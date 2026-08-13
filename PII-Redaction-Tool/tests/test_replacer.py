import sys
import os
import unittest

# Add src to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src')))

from replacer import PIIReplacer

class TestPIIReplacer(unittest.TestCase):
    def setUp(self):
        # Initialize replacer for each test
        self.replacer = PIIReplacer(seed=123)

    def test_same_person_gets_same_replacement(self):
        repl1 = self.replacer.get_replacement("Sarthak Malvadkar", "PERSON")
        repl2 = self.replacer.get_replacement("Sarthak Malvadkar", "PERSON")
        self.assertEqual(repl1, repl2)
        
        # Test case-insensitivity mapping (optional but good for robustness)
        repl3 = self.replacer.get_replacement("sarthak malvadkar", "PERSON")
        self.assertEqual(repl1, repl3)

    def test_same_email_gets_same_replacement(self):
        repl1 = self.replacer.get_replacement("test@example.com", "EMAIL")
        repl2 = self.replacer.get_replacement("test@example.com", "EMAIL")
        self.assertEqual(repl1, repl2)

    def test_different_people_get_different_replacements(self):
        repl1 = self.replacer.get_replacement("Alice Smith", "PERSON")
        repl2 = self.replacer.get_replacement("Bob Jones", "PERSON")
        self.assertNotEqual(repl1, repl2)

    def test_different_pii_types_receive_appropriate_formats(self):
        person_repl = self.replacer.get_replacement("Alice", "PERSON")
        email_repl = self.replacer.get_replacement("alice@a.com", "EMAIL")
        ip_repl = self.replacer.get_replacement("1.1.1.1", "IP_ADDRESS")
        phone_repl = self.replacer.get_replacement("9999999999", "PHONE")
        
        self.assertIn("@", email_repl)
        self.assertNotIn("@", person_repl)
        self.assertIn(".", ip_repl)
        self.assertTrue(phone_repl.startswith("+91") or any(c.isdigit() for c in phone_repl))
        
    def test_replacement_does_not_accidentally_look_like_original(self):
        orig_ip = "192.168.1.1"
        repl = self.replacer.get_replacement(orig_ip, "IP_ADDRESS")
        self.assertNotEqual(orig_ip, repl)

    def test_process_detections_batch(self):
        detections = [
            {"value": "Rashi Patil", "type": "PERSON", "start": 0, "end": 11},
            {"value": "rashhi@gmail.com", "type": "EMAIL", "start": 15, "end": 31},
            {"value": "Rashi Patil", "type": "PERSON", "start": 50, "end": 61}
        ]
        
        processed = self.replacer.process_detections(detections)
        
        # Check that all have replacements
        self.assertTrue(all("replacement" in d for d in processed))
        
        # Check consistency in batch
        self.assertEqual(processed[0]["replacement"], processed[2]["replacement"])

if __name__ == '__main__':
    unittest.main()
