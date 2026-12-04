"""
MoEYS BacII Official Exam Key (`អត្រាកំណែ`) Style Verification Tests — KhmerMath

Verifies that all upgraded solver modules emit authentic Cambodian BacII exam
connectors (`គេមាន`, `គេបាន`, `តាមរូបមន្ត`, `លក្ខខណ្ឌ`, `តាម (1):`, `នោះ`, `ដូចនេះ`),
clean continuation flags (`is_continuation`), Cambodian square-bracket trig form,
and backwards-compatible `connector_km` / `connector_en` fields.
"""

from app.core.router import route_and_solve


def test_moeys_limit_0_0_uses_we_get_and_indeterminate_form():
    res = route_and_solve(r"\lim_{x \to 2} \frac{x^2 - 4}{x - 2}")
    assert res.status == "solved"
    assert res.domain == "limits"
    assert res.steps[0].connector_km == "គេបាន"
    assert res.steps[0].connector_en == "We get"
    assert not res.steps[0].formal_latex.startswith("L =")
    assert "មានរាងមិនកំណត់" in res.steps[0].formal_latex
    assert res.steps[1].is_continuation is True
    assert res.steps[2].is_continuation is True
    assert res.steps[3].is_continuation is True
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 4")


def test_moeys_limit_direct_sub_no_forced_let_L():
    res = route_and_solve(r"\lim_{x \to 3} (2x + 1)")
    assert res.status == "solved"
    assert res.steps[0].connector_km == "គេបាន"
    assert not res.steps[0].formal_latex.startswith("L =")
    assert res.steps[1].is_continuation is True


def test_moeys_limit_infinity_indeterminate_wording():
    res = route_and_solve(r"\lim_{x \to +\infty} \frac{3x^2 + 1}{x^2 - 5}")
    assert res.status == "solved"
    assert res.steps[0].connector_km == "គេបាន"
    assert "មានរាងមិនកំណត់" in res.steps[0].formal_latex
    assert res.steps[1].is_continuation is True


def test_moeys_definite_integral_uses_square_brackets_and_continuations():
    res = route_and_solve(r"\int_0^1 (3x^2 - 2x) \, dx")
    assert res.status == "solved"
    assert res.domain == "integrals"
    assert res.steps[0].connector_km == "គេបាន"
    assert res.steps[1].is_continuation is True
    assert r"\left[" in res.steps[1].formal_latex
    assert r"\right]_{0}^{1}" in res.steps[1].formal_latex
    assert res.steps[2].is_continuation is True
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 0")


def test_moeys_substitution_integral_uses_let_and_we_get():
    res = route_and_solve(r"\int (2x + 1)^3 \, dx")
    assert res.status == "solved"
    assert res.steps[0].connector_km == "គេបាន"
    assert res.steps[1].connector_km == "តាង"
    assert res.steps[2].connector_km == "គេបាន"
    assert res.steps[3].is_continuation is True


def test_moeys_complex_trig_form_uses_cambodian_square_brackets():
    res = route_and_solve(r"trig(\sqrt{3} - i)")
    assert res.status == "solved"
    assert res.domain == "complex_nums"
    assert res.steps[0].connector_km == "គេមាន"
    assert res.steps[1].connector_km == "គេបាន"
    assert res.steps[-1].connector_km == "ដូចនេះ"
    assert r"\left[\cos" in (res.final_answer_latex or "")
    assert r"+ i\sin" in (res.final_answer_latex or "")


def test_moeys_complex_demoivre_uses_therefore_step_and_square_brackets():
    res = route_and_solve(r"(1 + i)^6")
    assert res.status == "solved"
    assert res.domain == "complex_nums"
    assert res.steps[0].connector_km == "គេមាន"
    assert res.steps[1].connector_km == "នោះ"
    assert r"\left[\cos" in res.steps[1].formal_latex
    assert res.steps[2].is_continuation is True


def test_moeys_system_2x2_uses_numbered_equations_and_from_eq():
    res = route_and_solve("2x + y = 5, x - y = 1")
    assert res.status == "solved"
    assert res.domain == "equations"
    assert res.steps[0].connector_km == "គេមាន"
    assert "(1)" in res.steps[0].formal_latex and "(2)" in res.steps[0].formal_latex
    assert any(s.connector_km in ("តាម (1):", "តាម (2):") for s in res.steps)
    assert res.steps[-1].connector_km == "ដូចនេះ"


def test_moeys_second_order_ode_has_inline_delta_note_and_therefore():
    res = route_and_solve("y'' - 3y' + 2y = 0")
    assert res.status == "solved"
    assert res.domain == "diff_eq"
    assert any(s.connector_km == "សមីការសម្គាល់" for s in res.steps)
    assert any(s.inline_note_km and "ព្រោះ" in s.inline_note_km for s in res.steps)
    assert res.steps[-1].connector_km == "ដូចនេះ"


def test_moeys_combinatorics_equation_uses_domain_and_we_get():
    res = route_and_solve(r"C_n^2 = 15")
    assert res.status == "solved"
    assert res.domain == "combinatorics"
    assert res.steps[0].connector_km == "លក្ខខណ្ឌ"
    assert res.steps[0].connector_en == "Domain"
    assert res.steps[1].connector_km == "គេបាន"
    assert res.steps[2].connector_km == "នោះ"
    assert res.steps[-1].connector_km == "ដូចនេះ"


def test_moeys_combinatorics_combination_uses_by_formula_and_continuation():
    res = route_and_solve(r"C_6^2")
    assert res.status == "solved"
    assert res.steps[0].connector_km == "តាមរូបមន្ត"
    assert res.steps[1].is_continuation is True


def test_moeys_trig_eq_empty_set_has_inline_because_note():
    res = route_and_solve(r"\sin x = 2")
    assert res.status == "solved"
    assert res.domain == "trig_eq"
    assert res.steps[0].connector_km == "គេមាន"
    assert res.steps[1].connector_km == "ដូចនេះ"
    assert res.steps[1].inline_note_km is not None
    assert "ព្រោះ" in res.steps[1].inline_note_km


def test_moeys_trig_eq_basic_uses_given_and_we_get():
    res = route_and_solve(r"\sin x = \frac{1}{2}")
    assert res.status == "solved"
    assert res.steps[0].connector_km == "គេមាន"
    assert res.steps[1].connector_km == "គេបាន"


def test_moeys_sequence_arith_uses_by_formula_and_we_get():
    res = route_and_solve(r"arith(2, 3, 10)")
    assert res.status == "solved"
    assert res.domain == "sequences"
    assert res.steps[0].connector_km == "តាមរូបមន្ត"
    assert res.steps[1].connector_km == "គេបាន"


def test_moeys_sigma_sum_uses_by_formula():
    res = route_and_solve(r"\sum_{k=1}^{10} k")
    assert res.status == "solved"
    assert res.domain == "sequences"
    assert res.steps[0].connector_km == "តាមរូបមន្ត"


def test_moeys_exponential_and_logarithm_use_concise_connectors():
    exp_res = route_and_solve(r"e^{2x} - 3e^x + 2 = 0")
    assert exp_res.status == "solved"
    assert exp_res.steps[0].connector_km == "គេមាន"
    assert exp_res.steps[0].connector_en == "Given"

    log_res = route_and_solve(r"\ln(x - 1) = 2")
    assert log_res.status == "solved"
    assert any(s.connector_km == "លក្ខខណ្ឌ" for s in log_res.steps)
