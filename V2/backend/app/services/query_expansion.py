from typing import List

ROLE_SYNONYMS = {
    "account executive": ["ae", "account executive", "sales executive", "sales manager"],
    "enterprise sales": ["enterprise account executive", "enterprise ae", "strategic account executive"],
    "sales engineer": ["se", "sales engineer", "presales", "pre-sales", "solution consultant", "solutions consultant"],
    "solutions architect": ["sa", "solutions architect", "solution architect", "customer engineer"],
    "developer relations": ["devrel", "developer advocate", "developer relations"],
    "machine learning engineer": ["ml engineer", "mle", "ai engineer"],
}

def expand_query(query: str) -> List[str]:
    """Expands a natural language query with synonyms for better lexical match if needed."""
    expanded = set([query.lower()])
    for key, synonyms in ROLE_SYNONYMS.items():
        if key in query.lower() or any(syn in query.lower() for syn in synonyms):
            expanded.add(key)
            expanded.update(synonyms)
    return list(expanded)
