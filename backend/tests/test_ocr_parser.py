"""
Focused unit tests for OCR parser reliability, Khmer/Unicode normalization,
common LaTeX misread repairs, BacII sub-part label normalization, and graceful
fallback parsing (`backend/app/services/ocr_service.py` & `function_study_ocr_service.py`).
"""

from __future__ import annotations

import pytest

from app.services.function_study_ocr_service import (
    normalize_parsed_function_study,
    sanitize_fs_latex,
)
from app.services.ocr_service import (
    _parse_gemini_json,
    normalize_khmer_digits_and_symbols,
    normalize_subpart_label,
    repair_common_ocr_latex,
    sanitize_ocr_latex,
)


def test_khmer_digits_and_unicode_math_normalization() -> None:
    raw = "គណនា x² − ៣x + ១ ≤ ០"
    cleaned = sanitize_ocr_latex(raw)
    assert cleaned == r"x^{2} - 3x + 1 \le 0"

    assert normalize_khmer_digits_and_symbols("២×x ÷ ៣ → ∞").startswith(r"2 \times x \div 3")


def test_fraction_and_function_ocr_repairs() -> None:
    assert repair_common_ocr_latex(r"\frac12 + \dfrac{x+1}3") == r"\frac{1}{2} + \frac{x+1}{3}"
    assert sanitize_ocr_latex(r"$$ \frac1{x-1} + ln(x) $$") == r"\frac{1}{x-1} + \ln (x)"


def test_unbalanced_brackets_and_braces_repair_gracefully() -> None:
    # Missing 1 closing brace or paren is closed cleanly for editable MathLive fallback
    assert repair_common_ocr_latex(r"\frac{x^2 + 1}{x - 1") == r"\frac{x^2 + 1}{x - 1}"
    assert repair_common_ocr_latex(r"\sin(2x + 1") == r"\sin(2x + 1)"
    # Mismatched `\left(` without `\right)` drops stray `\left`
    assert repair_common_ocr_latex(r"\left(x + 1)") == "(x + 1)"


def test_bacii_subpart_label_normalization() -> None:
    assert normalize_subpart_label("A.1)", 1) == "A.1"
    assert normalize_subpart_label("១.", 1) == "1"
    assert normalize_subpart_label("2.", 2) == "2"
    assert normalize_subpart_label("a)", 3) == "a"
    assert normalize_subpart_label("(b)", 4) == "b"
    assert normalize_subpart_label("2 . ក.", 5) == "2.ក"
    assert normalize_subpart_label("   ", 6) == "6"


def test_parse_gemini_json_graceful_fallbacks() -> None:
    # Prose-wrapped valid JSON
    wrapped = 'Here is the transcription:\n{"status": "ok", "latex": "x^2 - 1 = 0", "confidence": "high"}'
    parsed = _parse_gemini_json(wrapped)
    assert parsed["status"] == "ok"
    assert parsed["latex"] == "x^2 - 1 = 0"

    # Non-JSON raw math text degrades to editable low-confidence fallback instead of crashing
    raw_math = r"$$\frac{x^2 - 4}{x - 2}$$"
    fallback = _parse_gemini_json(raw_math)
    assert fallback["status"] == "ok"
    assert fallback["confidence"] == "low"
    assert fallback["latex"] == r"\frac{x^2 - 4}{x - 2}"

    # Broken JSON object still raises ValueError cleanly
    with pytest.raises(ValueError):
        _parse_gemini_json('{"status": "ok", "latex": ')


def test_function_study_ocr_normalizes_khmer_digits_and_subpart_labels() -> None:
    raw_fs = sanitize_fs_latex(r"f(x) = \dfrac{x² − ១}{x − ២}", strip_fn_lhs=True)
    assert raw_fs == r"\frac{x^{2} - 1}{x - 2}"

    res = normalize_parsed_function_study(
        {
            "status": "ok",
            "confidence": "high",
            "function_name": "f",
            "primary_function": {"name": "f", "latex": r"x³ − ៣x"},
            "tasks": [
                {"label": "១.", "target_fn": "f", "type": "domain", "params": {}},
                {"label": "A.2)", "target_fn": "f", "type": "variation_table", "params": {}},
            ],
        }
    )
    assert res.status == "ok"
    assert res.primary_function is not None
    assert res.primary_function.latex == r"x^{3} - 3x"
    assert [t.label for t in res.tasks] == ["1", "A.2"]
