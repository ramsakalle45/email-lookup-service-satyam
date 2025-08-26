from app.services.extractor import extract_emails

def test_extract_emails_basic_normalizes_and_dedups():
    text = "Contact: USER.Name+news@Example.COM, user.name+news@example.com"
    assert extract_emails(text) == ["user.name+news@example.com"]

def test_extract_emails_trailing_punctuation_removed():
    text = "support@example.org), 'sales@example.org'.;"
    res = extract_emails(text)
    assert "support@example.org" in res
    assert "sales@example.org" in res
    for e in res:
        assert not any(ch in e for ch in [")", "'", ".", ";", ","])

def test_invalid_addresses_filtered_out():
    text = "invalid: a@b and not-an-email, also example@com"
    assert extract_emails(text) == []

def test_no_text_returns_empty_list():
    assert extract_emails("") == []
    assert extract_emails(None) == []
