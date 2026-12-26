r"""
Batch 6A Tests — Modular Function Study Engine (`សិក្សាអនុគមន៍`) & `POST /api/function-study`

Covers:
  1. All 4 real Cambodian BacII Grade 12 Function Study exam structures end-to-end:
     - Exam 1: f(x) = -x + ln(1 + x*e^x)
     - Exam 2: Chain g(x) = 1 - x*e^(-x) -> f(x) = x + 2 + (x + 1)*e^(-x)
     - Exam 3: Chain g(x) = x - e^x -> f(x) = x^2/2 - e^x
     - Exam 4: Rational-exp f(x) = (x + e^x)/(e^x - 1) on R \ {0}
  2. Edge cases: unsafe/injection input rejection, wrong rewrite/derivative target,
     failed IVT sign check, unsupported task graceful isolation, zero NaN/Inf in plot JSON,
     and FastAPI TestClient integration tests for `POST /api/function-study`.
"""

import json
import math

from fastapi.testclient import TestClient

from app.main import app
from app.solvers.function_study import (
    FunctionDef,
    FunctionStudyRequest,
    StudyHint,
    StudyTaskInput,
    run_function_study,
)


client = TestClient(app)


def _assert_plot_json_finite(plot_dict: dict) -> None:
    """Assert strict JSON serialization (allow_nan=False) and bounded point counts."""
    raw = json.dumps(plot_dict, allow_nan=False)
    assert "NaN" not in raw
    assert "Infinity" not in raw
    assert math.isfinite(plot_dict["x_min"])
    assert math.isfinite(plot_dict["x_max"])
    assert math.isfinite(plot_dict["y_min"])
    assert math.isfinite(plot_dict["y_max"])
    for curve in plot_dict["curves"]:
        total_pts = sum(len(seg) for seg in curve["segments"])
        assert total_pts <= 250


# ---------------------------------------------------------------------------
# EXAM 1: f(x) = -x + ln(1 + x*e^x)
# ---------------------------------------------------------------------------

def test_bacii_exam1_ln_exp_full_chain():
    req = FunctionStudyRequest(
        primary_function=FunctionDef(name="f", latex=r"-x + \ln(1 + x e^x)"),
        hints=[
            StudyHint(kind="positive_expr", expr_latex=r"1 + x e^x"),
            StudyHint(kind="limit_given", expr_latex=r"x e^x", target_latex="-oo", value=0.0),
            StudyHint(kind="approx_value", expr_latex=r"\ln(e + 1)", value=1.3),
        ],
        tasks=[
            StudyTaskInput(id="t1", label="1", target_fn="f", type="domain"),
            StudyTaskInput(
                id="t2",
                label="2",
                target_fn="f",
                type="rewrite_verify",
                params={"target_latex": r"\ln\left(\frac{1}{e^x} + x\right)"},
            ),
            StudyTaskInput(
                id="t3",
                label="3",
                target_fn="f",
                type="limits",
                params={"targets": ["-oo", "+oo"]},
            ),
            StudyTaskInput(
                id="t4",
                label="4a",
                target_fn="f",
                type="asymptotes",
                params={"line_latex": r"(L): y = -x", "side": "-oo"},
            ),
            StudyTaskInput(
                id="t5",
                label="4b",
                target_fn="f",
                type="relative_position",
                params={"line_latex": r"y = -x"},
            ),
            StudyTaskInput(
                id="t6",
                label="5a",
                target_fn="f",
                type="derivative_verify",
                params={"target_latex": r"\frac{e^x - 1}{1 + x e^x}"},
            ),
            StudyTaskInput(
                id="t7",
                label="5b",
                target_fn="f",
                type="variation_table",
            ),
            StudyTaskInput(
                id="t8",
                label="6",
                target_fn="f",
                type="tangent_line",
                params={"mode": "parallel_to", "line_latex": r"y = -x"},
            ),
            StudyTaskInput(
                id="t9",
                label="7",
                target_fn="f",
                type="evaluate_points",
                params={"points": [1]},
            ),
        ],
    )

    resp = run_function_study(req)
    assert resp.status == "solved"
    by_id = {r.id: r for r in resp.results}

    # 1. Domain R
    assert by_id["t1"].verified is True
    assert r"\mathbb{R}" in by_id["t1"].final_latex

    # 2. Rewrite verified
    assert by_id["t2"].status == "solved"
    assert by_id["t2"].data["equivalent"] is True

    # 3. Limits at -oo and +oo both +oo
    lims = {item["target"]: item["value_latex"] for item in by_id["t3"].data["limits"]}
    assert lims["-oo"] == r"+\infty"
    assert lims["+oo"] == r"+\infty"

    # 4. Oblique asymptote y = -x at -oo
    assert by_id["t4"].status == "solved"
    assert by_id["t4"].data["kind"] == "oblique"
    assert r"-\infty" in by_id["t4"].data["verified_sides"]

    # 5. Relative position: below on (-oo, 0), above on (0, +oo), intersect (0, 0)
    rp = by_id["t5"].data
    assert rp["below_intervals"] == [r"(-\infty, 0)"]
    assert rp["above_intervals"] == [r"(0, +\infty)"]
    assert rp["intersections"] == [{"x_latex": "0", "y_latex": "0"}]

    # 6. Derivative verified
    assert by_id["t6"].status == "solved"
    assert by_id["t6"].verified is True

    # 7. Variation table: min at (0, 0), down then up
    vt = by_id["t7"].variation_table
    assert vt is not None
    assert vt.deriv_signs == ["-", "+"]
    assert vt.directions == ["down", "up"]
    assert len(vt.extrema) == 1
    assert vt.extrema[0].kind == "min"
    assert vt.extrema[0].x_latex == "0"
    assert vt.extrema[0].y_latex == "0"

    # 8. Tangent parallel to y = -x at x = -1
    tans = by_id["t8"].data["tangents"]
    assert len(tans) == 1
    assert tans[0]["x_latex"] == "-1"
    assert tans[0]["slope_latex"] == "-1"

    # 9. Evaluate f(1) using hint ln(e + 1) = 1.3 -> approx 0.3
    pts = by_id["t9"].data["points"]
    assert len(pts) == 1
    assert pts[0]["used_hint"] is True
    assert abs(pts[0]["y_approx"] - 0.3) < 1e-3

    # Plot data valid, finite, includes asymptote + tangent + markers
    _assert_plot_json_finite(resp.plot_data.model_dump())
    assert len(resp.plot_data.curves) == 1
    assert len(resp.plot_data.asymptotes) >= 1
    assert len(resp.plot_data.tangents) == 1


# ---------------------------------------------------------------------------
# EXAM 2: Chain g(x) = 1 - x*e^(-x) -> f(x) = x + 2 + (x + 1)*e^(-x)
# ---------------------------------------------------------------------------

def test_bacii_exam2_two_function_chain_g_to_f():
    req = FunctionStudyRequest(
        primary_function=FunctionDef(name="f", latex=r"x + 2 + (x + 1)e^{-x}"),
        auxiliary_function=FunctionDef(name="g", latex=r"1 - x e^{-x}"),
        tasks=[
            StudyTaskInput(
                id="g1",
                label="I.1",
                target_fn="g",
                type="derivative_verify",
                params={"target_latex": r"(x - 1)e^{-x}"},
            ),
            StudyTaskInput(
                id="g2",
                label="I.2",
                target_fn="g",
                type="variation_table",
                params={"skip_endpoint_limits": True},
            ),
            StudyTaskInput(
                id="f1",
                label="II.1",
                target_fn="f",
                type="derivative_verify",
                params={"target_fn_ref": "g"},
            ),
            StudyTaskInput(
                id="f2",
                label="II.2",
                target_fn="f",
                type="variation_table",
            ),
            StudyTaskInput(
                id="f3",
                label="II.3a",
                target_fn="f",
                type="asymptotes",
                params={"line_latex": r"(D): y = x + 2", "side": "+oo"},
            ),
            StudyTaskInput(
                id="f4",
                label="II.3b",
                target_fn="f",
                type="relative_position",
                params={"line_latex": r"y = x + 2"},
            ),
            StudyTaskInput(
                id="f5",
                label="II.4",
                target_fn="f",
                type="ivt_root",
                params={"a": -2, "b": -1, "require_unique": True},
            ),
        ],
    )

    resp = run_function_study(req)
    assert resp.status == "solved"
    by_id = {r.id: r for r in resp.results}

    # g'(x) = (x-1)e^(-x) verified
    assert by_id["g1"].verified is True

    # g variation table with skip_endpoint_limits=True deduces g(x) > 0 everywhere
    vt_g = by_id["g2"].variation_table
    assert vt_g is not None
    assert vt_g.skip_endpoint_limits is True
    assert vt_g.deriv_signs == ["-", "+"]
    assert len(vt_g.extrema) == 1
    assert vt_g.extrema[0].kind == "min"
    assert vt_g.extrema[0].x_latex == "1"
    assert by_id["g2"].data["deduced_global_sign"] == 1

    # f'(x) = g(x) linked and carries +1 sign forward into f's variation table
    assert by_id["f1"].data["linked_fn"] == "g"
    assert by_id["f1"].data["linked_sign"] == 1

    vt_f = by_id["f2"].variation_table
    assert vt_f is not None
    assert vt_f.deriv_signs == ["+"]
    assert vt_f.directions == ["up"]

    # Oblique asymptote y = x + 2 at +oo
    assert by_id["f3"].data["kind"] == "oblique"
    assert r"+\infty" in by_id["f3"].data["verified_sides"]

    # Relative position vs y = x + 2: below on (-oo, -1), above on (-1, +oo), intersect (-1, 1)
    rp = by_id["f4"].data
    assert rp["below_intervals"] == [r"(-\infty, -1)"]
    assert rp["above_intervals"] == [r"(-1, +\infty)"]
    assert rp["intersections"] == [{"x_latex": "-1", "y_latex": "1"}]

    # IVT root on [-2, -1]: unique root
    ivt = by_id["f5"]
    assert ivt.status == "solved"
    assert ivt.verified is True
    assert ivt.data["unique"] is True
    assert -2.0 < ivt.data["root_approx"] < -1.0

    # Both f and g curves present in finite plot_data
    _assert_plot_json_finite(resp.plot_data.model_dump())
    assert [c.name for c in resp.plot_data.curves] == ["f", "g"]


# ---------------------------------------------------------------------------
# EXAM 3: Chain g(x) = x - e^x -> f(x) = x^2/2 - e^x
# ---------------------------------------------------------------------------

def test_bacii_exam3_chain_g_negative_and_curve_vs_curve():
    req = FunctionStudyRequest(
        primary_function=FunctionDef(name="f", latex=r"\frac{x^2}{2} - e^x"),
        auxiliary_function=FunctionDef(name="g", latex=r"x - e^x"),
        tasks=[
            StudyTaskInput(
                id="g1",
                label="1a",
                target_fn="g",
                type="variation_table",
                params={"skip_endpoint_limits": True},
            ),
            StudyTaskInput(
                id="f1",
                label="2a",
                target_fn="f",
                type="derivative_verify",
                params={"target_fn_ref": "g"},
            ),
            StudyTaskInput(
                id="f2",
                label="2b",
                target_fn="f",
                type="variation_table",
            ),
            StudyTaskInput(
                id="f3",
                label="3",
                target_fn="f",
                type="ivt_root",
                params={"a": -1, "b": 0, "require_unique": True},
            ),
            StudyTaskInput(
                id="f4",
                label="4",
                target_fn="f",
                type="relative_position",
                params={"compare_fn": "g"},
            ),
        ],
    )

    resp = run_function_study(req)
    assert resp.status == "solved"
    by_id = {r.id: r for r in resp.results}

    # g max at (0, -1) < 0 -> global sign -1
    assert by_id["g1"].data["deduced_global_sign"] == -1
    vt_g = by_id["g1"].variation_table
    assert vt_g is not None
    assert vt_g.extrema[0].kind == "max"
    assert vt_g.extrema[0].x_latex == "0"
    assert vt_g.extrema[0].y_latex == "-1"

    # f'(x) = g(x) < 0 -> strictly decreasing
    assert by_id["f1"].data["linked_sign"] == -1
    vt_f = by_id["f2"].variation_table
    assert vt_f is not None
    assert vt_f.deriv_signs == ["-"]
    assert vt_f.directions == ["down"]

    # Unique IVT root on [-1, 0]
    ivt = by_id["f3"]
    assert ivt.verified is True
    assert ivt.data["unique"] is True
    assert -1.0 < ivt.data["root_approx"] < 0.0

    # Curve-vs-curve relative position: h(x) = x^2/2 - x, roots 0 and 2
    rp = by_id["f4"].data
    assert [pt["x_latex"] for pt in rp["intersections"]] == ["0", "2"]
    assert rp["above_intervals"] == [r"(-\infty, 0)", r"(2, +\infty)"]
    assert rp["below_intervals"] == [r"(0, 2)"]

    _assert_plot_json_finite(resp.plot_data.model_dump())


# ---------------------------------------------------------------------------
# EXAM 4: Rational-exp f(x) = (x + e^x)/(e^x - 1) on R \ {0}
# ---------------------------------------------------------------------------

def test_bacii_exam4_rational_exp_with_vertical_asymptote():
    req = FunctionStudyRequest(
        primary_function=FunctionDef(name="f", latex=r"\frac{x + e^x}{e^x - 1}"),
        hints=[
            StudyHint(kind="positive_expr", expr_latex=r"1 + x e^x"),
            StudyHint(kind="approx_value", expr_latex="e", value=2.7),
            StudyHint(kind="approx_value", expr_latex="e^2", value=7.4),
        ],
        tasks=[
            StudyTaskInput(id="t1", label="1", target_fn="f", type="domain"),
            StudyTaskInput(
                id="t2",
                label="2",
                target_fn="f",
                type="limits",
                params={"targets": ["-oo", "+oo", "0-", "0+"]},
            ),
            StudyTaskInput(
                id="t3",
                label="3a",
                target_fn="f",
                type="asymptotes",
                params={"line_latex": r"y = 1", "side": "+oo"},
            ),
            StudyTaskInput(
                id="t4",
                label="3b",
                target_fn="f",
                type="relative_position",
                params={"line_latex": r"y = 1"},
            ),
            StudyTaskInput(
                id="t5",
                label="4a",
                target_fn="f",
                type="rewrite_verify",
                params={"target_latex": r"-x + \frac{(x + 1)e^x}{e^x - 1}"},
            ),
            StudyTaskInput(
                id="t6",
                label="4b",
                target_fn="f",
                type="asymptotes",
                params={"line_latex": r"y = -x", "side": "-oo"},
            ),
            StudyTaskInput(
                id="t7",
                label="4c",
                target_fn="f",
                type="relative_position",
                params={"line_latex": r"y = -x"},
            ),
            StudyTaskInput(
                id="t8",
                label="5a",
                target_fn="f",
                type="derivative_verify",
                params={"target_latex": r"-\frac{1 + x e^x}{(e^x - 1)^2}"},
            ),
            StudyTaskInput(
                id="t9",
                label="5b",
                target_fn="f",
                type="variation_table",
            ),
            StudyTaskInput(
                id="t10",
                label="6",
                target_fn="f",
                type="evaluate_points",
                params={"points": [1, 2]},
            ),
        ],
    )

    resp = run_function_study(req)
    assert resp.status == "solved"
    by_id = {r.id: r for r in resp.results}

    # 1. Domain R \ {0}
    assert by_id["t1"].data["excluded_points"] == ["0"]

    # 2. All 4 limits
    lims = {item["target"]: item["value_latex"] for item in by_id["t2"].data["limits"]}
    assert lims["-oo"] == r"+\infty"
    assert lims["+oo"] == "1"
    assert lims["0-"] == r"-\infty"
    assert lims["0+"] == r"+\infty"

    # 3. Horizontal y = 1 at +oo + relative position (root at -1, pole at 0)
    assert by_id["t3"].data["kind"] == "horizontal"
    rp1 = by_id["t4"].data
    assert rp1["above_intervals"] == [r"(-\infty, -1)", r"(0, +\infty)"]
    assert rp1["below_intervals"] == [r"(-1, 0)"]
    assert rp1["intersections"] == [{"x_latex": "-1", "y_latex": "1"}]

    # 4. Rewrite + oblique y = -x at -oo + relative position
    assert by_id["t5"].data["equivalent"] is True
    assert by_id["t6"].data["kind"] == "oblique"
    rp2 = by_id["t7"].data
    assert rp2["intersections"] == [{"x_latex": "-1", "y_latex": "1"}]

    # 5. Derivative & variation table with double-bar asymptote at x = 0
    assert by_id["t8"].verified is True
    vt = by_id["t9"].variation_table
    assert vt is not None
    assert vt.deriv_signs == ["-", "-"]
    assert vt.directions == ["down", "down"]
    asym_nodes = [n for n in vt.x_nodes if n.is_asymptote]
    assert len(asym_nodes) == 1
    assert asym_nodes[0].x_latex == "0"
    assert asym_nodes[0].deriv_mark == "||"
    assert asym_nodes[0].f_left_latex == r"-\infty"
    assert asym_nodes[0].f_right_latex == r"+\infty"

    # 6. Evaluate f(1) and f(2) with e=2.7, e^2=7.4 hints
    pts = by_id["t10"].data["points"]
    assert len(pts) == 2
    assert pts[0]["used_hint"] is True
    assert abs(pts[0]["y_approx"] - (3.7 / 1.7)) < 1e-3
    assert pts[1]["used_hint"] is True
    assert abs(pts[1]["y_approx"] - (9.4 / 6.4)) < 1e-3

    # Curve must split into >= 2 segments across vertical asymptote x = 0
    _assert_plot_json_finite(resp.plot_data.model_dump())
    assert len(resp.plot_data.curves[0].segments) >= 2
    assert any(a.kind == "vertical_asymptote" and a.x_const == 0.0 for a in resp.plot_data.asymptotes)


# ---------------------------------------------------------------------------
# Edge Cases, Honest Failure Reporting & Security Guards
# ---------------------------------------------------------------------------

def test_wrong_rewrite_and_derivative_targets_rejected_honestly():
    req = FunctionStudyRequest(
        primary_function=FunctionDef(name="f", latex=r"x^2 - 2x + 1"),
        tasks=[
            StudyTaskInput(
                id="bad_rw",
                label="1",
                target_fn="f",
                type="rewrite_verify",
                params={"target_latex": r"(x + 1)^2"},
            ),
            StudyTaskInput(
                id="bad_der",
                label="2",
                target_fn="f",
                type="derivative_verify",
                params={"target_latex": r"2x + 2"},
            ),
            StudyTaskInput(
                id="good_dom",
                label="3",
                target_fn="f",
                type="domain",
            ),
        ],
    )
    resp = run_function_study(req)
    assert resp.status == "partial"
    by_id = {r.id: r for r in resp.results}
    assert by_id["bad_rw"].status == "unsupported"
    assert by_id["bad_rw"].verified is False
    assert by_id["bad_der"].status == "unsupported"
    assert by_id["bad_der"].verified is False
    assert by_id["good_dom"].status == "solved"


def test_failed_ivt_check_reported_honestly():
    # f(x) = x^2 + 1 has no real roots -> IVT must reject honestly
    req = FunctionStudyRequest(
        primary_function=FunctionDef(name="f", latex=r"x^2 + 1"),
        tasks=[
            StudyTaskInput(
                id="ivt_fail",
                label="1",
                target_fn="f",
                type="ivt_root",
                params={"a": -1, "b": 1, "require_unique": True},
            )
        ],
    )
    resp = run_function_study(req)
    assert resp.status == "unsupported"
    assert resp.results[0].status == "unsupported"
    assert resp.results[0].verified is False


def test_unsupported_task_does_not_crash_siblings():
    req = FunctionStudyRequest(
        primary_function=FunctionDef(name="f", latex=r"x^3 - 3x"),
        tasks=[
            StudyTaskInput(id="u1", label="1", target_fn="f", type="future_unknown_task"),
            StudyTaskInput(
                id="t_at_x",
                label="2",
                target_fn="f",
                type="tangent_line",
                params={"mode": "at_x", "x0": 0},
            ),
            StudyTaskInput(id="a1", label="3", target_fn="f", type="asymptotes"),
        ],
    )
    resp = run_function_study(req)
    assert resp.status == "partial"
    assert resp.results[0].status == "unsupported"
    assert resp.results[1].status == "solved"
    assert resp.results[1].data["tangents"][0]["equation_latex"] == r"(T): y = - 3 x" or "-3" in resp.results[1].data["tangents"][0]["equation_latex"]
    assert resp.results[2].status == "solved"


def test_auto_asymptotes_detects_vertical_and_oblique():
    req = FunctionStudyRequest(
        primary_function=FunctionDef(name="f", latex=r"\frac{x^2 + 1}{x - 1}"),
        tasks=[StudyTaskInput(id="a1", label="1", target_fn="f", type="asymptotes")],
    )
    resp = run_function_study(req)
    assert resp.status == "solved"
    kinds = {a["kind"] for a in resp.results[0].data["asymptotes"]}
    assert "vertical" in kinds
    assert "oblique" in kinds
    _assert_plot_json_finite(resp.plot_data.model_dump())


# ---------------------------------------------------------------------------
# FastAPI `POST /api/function-study` Integration & Security Tests
# ---------------------------------------------------------------------------

def test_api_function_study_endpoint_success():
    payload = {
        "primary_function": {"name": "f", "latex": r"\frac{x^2}{2} - e^x"},
        "auxiliary_function": {"name": "g", "latex": r"x - e^x"},
        "tasks": [
            {"id": "g1", "label": "1", "target_fn": "g", "type": "variation_table", "params": {"skip_endpoint_limits": True}},
            {"id": "f1", "label": "2", "target_fn": "f", "type": "derivative_verify", "params": {"target_fn_ref": "g"}},
            {"id": "f2", "label": "3", "target_fn": "f", "type": "ivt_root", "params": {"a": -1, "b": 0, "require_unique": True}},
        ],
    }
    res = client.post("/api/function-study", json=payload)
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "solved"
    assert len(body["results"]) == 3
    assert all(r["verified"] is True for r in body["results"])
    _assert_plot_json_finite(body["plot_data"])


def test_api_function_study_rejects_code_injection_and_power_tower():
    for bad_latex in (
        "__import__('os').system('echo pwn')",
        "9^{9^9} + x",
        "x + y",
    ):
        res = client.post(
            "/api/function-study",
            json={
                "primary_function": {"name": "f", "latex": bad_latex},
                "tasks": [{"id": "t1", "label": "1", "target_fn": "f", "type": "domain"}],
            },
        )
        assert res.status_code == 400
        body = res.json()
        assert body["status"] == "error"
        assert body["message_km"]
        assert body["message_en"]


def test_api_function_study_rejects_too_many_tasks():
    too_many = [
        {"id": f"t{i}", "label": str(i), "target_fn": "f", "type": "domain"}
        for i in range(17)
    ]
    res = client.post(
        "/api/function-study",
        json={
            "primary_function": {"name": "f", "latex": "x^2"},
            "tasks": too_many,
        },
    )
    assert res.status_code == 422


def test_unicode_quick_domain_overrides_and_mof_classroom_phrasing():
    # Verify Quick Domain strip tokens (ℝ, \, {, }, [, ], ∪, -∞, +∞) parse cleanly
    req_excl = FunctionStudyRequest(
        primary_function=FunctionDef(name="f", latex=r"\frac{1}{x}", domain_override="ℝ \\ {0}"),
        tasks=[
            StudyTaskInput(id="d1", label="1", target_fn="f", type="domain"),
            StudyTaskInput(id="v1", label="2", target_fn="f", type="variation_table"),
        ],
    )
    resp_excl = run_function_study(req_excl)
    assert resp_excl.status == "solved"
    assert resp_excl.results[0].data["excluded_points"] == ["0"]
    assert resp_excl.results[0].summary_km == "រកដែនកំណត់នៃអនុគមន៍ f"
    assert resp_excl.results[1].summary_km == "សិក្សាអថេរភាពនៃ f លើដែនកំណត់"

    req_union = FunctionStudyRequest(
        primary_function=FunctionDef(
            name="f",
            latex=r"\frac{x + 1}{x - 2}",
            domain_override="(-∞, 2) ∪ (2, +∞)",
        ),
        tasks=[StudyTaskInput(id="d2", label="1", target_fn="f", type="domain")],
    )
    resp_union = run_function_study(req_union)
    assert resp_union.status == "solved"
    assert resp_union.results[0].data["excluded_points"] == ["2"]

    req_interval = FunctionStudyRequest(
        primary_function=FunctionDef(name="f", latex=r"x^3 - 3x"),
        auxiliary_function=FunctionDef(
            name="g",
            latex=r"x^2 - 4",
            domain_override="(-3, 3)",
        ),
        tasks=[StudyTaskInput(id="d3", label="1", target_fn="g", type="domain")],
    )
    resp_int = run_function_study(req_interval)
    assert resp_int.status_code if hasattr(resp_int, "status_code") else True
    assert resp_int.results[0].data["domain_latex"] == "(-3, 3)"
    assert resp_int.results[0].summary_km == "រកដែនកំណត់នៃអនុគមន៍ g"


# ---------------------------------------------------------------------------
# Batch A BacII Reference Suite: g(x) = ln((-x - 3)/(x - 3))
# ---------------------------------------------------------------------------

def test_bacii_ln_rational_g_full_suite_with_ln_parity_sign_aux_deriv_and_area():
    """
    Full BacII Grade 12 reference verification for g(x) = ln((-x-3)/(x-3)):
      1. Domain D_g = (-3, 3), preserving letter `g` and using `\\ln` (zero `\\log`)
      2. Parity -> odd function (`អនុគមន៍សេស`)
      3. Sign study -> g(x) < 0 on (-3, 0), g(0) = 0, g(x) > 0 on (0, 3)
      4. Auxiliary derivative h(x) = x*g(x) -> h'(x) = ln((-x-3)/(x-3)) - 6x/(x^2 - 9)
      5. Area bounded by (C), x-axis, x = 0, x = 1 -> exact symbolic ln answer (10 ln 2 - 6 ln 3)
    """
    res = client.post(
        "/api/function-study",
        json={
            "function_name": "g",
            "primary_function": {
                "name": "g",
                "latex": r"\ln\left(\frac{-x - 3}{x - 3}\right)",
            },
            "tasks": [
                {"id": "p1", "label": "1", "target_fn": "g", "type": "domain", "params": {}},
                {"id": "p2", "label": "2", "target_fn": "g", "type": "parity", "params": {}},
                {"id": "p3", "label": "3", "target_fn": "g", "type": "sign_study", "params": {}},
                {
                    "id": "p4",
                    "label": "4",
                    "target_fn": "g",
                    "type": "auxiliary_derivative",
                    "params": {"aux_name": "h", "expr_latex": "h(x) = x g(x)"},
                },
                {
                    "id": "p5",
                    "label": "5",
                    "target_fn": "g",
                    "type": "area",
                    "params": {"a": "0", "b": "1"},
                },
            ],
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "solved"
    assert body["function_name"] == "g"
    assert body["primary_function"]["name"] == "g"

    # Zero `\log` anywhere in serialized steps, results, or plot curves!
    raw_json = json.dumps(body)
    assert r"\\log" not in raw_json
    assert r"\\ln" in raw_json

    by_id = {r["id"]: r for r in body["results"]}

    # 1. Domain D_g = (-3, 3) preserving g
    dom = by_id["p1"]
    assert dom["status"] == "solved"
    assert dom["data"]["domain_latex"] == "(-3, 3)"
    assert "D_{g} = (-3, 3)" in dom["final_latex"]
    assert "g" in dom["summary_km"]

    # 2. Parity -> odd function
    par = by_id["p2"]
    assert par["status"] == "solved"
    assert par["data"]["parity"] == "odd"
    assert par["data"]["symmetric_domain"] is True
    assert "g(-x) = -g(x)" in par["final_latex"]
    assert any("អនុគមន៍សេស" in s["text_km"] for s in par["steps"])

    # 3. Sign study on (-3, 0) vs (0, 3)
    sgn = by_id["p3"]
    assert sgn["status"] == "solved"
    assert sgn["data"]["roots_latex"] == ["0"]
    assert "(-3, 0)" in sgn["data"]["negative_intervals"]
    assert "(0, 3)" in sgn["data"]["positive_intervals"]

    # 4. Auxiliary derivative h(x) = x*g(x) -> ln((-x-3)/(x-3)) - 6x/(x^2 - 9)
    aux_d = by_id["p4"]
    assert aux_d["status"] == "solved"
    assert aux_d["data"]["aux_name"] == "h"
    assert "h'(x) =" in aux_d["final_latex"]
    assert r"\ln" in aux_d["data"]["derivative_latex"]
    # Verify exact symbolic equivalence against ln((-x-3)/(x-3)) - 6x/(x^2 - 9)
    import sympy as sp
    from app.solvers.function_study.context import X_SYM, expressions_equivalent, safe_parse_expr

    parsed_deriv = safe_parse_expr(aux_d["data"]["derivative_latex"], allow_x=True)
    expected_deriv = sp.log((-X_SYM - 3) / (X_SYM - 3)) - (6 * X_SYM) / (X_SYM**2 - 9)
    assert expressions_equivalent(
        parsed_deriv,
        expected_deriv,
        sample_points=[-2.0, -1.0, 0.5, 1.5, 2.2],
    )

    # 5. Area on [0, 1] -> exact symbolic ln answer (10 ln 2 - 6 ln 3 ≈ 0.3398)
    area = by_id["p5"]
    assert area["status"] == "solved"
    assert r"\ln" in area["data"]["area_latex"]
    assert "ឯកតាផ្ទៃ" in area["final_latex"]
    assert math.isclose(area["data"]["area_approx"], 10 * math.log(2) - 6 * math.log(3), abs_tol=1e-3)
    _assert_plot_json_finite(body["plot_data"])
    assert len(body["plot_data"]["curves"]) == 1
    assert body["plot_data"]["curves"][0]["name"] == "g"


def test_parity_even_and_asymmetric_and_area_sign_split():
    # Even function f(x) = x^2 - 1 on [-2, 2] with sign split at x = -1 and x = 1!
    res = client.post(
        "/api/function-study",
        json={
            "primary_function": {"name": "f", "latex": "x^2 - 1"},
            "tasks": [
                {"id": "par", "label": "1", "target_fn": "f", "type": "parity", "params": {}},
                {"id": "ar", "label": "2", "target_fn": "f", "type": "area", "params": {"a": "0", "b": "2"}},
            ],
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["results"][0]["data"]["parity"] == "even"
    # Integral of |x^2 - 1| from 0 to 2: int_0^1 (1 - x^2) dx + int_1^2 (x^2 - 1) dx = 2/3 + 4/3 = 2
    assert body["results"][1]["data"]["area_latex"] == "2"
    assert math.isclose(body["results"][1]["data"]["area_approx"], 2.0, abs_tol=1e-6)


# ---------------------------------------------------------------------------
# Batch B BacII Regression Suite:
#   - Two-sided oblique asymptotes
#   - Symmetry center / axis
#   - Relative position (parabola + auto-asymptote)
#   - Inflection point & concavity
#   - Tangent by slope / parallel / perpendicular
# ---------------------------------------------------------------------------

def test_batch_b_two_sided_oblique_asymptotes_exp_and_ln():
    # 1. f(x) = x - 1 + 3/(e^x + 1) -> y = x - 1 (+oo), y = x + 2 (-oo)
    res1 = client.post(
        "/api/function-study",
        json={
            "primary_function": {"name": "f", "latex": r"x - 1 + \frac{3}{e^x + 1}"},
            "tasks": [
                {"id": "a1", "label": "1", "target_fn": "f", "type": "asymptotes", "params": {}}
            ],
        },
    )
    assert res1.status_code == 200
    body1 = res1.json()
    assert body1["status"] == "solved"
    asym_res1 = body1["results"][0]
    assert asym_res1["data"]["two_sided_distinct"] is True
    asym_list1 = asym_res1["data"]["asymptotes"]
    assert len(asym_list1) == 2
    by_side1 = {item["side_key"]: item["latex"] for item in asym_list1}
    assert by_side1["+oo"] == "y = x - 1"
    assert by_side1["-oo"] == "y = x + 2"
    assert r"ខាង " in asym_res1["final_latex"]
    # Both dashed oblique asymptotes must be present in plot_data.asymptotes
    plot_asyms1 = body1["plot_data"]["asymptotes"]
    assert len(plot_asyms1) == 2
    assert {ln["latex"] for ln in plot_asyms1} == {"y = x - 1", "y = x + 2"}
    assert all(len(ln["points"]) == 2 for ln in plot_asyms1)
    _assert_plot_json_finite(body1["plot_data"])

    # 2. f(x) = ln(1 + e^(-x)) + (1/3)x -> y = x/3 (+oo), y = -2x/3 (-oo), zero \log
    res2 = client.post(
        "/api/function-study",
        json={
            "function_name": "g",
            "primary_function": {"name": "g", "latex": r"\ln(1 + e^{-x}) + \frac{1}{3}x"},
            "tasks": [
                {"id": "a2", "label": "1", "target_fn": "g", "type": "asymptotes", "params": {}}
            ],
        },
    )
    assert res2.status_code == 200
    body2 = res2.json()
    assert r"\\log" not in json.dumps(body2)
    asym_res2 = body2["results"][0]
    assert asym_res2["data"]["two_sided_distinct"] is True
    by_side2 = {item["side_key"]: item for item in asym_res2["data"]["asymptotes"]}
    assert by_side2["+oo"]["slope_latex"].replace(" ", "") == r"\frac{1}{3}"
    assert by_side2["-oo"]["slope_latex"].replace(" ", "") == r"-\frac{2}{3}"
    assert len(body2["plot_data"]["asymptotes"]) == 2


def test_batch_b_symmetry_center_origin_and_axis():
    # 1. Center of symmetry I(1, 0) for f(x) = (x^2 - 2x + 2)/(x - 1)
    res_center = client.post(
        "/api/function-study",
        json={
            "primary_function": {"name": "f", "latex": r"\frac{x^2 - 2x + 2}{x - 1}"},
            "tasks": [
                {
                    "id": "s1",
                    "label": "1",
                    "target_fn": "f",
                    "type": "symmetry",
                    "params": {"mode": "center", "a": "1", "b": "0"},
                }
            ],
        },
    )
    assert res_center.status_code == 200
    c_data = res_center.json()["results"][0]["data"]
    assert c_data["mode"] == "center"
    assert c_data["symmetric_domain"] is True
    assert c_data["is_symmetric"] is True

    # 2. Origin symmetry O(0, 0) for g(x) = ln((5 - x)/(5 + x)) with zero \log
    res_origin = client.post(
        "/api/function-study",
        json={
            "function_name": "g",
            "primary_function": {"name": "g", "latex": r"\ln\left(\frac{5 - x}{5 + x}\right)"},
            "tasks": [
                {
                    "id": "s2",
                    "label": "1",
                    "target_fn": "g",
                    "type": "symmetry",
                    "params": {"mode": "center", "a": "0", "b": "0"},
                }
            ],
        },
    )
    assert res_origin.status_code == 200
    orig_body = res_origin.json()
    assert r"\\log" not in json.dumps(orig_body)
    assert orig_body["results"][0]["data"]["is_symmetric"] is True
    assert "O" in orig_body["results"][0]["final_latex"]

    # 3. Axis of symmetry x = 2 for f(x) = (x^2 - 4x)/(x^2 - 4x + 3)
    res_axis = client.post(
        "/api/function-study",
        json={
            "primary_function": {"name": "f", "latex": r"\frac{x^2 - 4x}{x^2 - 4x + 3}"},
            "tasks": [
                {
                    "id": "s3",
                    "label": "1",
                    "target_fn": "f",
                    "type": "symmetry",
                    "params": {"mode": "axis", "a": "2"},
                }
            ],
        },
    )
    assert res_axis.status_code == 200
    a_data = res_axis.json()["results"][0]["data"]
    assert a_data["mode"] == "axis"
    assert a_data["symmetric_domain"] is True
    assert a_data["is_symmetric"] is True


def test_batch_b_relative_position_parabola_and_auto_asymptote():
    # 1. f(x) = x - ln(1 + x) vs parabola y = (1/2)x^2 -> intersection (0, 0), above (-1, 0), below (0, +oo)
    res_parab = client.post(
        "/api/function-study",
        json={
            "primary_function": {"name": "f", "latex": r"x - \ln(1 + x)"},
            "tasks": [
                {
                    "id": "rp1",
                    "label": "1",
                    "target_fn": "f",
                    "type": "relative_position",
                    "params": {"reference_expr": r"y = \frac{1}{2}x^2"},
                }
            ],
        },
    )
    assert res_parab.status_code == 200
    body_p = res_parab.json()
    assert r"\\log" not in json.dumps(body_p)
    rp_p = body_p["results"][0]
    assert rp_p["status"] == "solved"
    assert rp_p["data"]["intersections"] == [{"x_latex": "0", "y_latex": "0"}]
    assert "(-1, 0)" in rp_p["data"]["above_intervals"]
    assert r"(0, +\infty)" in rp_p["data"]["below_intervals"]

    # 2. f(x) = x + 2 + 4/(x - 1) with omitted reference_expr -> auto-detects asymptote y = x + 2
    res_auto = client.post(
        "/api/function-study",
        json={
            "primary_function": {"name": "f", "latex": r"x + 2 + \frac{4}{x - 1}"},
            "tasks": [
                {
                    "id": "rp2",
                    "label": "1",
                    "target_fn": "f",
                    "type": "relative_position",
                    "params": {},
                }
            ],
        },
    )
    assert res_auto.status_code == 200
    rp_a = res_auto.json()["results"][0]
    assert rp_a["status"] == "solved"
    assert rp_a["data"]["reference_latex"] == "x + 2"
    assert rp_a["data"]["intersections"] == []
    assert r"(1, +\infty)" in rp_a["data"]["above_intervals"]
    assert r"(-\infty, 1)" in rp_a["data"]["below_intervals"]


def test_batch_b_inflection_point_and_no_inflection_case():
    # 1. f(x) = 1 + (x - 2)e^x -> f''(x) = x e^x = 0 => I(0, -1)
    res_inf = client.post(
        "/api/function-study",
        json={
            "primary_function": {"name": "f", "latex": r"1 + (x - 2)e^x"},
            "tasks": [
                {"id": "ip1", "label": "1", "target_fn": "f", "type": "inflection_point", "params": {}}
            ],
        },
    )
    assert res_inf.status_code == 200
    ip_res = res_inf.json()["results"][0]
    assert ip_res["status"] == "solved"
    assert ip_res["data"]["inflection_points"] == [
        {"x_latex": "0", "y_latex": "-1", "y_approx": -1.0}
    ]
    assert r"(-\infty, 0)" in ip_res["data"]["concave_down_intervals"]
    assert r"(0, +\infty)" in ip_res["data"]["concave_up_intervals"]
    assert r"I\left(0, -1\right)" in ip_res["final_latex"]

    # 2. f(x) = x^4 -> f''(x) = 12x^2 >= 0 (no sign change -> no inflection point)
    res_none = client.post(
        "/api/function-study",
        json={
            "primary_function": {"name": "f", "latex": r"x^4"},
            "tasks": [
                {"id": "ip2", "label": "1", "target_fn": "f", "type": "inflection_point", "params": {}}
            ],
        },
    )
    assert res_none.status_code == 200
    none_res = res_none.json()["results"][0]
    assert none_res["status"] == "solved"
    assert none_res["data"]["inflection_points"] == []
    assert "គ្មានចំណុចរបត់" in none_res["final_latex"]


def test_batch_b_tangent_condition_parallel_slope_and_perpendicular():
    # 1. Parallel to y = x for f(x) = x + 2 ln(x+1)/(x+1) -> x0 = e - 1, tangent y = x + 2/e, zero \log
    res_par = client.post(
        "/api/function-study",
        json={
            "primary_function": {"name": "f", "latex": r"x + \frac{2\ln(x + 1)}{x + 1}"},
            "tasks": [
                {
                    "id": "tc1",
                    "label": "1",
                    "target_fn": "f",
                    "type": "tangent_condition",
                    "params": {"relation": "parallel", "line_expr": "y = x"},
                }
            ],
        },
    )
    assert res_par.status_code == 200
    body_par = res_par.json()
    assert r"\\log" not in json.dumps(body_par)
    tc1 = body_par["results"][0]
    assert tc1["status"] == "solved"
    assert tc1["data"]["target_slope_latex"] == "1"
    assert len(tc1["data"]["tangents"]) == 1
    assert tc1["data"]["tangents"][0]["x_latex"] == "-1 + e" or tc1["data"]["tangents"][0]["x_latex"] == "e - 1"
    assert len(body_par["plot_data"]["tangents"]) == 1

    # 2. Direct slope m = -5/3 and perpendicular to y = (3/5)x + 1 -> same slope m = -5/3
    res_slope = client.post(
        "/api/function-study",
        json={
            "primary_function": {"name": "f", "latex": r"\frac{5}{3(x - 1)}"},
            "tasks": [
                {
                    "id": "tc2",
                    "label": "1",
                    "target_fn": "f",
                    "type": "tangent_condition",
                    "params": {"relation": "slope", "slope": r"-\frac{5}{3}"},
                },
                {
                    "id": "tc3",
                    "label": "2",
                    "target_fn": "f",
                    "type": "tangent_condition",
                    "params": {"relation": "perpendicular", "line_expr": r"y = \frac{3}{5}x + 1"},
                },
            ],
        },
    )
    assert res_slope.status_code == 200
    by_id = {r["id"]: r for r in res_slope.json()["results"]}
    assert by_id["tc2"]["status"] == "solved"
    assert [t["x_latex"] for t in by_id["tc2"]["data"]["tangents"]] == ["0", "2"]
    assert by_id["tc3"]["status"] == "solved"
    assert by_id["tc3"]["data"]["target_slope_latex"].replace(" ", "") == r"-\frac{5}{3}"
    assert [t["x_latex"] for t in by_id["tc3"]["data"]["tangents"]] == ["0", "2"]


# ---------------------------------------------------------------------------
# f(x) = k ROOT DISCUSSION (`root_discussion`)
# ---------------------------------------------------------------------------

def _run_root_discussion(latex: str, *, param_name: str = "k", domain_override: str | None = None):
    req = FunctionStudyRequest(
        primary_function=FunctionDef(name="f", latex=latex, domain_override=domain_override),
        tasks=[
            StudyTaskInput(
                id="rd1",
                label="5",
                target_fn="f",
                type="root_discussion",
                params={"param_name": param_name},
            )
        ],
    )
    resp = run_function_study(req)
    assert resp.status == "solved"
    res = resp.results[0]
    assert res.status == "solved"
    assert res.verified is True
    return res


def test_root_discussion_cubic_extrema():
    # f(x) = x^3 - 3x: local max (-1, 2), local min (1, -2)
    res = _run_root_discussion(r"x^3 - 3x")
    by_count = {c["root_count"]: c for c in res.data["cases"]}
    assert set(by_count.keys()) == {1, 2, 3}
    assert by_count[1]["condition_latex"] == r"k < -2 \text{ ឬ } k > 2"
    assert by_count[2]["condition_latex"] == r"k = -2 \text{ ឬ } k = 2"
    assert by_count[3]["condition_latex"] == r"-2 < k < 2"
    assert "សមីការមានឫសតែមួយ" in by_count[1]["description_km"]
    assert "2" in by_count[2]["description_km"]
    assert "3" in by_count[3]["description_km"]


def test_root_discussion_strictly_monotone_saddle():
    # f(x) = x^3: saddle at x = 0 merges cleanly into all k in R -> 1 root
    res = _run_root_discussion(r"x^3")
    assert len(res.data["cases"]) == 1
    case0 = res.data["cases"][0]
    assert case0["root_count"] == 1
    assert case0["condition_latex"] == r"\forall k \in \mathbb{R}"


def test_root_discussion_rational_va_ha():
    # f(x) = (2x - 1)/(x - 1): VA x = 1, HA y = 2 -> k = 2 (0 roots), k != 2 (1 root)
    res = _run_root_discussion(r"\frac{2x - 1}{x - 1}")
    by_count = {c["root_count"]: c for c in res.data["cases"]}
    assert set(by_count.keys()) == {0, 1}
    assert by_count[0]["condition_latex"] == "k = 2"
    assert by_count[1]["condition_latex"] == r"k \neq 2"


def test_root_discussion_rational_two_extrema_and_va():
    # f(x) = x + 1/x: max (-1, -2), min (1, 2), VA x = 0
    res = _run_root_discussion(r"x + \frac{1}{x}")
    by_count = {c["root_count"]: c for c in res.data["cases"]}
    assert set(by_count.keys()) == {0, 1, 2}
    assert by_count[0]["condition_latex"] == "-2 < k < 2"
    assert by_count[1]["condition_latex"] == r"k = -2 \text{ ឬ } k = 2"
    assert by_count[2]["condition_latex"] == r"k < -2 \text{ ឬ } k > 2"


def test_root_discussion_bacii_ln_over_x_asymptote_crossed():
    # f(x) = ln(x)/x on (0, +oo): HA y = 0 (attained at x = 1), max (e, 1/e)
    res = _run_root_discussion(r"\frac{\ln(x)}{x}")
    by_count = {c["root_count"]: c for c in res.data["cases"]}
    assert set(by_count.keys()) == {0, 1, 2}
    assert by_count[0]["condition_latex"] == r"k > e^{-1}" or by_count[0]["condition_latex"] == r"k > \frac{1}{e}"
    # k <= 0 and k = 1/e both yield 1 root
    assert r"k \le 0" in by_count[1]["condition_latex"]
    assert "0 < k <" in by_count[2]["condition_latex"]


def test_root_discussion_removable_hole():
    # f(x) = (x^2 - 1)/(x - 1): hole at (1, 2) -> k = 2 (0 roots), k != 2 (1 root)
    res = _run_root_discussion(r"\frac{x^2 - 1}{x - 1}")
    by_count = {c["root_count"]: c for c in res.data["cases"]}
    assert set(by_count.keys()) == {0, 1}
    assert by_count[0]["condition_latex"] == "k = 2"
    assert by_count[1]["condition_latex"] == r"k \neq 2"


def test_root_discussion_jump_discontinuity():
    # f(x) = x + |x|/x: jump from -1 to +1 at x = 0 -> -1 <= k <= 1 (0 roots), k < -1 or k > 1 (1 root)
    res = _run_root_discussion(r"x + \frac{|x|}{x}")
    by_count = {c["root_count"]: c for c in res.data["cases"]}
    assert set(by_count.keys()) == {0, 1}
    assert by_count[0]["condition_latex"] == r"-1 \le k \le 1"
    assert by_count[1]["condition_latex"] == r"k < -1 \text{ ឬ } k > 1"


def test_root_discussion_closed_boundary_and_constant():
    # Closed endpoint: f(x) = sqrt(x) on [0, +oo) -> k < 0 (0 roots), k >= 0 (1 root)
    res_sqrt = _run_root_discussion(r"\sqrt{x}")
    by_sqrt = {c["root_count"]: c for c in res_sqrt.data["cases"]}
    assert set(by_sqrt.keys()) == {0, 1}
    assert by_sqrt[0]["condition_latex"] == "k < 0"
    assert by_sqrt[1]["condition_latex"] == r"k \ge 0"

    # Constant function: f(x) = 5 -> k != 5 (0 roots), k = 5 (inf roots)
    res_const = _run_root_discussion("5")
    by_const = {c["root_count"]: c for c in res_const.data["cases"]}
    assert set(by_const.keys()) == {0, "inf"}
    assert by_const[0]["condition_latex"] == r"k \neq 5"
    assert by_const["inf"]["condition_latex"] == "k = 5"


def test_root_discussion_api_custom_param_m():
    res = client.post(
        "/api/function-study",
        json={
            "primary_function": {"name": "f", "latex": r"x^2 - 4x + 3"},
            "tasks": [
                {
                    "id": "rd_m",
                    "label": "4",
                    "target_fn": "f",
                    "type": "root_discussion",
                    "params": {"param_name": "m"},
                }
            ],
        },
    )
    assert res.status_code == 200
    body = res.json()
    task_res = body["results"][0]
    assert task_res["status"] == "solved"
    assert task_res["data"]["param_name"] == "m"
    by_count = {c["root_count"]: c for c in task_res["data"]["cases"]}
    assert by_count[0]["condition_latex"] == "m < -1"
    assert by_count[1]["condition_latex"] == "m = -1"
    assert by_count[2]["condition_latex"] == "m > -1"


# ---------------------------------------------------------------------------
# Phase 2 #2 — BacII Asymptote & Tangent Line Refinements
# ---------------------------------------------------------------------------

def test_bacii_asymptotes_vertical_open_domain_and_limit_steps():
    """f(x) = ln(x)/x has VA x = 0 at open domain boundary (0, +oo) and HA y = 0 at +oo."""
    req = FunctionStudyRequest(
        primary_function=FunctionDef(name="f", latex=r"\frac{\ln(x)}{x}"),
        tasks=[StudyTaskInput(id="a_ln", label="1", target_fn="f", type="asymptotes")],
    )
    resp = run_function_study(req)
    assert resp.status == "solved"
    res = resp.results[0]
    assert res.status == "solved"
    kinds = {a["kind"]: a["latex"] for a in res.data["asymptotes"]}
    assert kinds.get("vertical") == "x = 0"
    assert kinds.get("horizontal") == "y = 0"

    # Explicit BacII limit justification steps in LaTeX, zero raw `\infty` in Khmer prose
    all_latex = " ".join(s.latex for s in res.steps)
    all_text_km = " ".join(s.text_km for s in res.steps)
    assert r"\lim_{x \to 0^+} f(x) = -\infty" in all_latex
    assert r"\lim_{x \to +\infty} f(x) = 0" in all_latex
    assert r"\infty" not in all_text_km

    # Both asymptotes present in plot_data and finite
    plot_kinds = {a.kind for a in resp.plot_data.asymptotes}
    assert "vertical_asymptote" in plot_kinds
    assert "horizontal_asymptote" in plot_kinds
    _assert_plot_json_finite(resp.plot_data.model_dump())


def test_bacii_asymptotes_none_graceful_khmer():
    """Polynomial has no asymptotes -> graceful Khmer message, empty asymptotes list, no crash."""
    req = FunctionStudyRequest(
        primary_function=FunctionDef(name="f", latex=r"x^3 - 3x + 1"),
        tasks=[StudyTaskInput(id="a_poly", label="1", target_fn="f", type="asymptotes")],
    )
    resp = run_function_study(req)
    assert resp.status == "solved"
    res = resp.results[0]
    assert res.status == "solved"
    assert res.data["asymptotes"] == []
    assert res.final_latex == r"\emptyset"
    assert any("គ្មានអាស៊ីមតូត" in s.text_km for s in res.steps)
    assert resp.plot_data.asymptotes == []
    _assert_plot_json_finite(resp.plot_data.model_dump())


def test_bacii_tangent_point_slope_horizontal_and_out_of_domain():
    """Verify point-slope derivation, horizontal tangents at extrema/inflection, and out-of-domain guard."""
    # 1. General point + extremum horizontal tangent on f(x) = x^3 - 3x + 1
    req = FunctionStudyRequest(
        primary_function=FunctionDef(name="f", latex=r"x^3 - 3x + 1"),
        tasks=[
            StudyTaskInput(
                id="t_pt",
                label="2",
                target_fn="f",
                type="tangent_line",
                params={"mode": "at_x", "x0": "2"},
            ),
            StudyTaskInput(
                id="t_ext",
                label="3",
                target_fn="f",
                type="tangent_line",
                params={"mode": "at_x", "x0": "1"},
            ),
        ],
    )
    resp = run_function_study(req)
    assert resp.status == "solved"
    r_pt, r_ext = resp.results
    assert r_pt.status == "solved"
    assert r_pt.data["tangents"][0]["equation_latex"] == "(T): y = 9 x - 15"
    assert r_pt.data["tangents"][0]["is_horizontal"] is False
    pt_latex = " ".join(s.latex for s in r_pt.steps)
    assert "f'(x_0)(x - x_0) + f(x_0)" in pt_latex
    assert r"9\left(x - 2\right) + 3 = 9 x - 15" in pt_latex

    assert r_ext.status == "solved"
    assert r_ext.data["tangents"][0]["equation_latex"] == "(T): y = -1"
    assert r_ext.data["tangents"][0]["is_horizontal"] is True
    assert any("បន្ទាត់ប៉ះដេក" in s.text_km for s in r_ext.steps)

    # Tangency markers recorded on graph
    tan_markers = [m for m in resp.plot_data.markers if m.kind == "tangent_point"]
    assert len(tan_markers) == 2
    assert {(m.x, m.y) for m in tan_markers} == {(2.0, 3.0), (1.0, -1.0)}
    _assert_plot_json_finite(resp.plot_data.model_dump())

    # 2. Horizontal inflection point on f(x) = x^3 + mode="horizontal"
    req_inf = FunctionStudyRequest(
        primary_function=FunctionDef(name="f", latex=r"x^3"),
        tasks=[
            StudyTaskInput(id="ip", label="1", target_fn="f", type="inflection_point"),
            StudyTaskInput(
                id="t_h",
                label="2",
                target_fn="f",
                type="tangent_line",
                params={"mode": "horizontal"},
            ),
        ],
    )
    resp_inf = run_function_study(req_inf)
    assert resp_inf.status == "solved"
    ip_pts = resp_inf.results[0].data["inflection_points"]
    assert len(ip_pts) == 1
    assert ip_pts[0]["has_horizontal_tangent"] is True
    assert ip_pts[0]["tangent_equation_latex"] == "y = 0"
    assert resp_inf.results[1].data["tangents"][0]["equation_latex"] == "(T): y = 0"
    assert resp_inf.results[1].data["tangents"][0]["is_horizontal"] is True

    # 3. Requested tangent point outside domain of f(x) = ln(x) -> clean Khmer message, no crash/NaN
    req_ood = FunctionStudyRequest(
        primary_function=FunctionDef(name="f", latex=r"\ln(x)"),
        tasks=[
            StudyTaskInput(
                id="t_neg",
                label="1",
                target_fn="f",
                type="tangent_line",
                params={"mode": "at_x", "x0": "-1"},
            ),
            StudyTaskInput(
                id="t_zero",
                label="2",
                target_fn="f",
                type="tangent_line",
                params={"mode": "at_x", "x0": "0"},
            ),
        ],
    )
    resp_ood = run_function_study(req_ood)
    for res_ood in resp_ood.results:
        assert res_ood.status == "unsupported"
        assert res_ood.reason_km and "ដែនកំណត់" in res_ood.reason_km
    _assert_plot_json_finite(resp_ood.plot_data.model_dump())




