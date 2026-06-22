import re

def infer_eligibility(description: str, location_raw: str) -> str:
    """Infers visa sponsorship and clearance requirements."""
    if not description: return "unknown"
    desc = description.lower()
    loc = (location_raw or "").lower()
    
    # Clearance / US Citizen
    if any(x in desc for x in ["security clearance", "ts/sci", "polygraph", "us citizen", "u.s. citizen", "us citizenship"]):
        return "us_citizen_clearance_required"
    
    # Visa Sponsorship
    if any(x in desc for x in ["no visa sponsorship", "not provide sponsorship", "not sponsor", "will not sponsor", "unable to sponsor"]):
        return "sponsorship_unlikely"
        
    # EU Right to Work
    if any(x in desc for x in ["eu citizen", "right to work in the eu", "right to work in europe"]):
        return "eu_auth_required"
        
    # US Only restrictions
    if "remote us" in loc or "us only" in desc or "remote - us" in loc:
        return "us_only"
        
    return "accessible" # default optimistic

def infer_remote_scope(description: str, location_raw: str) -> str:
    """Infers the geographic scope of remote work."""
    loc = (location_raw or "").lower()
    desc = (description or "").lower()
    
    if "worldwide" in loc or "anywhere" in loc or "global" in loc or "remote - global" in desc:
        return "worldwide"
    if "emea" in loc or "europe" in loc or "remote - emea" in desc:
        return "region_eu"
    if "us " in loc or "united states" in loc or "usa" in loc or "remote us" in loc:
        return "us_only"
    if "remote" in loc or "remote" in desc:
        return "remote_unknown_scope"
        
    return "unknown"

def infer_language(description: str) -> str:
    """Simple heuristic to detect non-English roles, or use English as default."""
    if not description: return "en"
    desc = description.lower()
    
    # Just basic keyword checks for foreign languages required
    if "fluent german" in desc or "native german" in desc or "fließend deutsch" in desc:
        return "de"
    if "fluent french" in desc or "native french" in desc or "courant" in desc:
        return "fr"
    if "fluent spanish" in desc or "native spanish" in desc or "español" in desc:
        return "es"
        
    return "en"
