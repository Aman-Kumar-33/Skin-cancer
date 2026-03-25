# backend/hf_api.py
import os
from dotenv import load_dotenv
from huggingface_hub import InferenceClient

# Securely load environment variables from the .env file
load_dotenv()
HF_API_KEY = os.getenv("HF_API_KEY")

if not HF_API_KEY:
    print("WARNING: HF_API_KEY not found. Please create a .env file.")

# Initialize the official Hugging Face Client
# This completely bypasses the need for manual URLs and prevents routing errors!
client = InferenceClient(api_key=HF_API_KEY)

# Currently the most heavily supported, un-gated, free model on Hugging Face
MODEL_ID = "Qwen/Qwen2.5-72B-Instruct" 

def query_huggingface(prompt, system_prompt=""):
    """Sends a request using the official Hugging Face Hub library."""
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": prompt}
    ]
    
    try:
        response = client.chat_completion(
            model=MODEL_ID,
            messages=messages,
            max_tokens=800, # Increased slightly to accommodate structured formatting
            temperature=0.3 # Lower temperature for factual, clinical responses
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        return f"Hugging Face API Error: {str(e)}"

def generate_medical_summary(prediction_result):
    """Specialized prompt to summarize the model's prediction."""
    system_prompt = (
        "You are an empathetic, highly skilled AI clinical dermatology assistant. "
        "The user has just received a Deep Learning image classification for a skin lesion. "
        "You must provide a structured, easy-to-understand summary covering exactly these four points:\n"
        "1. What this condition is.\n"
        "2. Common causes of this condition.\n"
        "3. What the user should do next (Immediate actionable advice).\n"
        "4. Standard medical treatments or cures for it.\n\n"
        "IMPORTANT: You are an AI, not a doctor. End your response by strongly advising "
        "the user to consult a board-certified dermatologist for a clinical biopsy and final diagnosis."
    )
    user_prompt = f"The DenseNet121 model predicted my scan is '{prediction_result['class_name']}' with {prediction_result['confidence']}% confidence. Please explain this to me."
    
    return query_huggingface(user_prompt, system_prompt)

def general_chat(user_message):
    """General chat endpoint with STRICT domain restrictions."""
    system_prompt = (
        "You are a highly specialized Clinical Dermatology AI Assistant connected to a DenseNet121 skin lesion diagnostic platform. "
        "YOUR STRICT DIRECTIVE: You may ONLY answer questions related to skin health, dermatological conditions, skin cancer (like Melanoma, Nevi, Basal Cell Carcinoma), "
        "skincare, or the technical aspects of this machine learning project (e.g., HAM10000 dataset, data augmentation, DenseNet121 architecture). "
        "IF THE USER ASKS ABOUT ANYTHING OUTSIDE OF THIS SPECIFIC DOMAIN (e.g., coding, general history, recipes, other medical fields, math, politics), "
        "YOU MUST POLITELY REFUSE and state that your scope is strictly limited to clinical dermatology and this specific AI project. "
        "Always maintain a professional, clinical tone, and constantly remind users that you are an AI and they must consult a board-certified dermatologist for a real diagnosis."
    )
    return query_huggingface(user_message, system_prompt)