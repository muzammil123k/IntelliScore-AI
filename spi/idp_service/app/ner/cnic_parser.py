import re
import json

def parse_cnic_data(ocr_text):
    data = {
        "document_type": "CNIC",
        "cnic_number": None,
        "name": None,
        "father_name": None,
        "husband_name": None,
        "gender": None,
        "dob": None,
        "expiry_date": None
    }

    # 1. CLEANING: Remove typical OCR noise
    text = ocr_text.replace("Namnt", "Name").replace("|", " ").replace(";", " ")

    # 2. EXTRACT CNIC NUMBER & GENDER (Smart Logic)
    cnic_match = re.search(r'\b\d{5}[- ]?\d{7}[- ]?(\d{1})\b', text)
    if cnic_match:
        full_cnic = cnic_match.group(0).replace(" ", "-")
        last_digit = int(cnic_match.group(1))
        
        data['cnic_number'] = full_cnic
        
        # [cite_start]Smart Logic: Even = Female, Odd = Male [cite: 5]
        if last_digit % 2 == 0:
            data['gender'] = "F"
        else:
            data['gender'] = "M"

    # 3. EXTRACT DATES
    dates = re.findall(r'\d{2}[\./]\d{2}[\./]\d{4}', text)
    if len(dates) >= 1: data['dob'] = dates[0]
    if len(dates) >= 3: data['expiry_date'] = dates[-1]

    # 4. EXTRACT NAME
    name_match = re.search(r'Name\s+([A-Za-z\s]+?)(?=\s+Husband|Father|Gender|\d)', text, re.IGNORECASE)
    if name_match:
        data['name'] = name_match.group(1).strip()

    # 5. EXTRACT RELATION (Husband vs Father)
    # We strip the trailing " U" or single chars if they appear at the end
    husband_match = re.search(r'Husband Name\s+([A-Za-z\s]+)', text, re.IGNORECASE)
    father_match = re.search(r'Father Name\s+([A-Za-z\s]+)', text, re.IGNORECASE)

    if husband_match:
        # .rstrip removes trailing " U" or spaces
        raw_name = husband_match.group(1).strip()
        # Logic: If name ends with space+single letter (like " U"), remove it
        data['husband_name'] = re.sub(r'\s+[A-Z]$', '', raw_name)
    elif father_match:
        raw_name = father_match.group(1).strip()
        data['father_name'] = re.sub(r'\s+[A-Z]$', '', raw_name)

    return data

# --- TEST ---
if __name__ == "__main__":
    real_ocr_output = "PAKISTAN National Identity Card BLAMIC RLPUULIC OF Pamistan Namnt Shakeela Bano 74 Husband Name Muhammad Idrees U-,} Gender Country of Stay Pakistan Identity Number Dale of Birth 31304-1976973-6 04.09.1972 Date ol Issue Date 0/ Expiry 27.06.2022 27.06.2032 Hulder Signatune JE"
    print(json.dumps(parse_cnic_data(real_ocr_output), indent=4))