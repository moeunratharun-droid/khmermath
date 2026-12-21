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
    assert resp_int.status == "solved"
    assert resp_int.results[0].data["domain_latex"] == "(-3, 3)"
    assert resp_int.results[0].summary_km == "រកដែនកំណត់នៃអនុគមន៍ g"
