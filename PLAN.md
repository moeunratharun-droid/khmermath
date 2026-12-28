# KhmerMath — Master Architecture & Curriculum Plan

## 1. Product Vision
**KhmerMath** is a mobile-first math solver web application tailored to the **Cambodian MoEYS curriculum**, inspired by Photomath's direct-entry flow.

- **Direct Entry:** Opens straight to the visual math input box and custom on-screen keyboard—no login screen, no grade selector, and no lesson menus.
- **Strict Separation:** The **Formal Exam Solution** (`ដំណោះស្រាយផ្លូវការ`, always in Khmer exam style) is completely separated from **Step Explanations** (short bilingual "why" notes hidden by default and revealed only when the student taps a step).
- **Never Guess:** Every intermediate step and final answer is independently verified by SymPy before returning. Unverified or unsupported problems cleanly return `status: "unsupported"`.

---

## 2. Tech Stack & Project Structure
- **Frontend (`frontend/`):** Next.js (App Router, TypeScript, Tailwind CSS), `mathlive` (visual math input), `katex` (math rendering), `Noto Sans Khmer` + `Inter`.
- **Backend (`backend/`):** FastAPI, Pydantic, SymPy, `latex2sympy2`, `pytest`.
- **Theme:** Crisp white (`#FFFFFF` / `#F8FAFC`) with royal blue (`#1D4ED8`) accents, borders, and primary actions; mobile-first (`360px–430px`) centered cleanly on desktop.

---

## 3. Backend Extensible Solver Architecture
- `backend/app/core/models.py`: `SolveRequest`, `SolutionStep`, `SolveResponse`.
- `backend/app/core/parser.py`: LaTeX-to-SymPy parsers for each domain.
- `backend/app/core/verifier.py`: Independent SymPy oracle verifying every step and final answer.
- `backend/app/core/router.py`: `MathRouter` auto-detecting domains and dispatching to `BaseSolver` plugins.
- `backend/app/solvers/base.py`: Abstract `BaseSolver` (`can_solve()`, `solve()`).
- `backend/app/templates/khmer_phrases.py`: Isolated Khmer exam phrases and bilingual explanations (`# TODO: Needs MoEYS verification` for unconfirmed terms).

---

## 4. API Contract
- `GET /api/health` → `{"status": "ok", "message": "KhmerMath backend ready"}`
- `POST /api/solve` → accepts `{"latex": "..."}`, returns verified `SolveResponse` (`status: "solved" | "unsupported"`).

---

## 5. Verification & Testing Strategy
- Every solver plugin must ship with comprehensive `pytest` unit tests covering valid cases, edge cases, SymPy oracle tampering checks, and unsupported fallbacks.
- Frontend must pass `eslint` and `tsc --noEmit` with 0 errors and 0 React hydration warnings.

---

## 6. Execution Phases
- **Phase 0 (Done):** Repository scaffold (`frontend/` + `backend/`), CORS, and `/api/health` connectivity check.
- **Phase 1 (Done):** Mobile-first UI (`Header`, `MathInputPad`, `FormalSolution`, `StepPopover`, `FinalAnswerBox`, `UnsupportedCard`) with KaTeX, MathLive, and bilingual `ខ្មែរ | EN` toggle.
- **Phase 2 (Done):** Extensible `BaseSolver` + `MathRouter` + SymPy `verifier.py` + first two Limit solvers (`direct_sub.py`, `poly_factor.py`) + live `/api/solve` integration.
- **Version 1 Focus:** Complete **Limits (លីមីត)** thoroughly before expanding systematically across the rest of the focused MoEYS Grades 7–12 roadmap.
- **UI Polish — Phase 1:**
  - [x] Hide placeholder on focus (global across all 5 tabs)
  - [x] Smart exponent logic for `□²` and `□^□` (global across all 5 tabs)
  - [x] Clean default input values in Vectors & Conics (placeholders instead of hardcoded numbers + empty-submission validation)
  - [x] Fix Conics dropdown heights and mobile spacing (normalized trigger heights, Khmer line-height/padding, bounded scroll menus)
- **UI Polish — Phase 2:**
  - [x] Graph zoom, pan, and smart auto-framing (`FunctionGraph` & `ConicGraphSvg` with desktop wheel/drag, mobile pinch/pan, dynamic ticks, and `+`/`−`/Reset controls)
  - [x] `f(x) = k` root discussion logic
  - [x] `f(x) = k` (3/3) Graph line & intersections
  - [x] BacII asymptote / tangent line changes
  - [x] Function Study "Given" / method tab cleanup
  - [x] OCR scan preview
- **UI Polish — Phase 3:**
  - [x] Standardize `ដោះស្រាយលំហាត់` primary solve button label & styling across all 5 workspaces (plus clean `+ បន្ថែម` Given CTA in Function Study)
  - [x] Standardize flat `UnderlineTabBar` method tabs across all 5 workspaces and multi-method `FormalSolution` views
  - [x] Conflict-free horizontal touch swipe navigation (`swipeNavigation` + `useSwipeTabs`) across all 5 workspaces and method tabs
- **Update 1 — Scan UI Polish, OCR Reliability & History Drawer:**
  - [x] Flat post-scan `OcrScanPreviewCard` with compact `ថតឡើងវិញ` (Retake), `កែប្រែ` (Edit), `លុប` (Delete) actions and optional parsed summary
  - [x] Backend OCR reliability: Khmer numeral/symbol normalization, fraction/bracket/function repairs, BacII sub-part label normalization, and graceful non-JSON fallback (`test_ocr_parser.py`)
  - [x] Persistent localStorage `HistoryDrawer` across all 5 workspaces with grouped tab view, 1-tap full state restore, single delete, and `សម្អាតប្រវត្តិ` inline confirm clear
- **Update 2B — 3D Vectors UI (Frontend):**
  - [x] Flat `2D` / `3D` underline toggle in `VectorWorkspace.tsx`, `VisualMathField` `(x, y, z)` inputs wired to `SmartDockedKeypad`, and automatic `3D` mode switching from `/api/vectors/ocr`
  - [x] Exposed all Update 2A 3D operations (`unit_vector`, `scalar_triple_product`, 3-vector `coplanar`, `parallelepiped_volume`, `plane_relation`, `point_to_line_distance`, `parallel_planes_distance`, `line_plane_intersection`) with conditional secondary inputs and zero-component-safe `cartesian_latex` KaTeX rendering
  - [x] Pure 3D payload/OCR/history helpers (`frontend/src/lib/vector3d.ts`) and unit tests (`frontend/tests/vector3d.test.mjs`)
- **Update 2A — 3D Vectors Engine (Backend):**
  - [x] Dedicated `backend/app/services/vector_3d_service.py` + `mof_vector_engine.py` extensions: unit vector (with zero guard), scalar triple product, 3-vector & 4-point coplanarity, parallelepiped volume, parallel/coincident/perpendicular/intersecting plane relations, safe 3D line Cartesian form for zero direction components, point-to-line distance, parallel planes distance, and line-plane intersection (with parallel/contained guards)
  - [x] Backward-compatible `VectorSolveRequest` (`dimension: "2d" | "3d"`) & 3D OCR normalization (Khmer digits, plane/line equations, safe fallback)
  - [x] BacII Grade 12 3D vector pytest suite (`backend/tests/test_vector_3d.py`)

---

## 7. Roadmap of MoEYS Problem Types (Focused Grades 7–12 Curriculum)

> **Version 1 Execution Rule:** Keep Version 1 execution focused strictly on **Limits (លីមីត)** before starting the remaining modules. Every solver module plugs into `backend/app/solvers/[domain]/` via `BaseSolver` and is independently verified by SymPy.

### 1. Core Symbolic Solvers (18 Topics — SymPy Verified)
Implemented as pluggable `BaseSolver` modules under `backend/app/solvers/`:

#### Grades 7–9
| # | Topic (EN) | Topic (ខ្មែរ) | Status |
|---|---|---|---|
| 1 | Numbers | ចំនួន | Planned |
| 2 | Polynomials | ពហុធា | Planned |
| 3 | Equations | សមីការ | Prototype (`QuadraticDeltaSolver` Δ added) |
| 4 | Inequalities | វិសមីការ | Planned |
| 5 | GCD, LCM & Primes | តួចែក ពហុគុណ ចំនួនបឋម | Planned |

#### Grades 10–12 & BacII
| # | Topic (EN) | Topic (ខ្មែរ) | Status |
|---|---|---|---|
| 6 | Permutations & Combinations | ចម្លាស់-បន្សំ | Planned |
| 7 | Matrices | ម៉ាទ្រីស | Planned |
| 8 | Determinants | ដេទែមីណង់ | Planned |
| 9 | Functions | អនុគមន៍ | Planned |
| 10 | Sequences | ស្វ៊ីត | Planned |
| 11 | Exponentials | អ៊ិចស្ប៉ូណង់ស្យែល | Planned |
| 12 | Logarithms | លោការីត | Planned |
| 13 | Trigonometry | ត្រីកោណមាត្រ | Planned |
| 14 | Complex Numbers | ចំនួនកុំផ្លិច | Planned |
| **15** | **Limits** | **លីមីត** | **Active Version 1 Focus** (All 8 Grade 11–12 & BacII limit types built & verified) |
| 16 | Derivatives | ដេរីវេ | Planned |
| 17 | Integrals | អាំងតេក្រាល | Planned |
| 18 | Differential Equations | សមីការឌីផេរ៉ង់ស្យែល | Planned |

### 2. Structured Template Solvers (5 Topics — Future Phase)
Implemented as structured formula-verified `BaseSolver` modules in future phases:

| # | Topic (EN) | Topic (ខ្មែរ) | Status |
|---|---|---|---|
| 1 | Conic Sections — Parabolas | ប៉ារ៉ាបូល | Planned |
| 2 | Conic Sections — Ellipses | អេលីប | Planned |
| 3 | Conic Sections — Hyperbolas | អ៊ីពែបូល | Planned |
| 4 | Perimeter, Area & Volume | បរិមាត្រ-ផ្ទៃ-មាឌ | Planned |
| 5 | Probability & Statistics | ប្រូបាប និងស្ថិតិ | Planned |

### 3. Compact Formula Reference Drawer (3 Combined Cards)
Fast offline JSON reference cards stored under `frontend/src/data/references/`:

1. **Interactive Unit Circle & Trig/Radian Table** (`រង្វង់ត្រីកោណមាត្រ`)
2. **Math Symbols & Constants** (`និមិត្តសញ្ញា និងតម្លៃថេរ`)
3. **Divisibility Rules** (`លក្ខណៈចែកដាច់`)

### 4. Explicitly Excluded
To keep KhmerMath sharp, fast, and focused on high-value MoEYS exam solving, the following non-solver book filler is **explicitly excluded**:
- Card tricks and mental multiplication novelty tricks
- Math history and recreational math games/puzzles
- English reading guides and computer typing tutorials
- Static paper logarithm/mantissa and powers/roots lookup tables
- University-level linear transformations
- Freeform geometric diagram proofs
