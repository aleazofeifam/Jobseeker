import re
import hashlib

def normalize_title(raw_title: str) -> str:
    """Cleans up job titles, removes brackets, and standardizes formats."""
    if not raw_title: return ""
    
    # Remove text in parentheses and brackets
    t = re.sub(r'\(.*?\)|\[.*?\]', '', raw_title)
    t = t.lower()
    
    # Standardize seniorities
    t = re.sub(r'\bsr\.?\b', 'senior', t)
    t = re.sub(r'\bjr\.?\b', 'junior', t)
    
    # Standardize roles
    t = re.sub(r'\baccount executive\b', 'ae', t)
    t = re.sub(r'\bsolutions engineer\b', 'se', t)
    t = re.sub(r'\bsolutions architect\b', 'sa', t)
    
    # Replace separators with spaces
    t = re.sub(r'[-/|,]', ' ', t)
    
    # Remove special chars and clean whitespace
    t = re.sub(r'[^a-z0-9\s]', '', t)
    t = " ".join(t.split())
    return t

def compute_duplicate_group_id(normalized_company: str, normalized_title: str, country_code: str) -> str:
    """
    Computes a deduplication group ID based on company, title, and country.
    Jobs with the same hash should be grouped together on the UI.
    """
    comp = normalized_company.strip().lower() if normalized_company else ""
    country = country_code.strip().lower() if country_code else "unknown"
    s = f"{comp}||{normalized_title}||{country}"
    return hashlib.md5(s.encode("utf-8")).hexdigest()
