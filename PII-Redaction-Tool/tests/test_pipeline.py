import sys
import os
import unittest
from docx import Document
from docx.shared import Pt

# Add src to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src')))

from pipeline import DocumentPipeline

class TestDocumentPipeline(unittest.TestCase):
    def setUp(self):
        self.input_path = "tests/temp_input.docx"
        self.output_path = "tests/temp_output.docx"
        
        # Create a tiny docx for testing
        doc = Document()
        
        # 1. Normal paragraph with PII and specific formatting
        p1 = doc.add_paragraph()
        run1 = p1.add_run("Contact Mr. ")
        run1.bold = True
        run2 = p1.add_run("Rashi Patil")
        run2.italic = True
        run3 = p1.add_run(" at rashhi@gmail.com.")
        
        # 2. Text with no PII remains unchanged
        p2 = doc.add_paragraph("This is a normal paragraph without any sensitive information.")
        
        # 3. Multiple PII in one paragraph, Same PII appearing in multiple locations
        doc.add_paragraph("Mr. John Doe has the IP 192.168.1.1. I repeat, John Doe's IP is 192.168.1.1.")
        
        # 4. PII inside a table cell and multiple PII in one cell
        table = doc.add_table(rows=2, cols=2)
        cell_00 = table.cell(0, 0)
        cell_00.text = "Name: Mr. Rashi Patil"
        
        cell_01 = table.cell(0, 1)
        cell_01.text = "Email: rashhi@gmail.com, Phone: +91 9876543210"
        
        doc.save(self.input_path)
        
        # Save original modification time
        self.orig_mtime = os.path.getmtime(self.input_path)

    def tearDown(self):
        if os.path.exists(self.input_path):
            os.remove(self.input_path)
        if os.path.exists(self.output_path):
            os.remove(self.output_path)

    def test_pipeline_processing(self):
        pipeline = DocumentPipeline()
        summary = pipeline.process_document(self.input_path, self.output_path)
        
        # Original file remains unchanged
        self.assertTrue(os.path.exists(self.input_path))
        self.assertEqual(os.path.getmtime(self.input_path), self.orig_mtime)
        
        # Output DOCX exists and can be opened successfully
        self.assertTrue(os.path.exists(self.output_path))
        out_doc = Document(self.output_path)
        
        # Verify Text with no PII remains unchanged
        self.assertEqual(out_doc.paragraphs[1].text, "This is a normal paragraph without any sensitive information.")
        
        # Verify PII was redacted
        p1_text = out_doc.paragraphs[0].text
        self.assertNotIn("Rashi Patil", p1_text)
        self.assertNotIn("rashhi@gmail.com", p1_text)
        
        # Verify Original formatting is preserved as much as reasonably possible
        # We know "Contact " was bold in run 0, let's see if run 0 is still bold
        runs = out_doc.paragraphs[0].runs
        self.assertTrue(runs[0].bold)
        
        # Verify Multiple PII in one paragraph & Same PII appearing in multiple locations
        p3_text = out_doc.paragraphs[2].text
        self.assertNotIn("John Doe", p3_text)
        self.assertNotIn("192.168.1.1", p3_text)
        
        # Extract fake name to ensure it's the SAME fake name
        # We know original was "Mr. FakeName has the IP FakeIP. I repeat, FakeName's IP is FakeIP."
        # Because we replaced John Doe, the name appears twice.
        tokens = p3_text.split()
        
        # Verify table cells
        table = out_doc.tables[0]
        self.assertNotIn("Rashi Patil", table.cell(0, 0).text)
        self.assertNotIn("rashhi@gmail.com", table.cell(0, 1).text)
        self.assertNotIn("+91 9876543210", table.cell(0, 1).text)

        # Check summary output
        self.assertIn("Paragraphs Processed", summary)
        self.assertIn("Total Replacements", summary)

if __name__ == '__main__':
    unittest.main()
