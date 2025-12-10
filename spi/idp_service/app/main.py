from fastapi import FastAPI, UploadFile, File
import shutil
import os
import uvicorn
import sys

# --- SMART IMPORTS ---
# This block tries to find the modules no matter where you run the command from
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.append(current_dir) # Add 'app' folder to path
sys.path.append(os.path.dirname(current_dir)) # Add 'idp_service' folder

try:
    # Attempt 1: Standard Import (for Docker)
    from app.ocr_engine import extract_text_from_image
    from app.ner.classifier import classify_document
    from app.ner.parsers import parse_cnic, parse_ticket, parse_uni_card, parse_vehicle_card, parse_generic
    from app.database import save_document
except ImportError:
    # Attempt 2: Direct Import (for Local Testing)
    from ocr_engine import extract_text_from_image
    from ner.classifier import classify_document
    from ner.parsers import parse_cnic, parse_ticket, parse_uni_card, parse_vehicle_card, parse_generic
    from database import save_document
# ---------------------

app = FastAPI(title="SPI - Intelligent Document Processing API")
# --- NEW: Allow Frontend to Connect ---
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows ALL frontends (React, localhost, etc.)
    allow_credentials=True,
    allow_methods=["*"],  # Allow POST, GET, OPTIONS
    allow_headers=["*"],
)
UPLOAD_DIR = "temp_uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

@app.get("/")
def home():
    return {"message": "SPI IDP Service is Online 🟢"}

@app.post("/process-document")
async def process_document(file: UploadFile = File(...)):
    file_path = f"{UPLOAD_DIR}/{file.filename}"
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    try:
        # 1. OCR
        raw_text = extract_text_from_image(file_path)

        # 2. Classify
        doc_type = classify_document(raw_text)

        # 3. Extract
        if doc_type == "CNIC":
            extracted_data = parse_cnic(raw_text)
        elif doc_type == "TICKET":
            extracted_data = parse_ticket(raw_text)
        elif doc_type == "UNI_CARD":
            extracted_data = parse_uni_card(raw_text)
        elif doc_type == "VEHICLE_CARD":
            extracted_data = parse_vehicle_card(raw_text)
        else:
            extracted_data = parse_generic(raw_text)

        # 4. Save to Database
        # This will fail if 'motor' isn't installed. Run: pip install motor
        doc_id = await save_document(file.filename, doc_type, extracted_data)

        return {
            "status": "success",
            "document_id": doc_id,
            "filename": file.filename,
            "detected_type": doc_type,
            "data": extracted_data
        }

    except Exception as e:
        return {"status": "error", "message": str(e)}
    finally:
        if os.path.exists(file_path):
            os.remove(file_path)

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)