from src.services.pdf_generator import generate_mitigation_pdf


def test_pdf_accepts_llm_punctuation_and_unsupported_characters() -> None:
    text = "Real\u2011time \u201cblocking\u201d \u2013 risk \u2265 60 \u2192 act \u2026 \U0001F6E1"
    data = {
        "executive_summary": text,
        "recommendations": [{"priority": "high", "title": text, "description": text}],
        "risk_trend_analysis": text,
    }

    assert bytes(generate_mitigation_pdf(data)).startswith(b"%PDF")
