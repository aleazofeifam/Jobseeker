"""Generador de búsquedas Boolean para LinkedIn.

No se extraen datos ni se automatizan acciones en LinkedIn: únicamente se
generan URLs de búsqueda para abrir manualmente.
"""
from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import quote

_LOCATIONS = '("Costa Rica" OR LATAM OR "Latin America" OR Americas OR Remote)'
_TECH = "(cloud OR SaaS OR data OR AI OR analytics OR cybersecurity)"


@dataclass(frozen=True)
class LinkedInSearch:
    label: str
    query: str

    @property
    def url(self) -> str:
        return f"https://www.linkedin.com/jobs/search/?keywords={quote(self.query)}"


def build_linkedin_searches() -> list[LinkedInSearch]:
    base_roles = ('("Enterprise Account Executive" OR "Strategic Account Executive" OR '
                  '"Sales Director" OR "Regional Sales Manager" OR "Customer Success Director")')
    searches = [
        LinkedInSearch(
            "General (empresa final)",
            f"{base_roles} AND {_TECH} AND {_LOCATIONS} NOT (recruiter OR staffing OR agency)",
        ),
        LinkedInSearch(
            "Recruiters y staffing",
            f"{base_roles} AND (recruiter OR staffing OR \"talent network\" OR headhunter) "
            f"AND {_LOCATIONS}",
        ),
        LinkedInSearch(
            "Remoto LATAM",
            f"{base_roles} AND {_TECH} AND "
            '("Remote LATAM" OR "Remote Latin America" OR "LATAM Remote" OR "Spanish LATAM")',
        ),
        LinkedInSearch(
            "Customer Success",
            '("Customer Success Director" OR "Customer Success Manager" OR '
            '"Customer Experience Director" OR "Head of Customer Success") '
            f"AND {_TECH} AND {_LOCATIONS}",
        ),
        LinkedInSearch(
            "Sales leadership",
            '("Head of Sales" OR "Sales Director" OR "Country Manager" OR '
            '"Regional Sales Manager" OR "Commercial Director") '
            f"AND {_TECH} AND {_LOCATIONS}",
        ),
        LinkedInSearch(
            "Data y AI",
            f"{base_roles} AND (\"data platform\" OR lakehouse OR Databricks OR Snowflake OR "
            f"\"artificial intelligence\" OR \"generative AI\") AND {_LOCATIONS}",
        ),
        LinkedInSearch(
            "Cloud",
            f"{base_roles} AND (Azure OR AWS OR \"Google Cloud\" OR \"cloud sales\") "
            f"AND {_LOCATIONS}",
        ),
        LinkedInSearch(
            "Ciberseguridad",
            f"{base_roles} AND (cybersecurity OR \"cyber security\" OR SecOps OR SIEM) "
            f"AND {_LOCATIONS}",
        ),
    ]
    return searches


def render_markdown() -> str:
    lines = ["# Búsquedas Boolean para LinkedIn", "",
             "Abrir manualmente; esta herramienta no automatiza acciones en LinkedIn.", ""]
    for s in build_linkedin_searches():
        lines += [f"## {s.label}", "", "```", s.query, "```", "", f"[Abrir en LinkedIn]({s.url})", ""]
    return "\n".join(lines)
