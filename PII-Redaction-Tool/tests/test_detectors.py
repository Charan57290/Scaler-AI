import sys
import os
import unittest

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src')))

from detectors import PIIDetector

class TestPIIDetector(unittest.TestCase):
    def setUp(self):
        self.detector = PIIDetector()
        
    def _get_types(self, text):
        return [d["type"] for d in self.detector.detect(text)]
        
    def _get_values_for_type(self, text, ptype):
        return [d["value"] for d in self.detector.detect(text) if d["type"] == ptype]

    # --- PERSON TESTS ---
    def test_person_standalone(self):
        text = "Sarthak Malvadkar"
        self.assertIn("PERSON", self._get_types(text))
        self.assertIn("Sarthak Malvadkar", self._get_values_for_type(text, "PERSON"))
        
        text2 = "Lokesh Shah"
        self.assertIn("PERSON", self._get_types(text2))
        self.assertIn("Lokesh Shah", self._get_values_for_type(text2, "PERSON"))

    def test_person_table_context(self):
        text = "Name: Kishan Rastogi"
        self.assertIn("PERSON", self._get_types(text))
        self.assertIn("Kishan Rastogi", self._get_values_for_type(text, "PERSON"))

    def test_person_false_positives(self):
        # Company names should NOT be persons
        text = "Corporate Office"
        self.assertNotIn("PERSON", self._get_types(text))
        
        text2 = "Bse Limited"
        self.assertNotIn("PERSON", self._get_types(text2))

    # --- PHONE TESTS ---
    def test_phone_valid(self):
        text = "Call me at +91 9876543210"
        self.assertIn("PHONE", self._get_types(text))
        self.assertIn("+91 9876543210", self._get_values_for_type(text, "PHONE"))
        
        text2 = "020 45053237 is the landline"
        self.assertIn("PHONE", self._get_types(text2))
        self.assertIn("020 45053237", self._get_values_for_type(text2, "PHONE"))

    def test_phone_false_positives(self):
        text = "Registration INM000013004"
        self.assertNotIn("PHONE", self._get_types(text))
        
        text_cin = "CIN U12345MH2025PTC123456"
        self.assertNotIn("PHONE", self._get_types(text_cin))
        
        text_fin = "Total amount is 4,200.00 or 1528000 shares"
        self.assertNotIn("PHONE", self._get_types(text_fin))

    # --- ADDRESS TESTS ---
    def test_address_valid(self):
        text = "Registered Office: 11/3, 11/4 and 11/5, Village Birdewadi, Chakan Taluka - Khed, Pune – 410 501, Maharashtra, India;"
        self.assertIn("ADDRESS", self._get_types(text))
        
    def test_address_false_positives(self):
        text = "Our financial results for the quarter ending March 2024 were strong."
        self.assertNotIn("ADDRESS", self._get_types(text))

if __name__ == '__main__':
    unittest.main()
