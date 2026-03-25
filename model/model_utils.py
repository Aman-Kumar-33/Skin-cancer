import torch
import torch.nn as nn
from torchvision import models, transforms
from PIL import Image
import io

# 1. Map the class indices to their actual names (matching your training script)
CLASS_MAPPING = {
    0: 'Actinic keratoses (akiec)',
    1: 'Basal cell carcinoma (bcc)',
    2: 'Benign keratosis-like lesions (bkl)',
    3: 'Dermatofibroma (df)',
    4: 'Melanocytic nevi (nv)',
    5: 'Vascular lesions (vasc)',
    6: 'Melanoma (mel)' 
}

# 2. Exact normalization from your training script
NORM_MEAN = [0.49139968, 0.48215827, 0.44653124]
NORM_STD = [0.24703233, 0.24348505, 0.26158768]
INPUT_SIZE = 224

# Set up the transformation pipeline for incoming images
image_transform = transforms.Compose([
    transforms.Resize((INPUT_SIZE, INPUT_SIZE)),
    transforms.ToTensor(),
    transforms.Normalize(NORM_MEAN, NORM_STD)
])

def load_model(weights_path="model/best_model.pth"):
    """
    Initializes the DenseNet121 model and loads the trained weights.
    """
    # Initialize DenseNet121
    model = models.densenet121(pretrained=False)
    
    # Replace the classifier head for 7 classes
    num_ftrs = model.classifier.in_features
    model.classifier = nn.Linear(num_ftrs, 7)
    
    # Load the weights (mapping to CPU so it runs safely on Render later)
    checkpoint = torch.load(weights_path, map_location=torch.device('cpu'))
    
    # Load the state dictionary
    model.load_state_dict(checkpoint['model_state_dict'])
    
    # Set to evaluation mode
    model.eval()
    return model

def predict_image(image_bytes, model):
    """
    Takes raw image bytes from the frontend, applies transforms, and returns the prediction.
    """
    # Load image from bytes
    image = Image.open(io.BytesIO(image_bytes)).convert('RGB')
    
    # Apply transforms and add batch dimension (C, H, W) -> (1, C, H, W)
    input_tensor = image_transform(image).unsqueeze(0)
    
    # Make prediction
    with torch.no_grad():
        outputs = model(input_tensor)
        # Apply softmax to get percentages
        probabilities = torch.nn.functional.softmax(outputs[0], dim=0)
        
        # Get the highest probability class
        confidence, predicted_idx = torch.max(probabilities, 0)
        
    class_idx = predicted_idx.item()
    result = {
        "class_index": class_idx,
        "class_name": CLASS_MAPPING[class_idx],
        "confidence": round(confidence.item() * 100, 2), # percentage
        "all_probabilities": {CLASS_MAPPING[i]: round(p.item() * 100, 2) for i, p in enumerate(probabilities)}
    }
    
    return result