from app.pipeline.crm.company_identity import canonical_company_key


def test_canonical_company_key_strips_legal_suffixes():
    assert canonical_company_key("Anthropic") == "anthropic"
    assert canonical_company_key("Anthropic, Inc.") == "anthropic"
    assert canonical_company_key("Anthropic PBC") == "anthropic"
    assert canonical_company_key("Stripe Inc") == "stripe"


def test_canonical_company_key_multiword():
    assert canonical_company_key("Scale AI") == "scale ai"
    assert canonical_company_key("Hugging Face Inc.") == "hugging face"
