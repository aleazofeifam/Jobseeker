from __future__ import annotations

from urllib.parse import quote_plus

BASE_ROLES = [
    '"Enterprise Account Executive"', '"Strategic Account Executive"', '"Sales Director"',
    '"Regional Sales Manager"', '"Customer Success Director"', '"Account Director"',
]
BASE_TECH = ["cloud", "SaaS", "data", "AI", "analytics", "cybersecurity"]
BASE_LOCATION = ['"Costa Rica"', "LATAM", '"Latin America"', "Americas", "Remote"]


def _or(items: list[str]) -> str:
    return "(" + " OR ".join(items) + ")"


def linkedin_queries() -> dict[str, str]:
    queries = {
        "empresa_final": f"{_or(BASE_ROLES)} AND {_or(BASE_TECH)} AND {_or(BASE_LOCATION)} NOT recruiter NOT staffing",
        "recruiter": f"{_or(BASE_ROLES)} AND {_or(BASE_LOCATION)} AND (recruiter OR staffing OR \"talent partner\")",
        "remoto_latam": f"{_or(BASE_ROLES)} AND (LATAM OR \"Latin America\" OR Americas) AND (Remote OR remoto)",
        "customer_success": f"(\"Customer Success Director\" OR \"Customer Success Manager\" OR \"Client Success\" OR \"Customer Experience Director\") AND {_or(BASE_LOCATION)}",
        "sales_leadership": f"(\"Sales Director\" OR \"Head of Sales\" OR \"Regional Sales Manager\" OR \"Country Manager\" OR \"Commercial Director\") AND {_or(BASE_LOCATION)}",
        "data_ai": f"{_or(BASE_ROLES)} AND (Databricks OR lakehouse OR Spark OR Snowflake OR \"data platform\" OR AI) AND {_or(BASE_LOCATION)}",
        "cloud": f"{_or(BASE_ROLES)} AND (Azure OR AWS OR \"Google Cloud\" OR cloud) AND {_or(BASE_LOCATION)}",
        "ciberseguridad": f"{_or(BASE_ROLES)} AND (cybersecurity OR security OR observability OR SentinelOne OR Snyk) AND {_or(BASE_LOCATION)}",
    }
    return queries


def linkedin_search_urls() -> dict[str, str]:
    return {
        name: f"https://www.linkedin.com/jobs/search/?keywords={quote_plus(query)}"
        for name, query in linkedin_queries().items()
    }
