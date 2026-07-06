import re

def mask_sensitive_budget(text: str) -> str:
    """
    Masks exact budget figures if they appear in public descriptions.
    Finds numbers with 'บาท', 'THB', 'Baht' and replaces them with [CONFIDENTIAL BUDGET].
    """
    if not text:
        return text
    # Regex to find numbers with optional commas and decimals followed by Baht keywords
    pattern = r'\b\d{1,}(?:,\d{3})*(?:\.\d+)?\s*(?:บาท|THB|Baht)\b'
    return re.sub(pattern, '[CONFIDENTIAL BUDGET]', text, flags=re.IGNORECASE)

def is_vendor_blacklisted(vendor_name: str) -> bool:
    """
    Checks if a given vendor name matches any known blacklisted entities.
    """
    if not vendor_name:
        return False
        
    blacklist = [
        "scam company", 
        "bad vendor",
        "delay corp"
    ]
    
    vendor_lower = vendor_name.lower()
    return any(b in vendor_lower for b in blacklist)
