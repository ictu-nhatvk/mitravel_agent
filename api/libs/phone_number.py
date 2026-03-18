import re

phone_pattern = r"^\+?\d[\d\s\-\(\)]{6,14}\d$"

def valid_phone_number(phone):
    # Define a regex pattern for phone number rules
    pattern = phone_pattern
    # Check if the phone number matches the pattern
    if re.match(pattern, phone) is not None:
        return phone

    raise ValueError("Not a valid phone number.")