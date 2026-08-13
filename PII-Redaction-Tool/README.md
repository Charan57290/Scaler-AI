# PII Redaction Tool

## 1. Project Objective
This project is an automated document processing pipeline that detects and redacts Personally Identifiable Information (PII) from legal and financial documents. It processes the input `Red Herring Prospectus.docx` and generates a sanitized `redacted_prospectus.docx` using realistic fake replacements, without destroying the underlying document structure or formatting.

## 2. Assignment Requirements
The goal of this assignment is to automatically detect and replace PII entities in a 127-page financial prospectus. The pipeline must traverse paragraphs, table rows, headers, and footers while strictly preserving document styling (bolding, italics, runs). The final output must consistently map the same fake PII string to the same original PII string to maintain document coherence.

## 3. PII Categories Supported
The tool actively detects and replaces the following entity categories:
- **PERSON**: Full names of individuals (using fallback context heuristics).
- **COMPANY**: Corporate entities and organizations.
- **PHONE**: Indian mobile and landline numbers.
- **EMAIL**: Email addresses.
- **ADDRESS**: Physical, corporate, and mailing addresses.
- **IP_ADDRESS**: IPv4 addresses.
- **CREDIT_CARD**: Standard 13-16 digit credit cards.
- **SSN**: Social Security Numbers.
- **DOB**: Standard Dates of Birth.

## 4. Technology Stack
- **Python 3**: Core language.
- **python-docx**: Used for safely parsing, traversing, and rewriting complex XML structures of the `.docx` file without stripping out embedded runs or styling.
- **Faker**: Used to dynamically generate realistic, locale-aware fake data to replace detected PII.
- **Regex**: Core pattern matching engine used for detection, acting as a standalone fallback when large Machine Learning NLP models (like spaCy) fail to load on restricted enterprise networks.

## 5. Detection Methodology
Because the `en_core_web_sm` spaCy model could not be downloaded in the restricted environment, this project implements a highly structured, custom fallback detection system using `re` patterns:
- **Deterministic Patterns**: Emails, Phone numbers, IPs, and SSNs use tight regex patterns with lookbehinds and validation loops (to ensure we don't accidentally redact financial figures).
- **Contextual Patterns**: PERSON detection searches for structural anchors (e.g., `Mr.`, `Name:`) and utilizes strict capitalized-word counting bounded by an extensive negative look-up set (e.g. ignoring phrases containing "Office", "Limited", "Bank").
- **Address Blocks**: Looks for address-specific keywords (e.g. "Village", "Tower") combined with geographical anchors ("India", "Pune") and 6-digit pin codes.

## 6. Replacement Methodology
The system uses `src/replacer.py` utilizing the `Faker` library. 
To guarantee consistency across a 127-page document, the replacer maintains an internal memory state (`self.memory = {}`). The first time a specific PII string (e.g., "John Doe") is detected, a fake replacement is generated. Any subsequent detection of the exact same string will retrieve the identical replacement from memory. 

## 7. DOCX Processing Approach
Unlike basic scripts that simply run `paragraph.text.replace()`, this pipeline deeply iterates through the nested XML components of the `Document`:
- Headers
- Footers
- Tables -> Rows -> Cells
- Paragraphs -> Runs
It attempts replacement exclusively at the `Run` level first. By only swapping the text payload inside an isolated `Run` object, all rich text formatting (bold, italics, underlines) is fully preserved.

## 8. Installation Instructions
1. Ensure Python 3.8+ is installed.
2. Clone the repository and navigate into it.
3. Create a virtual environment:
   `python -m venv venv`
4. Activate the virtual environment:
   - Windows: `.\venv\Scripts\activate`
   - Mac/Linux: `source venv/bin/activate`
5. Install dependencies:
   `pip install -r requirements.txt`

## 9. Usage Instructions
1. Place the target document inside the `input/` folder and name it `Red Herring Prospectus.docx`.
2. Run the processing pipeline:
   `python -m src.pipeline`
3. Check the `output/` folder for `redacted_prospectus.docx`.

To generate an evaluation report:
`python -m src.evaluator`

To run the full unit test suite:
`python -m unittest discover -s tests -v`

## 10. Project Structure
```
PII-Redaction-Tool/
│
├── input/
│   └── Red Herring Prospectus.docx      <- Original File
│
├── output/
│   ├── redacted_prospectus.docx         <- Generated output
│   └── evaluation_report.txt            <- Generated report
│
├── src/
│   ├── detectors.py                     <- Detection logic & regex
│   ├── evaluator.py                     <- TP/FP/FN Metrics
│   ├── pipeline.py                      <- DOCX Traversal
│   └── replacer.py                      <- Faker replacement logic
│
├── tests/                               <- Automated Unit Tests
│   ├── test_detectors.py
│   ├── test_evaluator.py
│   ├── test_pipeline.py
│   └── test_replacer.py
│
├── README.md
└── requirements.txt
```

## 11. Evaluation Methodology
Because evaluating a 127-page document manually is inefficient, we generated a verifiable ground truth by extracting a representative evaluation sample: the first 30 paragraphs and the first 3 tables of the prospectus. 
This sample was manually annotated with exact EXPECTED values. The `evaluator.py` script automatically runs the detector against this sample and mathematically calculates True Positives, False Positives, and False Negatives.

## 12. Actual Evaluation Results
| PII Type | TP | FP | FN | Precision | Recall |
|---|---|---|---|---|---|
| PERSON | 9 | 4 | 3 | 0.6923 | 0.7500 |
| COMPANY | 8 | 5 | 1 | 0.6154 | 0.8889 |
| ADDRESS | 5 | 1 | 2 | 0.8333 | 0.7143 |
| PHONE | 8 | 0 | 2 | 1.0000 | 0.8000 |
| EMAIL | 11 | 0 | 0 | 1.0000 | 1.0000 |

*Overall Precision: 0.8039 | Overall Recall: 0.8367*

## 13. False Positives
- **PERSON**: "Anchor Investors" and "Chartered Accountants". Because these are capitalized two-word phrases that lack standard corporate suffixes (like "Ltd" or "Pvt"), the fallback logic misclassified them as names.
- **COMPANY**: "BSE Limited" was detected. While technically a company, in the context of stock exchanges it shouldn't always be redacted.

## 14. False Negatives
- **PERSON**: "Soumavo Sarkar" was missed because it fell into an overlapping text segment where the surrounding context threw off the delimiter boundary checks.
- **PHONE**: "+91 22 40094400" was missed because the regex relies heavily on specific spatial arrangements for Indian area codes to avoid accidentally redacting financial amounts.

## 15. Limitations
- **No Machine Learning**: Relying purely on heuristics and regex restricts recall for ambiguous text compared to using a BERT/spaCy based NER model.
- **Accuracy Metric Omitted**: The system correctly reports Precision and Recall but explicitly omits Accuracy. In unbounded token classification, calculating True Negatives on 50,000 unredacted words falsely inflates Accuracy to >99%, rendering it mathematically meaningless for this task. 
