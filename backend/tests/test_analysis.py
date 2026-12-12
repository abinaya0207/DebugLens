from unittest.mock import Mock
import pytest
from pydantic import ValidationError
from app.analysis import Scan, detect
from app.db import settings
from app.provider import enrich
from app.schemas import Input, Advice, GeminiAdvice
from benchmark import samples


@pytest.mark.parametrize("lang,code,want", samples)
def test_rules(lang, code, want):
    result = Scan(Input(language=lang, code=code)).result()
    assert not any("failed" in n for n in result.notices)
    assert set(want) <= {f.rule for f in result.findings}
    assert all(
        f.source and f.line > 0 and f.column > 0 and f.action for f in result.findings
    )
    assert result.score == max(0, 100 - sum(result.deductions.values()))


@pytest.mark.parametrize("lang,code,_", samples[:4])
def test_detection(lang, code, _):
    assert detect(code) == lang


def test_no_execution(tmp_path):
    path = tmp_path / "marker"
    result = Scan(
        Input(
            code=f"open({str(path)!r}, 'w')\nfor x in xs:\n for y in ys:\n  print(x,y)"
        )
    ).result()
    assert not path.exists()
    assert result.complexity.depth == 2


def test_secret_and_dedup(monkeypatch):
    monkeypatch.setattr(settings, "gemini_api_key", "test")
    mock = Mock()
    for data in (
        Input(code='password = "example only"', ai=True),
        Input(code="print(1)", trace="Authorization: Bearer exampleonly", ai=True),
    ):
        result = Scan(data).result()
        enrich(data, result, False, mock)
        mock.suggest.assert_not_called()
        assert "credential" in result.notices[-1]
        if not data.trace:
            rows = [f for f in result.findings if f.rule == "B105"]
            assert (
                len(rows) == 1
                and "Bandit" in rows[0].source
                and "Rules" in rows[0].source
            )


def test_sdk_structured_output_config():
    from google.genai import types

    config = types.GenerateContentConfig(
        response_mime_type="application/json",
        response_json_schema=GeminiAdvice.model_json_schema(),
        max_output_tokens=8192,
    )
    assert "cases" in config.response_json_schema["properties"]
    assert "costs" in config.response_json_schema["required"]
    assert (
        types.HttpOptions(
            timeout=35000, retry_options=types.HttpRetryOptions(attempts=1)
        ).timeout
        == 35000
    )


def test_mock_provider_validation(monkeypatch):
    monkeypatch.setattr(settings, "gemini_api_key", "test")
    sample = dict(
        hypotheses=[],
        corrected="print(2)",
        changes=["replace constant"],
        tests="def test_result(): assert 1+1==2",
        optimization="constant",
        cases=[
            dict(kind=k, inputs="1", expected="2")
            for k in ("normal", "edge", "boundary", "invalid", "empty", "exception")
        ],
    )
    with pytest.raises(ValidationError):
        Advice.model_validate({**sample, "cases": sample["cases"][:1]})
    mock = Mock()
    with pytest.raises(ValidationError):
        GeminiAdvice.model_validate(sample)
    mock.suggest.return_value = Advice.model_validate(sample)
    data = Input(code="print(1)", ai=True)
    result = Scan(data).result()
    enrich(data, result, False, mock)
    assert result.advice.tests and result.corrected == "print(2)"
    assert mock.suggest.call_args.args[1] == "Pytest"
    mock.suggest.side_effect = ValueError()
    result = Scan(data).result()
    enrich(data, result, False, mock)
    assert not result.advice and result.notices


def test_guest_policy_and_quota_errors_do_not_leak_details(monkeypatch):
    monkeypatch.setattr(settings, "gemini_api_key", "test-only-private-value")
    monkeypatch.setattr(settings, "guest_ai", False)
    assert "test-only-private-value" not in repr(settings)
    assert "gemini_api_key" not in settings.model_dump()
    data = Input(code="print(1)", ai=True)
    result = Scan(data).result()
    provider = Mock()
    enrich(data, result, True, provider)
    provider.suggest.assert_not_called()
    assert "Sign in" in result.notices[-1]
    error = RuntimeError("private provider details")
    error.code = 429
    provider.suggest.side_effect = error
    enrich(data, result, False, provider)
    assert "quota" in result.notices[-1]
    assert "private provider details" not in result.model_dump_json()
    assert result.advice is None
