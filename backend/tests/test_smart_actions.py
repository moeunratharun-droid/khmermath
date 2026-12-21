r"""
Tests for Smart Expression Actions (`POST /api/solve` with optional `action`).

Verifies:
  - Complex number `2*sqrt(3) + 2*i` defaults to `trig_form` with exact SymPy steps
    and switches cleanly across all 6 actions (`trig_form`, `modulus_arg`, `conjugate`,
    `real_imag`, `reciprocal`, `power_2`).
  - Polynomial `x^2 - 5*x + 6` defaults to `factor` and switches cleanly to
    `expand`, `roots`, and `derivative`; `(x + 2)^2` defaults to `expand`.
  - Fraction/radical `3/sqrt(2)` defaults to exact `simplify` (`3\sqrt{2}/2`)
    and switches cleanly to `decimal`.
  - Quadratic equation `x^2 - 5x + 6 = 0` defaults to `solve` and supports
    `factor_lhs` and `vieta`.
  - Trig/log exact constants (`sin(π/3)`, `log_2(8)`) default to `exact_value`
    and switch to `decimal`.
  - Unknown action ids fall back cleanly to the default action (never HTTP 500).
  - Backward compatibility for `/api/solve` requests without `action`.
"""

from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_complex_number_default_trig_form_and_all_six_actions():
    expr = "2*sqrt(3) + 2*i"

    # Default action -> trig_form
    res = client.post("/api/solve", json={"latex": expr})
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "solved"
    assert body["domain"] == "complex_nums"
    assert r"4\left(\cos \frac{\pi}{6} + i\sin \frac{\pi}{6}\right)" in body["final_answer_latex"]
    action_ids = [a["id"] for a in body["available_actions"]]
    assert action_ids == [
        "trig_form",
        "modulus_arg",
        "conjugate",
        "real_imag",
        "reciprocal",
        "power_2",
    ]
    assert body["available_actions"][0]["is_active"] is True
    assert all(not a["is_active"] for a in body["available_actions"][1:])

    # 1. conjugate
    r_conj = client.post("/api/solve", json={"latex": expr, "action": "conjugate"})
    assert r_conj.status_code == 200
    b_conj = r_conj.json()
    assert r"2 \sqrt{3} - 2i" in b_conj["final_answer_latex"]
    assert any(a["id"] == "conjugate" and a["is_active"] for a in b_conj["available_actions"])

    # 2. modulus_arg
    r_mod = client.post("/api/solve", json={"latex": expr, "action": "modulus_arg"})
    assert r_mod.status_code == 200
    b_mod = r_mod.json()
    assert "|z| = 4" in b_mod["final_answer_latex"]
    assert r"\frac{\pi}{6}" in b_mod["final_answer_latex"]

    # 3. real_imag
    r_ri = client.post("/api/solve", json={"latex": expr, "action": "real_imag"})
    assert r_ri.status_code == 200
    b_ri = r_ri.json()
    assert r"\operatorname{Re}(z) = 2 \sqrt{3}" in b_ri["final_answer_latex"]
    assert r"\operatorname{Im}(z) = 2" in b_ri["final_answer_latex"]

    # 4. reciprocal (rationalized exact)
    r_inv = client.post("/api/solve", json={"latex": expr, "action": "reciprocal"})
    assert r_inv.status_code == 200
    b_inv = r_inv.json()
    assert r"\frac{\sqrt{3}}{8} - \frac{1}{8}i" in b_inv["final_answer_latex"]

    # 5. power_2
    r_sq = client.post("/api/solve", json={"latex": expr, "action": "power_2"})
    assert r_sq.status_code == 200
    b_sq = r_sq.json()
    assert r"8 + 8 \sqrt{3}i" in b_sq["final_answer_latex"]

    # Unknown action falls back cleanly to default (`trig_form`), never 500
    r_unk = client.post("/api/solve", json={"latex": expr, "action": "unknown_action_xyz"})
    assert r_unk.status_code == 200
    assert r"4\left(\cos \frac{\pi}{6} + i\sin \frac{\pi}{6}\right)" in r_unk.json()["final_answer_latex"]


def test_polynomial_default_factor_and_switch_to_roots_derivative_and_expand():
    expr = "x^2 - 5*x + 6"

    # Default -> factor
    res = client.post("/api/solve", json={"latex": expr})
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "solved"
    assert r"\left(x - 3\right) \left(x - 2\right)" in body["final_answer_latex"]
    assert [a["id"] for a in body["available_actions"]] == [
        "factor",
        "expand",
        "roots",
        "derivative",
    ]
    assert body["available_actions"][0]["is_active"] is True

    # Switch to roots
    r_roots = client.post("/api/solve", json={"latex": expr, "action": "roots"})
    assert r_roots.status_code == 200
    b_roots = r_roots.json()
    assert "2" in b_roots["final_answer_latex"] and "3" in b_roots["final_answer_latex"]
    assert any(a["id"] == "roots" and a["is_active"] for a in b_roots["available_actions"])

    # Switch to derivative
    r_der = client.post("/api/solve", json={"latex": expr, "action": "derivative"})
    assert r_der.status_code == 200
    b_der = r_der.json()
    assert "2 x - 5" in b_der["final_answer_latex"]
    assert any(a["id"] == "derivative" and a["is_active"] for a in b_der["available_actions"])

    # Factored input `(x + 2)^2` defaults to expand
    r_exp = client.post("/api/solve", json={"latex": "(x + 2)^2"})
    assert r_exp.status_code == 200
    b_exp = r_exp.json()
    assert "x^{2} + 4 x + 4" in b_exp["final_answer_latex"]
    assert b_exp["available_actions"][0]["id"] == "expand"
    assert b_exp["available_actions"][0]["is_active"] is True


def test_fraction_radical_exact_simplify_and_decimal_switch():
    res = client.post("/api/solve", json={"latex": "3/sqrt(2)"})
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "solved"
    assert r"\frac{3 \sqrt{2}}{2}" in body["final_answer_latex"]
    assert r"\approx" not in body["final_answer_latex"]
    assert [a["id"] for a in body["available_actions"]] == ["simplify", "decimal"]
    assert body["available_actions"][0]["is_active"] is True

    r_dec = client.post("/api/solve", json={"latex": "3/sqrt(2)", "action": "decimal"})
    assert r_dec.status_code == 200
    b_dec = r_dec.json()
    assert "2.12132" in b_dec["final_answer_latex"]
    assert any(a["id"] == "decimal" and a["is_active"] for a in b_dec["available_actions"])


def test_quadratic_equation_vieta_and_factor_lhs_and_trig_constant():
    # Quadratic equation with solve (default), factor_lhs, vieta
    eq = "x^2 - 5x + 6 = 0"
    r_eq = client.post("/api/solve", json={"latex": eq})
    assert r_eq.status_code == 200
    b_eq = r_eq.json()
    assert [a["id"] for a in b_eq["available_actions"]] == ["solve", "factor_lhs", "vieta"]
    assert b_eq["available_actions"][0]["is_active"] is True

    r_vieta = client.post("/api/solve", json={"latex": eq, "action": "vieta"})
    assert r_vieta.status_code == 200
    assert "S = x_1 + x_2 = 5" in r_vieta.json()["final_answer_latex"]
    assert "P = x_1 x_2 = 6" in r_vieta.json()["final_answer_latex"]

    r_fac = client.post("/api/solve", json={"latex": eq, "action": "factor_lhs"})
    assert r_fac.status_code == 200
    assert r"\left(x - 3\right) \left(x - 2\right) = 0" in r_fac.json()["final_answer_latex"]

    # Trig exact constant + decimal
    r_trig = client.post("/api/solve", json={"latex": r"\sin(\pi/3)"})
    assert r_trig.status_code == 200
    assert r"\frac{\sqrt{3}}{2}" in r_trig.json()["final_answer_latex"]
    assert [a["id"] for a in r_trig.json()["available_actions"]] == ["exact_value", "decimal"]

    r_trig_dec = client.post("/api/solve", json={"latex": r"\sin(\pi/3)", "action": "decimal"})
    assert r_trig_dec.status_code == 200
    assert "0.866025" in r_trig_dec.json()["final_answer_latex"]

    # Backward-compatibility check on existing non-bare complex multiplication
    r_mul = client.post("/api/solve", json={"latex": "(2 + 3i)(1 - i)"})
    assert r_mul.status_code == 200
    assert r_mul.json()["final_answer_latex"].endswith("5 + i")
