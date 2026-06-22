import re

ROLE_SYNONYMS: dict[str, list[str]] = {
    "account executive": [
        "enterprise account executive",
        "strategic account executive",
        "account executive",
        "ae",
    ],
    "sales engineer": ["sales engineer", "solutions engineer", "pre-sales engineer"],
    "solutions architect": ["solutions architect", "cloud architect", "technical architect"],
    "solutions consultant": ["solutions consultant", "presales consultant"],
    "enterprise sales": ["enterprise sales", "field sales", "regional sales director"],
}

# Tokens that carry little role signal; excluded from keyword matching so a long
# natural-language query does not over-filter results.
STOPWORDS: set[str] = {
    "remote",
    "hybrid",
    "onsite",
    "usa",
    "us",
    "eu",
    "europe",
    "european",
    "and",
    "or",
    "the",
    "for",
    "with",
    "job",
    "jobs",
    "role",
    "roles",
    "position",
    "work",
    "worldwide",
    "global",
    "company",
    "companies",
}


def expand_query(query: str) -> list[str]:
    """Backwards-compatible expansion: full query + synonyms + tokens (sorted)."""
    q = query.lower().strip()
    keywords = {q}
    for key, synonyms in ROLE_SYNONYMS.items():
        if key in q or any(s in q for s in synonyms):
            keywords.update(synonyms)
    tokens = re.findall(r"\w+", q)
    keywords.update(tokens)
    return sorted(keywords)


def keyword_tokens(query: str) -> list[str]:
    """Significant tokens + matched role phrases, used for loose any-match filtering."""
    q = query.lower()
    tokens = [t for t in re.findall(r"[a-z0-9]+", q) if len(t) >= 3 and t not in STOPWORDS]
    phrases: list[str] = []
    for key, synonyms in ROLE_SYNONYMS.items():
        if key in q or any(s in q for s in synonyms):
            phrases.append(key)
            phrases.extend(synonyms)
    out: list[str] = []
    for k in tokens + phrases:
        if k not in out:
            out.append(k)
    return out


def primary_term(query: str) -> str:
    """Best single search term to send to source-native search params (e.g. Remotive)."""
    q = query.lower()
    for key in ROLE_SYNONYMS:
        if key in q:
            return key
    tokens = [t for t in re.findall(r"[a-z0-9]+", q) if len(t) >= 3 and t not in STOPWORDS]
    return " ".join(tokens[:3]) if tokens else query.strip()


def matches_any_keyword(text: str | None, keywords: list[str]) -> bool:
    if not keywords:
        return True
    t = (text or "").lower()
    return any(k in t for k in keywords)
