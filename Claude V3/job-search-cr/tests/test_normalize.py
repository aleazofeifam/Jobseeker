"""Pruebas de normalización y extracción de señales."""
from job_search.models import WorkplaceType
from job_search.normalize import (
    extract_languages, extract_seniority, extract_technologies, infer_contract_model,
    infer_workplace, is_entry_level, match_role, normalize_company, normalize_text,
    normalize_title,
)


def test_normalize_text_removes_accents_and_case():
    assert normalize_text("Éxito del Cliente — Área") == "exito del cliente area"


def test_normalize_title_strips_noise():
    assert "remote" not in normalize_title("Enterprise Account Executive (Remote) - LATAM!!")
    assert normalize_title("Sr. Account Executive") == normalize_title("Senior Account Executive")


def test_normalize_company_strips_suffixes():
    assert normalize_company("Databricks, Inc.") == normalize_company("Databricks")


def test_match_role_tier1_english_and_spanish():
    assert match_role("Enterprise Account Executive")[1] == 1
    assert match_role("Director Comercial LATAM")[1] == 1
    assert match_role("Customer Success Director")[1] == 1


def test_match_role_tier2_and_none():
    assert match_role("Account Manager, Mid-Market")[1] == 2
    assert match_role("Warehouse Operator")[1] == 0


def test_is_entry_level_detects_sdr_but_not_manager():
    assert is_entry_level("Sales Development Representative")
    assert is_entry_level("BDR - LATAM")
    assert not is_entry_level("SDR Manager")
    assert not is_entry_level("Enterprise Account Executive")


def test_extract_seniority_levels():
    assert extract_seniority("VP of Sales") == "vp+"
    assert extract_seniority("Sales Director") == "director"
    assert extract_seniority("Senior Account Executive") == "senior"


def test_infer_workplace_from_hint_and_text():
    assert infer_workplace("remote", "") == WorkplaceType.REMOTE
    assert infer_workplace(None, "San José, Costa Rica (Hybrid)") == WorkplaceType.HYBRID
    assert infer_workplace(None, "Remote - LATAM") == WorkplaceType.REMOTE
    assert infer_workplace(None, "Heredia, Costa Rica") == WorkplaceType.ONSITE


def test_extract_technologies_and_languages():
    text = "Experience selling Azure and Databricks; Salesforce CRM. English and Spanish required."
    techs = extract_technologies(text)
    assert "azure" in techs and "databricks" in techs and "salesforce" in techs
    assert {"english", "spanish"} <= set(extract_languages(text))


def test_infer_contract_model_eor_sources():
    assert infer_contract_model("", "deel") == "eor_probable"
    assert infer_contract_model("hire through an Employer of Record", "acme") == "eor_probable"
    assert infer_contract_model("independent contractor agreement", "acme") == "contractor"
