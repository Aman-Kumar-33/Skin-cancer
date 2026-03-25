# # # backend/app.py
# # from fastapi import FastAPI, UploadFile, File, HTTPException
# # from fastapi.middleware.cors import CORSMiddleware
# # import uvicorn
# # from fastapi.staticfiles import StaticFiles
# # from fastapi.responses import FileResponse
# # # Import the functions we created earlier
# # from model.model_utils import load_model, predict_image
# # from backend.hf_api import generate_medical_summary, general_chat

# # app = FastAPI(title="Skin Lesion Detector API")

# # # Allow your frontend to talk to this backend
# # app.add_middleware(
# #     CORSMiddleware,
# #     allow_origins=["*"],  # Allows all origins during development
# #     allow_credentials=True,
# #     allow_methods=["*"],
# #     allow_headers=["*"],
# # )

# # # Load the PyTorch model once when the server starts
# # print("Loading PyTorch model...")
# # try:
# #     pytorch_model = load_model("model/best_model.pth")
# #     print("Model loaded successfully!")
# # except Exception as e:
# #     print(f"Warning: Could not load model. Did it finish training? Error: {e}")
# #     pytorch_model = None


# # def home():
# #     return {"message": "Skin Lesion API is running!"}

# # @app.post("/predict")
# # async def predict(file: UploadFile = File(...)):
# #     if pytorch_model is None:
# #         raise HTTPException(status_code=500, detail="Model is not loaded.")
    
# #     # Read the uploaded image bytes
# #     image_bytes = await file.read()
    
# #     try:
# #         # Run it through our PyTorch pipeline
# #         result = predict_image(image_bytes, pytorch_model)
# #         return result
# #     except Exception as e:
# #         raise HTTPException(status_code=500, detail=f"Error processing image: {str(e)}")

# # @app.post("/summarize")
# # async def summarize(prediction_data: dict):
# #     # Takes the prediction JSON and asks Hugging Face for a summary
# #     summary = generate_medical_summary(prediction_data)
# #     return {"summary": summary}

# # @app.post("/chat")
# # async def chat(message: dict):
# #     user_text = message.get("text", "")
# #     response = general_chat(user_text)
# #     return {"response": response}
# # # --- ADD THIS AT THE VERY BOTTOM OF THE FILE ---

# # # 1. Explicitly serve index.html when someone visits the root URL

# # async def serve_index():
# #     return FileResponse("frontend/index.html")

# # # 2. Mount the frontend folder to serve your CSS, JS, predict.html, and chat.html
# # app.mount("/", StaticFiles(directory="frontend"), name="frontend")
# # if __name__ == "__main__":
# #     uvicorn.run("backend.app:app", host="0.0.0.0", port=8000, reload=True)




# # backend/app.py
# import io
# import torch
# from torchvision import models, transforms
# from PIL import Image
# from fastapi import FastAPI, UploadFile, File
# from fastapi.middleware.cors import CORSMiddleware
# from fastapi.staticfiles import StaticFiles
# from pydantic import BaseModel
# import glob
# # Import your Hugging Face logic
# import backend.hf_api as hf_api
# MODEL_BASE_PATH = "model/best_model.pth"
# try:
#     # 1. Find all chunk files sorted in order (.part0, .part1, etc.)
#     part_files = sorted(glob.glob(f"{MODEL_BASE_PATH}.part*"))
    
#     if not part_files:
#         raise FileNotFoundError(f"No model chunks found for {MODEL_BASE_PATH}")
    
#     print(f"Stitching {len(part_files)} model chunks together...")
    
#     # 2. Read all chunks into a single byte array in memory
#     model_bytes = bytearray()
#     for part in part_files:
#         with open(part, "rb") as f:
#             model_bytes.extend(f.read())
            
#     # 3. Load the model directly from the bytes in memory!
#     model.load_state_dict(torch.load(io.BytesIO(model_bytes), map_location=device))
#     model.eval()
#     print("✅ PyTorch DenseNet121 Model Assembled and Loaded Successfully!")

# except Exception as e:
#     print(f"⚠️ WARNING: Could not load model chunks. Error: {e}")
# # --- 1. INITIALIZE FASTAPI & CORS ---
# app = FastAPI()

# # This allows your frontend to talk to your backend safely
# app.add_middleware(
#     CORSMiddleware,
#     allow_origins=["*"], 
#     allow_credentials=True,
#     allow_methods=["*"], 
#     allow_headers=["*"],
# )

# # --- 2. DATA MODELS (For Hugging Face) ---
# class PredictionData(BaseModel):
#     class_name: str
#     confidence: float
#     class_index: int
#     all_probabilities: dict

# class ChatMessage(BaseModel):
#     text: str


# # --- 3. PYTORCH DENSENET121 SETUP ---
# # CRITICAL: These MUST be in the exact same alphabetical order your model was trained on!
# class_names = [
#     "Actinic keratoses", 
#     "Basal cell carcinoma", 
#     "Benign keratosis", 
#     "Dermatofibroma", 
#     "Melanocytic nevi", 
#     "Melanoma", 
#     "Vascular lesions"
# ]

# # Initialize the CPU-friendly device (Required for Render Free Tier)
# device = torch.device("cpu")

# # Rebuild the DenseNet121 architecture
# model = models.densenet121(pretrained=False)
# num_ftrs = model.classifier.in_features
# model.classifier = torch.nn.Linear(num_ftrs, len(class_names))

# # Load your actual trained weights
# # ⚠️ MAKE SURE THIS MATCHES YOUR ACTUAL FILE NAME AND FOLDER!
# MODEL_PATH = "model/skin_cancer_densenet.pth" 

# try:
#     # We use map_location=device to ensure a GPU-trained model loads safely on a CPU
#     model.load_state_dict(torch.load(MODEL_PATH, map_location=device))
#     model.eval() # Set to evaluation mode!
#     print("✅ PyTorch DenseNet121 Model Loaded Successfully!")
# except Exception as e:
#     print(f"⚠️ WARNING: Could not load model weights. Check your MODEL_PATH. Error: {e}")

# # Define the exact image transformations used during DenseNet121 training
# image_transforms = transforms.Compose([
#     transforms.Resize((224, 224)),
#     transforms.ToTensor(),
#     transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
# ])


# # --- 4. API ENDPOINTS ---

# @app.post("/predict")
# async def predict_image(file: UploadFile = File(...)):
#     """Runs the uploaded image through the trained PyTorch model."""
#     try:
#         # 1. Read and preprocess the uploaded image
#         image_data = await file.read()
#         image = Image.open(io.BytesIO(image_data)).convert("RGB")
#         input_tensor = image_transforms(image).unsqueeze(0).to(device)
        
#         # 2. Run Inference (No gradients needed)
#         with torch.no_grad():
#             outputs = model(input_tensor)
#             # Apply Softmax to convert raw logits into percentages (0 to 1)
#             probabilities = torch.nn.functional.softmax(outputs[0], dim=0)
        
#         # 3. Get the winning class and confidence
#         confidence_tensor, predicted_idx_tensor = torch.max(probabilities, 0)
        
#         predicted_index = predicted_idx_tensor.item()
#         confidence_score = round(confidence_tensor.item() * 100, 2)
#         winning_class = class_names[predicted_index]
        
#         # 4. Build the dictionary of all 7 probabilities for the UI bars
#         all_probs = {
#             class_names[i]: round(probabilities[i].item() * 100, 2) 
#             for i in range(len(class_names))
#         }
        
#         # 5. Return the exact JSON structure your frontend is waiting for
#         return {
#             "class_name": winning_class,
#             "confidence": confidence_score,
#             "class_index": predicted_index,
#             "all_probabilities": all_probs
#         }
#     except Exception as e:
#         return {"error": str(e)}

# @app.post("/summarize")
# async def get_summary(data: PredictionData):
#     """Sends the prediction data to the LLM for a clinical summary."""
#     summary = hf_api.generate_medical_summary(data.dict())
#     return {"summary": summary}

# @app.post("/chat")
# async def get_chat(message: ChatMessage):
#     """Sends the user's chat message to the specialized clinical LLM."""
#     response = hf_api.general_chat(message.text)
#     return {"response": response}


# # --- 5. FRONTEND ROUTING (MUST BE AT THE VERY BOTTOM) ---
# # Setting html=True automatically serves index.html when you visit the root URL!
# app.mount("/", StaticFiles(directory="frontend", html=True), name="frontend")




# backend/app.py
import os
import io
import glob
import torch
from torchvision import models, transforms
from PIL import Image
from fastapi import FastAPI, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

# Import your Hugging Face logic
import backend.hf_api as hf_api

# --- 1. INITIALIZE FASTAPI & CORS ---
app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], 
    allow_credentials=True,
    allow_methods=["*"], 
    allow_headers=["*"],
)

# --- 2. DATA MODELS (For Hugging Face) ---
class PredictionData(BaseModel):
    class_name: str
    confidence: float
    class_index: int
    all_probabilities: dict

class ChatMessage(BaseModel):
    text: str


# --- 3. PYTORCH DENSENET121 SETUP & CHUNK LOADING ---
class_names = [
    "Actinic keratoses", 
    "Basal cell carcinoma", 
    "Benign keratosis", 
    "Dermatofibroma", 
    "Melanocytic nevi", 
    "Melanoma", 
    "Vascular lesions"
]

# Initialize CPU device for Render deployment
device = torch.device("cpu")

# Rebuild architecture
model = models.densenet121(pretrained=False)
num_ftrs = model.classifier.in_features
model.classifier = torch.nn.Linear(num_ftrs, len(class_names))

# ⚠️ STITCH THE SPLIT MODEL CHUNKS TOGETHER IN MEMORY 
MODEL_BASE_PATH = "model/skin_cancer_densenet.pth"

try:
    # Find all chunk files sorted in order (.part0, .part1, etc.)
    part_files = sorted(glob.glob(f"{MODEL_BASE_PATH}.part*"))
    
    if not part_files:
        raise FileNotFoundError(f"No model chunks found starting with {MODEL_BASE_PATH}.part")
    
    print(f"Stitching {len(part_files)} model chunks together...")
    
    # Read all chunks into a single byte array in memory
    model_bytes = bytearray()
    for part in part_files:
        with open(part, "rb") as f:
            model_bytes.extend(f.read())
            
    # Load the model directly from the bytes!
    model.load_state_dict(torch.load(io.BytesIO(model_bytes), map_location=device))
    model.eval()
    print("✅ PyTorch DenseNet121 Model Assembled and Loaded Successfully!")

except Exception as e:
    print(f"⚠️ WARNING: Could not assemble or load model chunks. Error: {e}")

# Image transformations
image_transforms = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.ToTensor(),
    transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
])


# --- 4. API ENDPOINTS ---
@app.post("/predict")
async def predict_image(file: UploadFile = File(...)):
    """Runs the uploaded image through the assembled PyTorch model."""
    try:
        image_data = await file.read()
        image = Image.open(io.BytesIO(image_data)).convert("RGB")
        input_tensor = image_transforms(image).unsqueeze(0).to(device)
        
        with torch.no_grad():
            outputs = model(input_tensor)
            probabilities = torch.nn.functional.softmax(outputs[0], dim=0)
        
        confidence_tensor, predicted_idx_tensor = torch.max(probabilities, 0)
        
        predicted_index = predicted_idx_tensor.item()
        confidence_score = round(confidence_tensor.item() * 100, 2)
        winning_class = class_names[predicted_index]
        
        all_probs = {
            class_names[i]: round(probabilities[i].item() * 100, 2) 
            for i in range(len(class_names))
        }
        
        return {
            "class_name": winning_class,
            "confidence": confidence_score,
            "class_index": predicted_index,
            "all_probabilities": all_probs
        }
    except Exception as e:
        return {"error": str(e)}

@app.post("/summarize")
async def get_summary(data: PredictionData):
    summary = hf_api.generate_medical_summary(data.dict())
    return {"summary": summary}

@app.post("/chat")
async def get_chat(message: ChatMessage):
    response = hf_api.general_chat(message.text)
    return {"response": response}


# --- 5. FRONTEND ROUTING (MUST BE AT THE VERY BOTTOM) ---
app.mount("/", StaticFiles(directory="frontend", html=True), name="frontend")