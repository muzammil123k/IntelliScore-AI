import re
import spacy

# Load AI Brain
try:
    nlp = spacy.load("en_core_web_sm")
except OSError:
    print("⚠️ AI Model missing.")
    nlp = spacy.blank("en")

def parse_generic_data(text):
    doc = nlp(text)
    uni_name = None
    person_name = None
    for ent in doc.ents:
        if ent.label_ == "ORG" and any(x in ent.text for x in ["University", "Institute", "College"]):
            if uni_name is None: uni_name = ent.text
        elif ent.label_ == "PERSON" and len(ent.text) > 3 and "University" not in ent.text:
            person_name = ent.text
    return uni_name, person_name

# --- 1. CNIC PARSER ---
def parse_cnic(text):
    data = {
        "type": "CNIC", "cnic_number": None, "name": None, "father_name": None, 
        "husband_name": None, "gender": None, "dob": None, "expiry_date": None
    }

    # 1. Typo Normalization
    clean_text = text.replace("Namnt", "Name").replace("Mrie", "Name") \
                     .replace("TathuNamn", "Father Name").replace("Numn", "Name") \
                     .replace("|", " ").replace(";", " ")

    # 2. CNIC & Gender
    match = re.search(r'\b\d{5}[- ]?\d{7}[- ]?(\d{1})\b', clean_text)
    if match:
        data['cnic_number'] = match.group(0).replace(" ", "-")
        data['gender'] = "F" if int(match.group(1)) % 2 == 0 else "M"

    # 3. Dates
    dates = re.findall(r'\d{2}[\./]\d{2}[\./]\d{4}', clean_text)
    if len(dates) >= 1: data['dob'] = dates[0]
    if len(dates) >= 3: data['expiry_date'] = dates[-1]

    # 4. Name (Stop at Father or Newline)
    name_match = re.search(r'Name[:\s]+(.*?)(?=\s+(?:Father|Husband))', clean_text, re.IGNORECASE)
    if name_match:
        raw = name_match.group(1).strip()
        # Filter "Zz": We remove words that are all uppercase if they are short (OCR noise)
        valid = [w for w in raw.split() if w.isalpha() and len(w) > 1 and w != "Zz"]
        data['name'] = " ".join(valid)

    # 5. Father Name (RELAXED REGEX)
    # We look for "Father Name", then grab words until we hit a digit or the word "Gender" or "Country"
    # The [^0-9]+ part means "keep reading as long as there are no numbers"
    father_match = re.search(r'Father Name[:\s]+([^0-9]+)', clean_text, re.IGNORECASE)
    
    if father_match:
        raw_father = father_match.group(1).strip()
        
        # Stop reading if we hit "Gender", "Country", or garbage like "Jm"
        # We take words that start with a Capital letter and are valid English-ish text
        valid_words = []
        for word in raw_father.split():
            # Stop if we hit known field keywords
            if word in ["Gender", "Country", "Identity", "Date", "M"]: 
                break
            # Filter garbage (like "Jm", "Unde" if they are lowercase or weird)
            if word[0].isupper() and word.isalpha() and len(word) > 1:
                 valid_words.append(word)

        data['father_name'] = " ".join(valid_words)

    return data

# --- 2. TICKET PARSER ---
def parse_ticket(text):
    data = {"type": "TICKET", "ticket_code": None, "passenger": None, "date": None}
    code = re.search(r'Code:\s*(\d+)', text)
    if code: data['ticket_code'] = code.group(1)
    date = re.search(r'(\d{2}-[A-Z]{3}-\d{2})', text)
    if date: data['date'] = date.group(1)
    name_match = re.search(r'Name\s+(?:Super Luxury\s+)?([A-Z\s]+?)(?=\s+Travel|Travel|$)', text, re.IGNORECASE)
    if name_match: data['passenger'] = name_match.group(1).strip()
    return data

# --- 3. VEHICLE CARD PARSER ---
def parse_vehicle_card(text):
    data = {"type": "VEHICLE_CARD", "authority": "Excise & Taxation Department", "owner_name": None, "father_name": None, "cnic_ntn": None, "registration_number": None, "registration_date": None}
    reg_match = re.search(r'\b[A-Z]{2,3}[-\s]?\d{3,4}\b', text)
    if reg_match: data['registration_number'] = reg_match.group(0)
    owner_match = re.search(r'Owne[rn]s\s+Name[:\s]+([A-Z\s]+?)(?=\s+F/H|F/|CNIC)', text, re.IGNORECASE)
    if owner_match: data['owner_name'] = owner_match.group(1).strip()
    fh_match = re.search(r'F/H\s+Name[:\s]+([A-Z\s]+?)(?=\s+CNIC|Address|HPA)', text, re.IGNORECASE)
    if fh_match: data['father_name'] = fh_match.group(1).strip()
    cnic_match = re.search(r'\b\d{5}[-]?\d{7}[-]?\d{1}\b|\b\d{9,}\b', text)
    if cnic_match: data['cnic_ntn'] = cnic_match.group(0)
    date_match = re.search(r'\d{4}-\d{2}-\d{2}', text)
    if date_match: data['registration_date'] = date_match.group(0)
    return data

# --- 4. UNI CARD PARSER (FINAL) ---
def parse_uni_card(text):
    data = {"type": "UNI_CARD", "university": None, "student_name": None, "registration_number": None, "program": None}
    
    # Uni Name
    uni_ai, name_ai = parse_generic_data(text)
    if uni_ai: data['university'] = uni_ai
    else:
        uni_match = re.search(r'([A-Za-z\s&]+(?:University|Institute)[A-Za-z\s&]*)', text, re.IGNORECASE)
        if uni_match: data['university'] = uni_match.group(1).strip()

    # ID Logic: Look for year-based ID first (e.g., 221-H440)
    batch_id = re.search(r'\b2[0-9][A-Z0-9l][-\s]?[A-Z0-9]{3,5}\b', text)
    general_id = re.search(r'\b\d{4}[-\s]?[A-Z]+[-\s]?\d+\b', text)

    if batch_id: data['registration_number'] = batch_id.group(0).replace(" ", "-")
    elif general_id: data['registration_number'] = general_id.group(0).replace(" ", "-")

    # Program
    prog_match = re.search(r'\b[BM]S\s?\(?\s?[A-Z]{2,}\s?\)?', text)
    if prog_match: data['program'] = prog_match.group(0)

    # Name Logic: The Nuclear Option
    clean_text = text
    if data['university']: clean_text = clean_text.replace(data['university'], "")
    if data['registration_number']: clean_text = clean_text.replace(data['registration_number'], "")
    
    name_match = re.search(r'\n([A-Z][a-z]+(?:\s[A-Z][a-z]+)+)', clean_text)
    if name_match:
        raw_name = name_match.group(1).strip()
        # STRICT FILTER: Remove words with digits (Removes V9nnt)
        valid_words = [w for w in raw_name.split() if w.isalpha()]
        data['student_name'] = " ".join(valid_words)
    elif name_ai:
        data['student_name'] = name_ai
    else:
        lines = [line for line in text.split('\n') if len(line) > 3]
        if lines: data['student_name'] = lines[-1]

    return data

def parse_generic(text):
    return {"type": "UNKNOWN_DOCUMENT", "raw_text_snippet": text[:100]}