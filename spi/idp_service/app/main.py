from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import easyocr
import numpy as np
import cv2
from PIL import Image
import io
import re

app = FastAPI(title="KYC IDP Engine")

# CORS for Frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize OCR (Loads model into memory once on startup)
print("⏳ Loading EasyOCR Model... (This may take a moment)")
try:
    reader = easyocr.Reader(['en'], gpu=False) # Set gpu=True if you have NVIDIA working
    print("✅ EasyOCR Model Loaded Successfully")
except Exception as e:
    print(f"⚠️ Warning: OCR Model failed to load: {e}")
    reader = None

# --- 1. HEALTH CHECK (Fixes the Red Light) ---
@app.get("/")
@app.get("/health")
def health():
    return {"status": "active", "service": "KYC Engine", "gpu": False}

# --- 2. DOCUMENT PROCESSING LOGIC ---
def extract_cnic_info(text_list):
    """Simple Logic to find Name/ID in text"""
    data = {"raw_text": text_list}
    
    # Simple RegEx for Pakistan CNIC (12345-1234567-1)
    cnic_pattern = re.compile(r"\d{5}-\d{7}-\d{1}")
    
    for text in text_list:
        if cnic_pattern.search(text):
            data["cnic_number"] = cnic_pattern.search(text).group()
        if "Name" in text or "Father" in text:
            # Very basic extraction - in production, use coordinate parsing
            pass
            
    return data

@app.post("/process-document")
@app.post("/extract") 
async def extract_document(file: UploadFile = File(...)):
    if not reader:
        raise HTTPException(status_code=500, detail="OCR Model not initialized")

    try:
        # Read Image
        contents = await file.read()
        image = Image.open(io.BytesIO(contents)).convert('RGB')
        img_np = np.array(image)

        # Run OCR
        results = reader.readtext(img_np, detail=0)
        
        # Parse logic
        extracted_data = extract_cnic_info(results)
        
        return {
            "status": "success",
            "detected_type": "CNIC" if "cnic_number" in extracted_data else "GENERIC_DOC",
            "data": extracted_data,
            "message": "Extraction complete"
        }

    except Exception as e:
        import traceback
        traceback.print_exc()
        return {"status": "error", "message": str(e)}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)