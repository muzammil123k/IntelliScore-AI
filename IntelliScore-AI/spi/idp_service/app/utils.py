import fitz  # This is PyMuPDF
import os

def convert_pdf_to_image(file_path):
    """
    Checks if a file is a PDF. If yes, converts the first page to an image.
    Returns the path to the image.
    """
    # 1. Check extension
    if not file_path.lower().endswith(".pdf"):
        return file_path  # It's already an image, do nothing

    print(f"📄 Detected PDF: {file_path}. Converting to image...")

    # 2. Open PDF
    doc = fitz.open(file_path)
    if len(doc) < 1:
        raise ValueError("PDF is empty!")

    # 3. Get First Page (KYC docs usually have the ID on page 1)
    page = doc.load_page(0) 
    pix = page.get_pixmap()

    # 4. Save as Image
    image_path = file_path.replace(".pdf", ".jpg")
    pix.save(image_path)
    
    doc.close()
    return image_path