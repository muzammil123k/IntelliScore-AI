import easyocr
import os

# --- NEW: Import the PDF Converter ---
# We use a try/except block so this works whether run from the root or inside the folder
try:
    from app.utils import convert_pdf_to_image
except ImportError:
    # If running this script directly for testing
    try:
        from utils import convert_pdf_to_image
    except ImportError:
        # Fallback if utils.py isn't found (e.g., specific test setup)
        print("⚠️ Warning: PDF utility not found. PDF support disabled.")
        convert_pdf_to_image = lambda x: x 

print("⏳ Loading AI Model... (First time will take a minute)")
reader = easyocr.Reader(['en'], gpu=False) 

def extract_text_from_image(file_path):
    """
    Main OCR function.
    1. Checks file existence.
    2. Converts PDF -> Image (if needed).
    3. Runs OCR.
    """
    if not os.path.exists(file_path):
        return "❌ Error: File not found!"

    # --- INTELLIGENCE UPGRADE: Handle PDFs ---
    # This automatically converts a PDF to an image before reading
    try:
        image_path = convert_pdf_to_image(file_path)
    except Exception as e:
        return f"❌ Error converting PDF: {str(e)}"

    print(f"👀 Reading: {image_path}")
    
    # 2. Extract text (detail=0 returns a list of strings)
    try:
        result = reader.readtext(image_path, detail=0)
    except Exception as e:
        return f"❌ OCR Error: {str(e)}"
    
    # 3. Combine list of words into a single paragraph string
    return " ".join(result)

# --- TEST SECTION ---
if __name__ == "__main__":
    # Test path (adjust as needed)
    image_path = os.path.join("spi", "data", "raw_documents", "sample.jpg")
    
    # FIX: We now call the correct function name
    text = extract_text_from_image(image_path)
    
    print("\n" + "="*30)
    print("📄 RESULT:")
    print("="*30)
    print(text)
    print("="*30)