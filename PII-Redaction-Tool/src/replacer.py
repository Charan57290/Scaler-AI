from faker import Faker
from collections import defaultdict
import re

class PIIReplacer:
    def __init__(self, seed=42):
        # We can seed Faker for reproducibility if needed, but usually random is fine.
        # We"ll use the seed to keep tests consistent.
        self.fake = Faker('en_IN') # Using Indian locale for realistic names/phones since prospectus is Indian
        if seed is not None:
            Faker.seed(seed)
        
        # Mapping: pii_type -> {original_value -> replacement_value}
        self.mapping = defaultdict(dict)

    def get_replacement(self, original_value, pii_type):
        """
        Gets a consistent fake replacement for the given original value and type.
        If we've seen this original value before (for this type), we return the same fake value.
        """
        # Normalize the original value for mapping to avoid missing duplicates due to slight formatting
        normalized_value = original_value.strip().lower()
        
        # If we already have a replacement for this exact value, return it
        if normalized_value in self.mapping[pii_type]:
            return self.mapping[pii_type][normalized_value]
            
        # Generate a new replacement based on type
        replacement = self._generate_fake(pii_type)
        
        # Save to mapping
        self.mapping[pii_type][normalized_value] = replacement
        
        return replacement

    def _generate_fake(self, pii_type):
        if pii_type == "PERSON":
            return self.fake.name()
        elif pii_type == "EMAIL":
            return self.fake.safe_email()
        elif pii_type == "PHONE":
            # Generate a realistic Indian phone number format
            return f"+91 {self.fake.msisdn()[3:]}"
        elif pii_type == "COMPANY":
            return self.fake.company()
        elif pii_type == "ADDRESS":
            # Generate a clean one-line address
            return self.fake.address().replace("\n", ", ")
        elif pii_type == "IP_ADDRESS":
            return self.fake.ipv4()
        elif pii_type == "CREDIT_CARD":
            return self.fake.credit_card_number(card_type="visa")
        elif pii_type == "SSN":
            return self.fake.ssn()
        elif pii_type == "DOB":
            return self.fake.date_of_birth(minimum_age=18, maximum_age=90).strftime("%d-%m-%Y")
        else:
            return "*****"

    def process_detections(self, detections):
        """
        Takes a list of PII detections (dicts or objects) and populates their "replacement" field.
        Returns the modified list.
        """
        for detection in detections:
            original = detection["value"]
            pii_type = detection["type"]
            replacement = self.get_replacement(original, pii_type)
            detection["replacement"] = replacement
            
        return detections
