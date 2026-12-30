from types import SimpleNamespace

from app.agents import groq_analyst
from app.agents.types import AnalystOutput


def test_gpt_oss_uses_groq_json_mode_output(monkeypatch):
    received = {}

    def fake_analyze(clauses, rule_matches, playbook, *, model=None, structured_method=None, strict=None):
        received.update(method=structured_method, strict=strict, model=model)
        return AnalystOutput(summary="Structured response", findings=[])

    model = SimpleNamespace(model_name="openai/gpt-oss-120b")
    monkeypatch.setattr(groq_analyst, "analyze_playbook", fake_analyze)

    result = groq_analyst.analyze_with_groq([], [], {}, model=model)

    assert result.summary == "Structured response"
    assert received == {"method": "json_mode", "strict": None, "model": model}


def test_other_groq_models_keep_function_calling(monkeypatch):
    received = {}

    def fake_analyze(clauses, rule_matches, playbook, *, model=None, structured_method=None, strict=None):
        received.update(method=structured_method, strict=strict)
        return AnalystOutput(summary="Structured response", findings=[])

    monkeypatch.setattr(groq_analyst, "analyze_playbook", fake_analyze)

    groq_analyst.analyze_with_groq([], [], {}, model=SimpleNamespace(model_name="qwen/qwen3.8-27b"))

    assert received == {"method": "function_calling", "strict": None}
