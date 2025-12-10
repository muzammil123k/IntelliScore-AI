def classify_document(text):
    """
    Analyzes text to determine document category.
    """
    text_lower = text.lower()

    # 1. Check for CNIC keywords
    if "identity card" in text_lower or "pakistan" in text_lower and "family" in text_lower:
        return "CNIC"
    
    # 2. Check for Ticket keywords
    if "ticket" in text_lower or "travel" in text_lower or "passenger" in text_lower:
        return "TICKET"

    # 3. Check for University Card (Example for your future expansion)
    if "university" in text_lower or "student" in text_lower or "semester" in text_lower:
        return "UNI_CARD"

    return "UNKNOWN"