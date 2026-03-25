import os
import glob
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader, Dataset
from torchvision import models, transforms
import pandas as pd
import numpy as np
from PIL import Image
from sklearn.model_selection import train_test_split
from tqdm import tqdm

# --- 1. CONFIGURATION & HYPERPARAMETERS ---
DATA_DIR = './data'
BATCH_SIZE = 32
EPOCHS = 10
LEARNING_RATE = 1e-3
INPUT_SIZE = 224
DEVICE = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")

# Explicitly map classes to indices to ensure consistency with the backend
CLASS_MAPPING = {
    'akiec': 0, 'bcc': 1, 'bkl': 2, 'df': 3,
    'nv': 4, 'vasc': 5, 'mel': 6
}

# Normalization stats from your notebook
NORM_MEAN = [0.49139968, 0.48215827, 0.44653124]
NORM_STD = [0.24703233, 0.24348505, 0.26158768]

# --- 2. DATA PREPARATION ---
def prepare_dataframes():
    print("Loading and preparing dataset...")
    # Read metadata
    df = pd.read_csv(os.path.join(DATA_DIR, 'HAM10000_metadata.csv'))
    
    # Map image IDs to their exact file paths across both part_1 and part_2 folders
    image_paths = glob.glob(os.path.join(DATA_DIR, 'HAM10000_images_part_*', '*.jpg'))
    imageid_path_dict = {os.path.splitext(os.path.basename(x))[0]: x for x in image_paths}
    
    df['path'] = df['image_id'].map(imageid_path_dict.get)
    df['cell_type_idx'] = df['dx'].map(CLASS_MAPPING.get)
    
    # LEAKAGE PREVENTION: Find lesions with duplicates vs single images
    df_undup = df.groupby('lesion_id').count()
    df_undup = df_undup[df_undup['image_id'] == 1]
    df_undup.reset_index(inplace=True)
    
    def get_duplicates(x):
        unique_list = list(df_undup['lesion_id'])
        return 'unduplicated' if x in unique_list else 'duplicated'

    df['duplicates'] = df['lesion_id'].apply(get_duplicates)
    
    # Isolate unduplicated images for a clean validation set
    df_undup_only = df[df['duplicates'] == 'unduplicated']
    y = df_undup_only['cell_type_idx']
    _, df_val = train_test_split(df_undup_only, test_size=0.2, random_state=101, stratify=y)
    
    # Everything not in validation goes to training
    def get_val_rows(x):
        val_list = list(df_val['image_id'])
        return 'val' if str(x) in val_list else 'train'

    df['train_or_val'] = df['image_id'].apply(get_val_rows)
    df_train = df[df['train_or_val'] == 'train']
    
    # CLASS IMBALANCE HANDLING: Duplicate rows of minority classes
    data_aug_rate = [15, 10, 5, 50, 0, 40, 5] # Corresponds to indices 0-6
    for i in range(7):
        if data_aug_rate[i]:
            df_train = pd.concat([df_train] + [df_train.loc[df_train['cell_type_idx'] == i, :]] * (data_aug_rate[i] - 1), ignore_index=True)
            
    return df_train.reset_index(), df_val.reset_index()

# --- 3. DATASET & DATALOADER ---
class HAM10000Dataset(Dataset):
    def __init__(self, df, transform=None):
        self.df = df
        self.transform = transform

    def __len__(self):
        return len(self.df)

    def __getitem__(self, index):
        image_path = self.df['path'][index]
        image = Image.open(image_path).convert('RGB')
        label = torch.tensor(int(self.df['cell_type_idx'][index]))

        if self.transform:
            image = self.transform(image)
        return image, label

# --- 4. MAIN TRAINING LOOP ---
def main():
    df_train, df_val = prepare_dataframes()
    print(f"Training samples: {len(df_train)} | Validation samples: {len(df_val)}")

    train_transform = transforms.Compose([
        transforms.Resize((INPUT_SIZE, INPUT_SIZE)),
        transforms.RandomHorizontalFlip(),
        transforms.RandomVerticalFlip(),
        transforms.RandomRotation(20),
        transforms.ColorJitter(brightness=0.1, contrast=0.1, hue=0.1),
        transforms.ToTensor(),
        transforms.Normalize(NORM_MEAN, NORM_STD)
    ])

    val_transform = transforms.Compose([
        transforms.Resize((INPUT_SIZE, INPUT_SIZE)),
        transforms.ToTensor(),
        transforms.Normalize(NORM_MEAN, NORM_STD)
    ])

    train_loader = DataLoader(HAM10000Dataset(df_train, transform=train_transform), batch_size=BATCH_SIZE, shuffle=True, num_workers=2)
    val_loader = DataLoader(HAM10000Dataset(df_val, transform=val_transform), batch_size=BATCH_SIZE, shuffle=False, num_workers=2)

    # Initialize Pretrained DenseNet121
    print("Initializing DenseNet121...")
    model = models.densenet121(pretrained=True)
    num_ftrs = model.classifier.in_features
    model.classifier = nn.Linear(num_ftrs, 7)
    model = model.to(DEVICE)

    optimizer = optim.Adam(model.parameters(), lr=LEARNING_RATE)
    criterion = nn.CrossEntropyLoss().to(DEVICE)

    best_val_acc = 0.0

    print(f"Starting training on {DEVICE}...")
    for epoch in range(1, EPOCHS + 1):
        # Training Phase
        model.train()
        train_loss, train_correct, train_total = 0.0, 0, 0
        
        loop = tqdm(train_loader, leave=False, desc=f"Epoch {epoch}/{EPOCHS} [Train]")
        for images, labels in loop:
            images, labels = images.to(DEVICE), labels.to(DEVICE)
            
            optimizer.zero_grad()
            outputs = model(images)
            loss = criterion(outputs, labels)
            loss.backward()
            optimizer.step()
            
            train_loss += loss.item() * images.size(0)
            _, predicted = torch.max(outputs, 1)
            train_total += labels.size(0)
            train_correct += (predicted == labels).sum().item()
            
            loop.set_postfix(loss=loss.item())

        train_acc = train_correct / train_total
        
        # Validation Phase
        model.eval()
        val_loss, val_correct, val_total = 0.0, 0, 0
        with torch.no_grad():
            for images, labels in tqdm(val_loader, leave=False, desc=f"Epoch {epoch}/{EPOCHS} [Val]"):
                images, labels = images.to(DEVICE), labels.to(DEVICE)
                outputs = model(images)
                loss = criterion(outputs, labels)
                
                val_loss += loss.item() * images.size(0)
                _, predicted = torch.max(outputs, 1)
                val_total += labels.size(0)
                val_correct += (predicted == labels).sum().item()

        val_acc = val_correct / val_total
        
        print(f"Epoch {epoch}/{EPOCHS} - Train Acc: {train_acc:.4f} | Val Acc: {val_acc:.4f}")

        # Checkpoint Saving
        if val_acc > best_val_acc:
            best_val_acc = val_acc
            torch.save({
                'epoch': epoch,
                'model_state_dict': model.state_dict(),
                'optimizer_state_dict': optimizer.state_dict(),
                'val_acc': val_acc
            }, 'model/best_model.pth')
            print(f"--> Saved new best model with Val Acc: {val_acc:.4f}")

    print("Training Complete!")

if __name__ == '__main__':
    main()