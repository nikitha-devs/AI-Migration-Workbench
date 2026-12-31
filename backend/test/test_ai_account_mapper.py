import json
from urllib.error import URLError

import pytest

from app.services import ai_account_mapper
from app.services.ai_account_mapper import (
    InvalidAISuggestionError,
    OllamaUnavailableError,
    generate_account_mapping_suggestions,
    parse_and_validate_suggestions,
)


SOURCE = {"6100": "Rent Expense", "1000": "Cash"}
TARGET = {"6200": "Rent Expense", "1010": "Cash on Hand"}


def valid_content():
    return json.dumps({
        "suggestions": [
            {
                "source_account_code": "6100",
                "suggested_target_account_code": "6200",
                "confidence": 0.93,
                "reasoning": "Both descriptions identify rent expense.",
            },
            {
                "source_account_code": "1000",
                "suggested_target_account_code": "1010",
                "confidence": 0.88,
                "reasoning": "Both descriptions identify cash holdings.",
            },
        ]
    })


def test_parse_suggestions_validates_and_enriches_target_names():
    result = parse_and_validate_suggestions(SOURCE, TARGET, valid_content())

    assert len(result) == 2
    rent = next(item for item in result if item["source_account_code"] == "6100")
    assert rent["suggested_target_account_code"] == "6200"
    assert rent["suggested_target_account_name"] == "Rent Expense"
    assert rent["confidence"] == 0.93


def test_rejects_target_account_not_in_uploaded_target_file():
    content = json.dumps({
        "suggestions": [
            {
                "source_account_code": "6100",
                "suggested_target_account_code": "9999",
                "confidence": 0.9,
                "reasoning": "Made-up target account.",
            },
            {
                "source_account_code": "1000",
                "suggested_target_account_code": "1010",
                "confidence": 0.8,
                "reasoning": "Cash descriptions are similar.",
            },
        ]
    })
    with pytest.raises(InvalidAISuggestionError, match="not in the uploaded file"):
        parse_and_validate_suggestions(SOURCE, TARGET, content)


def test_rejects_missing_source_suggestion():
    content = json.dumps({
        "suggestions": [{
            "source_account_code": "6100",
            "suggested_target_account_code": "6200",
            "confidence": 0.9,
            "reasoning": "Rent descriptions are similar.",
        }]
    })
    with pytest.raises(InvalidAISuggestionError, match="did not return suggestions"):
        parse_and_validate_suggestions(SOURCE, TARGET, content)


def test_rejects_duplicate_source_suggestion():
    suggestion = {
        "source_account_code": "6100",
        "suggested_target_account_code": "6200",
        "confidence": 0.9,
        "reasoning": "Rent descriptions are similar.",
    }
    content = json.dumps({"suggestions": [suggestion, suggestion]})
    with pytest.raises(InvalidAISuggestionError, match="more than once"):
        parse_and_validate_suggestions(SOURCE, TARGET, content)


def test_allows_no_match_suggestion_without_inventing_target():
    content = json.dumps({
        "suggestions": [
            {
                "source_account_code": "6100",
                "suggested_target_account_code": None,
                "confidence": 0.1,
                "reasoning": "No sufficiently similar account description was found.",
            },
            {
                "source_account_code": "1000",
                "suggested_target_account_code": "1010",
                "confidence": 0.8,
                "reasoning": "Both descriptions relate to cash.",
            },
        ]
    })
    result = parse_and_validate_suggestions(SOURCE, TARGET, content)
    rent = next(item for item in result if item["source_account_code"] == "6100")
    assert rent["suggested_target_account_code"] is None
    assert rent["suggested_target_account_name"] is None


def test_generate_calls_local_ollama_and_returns_validated_suggestions(monkeypatch):
    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def read(self):
            return json.dumps({"message": {"content": valid_content()}}).encode("utf-8")

    captured = {}

    def fake_urlopen(request, timeout):
        captured["url"] = request.full_url
        captured["payload"] = json.loads(request.data.decode("utf-8"))
        captured["timeout"] = timeout
        return FakeResponse()

    monkeypatch.setattr(ai_account_mapper, "urlopen", fake_urlopen)
    monkeypatch.setenv("OLLAMA_MODEL", "qwen2.5:3b")

    model, result = generate_account_mapping_suggestions(SOURCE, TARGET)

    assert model == "qwen2.5:3b"
    assert len(result) == 2
    assert captured["url"] == "http://127.0.0.1:11434/api/chat"
    assert captured["payload"]["stream"] is False
    assert captured["payload"]["options"]["temperature"] == 0
    assert isinstance(captured["payload"]["format"], dict)


def test_reports_local_ollama_unavailable(monkeypatch):
    def failing_urlopen(request, timeout):
        raise URLError("connection refused")

    monkeypatch.setattr(ai_account_mapper, "urlopen", failing_urlopen)
    with pytest.raises(OllamaUnavailableError, match="local Ollama"):
        generate_account_mapping_suggestions(SOURCE, TARGET)
