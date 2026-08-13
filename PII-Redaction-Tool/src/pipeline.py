import os
from collections import defaultdict
from docx import Document
from src.detectors import PIIDetector
from src.replacer import PIIReplacer

class DocumentPipeline:
    def __init__(self):
        self.detector = PIIDetector()
        self.replacer = PIIReplacer(seed=42)
        self.stats = {
            "paragraphs_processed": 0,
            "tables_processed": 0,
            "cells_processed": 0,
            "detections": defaultdict(int),
            "total_replacements": 0,
            "unique_pii": set()
        }

    def process_document(self, input_path, output_path):
        doc = Document(input_path)
        
        # Process Headers and Footers
        for section in doc.sections:
            if section.header:
                for p in section.header.paragraphs:
                    self._process_paragraph(p)
                for table in section.header.tables:
                    self._process_table(table)
            if section.footer:
                for p in section.footer.paragraphs:
                    self._process_paragraph(p)
                for table in section.footer.tables:
                    self._process_table(table)

        # Process main document paragraphs
        for p in doc.paragraphs:
            self._process_paragraph(p)
            
        # Process main document tables
        for table in doc.tables:
            self._process_table(table)

        doc.save(output_path)
        
        return self._generate_summary()

    def _process_table(self, table):
        self.stats["tables_processed"] += 1
        for row in table.rows:
            for cell in row.cells:
                self.stats["cells_processed"] += 1
                for p in cell.paragraphs:
                    self._process_paragraph(p)

    def _process_paragraph(self, paragraph):
        self.stats["paragraphs_processed"] += 1
        
        text = paragraph.text
        if not text.strip():
            return
            
        detections = self.detector.detect(text)
        if not detections:
            return
            
        processed_detections = self.replacer.process_detections(detections)
        
        # Sort by length descending to replace longer strings first and avoid partial overlaps
        processed_detections = sorted(processed_detections, key=lambda x: len(x["value"]), reverse=True)
        
        for det in processed_detections:
            orig = det["value"]
            rep = det["replacement"]
            
            self.stats["detections"][det["type"]] += 1
            self.stats["total_replacements"] += 1
            self.stats["unique_pii"].add(orig)
            
            self._replace_text_in_paragraph(paragraph, orig, rep)

    def _replace_text_in_paragraph(self, paragraph, orig, rep):
        # 1. Try to replace within individual runs (preserves formatting perfectly)
        for run in paragraph.runs:
            if orig in run.text:
                run.text = run.text.replace(orig, rep)
                
        # 2. Check if the text still exists (meaning it spans across multiple runs)
        if orig in paragraph.text:
            # Fallback: Replace the entire paragraph text. 
            # This loses inline run formatting (bold/italic on specific words) 
            # but guarantees redaction, which is the primary requirement.
            # Paragraph-level formatting (alignment, spacing) is preserved.
            paragraph.text = paragraph.text.replace(orig, rep)

    def _generate_summary(self):
        summary = [
            "--- Processing Summary ---",
            f"Paragraphs Processed: {self.stats['paragraphs_processed']}",
            f"Tables Processed: {self.stats['tables_processed']}",
            f"Cells Processed: {self.stats['cells_processed']}",
            "Detections by Type:"
        ]
        
        for pii_type, count in self.stats["detections"].items():
            summary.append(f"  - {pii_type}: {count}")
            
        summary.append(f"Total Replacements: {self.stats['total_replacements']}")
        summary.append(f"Unique PII Values Replaced: {len(self.stats['unique_pii'])}")
        
        return "\n".join(summary)

if __name__ == "__main__":
    pipeline = DocumentPipeline()
    input_file = "input/Red Herring Prospectus.docx"
    output_file = "output/redacted_prospectus.docx"
    
    if os.path.exists(input_file):
        print("Starting processing. This may take a few minutes...")
        summary = pipeline.process_document(input_file, output_file)
        print(summary)
        print(f"\nProcessing complete. Redacted document saved to {output_file}")
    else:
        print(f"Error: {input_file} not found.")
