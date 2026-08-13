import re
import spacy

# Load spaCy model
try:
    nlp = spacy.load("en_core_web_sm")
except OSError:
    # Fallback if not downloaded yet
    nlp = None

# Regex patterns
EMAIL_REGEX = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
# Broad phone number regex (handles +91, standard Indian, and general international)
PHONE_REGEX = r'(?<![a-zA-Z0-9])(?:\+?\s*91[\-\s]*)?(?:\(?0?\d{2,5}\)?[\-\s]*)?\d{3,5}[\-\s]*\d{4,5}(?![a-zA-Z0-9])'
ADDRESS_REGEX = r'(?i)\b(?:[a-zA-Z0-9/,-]+\s+){2,20}(?:Pune|Mumbai|Maharashtra|India|Delhi)\b[\s,-]*(?:\d{6}|\d{3}\s\d{3})?'

IP_REGEX = r'\b(?:(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\.){3}(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\b'
CREDIT_CARD_REGEX = r'\b(?:\d[ -]*?){13,16}\b'
SSN_REGEX = r'\b\d{3}-\d{2}-\d{4}\b'
DOB_REGEX = r'\b(?:0[1-9]|[12][0-9]|3[01])[-/\.](?:0[1-9]|1[0-2])[-/\.](?:19|20)\d{2}\b|\b(?:19|20)\d{2}[-/\.](?:0[1-9]|1[0-2])[-/\.](?:0[1-9]|[12][0-9]|3[01])\b'

# Exclusions to prevent false positives
CIN_REGEX = r'\b[LU]\d{5}[A-Z]{2}\d{4}[A-Z]{3}\d{6}\b'
YEAR_REGEX = r'\b(?:19|20)\d{2}\b' # To avoid matching just years as phones

INVALID_PERSON_WORDS = {"office", "limited", "private", "company", "bank", "tower", 
                        "centre", "park", "trust", "red", "herring", "prospectus", 
                        "section", "india", "maharashtra", "pune", "mumbai", "floor", 
                        "building", "estate", "capital", "financial", "equity", 
                        "shares", "offer", "bid", "date", "person", "contact",
                        "industrial", "waterloo", "bse", "nse", "sebi", "limited",
                        "anchor", "investors", "investor", "promoter", "selling", 
                        "shareholder", "shareholders", "dated", "december", "book", 
                        "running", "lead", "companies", "act", "managers"}

class PIIDetector:
    def __init__(self):
        # Fallback load if needed
        global nlp
        if nlp is None:
            try:
                nlp = spacy.load("en_core_web_sm")
            except OSError:
                pass

    def detect(self, text):
        detected_pii = []
        
        # 1. Detect using Regex
        detected_pii.extend(self._find_regex(text, EMAIL_REGEX, "EMAIL"))
        detected_pii.extend(self._find_regex(text, IP_REGEX, "IP_ADDRESS"))
        detected_pii.extend(self._find_regex(text, SSN_REGEX, "SSN"))
        detected_pii.extend(self._find_regex(text, DOB_REGEX, "DOB"))
        
        # Phone numbers are tricky, we need to filter out years, CINs, etc.
        for match in re.finditer(PHONE_REGEX, text):
            val = match.group()
            digits_only = re.sub(r"\D", "", val)
            
            is_phone = False
            # Strong indicator: +91 or Indian landline 020 or starts with 9/8/7/6
            if len(digits_only) >= 10 and (val.replace(' ', '').startswith('+91') or val.replace(' ', '').startswith('91') or digits_only.startswith('9') or digits_only.startswith('8') or digits_only.startswith('7') or digits_only.startswith('6')):
                is_phone = True
            elif len(digits_only) >= 8 and (val.startswith('0') or '+91' in val.replace(' ', '')):
                is_phone = True
            
            # Formatted number without country code (e.g. 123-4567, 123 4567)
            if not is_phone and len(digits_only) >= 8 and len(digits_only) <= 12:
                if ' ' in val or '-' in val:
                    is_phone = True
            
            if is_phone and not re.search(IP_REGEX, val):
                detected_pii.append({
                    "value": val.strip(),
                    "type": "PHONE",
                    "start": match.start(),
                    "end": match.end()
                })
                
        # Credit cards - check against phone number matches to avoid overlap
        for match in re.finditer(CREDIT_CARD_REGEX, text):
            val = match.group()
            digits_only = re.sub(r"\D", "", val)
            if 13 <= len(digits_only) <= 16:
                # If we detected parts of it as phone, remove them and keep as CC
                detected_pii = [p for p in detected_pii if not (max(match.start(), p["start"]) < min(match.end(), p["end"]) and p["type"] == "PHONE")]
                if not self._is_overlapping(match.start(), match.end(), detected_pii):
                    detected_pii.append({
                        "value": val.strip(),
                        "type": "CREDIT_CARD",
                        "start": match.start(),
                        "end": match.end()
                    })

        # 2. Detect using spaCy NER
        if nlp:
            doc = nlp(text)
            for ent in doc.ents:
                if ent.label_ == "PERSON":
                    if not self._is_overlapping(ent.start_char, ent.end_char, detected_pii):
                        detected_pii.append({
                            "value": ent.text,
                            "type": "PERSON",
                            "start": ent.start_char,
                            "end": ent.end_char
                        })
                elif ent.label_ == "ORG":
                    # Ignore CIN numbers that spaCy might think are ORGs
                    if not re.fullmatch(CIN_REGEX, ent.text) and not self._is_overlapping(ent.start_char, ent.end_char, detected_pii):
                        detected_pii.append({
                            "value": ent.text,
                            "type": "COMPANY",
                            "start": ent.start_char,
                            "end": ent.end_char
                        })
                elif ent.label_ in ["GPE", "LOC", "FAC"]:
                    if not self._is_overlapping(ent.start_char, ent.end_char, detected_pii):
                        detected_pii.append({
                            "value": ent.text,
                            "type": "ADDRESS",
                            "start": ent.start_char,
                            "end": ent.end_char
                        })
        else:
            # Fallback simple custom logic if spaCy is not available
            
            # ADDRESS fallback first so it doesn't get swallowed by PERSON
            for match in re.finditer(ADDRESS_REGEX, text):
                val = match.group()
                if any(k in val.lower() for k in ['tower', 'village', 'taluka', 'marg', 'road', 'street', 'off ', 'phase', 'sector', 'block', 'floor', 'building', 'complex', 'centre', 'wing', 'bkc', 'east', 'west', 'south', 'north']):
                    if not self._is_overlapping(match.start(), match.end(), detected_pii):
                        detected_pii.append({
                            "value": val.strip(),
                            "type": "ADDRESS",
                            "start": match.start(),
                            "end": match.end()
                        })

            # Context-based PERSON detection
            for match in re.finditer(r'\b(?:Mr\.|Mrs\.|Ms\.|Dr\.|Name:|Contact(?: Person)?:|Promoter:|Director:|by)\s+([A-Z][a-z]+\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)\b', text):
                if not self._is_overlapping(match.start(1), match.end(1), detected_pii):
                    detected_pii.append({
                        "value": match.group(1),
                        "type": "PERSON",
                        "start": match.start(1),
                        "end": match.end(1)
                    })
                    
            # Standalone PERSON detection for Tables
            # We only want to match if the entire segment (separated by commas or newlines) is exactly 2-3 capitalized words
            for part in re.split(r'[,|\n]', text):
                part = part.strip()
                if re.fullmatch(r'[A-Z][a-z]+\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+)?', part):
                    words = set(part.lower().split())
                    if not words.intersection(INVALID_PERSON_WORDS):
                        # Find the index of this part in the original text
                        idx = text.find(part)
                        if idx != -1 and not self._is_overlapping(idx, idx + len(part), detected_pii):
                            detected_pii.append({
                                "value": part,
                                "type": "PERSON",
                                "start": idx,
                                "end": idx + len(part)
                            })

            # Look for Companies (words ending with Limited, Ltd, Pvt, Private)
            for match in re.finditer(r'\b([A-Z][a-zA-Z0-9-]+\s(?:[A-Z][a-zA-Z0-9-]+\s)*?(?:Limited|Ltd\.?|Private|Pvt\.?|Inc\.?|LLP|Corp\.?|Corporation))\b', text):
                if not self._is_overlapping(match.start(), match.end(), detected_pii):
                    detected_pii.append({
                        "value": match.group(),
                        "type": "COMPANY",
                        "start": match.start(),
                        "end": match.end()
                    })
                        
        # Sort by start index
        detected_pii.sort(key=lambda x: x["start"])
        return detected_pii

    def _find_regex(self, text, pattern, pii_type):
        results = []
        for match in re.finditer(pattern, text):
            results.append({
                "value": match.group(),
                "type": pii_type,
                "start": match.start(),
                "end": match.end()
            })
        return results

    def _is_overlapping(self, start, end, current_detections):
        for det in current_detections:
            if max(start, det["start"]) < min(end, det["end"]):
                return True
        return False
