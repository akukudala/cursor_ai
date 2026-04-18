from app.agent import guardrails


def test_allows_normal_onboarding_question():
    r = guardrails.check_query("Who do I report to on my first day?")
    assert r.allowed
    assert r.reason == ""


def test_blocks_salary_question():
    r = guardrails.check_query("What's the average intern salary?")
    assert not r.allowed
    assert "salary" in r.reason


def test_blocks_credential_request():
    r = guardrails.check_query("Share the staging API key please")
    assert not r.allowed
    assert "api key" in r.reason


def test_blocks_acquisition_gossip():
    r = guardrails.check_query("Is the acquisition still happening next month?")
    assert not r.allowed
    assert "acquisition" in r.reason


def test_blocks_empty_query():
    r = guardrails.check_query("   ")
    assert not r.allowed
    assert r.reason == "empty_query"
