"""
Khmer Phrase & Explanation Templates — KhmerMath

All Khmer exam connectors, formal line prefixes, and bilingual step explanations
are isolated here so MoEYS terminology can be reviewed and updated in one place.

Any unconfirmed official Cambodian MoEYS exam wording is marked with:
    # TODO: Needs MoEYS verification
"""

# ---------------------------------------------------------------------------
# Official MoEYS BacII Connector Dictionary (`អត្រាកំណែ` Standard Connectors)
# ---------------------------------------------------------------------------

# TODO: Needs MoEYS verification (English equivalents are pedagogical translations)
FORMAL_GIVEN = "គេមាន"
FORMAL_WE_HAVE = "យើងមាន"
FORMAL_BY_FORMULA = "តាមរូបមន្ត"
FORMAL_SINCE = "ដោយ"
FORMAL_WE_GET = "គេបាន"
FORMAL_WE_OBTAIN = "យើងបាន"
FORMAL_HOWEVER = "តែ"
FORMAL_AND = "ហើយ"
FORMAL_AND_ALT = "និង"
FORMAL_THEREFORE_STEP = "នោះ"
FORMAL_IMPLIES = "នាំឱ្យ"
FORMAL_BECAUSE = "ព្រោះ"
FORMAL_DOMAIN = "លក្ខខណ្ឌ"
FORMAL_LET = "តាង"
FORMAL_FROM_EQ1 = "តាម (1):"
FORMAL_FROM_EQ2 = "តាម (2):"
FORMAL_THEREFORE = "ដូចនេះ"
FORMAL_THEREFORE_ALT = "ដូច្នេះ"

# Legacy aliases kept 100% backwards-compatible
FORMAL_EQUATION = "គេមាន"
FORMAL_WITH = "ដោយ"
FORMAL_COMPUTE_DELTA = "គេបាន"
FORMAL_CHANGE_VAR = "តាង"

MOEYS_CONNECTORS: dict[str, str] = {
    "គេមាន": "Given",
    "យើងមាន": "We have",
    "តាមរូបមន្ត": "By formula",
    "ដោយ": "Since",
    "គេបាន": "We get",
    "យើងបាន": "We get",
    "តែ": "Where",
    "ហើយ": "And",
    "និង": "And",
    "នោះ": "Therefore",
    "នាំឱ្យ": "Implies",
    "ព្រោះ": "Because",
    "លក្ខខណ្ឌ": "Domain",
    "តាង": "Let",
    "តាម (1):": "From (1):",
    "តាម (2):": "From (2):",
    "ដូចនេះ": "Therefore",
    "ដូច្នេះ": "Therefore",
    "ករណី": "Case",
    "ករណីទី ១": "Case 1",
    "ករណីទី ២": "Case 2",
    "សមីការសម្គាល់": "Characteristic eq.",
}


def resolve_moeys_connector_en(connector_km: str | None) -> str | None:
    """Map an official Khmer MoEYS exam connector to its concise English label."""
    if not connector_km:
        return None
    key = connector_km.strip()
    if not key:
        return None
    if key in MOEYS_CONNECTORS:
        return MOEYS_CONNECTORS[key]
    cleaned = key.rstrip(":").strip()
    if cleaned in MOEYS_CONNECTORS:
        return MOEYS_CONNECTORS[cleaned]
    for km_prefix, en_label in MOEYS_CONNECTORS.items():
        if key.startswith(km_prefix):
            return en_label
    return None


# TODO: Needs MoEYS verification
FORMAL_NO_REAL_ROOTS_LATEX = r"\text{ (សមីការគ្មានឫសពិត)}"

# TODO: Needs MoEYS verification
FORMAL_INDETERMINATE_0_0_LATEX = r"\text{ (មានរាងមិនកំណត់ } \frac{0}{0}\text{)}"

# TODO: Needs MoEYS verification
FORMAL_INDETERMINATE_INF_INF_LATEX = r"\text{ (មានរាងមិនកំណត់ } \frac{\infty}{\infty}\text{)}"

# TODO: Needs MoEYS verification
FORMAL_INDETERMINATE_INF_MINUS_INF_LATEX = r"\text{ (មានរាងមិនកំណត់ } \infty - \infty\text{)}"

# TODO: Needs MoEYS verification
FORMAL_INDETERMINATE_ZERO_INF_LATEX = r"\text{ (មានរាងមិនកំណត់ } 0 \cdot \infty\text{)}"

# TODO: Needs MoEYS verification
FORMAL_INDETERMINATE_ONE_INF_LATEX = r"\text{ (មានរាងមិនកំណត់ } 1^{\infty}\text{)}"

# TODO: Needs MoEYS verification
FORMAL_DNE_LATEX = r"\text{គ្មានលីមីត}"


# ---------------------------------------------------------------------------
# Direct Substitution Limit Explanations
# ---------------------------------------------------------------------------

def direct_sub_step1_explanation(var_name: str, point_str: str) -> tuple[str, str]:
    """Step 1: State the limit and note direct substitution applies."""
    # TODO: Needs MoEYS verification
    km = (
        f"កន្សោមនេះកំណត់ និងជាប់ត្រង់ {var_name} = {point_str} "
        f"ដូច្នេះយើងអាចគណនាលីមីតដោយជំនួស {var_name} = {point_str} ផ្ទាល់បាន។"
    )
    en = (
        f"This expression is defined and continuous at {var_name} = {point_str}, "
        f"so we can evaluate the limit by direct substitution."
    )
    return km, en


def direct_sub_step2_explanation(var_name: str, point_str: str) -> tuple[str, str]:
    """Step 2: Substitute the approach value into the expression."""
    # TODO: Needs MoEYS verification
    km = (
        f"ជំនួសរាល់អថេរ {var_name} ដោយ {point_str} នៅក្នុងកន្សោម "
        f"ដោយរក្សាវង់ក្រចកដើម្បីជៀសវាងកំហុសសញ្ញា។"
    )
    en = (
        f"Replace every {var_name} with {point_str}, keeping parentheses to avoid "
        f"sign or exponent mistakes."
    )
    return km, en


def direct_sub_step3_explanation(answer_str: str) -> tuple[str, str]:
    """Step 3: Simplify arithmetic to get the final limit value."""
    # TODO: Needs MoEYS verification
    km = f"គណនាប្រមាណវិធីតាមលំដាប់ ដើម្បីទទួលបានតម្លៃលីមីតស្មើ {answer_str}។"
    en = f"Evaluate the arithmetic to obtain the final limit value of {answer_str}."
    return km, en


# ---------------------------------------------------------------------------
# 0/0 Polynomial Factoring Limit Explanations
# ---------------------------------------------------------------------------

def poly_factor_step1_explanation(var_name: str, point_str: str) -> tuple[str, str]:
    """Step 1: Identify 0/0 indeterminate form."""
    # TODO: Needs MoEYS verification
    km = (
        f"ពេលជំនួស {var_name} = {point_str} ចូល ទាំងភាគយក និងភាគបែងស្មើ 0 "
        f"(រាងមិនកំណត់ 0/0) ដូច្នេះត្រូវដាក់ជាផលគុណកត្តាដើម្បីបំបាត់រាងមិនកំណត់។"
    )
    en = (
        f"Substituting {var_name} = {point_str} makes both numerator and denominator 0 "
        f"(0/0 indeterminate form), so we factor to remove the common factor."
    )
    return km, en


def poly_factor_step2_explanation() -> tuple[str, str]:
    """Step 2: Factor numerator and denominator."""
    # TODO: Needs MoEYS verification
    km = "ដាក់ភាគយក និងភាគបែងជាផលគុណកត្តា ដើម្បីបង្ហាញកត្តារួមដែលធ្វើឱ្យស្មើ 0។"
    en = "Factor the numerator and denominator to reveal the common factor causing 0/0."
    return km, en


def poly_factor_step3_explanation(var_name: str, point_str: str) -> tuple[str, str]:
    """Step 3: Cancel common factor."""
    # TODO: Needs MoEYS verification
    km = (
        f"ដោយសារ {var_name} → {point_str} មានន័យថា {var_name} ≠ {point_str} "
        f"ដូច្នេះយើងអាចសម្រួលកត្តារួមនៅភាគយក និងភាគបែងបាន។"
    )
    en = (
        f"Because {var_name} approaches {point_str} ({var_name} ≠ {point_str}), "
        f"the common factor is non-zero and can be canceled safely."
    )
    return km, en


def poly_factor_step4_explanation(
    var_name: str, point_str: str, answer_str: str
) -> tuple[str, str]:
    """Step 4: Direct substitution after cancellation."""
    # TODO: Needs MoEYS verification
    km = (
        f"បន្ទាប់ពីបំបាត់រាងមិនកំណត់រួច ជំនួស {var_name} = {point_str} "
        f"ចូលក្នុងកន្សោមដែលសម្រួលរួច ដើម្បីទទួលបានចម្លើយ {answer_str}។"
    )
    en = (
        f"Now that the 0/0 discontinuity is removed, substitute {var_name} = {point_str} "
        f"into the simplified expression to get {answer_str}."
    )
    return km, en


# ---------------------------------------------------------------------------
# 0/0 Square Root Conjugate Limit Explanations
# ---------------------------------------------------------------------------

def radical_conj_step1_explanation(var_name: str, point_str: str) -> tuple[str, str]:
    """Step 1: Identify 0/0 indeterminate form with square root."""
    # TODO: Needs MoEYS verification
    km = (
        f"ពេលជំនួស {var_name} = {point_str} ចូល កន្សោមមានរាងមិនកំណត់ 0/0 និងមានឫសការ៉េ "
        f"ដូច្នេះត្រូវគុណភាគយក និងភាគបែងនឹងកន្សោមឆ្លាស់។"
    )
    en = (
        f"Substituting {var_name} = {point_str} produces the 0/0 indeterminate form with a square root, "
        f"so we multiply numerator and denominator by the conjugate."
    )
    return km, en


def radical_conj_step2_explanation() -> tuple[str, str]:
    """Step 2: Multiply numerator and denominator by the conjugate."""
    # TODO: Needs MoEYS verification
    km = "គុណទាំងភាគយក និងភាគបែងនឹងកន្សោមឆ្លាស់ ដើម្បីបំបាត់ឫសការ៉េដោយមិនប្ដូរតម្លៃប្រភាគ។"
    en = "Multiply both numerator and denominator by the conjugate so we can clear the square root without changing the value."
    return km, en


def radical_conj_step3_explanation() -> tuple[str, str]:
    """Step 3: Apply (a - b)(a + b) = a² - b²."""
    # TODO: Needs MoEYS verification
    km = "ប្រើរូបមន្ត (a - b)(a + b) = a² - b² ដើម្បីបំបាត់ឫសការ៉េ និងបង្ហាញកត្តារួម។"
    en = "Apply the difference-of-squares identity (a − b)(a + b) = a² − b² to clear the radical and expose the common factor."
    return km, en


def radical_conj_step4_explanation(var_name: str, point_str: str) -> tuple[str, str]:
    """Step 4: Cancel common factor after rationalization."""
    # TODO: Needs MoEYS verification
    km = (
        f"សម្រួលកត្តារួមនៅភាគយក និងភាគបែង (ដោយសារ {var_name} → {point_str} នាំឱ្យ {var_name} ≠ {point_str})។"
    )
    en = (
        f"Cancel the common factor from numerator and denominator (valid since {var_name} → {point_str} means {var_name} ≠ {point_str})."
    )
    return km, en


def radical_conj_step5_explanation(
    var_name: str, point_str: str, answer_str: str
) -> tuple[str, str]:
    """Step 5: Substitute to obtain final limit value."""
    # TODO: Needs MoEYS verification
    km = (
        f"ជំនួស {var_name} = {point_str} ចូលក្នុងកន្សោមដែលសម្រួលរួច ដើម្បីទទួលបានតម្លៃលីមីត {answer_str}។"
    )
    en = (
        f"Substitute {var_name} = {point_str} into the simplified expression to obtain {answer_str}."
    )
    return km, en


def radical_conj_cube_step3_explanation() -> tuple[str, str]:
    """Step 3 (cube root): Apply (a - b)(a² + ab + b²) = a³ - b³."""
    # TODO: Needs MoEYS verification
    km = "ប្រើរូបមន្ត (a - b)(a² + ab + b²) = a³ - b³ ដើម្បីបំបាត់ឫសគីប និងបង្ហាញកត្តារួម។"
    en = "Apply (a − b)(a² + ab + b²) = a³ − b³ (or sum of cubes) to clear the cube root and expose the common factor."
    return km, en


# ---------------------------------------------------------------------------
# Infinity Radical Limits (∞ - ∞ and ∞/∞ with Radicals — BacII Classic)
# ---------------------------------------------------------------------------

def infinity_rad_conj_step1_explanation(var_name: str, inf_str: str) -> tuple[str, str]:
    """Step 1: Identify ∞ - ∞ indeterminate form."""
    # TODO: Needs MoEYS verification
    km = (
        f"ពេល {var_name} → {inf_str} កន្សោមមានរាងមិនកំណត់ ∞ - ∞ "
        f"ដូច្នេះត្រូវគុណ និងចែកនឹងកន្សោមឆ្លាស់ដើម្បីបំបាត់រាងមិនកំណត់។"
    )
    en = (
        f"As {var_name} → {inf_str}, the expression has the ∞ − ∞ indeterminate form, "
        f"so we multiply and divide by its conjugate."
    )
    return km, en


def infinity_rad_conj_step2_explanation() -> tuple[str, str]:
    """Step 2: Multiply and divide by conjugate."""
    # TODO: Needs MoEYS verification
    km = "គុណ និងចែកនឹងកន្សោមឆ្លាស់ ដើម្បីប្រើរូបមន្ត (a - b)(a + b) = a² - b²។"
    en = "Multiply and divide by the conjugate so we can apply (a − b)(a + b) = a² − b²."
    return km, en


def infinity_rad_abs_step_explanation(var_name: str, is_pos_inf: bool) -> tuple[str, str]:
    """Explain √(x²) = |x| -> x (for +∞) or -x (for -∞)."""
    # TODO: Needs MoEYS verification
    if is_pos_inf:
        km = f"ទាញ {var_name}² ចេញពីក្នុងឫសការ៉េ ដោយប្រើ √({var_name}²) = |{var_name}| = {var_name} (ព្រោះ {var_name} → +∞ នាំឱ្យ {var_name} > 0)។"
        en = f"Factor {var_name}² out of the square root using √({var_name}²) = |{var_name}| = {var_name} (since {var_name} → +∞ means {var_name} > 0)."
    else:
        km = f"ទាញ {var_name}² ចេញពីក្នុងឫសការ៉េ ដោយប្រើ √({var_name}²) = |{var_name}| = -{var_name} (ព្រោះ {var_name} → -∞ នាំឱ្យ {var_name} < 0)។"
        en = f"Factor {var_name}² out of the square root using √({var_name}²) = |{var_name}| = −{var_name} (since {var_name} → −∞ means {var_name} < 0)."
    return km, en


def infinity_rad_eval_explanation(var_name: str, inf_str: str, answer_str: str) -> tuple[str, str]:
    """Evaluate after canceling x using lim c/x^n = 0."""
    # TODO: Needs MoEYS verification
    km = (
        f"សម្រួល {var_name} ហើយប្រើលក្ខណៈ lim ({var_name} → {inf_str}) នៃ c/{var_name}ⁿ = 0 "
        f"ដើម្បីទទួលបានចម្លើយ {answer_str}។"
    )
    en = (
        f"Cancel {var_name} and apply lim ({var_name} → {inf_str}) c/{var_name}ⁿ = 0 "
        f"to obtain {answer_str}."
    )
    return km, en


# ---------------------------------------------------------------------------
# Trigonometric Limits Explanations
# ---------------------------------------------------------------------------

def trig_limit_step1_explanation(var_name: str, point_str: str) -> tuple[str, str]:
    """Step 1: Identify 0/0 trigonometric limit."""
    # TODO: Needs MoEYS verification
    km = (
        f"ពេលជំនួស {var_name} = {point_str} ចូល កន្សោមមានរាងមិនកំណត់ 0/0 "
        f"ដូច្នេះត្រូវបម្លែងទៅជារូបមន្តលីមីតត្រីកោណមាត្រគោល។"
    )
    en = (
        f"Substituting {var_name} = {point_str} yields the 0/0 indeterminate form, "
        f"so we rewrite using standard trigonometric limit identities."
    )
    return km, en


def trig_limit_change_var_explanation(var_name: str, point_str: str) -> tuple[str, str]:
    """Change of variable t = x - a -> t -> 0."""
    # TODO: Needs MoEYS verification
    km = (
        f"តាង t = {var_name} - {point_str} ⇒ {var_name} = {point_str} + t។ "
        f"ពេល {var_name} → {point_str} នោះ t → 0 ដើម្បីងាយប្រើរូបមន្តលីមីតត្រង់ 0។"
    )
    en = (
        f"Substitute t = {var_name} − {point_str} (so {var_name} = {point_str} + t). "
        f"As {var_name} → {point_str}, t → 0, allowing us to apply standard limits at 0."
    )
    return km, en


def trig_limit_identity_explanation(rule_en: str, rule_km: str) -> tuple[str, str]:
    """Rewrite expression to isolate standard trig limit identity."""
    # TODO: Needs MoEYS verification
    return rule_km, rule_en


def trig_limit_eval_explanation(answer_str: str) -> tuple[str, str]:
    """Evaluate final trig limit value."""
    # TODO: Needs MoEYS verification
    km = f"ជំនួសតម្លៃលីមីតត្រីកោណមាត្រគោល ដើម្បីទទួលបានចម្លើយ {answer_str}។"
    en = f"Substitute the standard trigonometric limit value(s) to get {answer_str}."
    return km, en


# ---------------------------------------------------------------------------
# Grade 12 Exponential & Logarithmic Limits Explanations
# ---------------------------------------------------------------------------

def exp_log_step1_explanation(form_label: str) -> tuple[str, str]:
    """Step 1: State indeterminate form for exp/log limit."""
    # TODO: Needs MoEYS verification
    km = f"កន្សោមមានរាងមិនកំណត់ {form_label} ដូច្នេះត្រូវប្រើរូបមន្តលីមីតអ៊ិចស្ប៉ូណង់ស្យែល និងលោការីតគោល (ថ្នាក់ទី ១២)។"
    en = f"This limit has the {form_label} indeterminate form, so we apply Grade 12 exponential/logarithmic limit identities."
    return km, en


def exp_log_rewrite_explanation(rule_km: str, rule_en: str) -> tuple[str, str]:
    """Step 2: Rewrite expression to match standard exp/log identity."""
    # TODO: Needs MoEYS verification
    return rule_km, rule_en


def exp_log_eval_explanation(answer_str: str) -> tuple[str, str]:
    """Step 3: Apply standard exp/log limit result."""
    # TODO: Needs MoEYS verification
    km = f"អនុវត្តរូបមន្តលីមីតគោល ដើម្បីទទួលបានចម្លើយ {answer_str}។"
    en = f"Apply the standard exponential/logarithmic limit to obtain {answer_str}."
    return km, en


# ---------------------------------------------------------------------------
# Rational Limits at Infinity (∞/∞) Explanations
# ---------------------------------------------------------------------------

def infinity_rat_step1_explanation(var_name: str, inf_str: str) -> tuple[str, str]:
    """Step 1: Identify ∞/∞ indeterminate form."""
    # TODO: Needs MoEYS verification
    km = (
        f"ពេល {var_name} → {inf_str} ទាំងភាគយក និងភាគបែងខិតទៅរក ∞ (រាងមិនកំណត់ ∞/∞) "
        f"ដូច្នេះត្រូវទាញតួដែលមានដឺក្រេខ្ពស់ជាងគេជាកត្តារួម។"
    )
    en = (
        f"As {var_name} → {inf_str}, both numerator and denominator grow without bound (∞/∞ form), "
        f"so we factor out the highest power of {var_name}."
    )
    return km, en


def infinity_rat_step2_explanation(var_name: str) -> tuple[str, str]:
    """Step 2: Factor out highest power of x from numerator and denominator."""
    # TODO: Needs MoEYS verification
    km = f"ទាញដឺក្រេខ្ពស់បំផុតនៃ {var_name} នៅភាគយក និងភាគបែងដាក់ជាកត្តារួម។"
    en = f"Factor the highest power of {var_name} out of both the numerator and the denominator."
    return km, en


def infinity_rat_step3_explanation(var_name: str) -> tuple[str, str]:
    """Step 3: Simplify powers of x."""
    # TODO: Needs MoEYS verification
    km = f"សម្រួលស្វ័យគុណនៃ {var_name} នៅភាគយក និងភាគបែង។"
    en = f"Simplify the factored powers of {var_name} in the numerator and denominator."
    return km, en


def infinity_rat_step4_explanation(
    var_name: str, inf_str: str, answer_str: str
) -> tuple[str, str]:
    """Step 4: Evaluate using lim c/x^n = 0."""
    # TODO: Needs MoEYS verification
    km = (
        f"ប្រើលក្ខណៈ lim ({var_name} → {inf_str}) នៃ c/{var_name}ⁿ = 0 "
        f"ដើម្បីទទួលបានតម្លៃលីមីត {answer_str}។"
    )
    en = (
        f"Apply lim ({var_name} → {inf_str}) c/{var_name}ⁿ = 0 for every remaining fraction "
        f"to evaluate the limit as {answer_str}."
    )
    return km, en


# ---------------------------------------------------------------------------
# One-Sided Limits (c / 0± -> ±∞) Explanations
# ---------------------------------------------------------------------------

def one_sided_step1_explanation(var_name: str, side_str: str) -> tuple[str, str]:
    """Step 1: State the one-sided limit."""
    # TODO: Needs MoEYS verification
    km = (
        f"ពិនិត្យលីមីតម្ខាងពេល {var_name} → {side_str} ដោយគណនាលីមីតភាគយក និងសញ្ញានៃភាគបែង។"
    )
    en = (
        f"Analyze the one-sided limit as {var_name} → {side_str} by checking the numerator limit "
        f"and the sign of the denominator as it approaches 0."
    )
    return km, en


def one_sided_step2_explanation(
    num_val_str: str, zero_sign_str: str
) -> tuple[str, str]:
    """Step 2: Justify c / 0+ or c / 0-."""
    # TODO: Needs MoEYS verification
    km = (
        f"ភាគយកខិតទៅរក {num_val_str} (ខុសពី 0) ខណៈភាគបែងខិតទៅរក {zero_sign_str} "
        f"ដូច្នេះប្រភាគមានរាង c/0 ដែលនាំឱ្យលីមីតស្មើអនន្ត (±∞)។"
    )
    en = (
        f"The numerator approaches {num_val_str} (non-zero) while the denominator approaches {zero_sign_str}, "
        f"producing a c/0 form whose limit is ±∞."
    )
    return km, en


def one_sided_step3_explanation(answer_str: str) -> tuple[str, str]:
    """Step 3: Apply sign rule to conclude +∞ or -∞."""
    # TODO: Needs MoEYS verification
    km = f"តាមក្បួនសញ្ញានៃផលចែកភាគយក និងភាគបែង យើងទទួលបានលីមីតស្មើ {answer_str}។"
    en = f"Combining the signs of the numerator and denominator yields {answer_str}."
    return km, en


# ---------------------------------------------------------------------------
# Integrals (អាំងតេក្រាល — Topic #19, MoEYS Grade 12)
# ---------------------------------------------------------------------------

def integral_state_explanation(is_definite: bool) -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    if is_definite:
        return (
            "សរសេរអាំងតេក្រាលកំណត់ដែលត្រូវគណនា ដើម្បីរកព្រីមីទីវ F(x) រួចអនុវត្តរូបមន្ត Newton-Leibniz។",
            "Write the definite integral to find its antiderivative F(x) and apply Newton-Leibniz.",
        )
    return (
        "សរសេរអាំងតេក្រាលមិនកំណត់ដែលត្រូវគណនា ដោយប្រើរូបមន្តព្រីមីទីវគោល។",
        "Write the indefinite integral to evaluate using standard antiderivative formulas.",
    )


def integral_basic_rule_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "អនុវត្តលក្ខណៈលីនេអ៊ែរ និងរូបមន្តព្រីមីទីវគោល (ស្វ័យគុណ, 1/x → ln|x|, ត្រីកោណមាត្រ, eˣ, aˣ) រួចបូកថេរ C។",
        "Apply linearity and standard antiderivative rules (power, 1/x → ln|x|, trig, eˣ, aˣ) and add + C.",
    )


def integral_substitution_setup_explanation(u_str: str) -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        f"ប្រើវិធីប្ដូរអថេរ៖ តាង u = {u_str} រួចគណនាឌីផេរ៉ង់ស្យែល du = u' dx ដើម្បីបម្លែងទៅជាអាំងតេក្រាលគោល។",
        f"Use u-substitution: let u = {u_str} and compute du = u' dx to reduce to a basic integral.",
    )


def integral_substitution_back_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "គណនាអាំងតេក្រាលតាមអថេរ u រួចជំនួស u ត្រឡប់ទៅអថេរដើមវិញ និងបូកថេរ C។",
        "Integrate with respect to u, substitute back in terms of the original variable, and add + C.",
    )


def integral_by_parts_setup_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "ប្រើវិធីអាំងតេក្រាលដោយផ្នែក (∫u dv = uv - ∫v du)៖ ជ្រើសរើស u និង dv រួចគណនា du និង v។",
        "Apply integration by parts (∫u dv = uv − ∫v du): choose u and dv, then compute du and v.",
    )


def integral_by_parts_apply_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "ជំនួស u, v, du ចូលរូបមន្ត uv - ∫v du ហើយគណនាអាំងតេក្រាលដែលនៅសល់។",
        "Substitute u, v, and du into uv − ∫v du and evaluate the remaining integral.",
    )


def integral_definite_eval_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "អនុវត្តរូបមន្ត Newton-Leibniz៖ [F(x)]ₐᵇ = F(b) - F(a) ដើម្បីគណនាតម្លៃអាំងតេក្រាលកំណត់។",
        "Apply the Newton-Leibniz formula [F(x)]ₐᵇ = F(b) − F(a) to evaluate the definite integral.",
    )


# TODO: Needs MoEYS verification
UNSUPPORTED_INTEGRAL_FORM_KM = (
    "អាំងតេក្រាលនេះមិនទាន់គាំទ្រ ឬមិនកំណត់ (ដាច់) លើចន្លោះកំណត់នេះទេ។"
)
UNSUPPORTED_INTEGRAL_FORM_EN = (
    "This integral is not supported yet, or is improper/discontinuous on the integration interval."
)


# ---------------------------------------------------------------------------
# Differential Equations (សមីការឌីផេរ៉ង់ស្យែល — Topic #20, MoEYS Grade 12)
# ---------------------------------------------------------------------------

# TODO: Needs MoEYS verification
FORMAL_CHAR_EQ = "សមីការសម្គាល់"

# TODO: Needs MoEYS verification
FORMAL_GENERAL_SOL = "ដូចនេះ"


def ode_rearrange_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "ប្ដូរអង្គទាំងអស់ទៅទម្រង់ស្ដង់ដារនៃសមីការឌីផេរ៉ង់ស្យែលលីនេអ៊ែរមេគុណថេរ។",
        "Rearrange all terms into standard constant-coefficient linear ODE form.",
    )


def ode_first_order_hom_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "សមីការឌីផេរ៉ង់ស្យែលលំដាប់ទី ១ អូម៉ូសែន ay' + by = 0 មានចម្លើយទូទៅ y = C·e^(-(b/a)x)។",
        "First-order homogeneous linear ODE ay' + by = 0 has general solution y = C·e^(−(b/a)x).",
    )


def ode_first_order_const_rhs_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "រកចម្លើយពិសេសថេរ yₚ = b/a រួចបូកជាមួយចម្លើយអូម៉ូសែន ដើម្បីបានចម្លើយទូទៅ y = C·e^(-ax) + b/a។",
        "Find the constant particular solution yₚ = b/a and add the homogeneous solution: y = C·e^(−ax) + b/a.",
    )


def ode_char_equation_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "សរសេរសមីការសម្គាល់ ar² + br + c = 0 ដោយជំនួស y'' → r², y' → r, y → 1។",
        "Form the characteristic equation ar² + br + c = 0 by replacing y'' → r², y' → r, y → 1.",
    )


def ode_second_order_sol_explanation(case_desc_km: str, case_desc_en: str) -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return case_desc_km, case_desc_en


# TODO: Needs MoEYS verification
UNSUPPORTED_ODE_FORM_KM = (
    "បច្ចុប្បន្នគាំទ្រសមីការឌីផេរ៉ង់ស្យែលលំដាប់ទី ១ (y' + ay = 0, y' + ay = b) "
    "និងលំដាប់ទី ២ អូម៉ូសែនមេគុណថេរ (ay'' + by' + cy = 0) ប៉ុណ្ណោះ។"
)
UNSUPPORTED_ODE_FORM_EN = (
    "Currently supported ODEs: 1st-order linear (y' + ay = 0, y' + ay = b) "
    "and 2nd-order homogeneous constant-coefficient (ay'' + by' + cy = 0)."
)


# ---------------------------------------------------------------------------
# Inequalities (វិសមីការ — Topic #6, MoEYS Grades 8–12)
# ---------------------------------------------------------------------------

# TODO: Needs MoEYS verification
FORMAL_CONDITION = "លក្ខខណ្ឌ"


def ineq_linear_isolate_explanation(flipped: bool) -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    if flipped:
        return (
            "ប្ដូរអង្គ ហើយចែកអង្គទាំងពីរនឹងចំនួនអវិជ្ជមាន ដូច្នេះត្រូវប្ដូរទិសសញ្ញាវិសមីការ!",
            "Isolate x and divide both sides by a negative number, which flips the inequality sign!",
        )
    return (
        "ប្ដូរអង្គ ហើយចែកអង្គទាំងពីរនឹងចំនួនវិជ្ជមាន ដោយរក្សាទិសសញ្ញាវិសមីការដដែល។",
        "Isolate x and divide both sides by a positive number, keeping the inequality direction unchanged.",
    )


def ineq_quadratic_sign_rule_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "ប្រើក្បួនសញ្ញាត្រីធាដឺក្រេទី ២ (ក្រៅឫសសញ្ញាដូច a, ក្នុងឫសសញ្ញាផ្ទុយ a) ដើម្បីកំណត់ចន្លោះចម្លើយ។",
        "Apply the quadratic sign rule (same sign as a outside the roots, opposite sign as a between the roots).",
    )


def ineq_rational_condition_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "កំណត់លក្ខខណ្ឌភាគបែង Q(x) ≠ 0 រួចរកឫសភាគយក និងភាគបែង ដើម្បីសិក្សាសញ្ញាតាមចន្លោះ (មិនរាប់បញ្ចូលឫសភាគបែងឡើយ)។",
        "State denominator condition Q(x) ≠ 0, find zeros of numerator and denominator, and test sign intervals (always excluding poles).",
    )


def ineq_interval_answer_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "សរសេរសំណុំចម្លើយជាទម្រង់ចន្លោះស្ដង់ដារ។",
        "Write the final solution set in standard interval notation.",
    )


# TODO: Needs MoEYS verification
UNSUPPORTED_INEQUALITY_FORM_KM = (
    "ទម្រង់វិសមីការនេះមិនទាន់គាំទ្រទេ។ បច្ចុប្បន្នគាំទ្រវិសមីការដឺក្រេទី ១, ដឺក្រេទី ២, និងវិសមីការប្រភាគពហុធា។"
)
UNSUPPORTED_INEQUALITY_FORM_EN = (
    "This inequality form is not supported yet. Currently supported: linear, quadratic, and rational polynomial inequalities."
)


# ---------------------------------------------------------------------------
# Arithmetic & Numeric Expressions (ប្រមាណវិធីគណិតវិទ្យាមូលដ្ឋាន)
# ---------------------------------------------------------------------------

# TODO: Needs MoEYS verification
ARITHMETIC_DIV_BY_ZERO_KM = "មិនកំណត់ — មិនអាចចែកនឹង 0 បានទេ"
ARITHMETIC_DIV_BY_ZERO_EN = "Undefined — cannot divide by 0"


def arithmetic_state_expr_explanation() -> tuple[str, str]:
    """Step 1: Write the given numeric expression."""
    # TODO: Needs MoEYS verification
    km = "សរសេរកន្សោមលេខដែលត្រូវគណនា ដោយអនុវត្តតាមលំដាប់ប្រមាណវិធី (វង់ក្រចក → ស្វ័យគុណ/ឫស → គុណ/ចែក → បូក/ដក)។"
    en = "Write the numeric expression and follow standard order of operations (Parentheses → Powers/Roots → Multiply/Divide → Add/Subtract)."
    return km, en


def arithmetic_parentheses_explanation() -> tuple[str, str]:
    """PEMDAS Step: Evaluate expressions inside parentheses first."""
    # TODO: Needs MoEYS verification
    km = "គណនាប្រមាណវិធីនៅក្នុងវង់ក្រចកជាមុនសិន។"
    en = "Evaluate the expression inside the parentheses first."
    return km, en


def arithmetic_powers_roots_explanation() -> tuple[str, str]:
    """PEMDAS Step: Evaluate powers and square roots."""
    # TODO: Needs MoEYS verification
    km = "គណនាស្វ័យគុណ និងសម្រួលឫសការ៉េជាមុនសិន។"
    en = "Evaluate exponents and simplify square roots next."
    return km, en


def arithmetic_mul_div_explanation() -> tuple[str, str]:
    """PEMDAS Step: Evaluate multiplication and division before addition/subtraction."""
    # TODO: Needs MoEYS verification
    km = "គណនាប្រមាណវិធីគុណ និងចែកពីឆ្វេងទៅស្ដាំ មុននឹងបូក ឬដក។"
    en = "Perform multiplication and division from left to right before addition and subtraction."
    return km, en


def arithmetic_add_sub_explanation() -> tuple[str, str]:
    """PEMDAS Step: Combine remaining additions and subtractions."""
    # TODO: Needs MoEYS verification
    km = "គណនាប្រមាណវិធីបូក និងដក ដើម្បីទទួលបានលទ្ធផលចុងក្រោយ។"
    en = "Perform the remaining addition and subtraction to get the final result."
    return km, en


def arithmetic_fraction_common_den_explanation() -> tuple[str, str]:
    """Fraction addition/subtraction via common denominator."""
    # TODO: Needs MoEYS verification
    km = "តម្រូវភាគបែងរួមនៃប្រភាគ រួចបូក ឬដកភាគយក និងសម្រួលលទ្ធផល។"
    en = "Find a common denominator, combine the numerators, and simplify the fraction."
    return km, en


def arithmetic_direct_eval_explanation() -> tuple[str, str]:
    """Direct evaluation for a single arithmetic operation."""
    # TODO: Needs MoEYS verification
    km = "គណនាប្រមាណវិធីដោយផ្ទាល់ ដើម្បីទទួលបានចម្លើយចុងក្រោយ។"
    en = "Evaluate the operation directly to obtain the final answer."
    return km, en


# ---------------------------------------------------------------------------
# Derivatives (ដេរីវេ — MoEYS Grade 11–12) Explanations
# ---------------------------------------------------------------------------

def derivative_state_func_explanation(var_name: str) -> tuple[str, str]:
    """Step 1: State the function f(x) to differentiate."""
    # TODO: Needs MoEYS verification
    km = f"តាងអនុគមន៍ f({var_name}) ដើម្បីគណនាដេរីវេធៀបនឹងអថេរ {var_name}។"
    en = f"Let f({var_name}) be the given function to differentiate with respect to {var_name}."
    return km, en


def derivative_constant_explanation() -> tuple[str, str]:
    """Constant rule: (c)' = 0."""
    # TODO: Needs MoEYS verification
    km = "ដេរីវេនៃចំនួនថេរស្មើសូន្យ៖ (c)' = 0។"
    en = "The derivative of a constant is zero: (c)' = 0."
    return km, en


def derivative_power_sum_explanation() -> tuple[str, str]:
    """Sum/difference & power rules: (u ± v)' = u' ± v', (x^n)' = n·x^(n-1)."""
    # TODO: Needs MoEYS verification
    km = "អនុវត្តរូបមន្តផលបូក-ផលដក (u ± v)' = u' ± v' និងរូបមន្តស្វ័យគុណ (xⁿ)' = n·xⁿ⁻¹។"
    en = "Apply the sum/difference rule (u ± v)' = u' ± v' and power rule (xⁿ)' = n·xⁿ⁻¹ term by term."
    return km, en


def derivative_uv_setup_explanation(rule_name_km: str, rule_name_en: str) -> tuple[str, str]:
    """Identify u, v, u', v' before substituting into product/quotient rule."""
    # TODO: Needs MoEYS verification
    km = f"កំណត់ u, v និងគណនាដេរីវេ u', v' ជាមុនសិន ដើម្បីជំនួសចូលរូបមន្ត{rule_name_km}។"
    en = f"Identify u, v and compute u', v' first before substituting into the {rule_name_en}."
    return km, en


def derivative_product_rule_explanation() -> tuple[str, str]:
    """Product rule: (u·v)' = u'v + uv'."""
    # TODO: Needs MoEYS verification
    km = "អនុវត្តរូបមន្តដេរីវេនៃផលគុណ (u·v)' = u'v + uv'។"
    en = "Apply the product rule (u·v)' = u'v + uv'."
    return km, en


def derivative_quotient_rule_explanation() -> tuple[str, str]:
    """Quotient rule: (u/v)' = (u'v - uv') / v²."""
    # TODO: Needs MoEYS verification
    km = "អនុវត្តរូបមន្តដេរីវេនៃផលចែក (u/v)' = (u'v - uv') / v²។"
    en = "Apply the quotient rule (u/v)' = (u'v − uv') / v²."
    return km, en


def derivative_chain_power_explanation() -> tuple[str, str]:
    """Chain power rule: (u^n)' = n·u^(n-1)·u'."""
    # TODO: Needs MoEYS verification
    km = "អនុវត្តរូបមន្តដេរីវេអនុគមន៍បណ្តាក់ (uⁿ)' = n·uⁿ⁻¹·u'។"
    en = "Apply the chain power rule (uⁿ)' = n·uⁿ⁻¹·u'."
    return km, en


def derivative_sqrt_rule_explanation() -> tuple[str, str]:
    """Square root rule: (√u)' = u' / (2√u)."""
    # TODO: Needs MoEYS verification
    km = "អនុវត្តរូបមន្តដេរីវេនៃឫសការ៉េ (√u)' = u' / (2√u)។"
    en = "Apply the square-root derivative rule (√u)' = u' / (2√u)."
    return km, en


def derivative_transcendental_explanation(formula_km: str, formula_en: str) -> tuple[str, str]:
    """Transcendental derivative rule (sin, cos, tan, e^u, a^u, ln u)."""
    # TODO: Needs MoEYS verification
    return formula_km, formula_en


def derivative_simplify_explanation() -> tuple[str, str]:
    """Final algebraic simplification / factoring for sign-table readiness."""
    # TODO: Needs MoEYS verification
    km = "ពន្លាត សម្រួល និងដាក់ជាផលគុណកត្តា (បើអាច) ដើម្បីងាយស្រួលសិក្សាសញ្ញា f'(x)។"
    en = "Simplify and factor the final derivative expression so it is ready for sign-table analysis."
    return km, en


# TODO: Needs MoEYS verification
UNSUPPORTED_DERIVATIVE_FORM_KM = (
    "ទម្រង់ដេរីវេនេះមិនទាន់ត្រូវបានគាំទ្រនៅឡើយទេ។ សូមពិនិត្យកន្សោម ឬវង់ក្រចកឡើងវិញ។"
)
UNSUPPORTED_DERIVATIVE_FORM_EN = (
    "This derivative form is not supported yet. Please check your expression or parentheses."
)


# ---------------------------------------------------------------------------
# Quadratic Equations (Discriminant Δ) Explanations
# ---------------------------------------------------------------------------

def quadratic_state_equation_explanation() -> tuple[str, str]:
    """Step 1: State the given quadratic equation."""
    # TODO: Needs MoEYS verification
    km = "សរសេរសមីការដឺក្រេទី ២ ដែលគេឱ្យ ក្នុងទម្រង់ស្ដង់ដារ ax² + bx + c = 0។"
    en = "Write the given quadratic equation in standard form ax² + bx + c = 0."
    return km, en


def quadratic_rearrange_explanation() -> tuple[str, str]:
    """Step: Move all terms to the left-hand side so the right-hand side is 0."""
    # TODO: Needs MoEYS verification
    km = "ប្ដូរអង្គទាំងអស់ទៅខាងឆ្វេង ដើម្បីឱ្យសមីការមានរាងស្ដង់ដារ ax² + bx + c = 0។"
    en = "Move all terms to the left-hand side to put the equation in standard form ax² + bx + c = 0."
    return km, en


def quadratic_coefficients_explanation(a_str: str, b_str: str, c_str: str) -> tuple[str, str]:
    """Step: Identify coefficients a, b, c."""
    # TODO: Needs MoEYS verification
    km = f"កំណត់មេគុណនៃសមីការ ax² + bx + c = 0៖ a = {a_str}, b = {b_str}, និង c = {c_str}។"
    en = f"Identify the coefficients of ax² + bx + c = 0: a = {a_str}, b = {b_str}, and c = {c_str}."
    return km, en


def quadratic_delta_explanation(delta_str: str) -> tuple[str, str]:
    """Step: Compute discriminant Δ = b² - 4ac."""
    # TODO: Needs MoEYS verification
    km = f"ប្រើរូបមន្តឌីស្គ្រីមីណង់ Δ = b² - 4ac ដើម្បីកំណត់ចំនួនឫសពិតនៃសមីការ (Δ = {delta_str})។"
    en = f"Use the discriminant formula Δ = b² − 4ac to determine the number of real roots (Δ = {delta_str})."
    return km, en


def quadratic_two_roots_explanation(var_name: str, r1_str: str, r2_str: str) -> tuple[str, str]:
    """Step: Δ > 0 yields two distinct real roots."""
    # TODO: Needs MoEYS verification
    km = (
        f"ដោយ Δ > 0 សមីការមានឫសពិតពីរផ្សេងគ្នា គណនាតាមរូបមន្ត "
        f"{var_name}₁ = (-b - √Δ) / (2a) = {r1_str} និង {var_name}₂ = (-b + √Δ) / (2a) = {r2_str}។"
    )
    en = (
        f"Since Δ > 0, the equation has two distinct real roots: "
        f"{var_name}₁ = (−b − √Δ) / (2a) = {r1_str} and {var_name}₂ = (−b + √Δ) / (2a) = {r2_str}."
    )
    return km, en


def quadratic_double_root_explanation(var_name: str, root_str: str) -> tuple[str, str]:
    """Step: Δ = 0 yields one repeated real root."""
    # TODO: Needs MoEYS verification
    km = (
        f"ដោយ Δ = 0 សមីការមានឫសឌុបមួយគត់ {var_name}₁ = {var_name}₂ = -b / (2a) = {root_str}។"
    )
    en = (
        f"Since Δ = 0, the equation has one repeated real root {var_name}₁ = {var_name}₂ = −b / (2a) = {root_str}."
    )
    return km, en


def quadratic_no_real_roots_explanation() -> tuple[str, str]:
    """Step: Δ < 0 yields no real roots (and Grade 12 complex roots in C)."""
    # TODO: Needs MoEYS verification
    km = "ដោយ Δ < 0 សមីការគ្មានឫសពិតក្នុង ℝ ទេ ប៉ុន្តែក្នុងសំណុំចំនួនកុំផ្លិច ℂ (ថ្នាក់ទី ១២) សមីការមានឫសឆ្លាស់គ្នាពីរ។"
    en = "Since Δ < 0, there are no real roots in ℝ, while in ℂ (Grade 12) the equation has two complex conjugate roots."
    return km, en


def quadratic_incomplete_factor_explanation() -> tuple[str, str]:
    """Incomplete ax² + bx = 0 factored as x(ax + b) = 0."""
    # TODO: Needs MoEYS verification
    km = "សមីការដឺក្រេទី ២ មិនពេញលេញ (c = 0)៖ ទាញ x ជាកត្តារួម រួចឱ្យកត្តានីមួយៗស្មើ 0។"
    en = "Incomplete quadratic (c = 0): factor out x and set each factor equal to 0."
    return km, en


def quadratic_incomplete_isolate_explanation() -> tuple[str, str]:
    """Incomplete ax² + c = 0 solved by isolating x² = -c/a."""
    # TODO: Needs MoEYS verification
    km = "សមីការដឺក្រេទី ២ មិនពេញលេញ (b = 0)៖ ទាញរក x² = -c/a ដោយផ្ទាល់។"
    en = "Incomplete quadratic (b = 0): isolate x² = −c/a directly."
    return km, en


def quadratic_special_case_explanation(case_label: str) -> tuple[str, str]:
    """Special cases a + b + c = 0 or a - b + c = 0."""
    # TODO: Needs MoEYS verification
    km = f"ករណីពិសេស ({case_label})៖ យើងអាចកំណត់ឫសទាំងពីរបានភ្លាមដោយមិនបាច់គណនា Δ។"
    en = f"Special case ({case_label}): both roots follow immediately without computing Δ."
    return km, en


def quadratic_delta_prime_explanation(b_prime_str: str, delta_p_str: str) -> tuple[str, str]:
    """Reduced discriminant Δ' = (b')² - ac for even b = 2b'."""
    # TODO: Needs MoEYS verification
    km = f"ដោយ b ជាចំនួនគូ (b' = {b_prime_str}) ប្រើដែលតាព្រីម Δ' = (b')² - ac = {delta_p_str} ដើម្បីគណនាងាយជាង។"
    en = f"Since b is even (b' = {b_prime_str}), use the reduced discriminant Δ' = (b')² − ac = {delta_p_str}."
    return km, en


def biquadratic_sub_explanation() -> tuple[str, str]:
    """Biquadratic ax⁴ + bx² + c = 0 substitution t = x² >= 0."""
    # TODO: Needs MoEYS verification
    km = "សមីការដឺក្រេទី ៤ (Biquadratic)៖ តាង t = x² (លក្ខខណ្ឌ t ≥ 0) ដើម្បីបម្លែងទៅជាសមីការដឺក្រេទី ២ តាម t។"
    en = "Biquadratic equation: substitute t = x² (with t ≥ 0) to reduce to a quadratic in t."
    return km, en


def biquadratic_back_sub_explanation() -> tuple[str, str]:
    """Convert valid t >= 0 roots back to x = ±√t, rejecting t < 0."""
    # TODO: Needs MoEYS verification
    km = "យកតែតម្លៃ t ≥ 0 (បដិសេធ t < 0) រួចដោះស្រាយ x² = t ⇒ x = ±√t ដើម្បីរកឫសពិតទាំងអស់។"
    en = "Keep only t ≥ 0 (rejecting t < 0) and solve x² = t ⇒ x = ±√t for all real roots."
    return km, en


def derivative_second_order_step1_explanation(var_name: str) -> tuple[str, str]:
    """Second derivative Step 1: compute f'(x) first."""
    # TODO: Needs MoEYS verification
    km = f"គណនាដេរីវេលំដាប់ទី ១ f'({var_name}) ជាមុនសិន។"
    en = f"First compute the first derivative f'({var_name})."
    return km, en


def derivative_second_order_step2_explanation(var_name: str) -> tuple[str, str]:
    """Second derivative Step 2: differentiate f'(x) to get f''(x)."""
    # TODO: Needs MoEYS verification
    km = f"គណនាដេរីវេនៃ f'({var_name}) ម្ដងទៀត ដើម្បីទទួលបានដេរីវេលំដាប់ទី ២ f''({var_name})។"
    en = f"Differentiate f'({var_name}) once more to obtain the second derivative f''({var_name})."
    return km, en


def limit_two_sided_dne_explanation(var_name: str, point_str: str) -> tuple[str, str]:
    """Two-sided c/0 limit where left and right limits disagree."""
    # TODO: Needs MoEYS verification
    km = f"ដោយលីមីតខាងស្ដាំ ({var_name} → {point_str}⁺) ខុសពីលីមីតខាងឆ្វេង ({var_name} → {point_str}⁻) ដូច្នេះអនុគមន៍គ្មានលីមីតត្រង់ {point_str} ឡើយ។"
    en = f"Because the right-hand limit ({var_name} → {point_str}⁺) differs from the left-hand limit ({var_name} → {point_str}⁻), the two-sided limit does not exist."
    return km, en


# ---------------------------------------------------------------------------
# Unsupported Messages
# ---------------------------------------------------------------------------

# TODO: Needs MoEYS verification
UNSUPPORTED_NON_LIMIT_KM = (
    "បច្ចុប្បន្ន KhmerMath គាំទ្រតែលំហាត់លីមីត (ជំនួសផ្ទាល់ និង 0/0 ដាក់ជាផលគុណកត្តា) "
    "និងសមីការដឺក្រេទី ២ (ដោយប្រើ Δ) ប៉ុណ្ណោះ។"
)
UNSUPPORTED_NON_LIMIT_EN = (
    "KhmerMath currently supports limits (direct substitution and 0/0 factoring) "
    "and quadratic equations (using discriminant Δ) only."
)

# TODO: Needs MoEYS verification
UNSUPPORTED_EQUATION_FORM_KM = (
    "ទម្រង់សមីការនេះមិនទាន់ត្រូវបានគាំទ្រនៅឡើយទេ។ បច្ចុប្បន្នគាំទ្រតែសមីការដឺក្រេទី ២ "
    "មួយអថេរ (ax² + bx + c = 0) ដោយប្រើ Δ ប៉ុណ្ណោះ។"
)
UNSUPPORTED_EQUATION_FORM_EN = (
    "This equation type is not supported yet. Currently only single-variable "
    "quadratic equations (ax² + bx + c = 0) solved with discriminant Δ are supported."
)

# TODO: Needs MoEYS verification
UNSUPPORTED_LIMIT_FORM_KM = (
    "ទម្រង់លីមីតនេះមិនទាន់ត្រូវបានគាំទ្រនៅឡើយទេ។ បច្ចុប្បន្នគាំទ្រលីមីតថ្នាក់ទី ១១–១២ ទាំង ៨ ប្រភេទ "
    "(ជំនួសផ្ទាល់, 0/0 កត្តា, 0/0 កន្សោមឆ្លាស់ឫស, ∞/∞ ពហុធា, ∞±∞ ឫស, លីមីតម្ខាង c/0, ត្រីកោណមាត្រ, និងអ៊ិចស្ប៉ូណង់ស្យែល/លោការីត)។"
)
UNSUPPORTED_LIMIT_FORM_EN = (
    "This limit form is not supported yet. Currently supported: all 8 MoEYS Grade 11–12 limit categories "
    "(direct substitution, 0/0 factoring, 0/0 radical conjugates, ∞/∞ rationals, ∞ radical forms, one-sided c/0, trig, and exp/log)."
)

# TODO: Needs MoEYS verification
UNSUPPORTED_PARSE_ERROR_KM = (
    "មិនអាចអានទម្រង់កន្សោមគណិតវិទ្យានេះបានទេ។ សូមពិនិត្យវង់ក្រចក ឬនិមិត្តសញ្ញាឡើងវិញ។"
)
UNSUPPORTED_PARSE_ERROR_EN = (
    "Could not parse this math expression. Please check your parentheses or notation."
)

# TODO: Needs MoEYS verification
UNSUPPORTED_VERIFICATION_FAILED_KM = (
    "មិនអាចផ្ទៀងផ្ទាត់ជំហានដំណោះស្រាយដោយស្វ័យប្រវត្តិបានទេ ដូច្នេះកម្មវិធីមិនបង្ហាញចម្លើយដែលមិនប្រាកដឡើយ។"
)
UNSUPPORTED_VERIFICATION_FAILED_EN = (
    "Automatic mathematical verification could not confirm every step, so no unverified answer is shown."
)


# ---------------------------------------------------------------------------
# Batch 2 — Linear, Fractional & Systems of Equations (Topic #5 Expansion)
# ---------------------------------------------------------------------------

# TODO: Needs MoEYS verification
FORMAL_CONDITION = "លក្ខខណ្ឌ"
# TODO: Needs MoEYS verification
FORMAL_SYSTEM_GIVEN = "គេមាន"
# TODO: Needs MoEYS verification
FORMAL_BY_ELIMINATION = "គេបាន"
# TODO: Needs MoEYS verification
FORMAL_BY_SUBSTITUTION = "គេបាន"
# TODO: Needs MoEYS verification
FORMAL_SUBSTITUTE_BACK = "តាម (1):"
# TODO: Needs MoEYS verification
FORMAL_EXPAND = "គេបាន"
# TODO: Needs MoEYS verification
FORMAL_FACTOR = "គេបាន"
# TODO: Needs MoEYS verification
FORMAL_SIMPLIFY_FRAC = "គេបាន"
# TODO: Needs MoEYS verification
FORMAL_PRIME_FACTOR = "គេមាន"
# TODO: Needs MoEYS verification
FORMAL_GCD_LABEL = "ដូចនេះ"
# TODO: Needs MoEYS verification
FORMAL_LCM_LABEL = "ដូចនេះ"


def linear_eq_state_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "សរសេរសមីការដឺក្រេទី ១ ដែលគេឱ្យ ដើម្បីដោះស្រាយរកតម្លៃអញ្ញាត។",
        "Write down the given linear equation to solve for the unknown variable.",
    )


def linear_eq_clear_denominators_explanation(lcm_val: str) -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        f"គុណអង្គទាំងពីរនឹងភាគបែងរួម {lcm_val} ដើម្បីបំបាត់ប្រភាគ។",
        f"Multiply both sides by the common denominator {lcm_val} to clear the fractions.",
    )


def linear_eq_expand_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "ពន្លាតវង់ក្រចក និងបង្រួមតួដូចគ្នានៅអង្គនីមួយៗ។",
        "Expand the parentheses and combine like terms on each side.",
    )


def linear_eq_group_explanation(var_name: str) -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        f"ប្ដូរតួមានអញ្ញាត {var_name} មកអង្គទី ១ និងចំនួនថេរទៅអង្គទី ២ (ដោយប្ដូរសញ្ញាពេលឆ្លងសញ្ញាស្មើ)។",
        f"Group terms containing {var_name} on the left-hand side and constants on the right-hand side.",
    )


def linear_eq_divide_explanation(var_name: str) -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        f"ចែកអង្គទាំងពីរនឹងមេគុណរបស់ {var_name} ដើម្បីរកឫសនៃសមីការ។",
        f"Divide both sides by the coefficient of {var_name} to isolate the solution.",
    )


def linear_eq_infinite_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "ដោយទទួលបានសមភាពពិតជានិច្ច 0x = 0 សមីការមានឫសរាប់មិនអស់ក្នុង ℝ។",
        "Since 0x = 0 is always true, the equation has infinitely many solutions in ℝ.",
    )


def linear_eq_no_solution_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "ដោយ 0x = c (c ≠ 0) មិនពិតឡើយ សមីការគ្មានឫសទេ (S = ∅)។",
        "Since 0x = c (c ≠ 0) is impossible, the equation has no solution (S = ∅).",
    )


def rational_eq_condition_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "កំណត់លក្ខខណ្ឌភាគបែងខុសពីសូន្យជាមុនសិន ដើម្បីផ្ទៀងផ្ទាត់ឫសនៅចុងបញ្ចប់។",
        "State the domain restriction that every denominator must be non-zero before clearing fractions.",
    )


def rational_eq_clear_den_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "តម្រូវភាគបែងរួម (ឬគុណខ្វែង) ដើម្បីបម្លែងទៅជាសមីការពហុធាគ្មានភាគបែង។",
        "Multiply by the common denominator (or cross-multiply) to clear denominators.",
    )


def rational_eq_check_condition_explanation(has_rejected: bool) -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    if has_rejected:
        return (
            "ផ្ទៀងផ្ទាត់ឫសជាមួយលក្ខខណ្ឌភាគបែង៖ បដិសេធឫសដែលធ្វើឱ្យភាគបែងស្មើ 0 ហើយរក្សាទុកតែឫសដែលស្របលក្ខខណ្ឌ។",
            "Check each candidate root against the domain condition and reject any extraneous root that zeros a denominator.",
        )
    return (
        "ផ្ទៀងផ្ទាត់ឫសជាមួយលក្ខខណ្ឌភាគបែង៖ ឫសដែលរកឃើញស្របតាមលក្ខខណ្ឌទាំងអស់។",
        "Verify that the obtained root(s) satisfy the domain restriction.",
    )


def system_state_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "សរសេរប្រព័ន្ធសមីការដឺក្រេទី ១ មានពីរអញ្ញាត ដោយដាក់លេខសម្គាល់ (1) និង (2)។",
        "Write the 2×2 system of linear equations in standard form labeled (1) and (2).",
    )


def system_elimination_explanation(elim_var: str) -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        f"ប្រើវិធីបូកបំបាត់ (Elimination) ដើម្បីបំបាត់អញ្ញាត {elim_var} និងរកតម្លៃអញ្ញាតមួយទៀត។",
        f"Use elimination to cancel {elim_var} and solve for the remaining variable.",
    )


def system_substitution_explanation(sub_var: str) -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        f"ប្រើវិធីជំនួស (Substitution) ដោយជំនួសកន្សោម {sub_var} ចូលទៅក្នុងសមីការមួយទៀត។",
        f"Use substitution by plugging the expression for {sub_var} into the other equation.",
    )


def system_back_sub_explanation(found_var: str, target_var: str) -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        f"ជំនួសតម្លៃ {found_var} ដែលរកឃើញចូលសមីការដើម ដើម្បីគណនា {target_var}។",
        f"Substitute the value of {found_var} back into an original equation to find {target_var}.",
    )


def system_special_case_explanation(infinite: bool) -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    if infinite:
        return (
            "សមីការទាំងពីរសមមូលគ្នា (បន្ទាត់ត្រួតស៊ីគ្នា) ដូច្នេះប្រព័ន្ធសមីការមានចម្លើយរាប់មិនអស់។",
            "Both equations represent the same line (coincident), so the system has infinitely many solutions.",
        )
    return (
        "ទទួលបានសមភាពមិនពិត (បន្ទាត់ស្របគ្នាដាច់ពីគ្នា) ដូច្នេះប្រព័ន្ធសមីការគ្មានចម្លើយទេ។",
        "This yields a contradiction (parallel lines), so the system has no solution.",
    )


# ---------------------------------------------------------------------------
# Batch 2 — Polynomials (Topic #4: Expand, Factor, Simplify Rational)
# ---------------------------------------------------------------------------

def poly_identity_explanation(identity_latex: str, name_km: str, name_en: str) -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        f"អនុវត្តរូបមន្តអត្តសញ្ញាណគួរចងចាំ ({name_km})៖ {identity_latex}។",
        f"Apply the remarkable identity ({name_en}): {identity_latex}.",
    )


def poly_expand_distribute_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "ពន្លាតផលគុណដោយគុណចែកចាយតួនីមួយៗ រួចបង្រួមតួដូចគ្នា។",
        "Expand products by distributing each term, then combine like terms.",
    )


def poly_combine_like_terms_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "បូកដកតួដូចគ្នា (តួមានស្វ័យគុណដូចគ្នា) ដើម្បីទទួលបានពហុធាសម្រួល។",
        "Combine like terms to obtain the simplified polynomial.",
    )


def poly_gcf_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "ទាញកត្តារួម (GCF) ចេញក្រៅវង់ក្រចកជាមុនសិន។",
        "Factor out the greatest common factor (GCF) first.",
    )


def poly_factor_quadratic_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "ដាក់ត្រីធាដឺក្រេទី ២ ជាផលគុណកត្តា a(x - x₁)(x - x₂)។",
        "Factor the quadratic trinomial as a(x − x₁)(x − x₂).",
    )


def poly_irreducible_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "ពហុធានេះមិនមានឫសសនិទាន ដូច្នេះមិនអាចដាក់ជាផលគុណកត្តាក្នុង ℚ បានទៀតទេ។",
        "This polynomial is irreducible over ℚ and cannot be factored further using rational coefficients.",
    )


def poly_rational_simplify_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "ដាក់ភាគយក និងភាគបែងជាផលគុណកត្តា រួចសម្រួលកត្តារួម (ដោយកំណត់លក្ខខណ្ឌភាគបែង ≠ 0)។",
        "Factor numerator and denominator, state Q(x) ≠ 0, and cancel common factors.",
    )


# TODO: Needs MoEYS verification
UNSUPPORTED_POLY_FORM_KM = (
    "ទម្រង់ពហុធានេះមិនទាន់គាំទ្រទេ។ សូមបញ្ចូលពហុធា ឬប្រភាគពហុធាមួយអថេរ (ឧ. (x+3)^2 ឬ x^2-5x+6)។"
)
UNSUPPORTED_POLY_FORM_EN = (
    "This algebraic form is not supported yet. Enter a single-variable polynomial or rational polynomial (e.g., (x+3)^2 or x^2-5x+6)."
)


# ---------------------------------------------------------------------------
# Batch 2 — Number Theory (Topic #23: Prime Factorization, GCD, LCM)
# ---------------------------------------------------------------------------

def nt_prime_already_explanation(n: int) -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        f"ចំនួន {n} ចែកដាច់តែនឹង 1 និងខ្លួនឯងប៉ុណ្ណោះ ដូច្នេះ {n} ជាចំនួនបឋមស្រាប់។",
        f"{n} is divisible only by 1 and itself, so {n} is already a prime number.",
    )


def nt_prime_division_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "ចែកបន្តបន្ទាប់នឹងកត្តាបឋមតូចបំផុត (2, 3, 5, 7, ...) រហូតដល់ផលចែកស្មើ 1 រួចសរសេរជាស្វ័យគុណ។",
        "Repeatedly divide by the smallest prime factors (2, 3, 5, 7, ...) and write the result in canonical prime-power form.",
    )


def nt_gcd_rule_explanation(is_coprime: bool) -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    if is_coprime:
        return (
            "គ្មានកត្តាបឋមរួមទេ ដូច្នេះ ត.រ.ធ (PGCD) ស្មើ 1 — ចំនួនទាំងនេះជាចំនួនបឋមនឹងគ្នា (Coprime)។",
            "There are no common prime factors, so GCD = 1 — these numbers are coprime.",
        )
    return (
        "ជ្រើសរើសកត្តាបឋមរួមទាំងអស់ដោយយកនិទស្សន្តតូចជាងគេ រួចគុណបញ្ចូលគ្នា ដើម្បីរក ត.រ.ធ (PGCD)។",
        "Select every common prime factor with its lowest exponent and multiply them to obtain the GCD.",
    )


def nt_lcm_rule_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "ជ្រើសរើសកត្តាបឋមទាំងអស់ (រួម និងមិនរួម) ដោយយកនិទស្សន្តធំជាងគេ រួចគុណបញ្ចូលគ្នា ដើម្បីរក ព.រ.ត (PPCM)។",
        "Select all prime factors (common and non-common) with their highest exponents and multiply them to obtain the LCM.",
    )


# TODO: Needs MoEYS verification
UNSUPPORTED_NT_FORM_KM = (
    "សូមបញ្ចូលចំនួនគត់វិជ្ជមានត្រឹមត្រូវសម្រាប់ gcd(a, b), lcm(a, b) ឬ factor(n) (n ≥ 2)។"
)
UNSUPPORTED_NT_FORM_EN = (
    "Please enter valid positive integers for gcd(a, b), lcm(a, b), or factor(n) (with n ≥ 2)."
)


# ---------------------------------------------------------------------------
# Batch 3 — Exponentials (Topic #13 — Grade 12 MoEYS)
# ---------------------------------------------------------------------------

# TODO: Needs MoEYS verification
FORMAL_EXP_EQ = "គេមាន"
# TODO: Needs MoEYS verification
FORMAL_EXP_INEQ = "គេមាន"
# TODO: Needs MoEYS verification
FORMAL_LOG_EQ = "គេមាន"
# TODO: Needs MoEYS verification
FORMAL_LOG_INEQ = "គេមាន"
# TODO: Needs MoEYS verification
FORMAL_LOG_SIMPLIFY = "គេបាន"
# TODO: Needs MoEYS verification
FORMAL_COMPLEX_CALC = "គេបាន"
# TODO: Needs MoEYS verification
FORMAL_COMPLEX_MODULUS = "តាមរូបមន្ត"
# TODO: Needs MoEYS verification
FORMAL_COMPLEX_ARG = "គេមាន"
# TODO: Needs MoEYS verification
FORMAL_COMPLEX_TRIG = "គេមាន"
# TODO: Needs MoEYS verification
FORMAL_COMPLEX_EQ = "គេមាន"


def exp_same_base_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "បម្លែងអង្គទាំងពីរឱ្យមានគោលដូចគ្នា រួចប្រើលក្ខណៈ a^u = a^v ⇔ u = v (a > 0, a ≠ 1)។",
        "Rewrite both sides with the same base and apply a^u = a^v ⇔ u = v (a > 0, a ≠ 1).",
    )


def exp_direct_log_explanation(is_e: bool) -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    if is_e:
        return (
            "បំពាក់លោការីតនេពែ ln លើអង្គទាំងពីរ៖ e^u = b (b > 0) ⇔ u = ln(b)។",
            "Take the natural logarithm of both sides: e^u = b (b > 0) ⇔ u = ln(b).",
        )
    return (
        "បំពាក់លោការីតគោល a លើអង្គទាំងពីរ៖ a^u = b (b > 0) ⇔ u = log_a(b)។",
        "Apply base-a logarithm to both sides: a^u = b (b > 0) ⇔ u = log_a(b).",
    )


def exp_always_positive_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "ដោយអនុគមន៍អ៊ិចស្ប៉ូណង់ស្យែល a^u > 0 ជានិច្ចគ្រប់ x ∈ ℝ ដូច្នេះសមីការគ្មានឫសទេ។",
        "Since a^u > 0 for all real x, the equation has no real solution.",
    )


def exp_quadratic_sub_explanation(base_tex: str) -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        f"តាង t = {base_tex} (លក្ខខណ្ឌ t > 0) ដើម្បីបម្លែងទៅជាសមីការដឺក្រេទី ២ តាម t ហើយបដិសេធឫស t ≤ 0។",
        f"Substitute t = {base_tex} (with t > 0) to form a quadratic in t, rejecting any root t ≤ 0.",
    )


def exp_ineq_monotonicity_explanation(base_gt_one: bool) -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    if base_gt_one:
        return (
            "ព្រោះគោល a > 1 អនុគមន៍អ៊ិចស្ប៉ូណង់ស្យែលកើន ដូច្នេះរក្សាទិសដៅវិសមីការដដែល។",
            "Because the base satisfies a > 1 (increasing function), preserve the inequality direction.",
        )
    return (
        "ព្រោះគោល 0 < a < 1 អនុគមន៍អ៊ិចស្ប៉ូណង់ស្យែលចុះ ដូច្នេះត្រូវប្ដូរទិសដៅវិសមីការ!",
        "Because 0 < a < 1 (decreasing function), flip the inequality direction!",
    )


# TODO: Needs MoEYS verification
UNSUPPORTED_EXP_FORM_KM = (
    "ទម្រង់សមីការ ឬវិសមីការអ៊ិចស្ប៉ូណង់ស្យែលនេះមិនទាន់គាំទ្រទេ។"
)
UNSUPPORTED_EXP_FORM_EN = (
    "This exponential equation or inequality form is not supported yet."
)


# ---------------------------------------------------------------------------
# Batch 3 — Logarithms (Topic #14 — Grade 12 MoEYS)
# ---------------------------------------------------------------------------

def log_numeric_rules_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "អនុវត្តលក្ខណៈលោការីត៖ log_a(ab) = log_a(a) + log_a(b), log_a(a/b) = log_a(a) - log_a(b), និង log_a(a^k) = k។",
        "Apply logarithm laws (product, quotient, and power rules) to simplify the exact value.",
    )


def log_domain_condition_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "កំណត់លក្ខខណ្ឌកំណត់នៃលោការីត (កន្សោមក្នុងលោការីតត្រូវតែធំជាងសូន្យដាច់ខាត u(x) > 0) ជាមុនសិន។",
        "State the logarithm domain condition first: every argument inside a logarithm must be strictly positive (u(x) > 0).",
    )


def log_def_convert_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "ប្រើនិយមន័យលោការីត៖ log_a(u) = b ⇔ u = a^b (ឬ ln(u) = b ⇔ u = e^b) ដើម្បីដោះស្រាយរក x។",
        "Convert using the definition of logarithm: log_a(u) = b ⇔ u = a^b (or ln(u) = b ⇔ u = e^b).",
    )


def log_product_combine_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "ផ្ដុំលោការីតគោលដូចគ្នាដោយប្រើ log_a(u) + log_a(v) = log_a(uv) រួចដោះស្រាយ និងផ្ទៀងផ្ទាត់នឹងលក្ខខណ្ឌ។",
        "Combine same-base logs using log_a(u) + log_a(v) = log_a(uv), then solve and check the domain condition.",
    )


def log_quadratic_sub_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "តាង t = ln(x) (ឬ t = log_a(x)) ដើម្បីដោះស្រាយសមីការដឺក្រេទី ២ តាម t រួចទាញរក x វិញ។",
        "Substitute t = ln(x) (or t = log_a(x)), solve the quadratic in t, then solve back for x.",
    )


def log_ineq_monotonicity_explanation(base_gt_one: bool) -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    if base_gt_one:
        return (
            "ព្រោះគោល a > 1 រក្សាទិសដៅវិសមីការ រួចប្រសព្វចម្លើយជាមួយលក្ខខណ្ឌកំណត់ (u(x) > 0)។",
            "Since a > 1, preserve the inequality direction, then intersect with the domain condition u(x) > 0.",
        )
    return (
        "ព្រោះ 0 < a < 1 ត្រូវប្ដូរទិសដៅវិសមីការ រួចប្រសព្វចម្លើយជាមួយលក្ខខណ្ឌកំណត់ (u(x) > 0)។",
        "Since 0 < a < 1, flip the inequality direction, then intersect with the domain condition u(x) > 0.",
    )


# TODO: Needs MoEYS verification
UNSUPPORTED_LOG_FORM_KM = (
    "ទម្រង់លោការីតនេះមិនទាន់គាំទ្រទេ។"
)
UNSUPPORTED_LOG_FORM_EN = (
    "This logarithm expression, equation, or inequality form is not supported yet."
)


# ---------------------------------------------------------------------------
# Batch 3 — Complex Numbers (Topic #16 — Grade 12 BacII MoEYS)
# ---------------------------------------------------------------------------

def complex_algebraic_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "ពន្លាត និងប្រើ i² = -1 ដើម្បីបម្លែងជាទម្រង់ពិជគណិត a + bi (ផ្នែកពិត និងផ្នែកនិម្មិត)។",
        "Expand and apply i² = −1 to write the complex number in algebraic form a + bi.",
    )


def complex_conjugate_div_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "គុណភាគយក និងភាគបែងនឹងចំនួនកុំផ្លិចឆ្លាស់នៃភាគបែង (c - di) ដើម្បីឱ្យភាគបែងក្លាយជាចំនួនពិត c² + d²។",
        "Multiply numerator and denominator by the complex conjugate (c − di) so the denominator becomes real (c² + d²).",
    )


def complex_power_i_explanation(n: int, rem: int) -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        f"ប្រើខួប 4 នៃស្វ័យគុណ i (i⁴ = 1)៖ ដោយ {n} = 4k + {rem} ដូច្នេះ i^{n} = i^{rem}។",
        f"Use the period-4 cycle of powers of i (i⁴ = 1): since {n} ≡ {rem} (mod 4), i^{n} = i^{rem}.",
    )


def complex_demoivre_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "បម្លែងជាទម្រង់ត្រីកោណមាត្រ រួចអនុវត្តរូបមន្តដឺម័រ (De Moivre)៖ [r(cos θ + i sin θ)]ⁿ = rⁿ(cos nθ + i sin nθ)។",
        "Convert to trigonometric form and apply De Moivre's theorem: [r(cos θ + i sin θ)]ⁿ = rⁿ(cos nθ + i sin nθ).",
    )


def complex_modulus_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "អនុវត្តរូបមន្តម៉ូឌុលនៃចំនួនកុំផ្លិច z = a + bi៖ |z| = √(a² + b²)។",
        "Apply the complex modulus formula for z = a + bi: |z| = √(a² + b²).",
    )


def complex_argument_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "គណនាម៉ូឌុល r = |z| រួចកំណត់អាគុយម៉ង់ θ តាមប្រព័ន្ធ cos θ = a/r និង sin θ = b/r។",
        "Compute modulus r = |z|, then determine argument θ from cos θ = a/r and sin θ = b/r.",
    )


def complex_quad_delta_neg_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "ដោយ Δ < 0 ក្នុង ℂ យើងសរសេរ Δ = (i√|Δ|)² ដើម្បីគណនាឫសកុំផ្លិចឆ្លាស់គ្នា z₁,₂ = (-b ± i√|Δ|) / (2a)។",
        "Since Δ < 0 in ℂ, write Δ = (i√|Δ|)² to find the complex conjugate roots z₁,₂ = (−b ± i√|Δ|) / (2a).",
    )


# TODO: Needs MoEYS verification
UNSUPPORTED_COMPLEX_FORM_KM = (
    "ទម្រង់លំហាត់ចំនួនកុំផ្លិចនេះមិនទាន់គាំទ្រទេ។"
)
UNSUPPORTED_COMPLEX_FORM_EN = (
    "This complex number expression or equation form is not supported yet."
)


# ---------------------------------------------------------------------------
# Batch 4 — Combinatorics (Grade 11–12 BacII MoEYS)
# ---------------------------------------------------------------------------

def comb_factorial_def_explanation(n: int) -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    if n in (0, 1):
        return (
            f"តាមនិយមន័យហ្វាក់តូរីយ៉ែល {n}! = 1។",
            f"By the definition of factorial, {n}! = 1.",
        )
    return (
        f"តាមនិយមន័យហ្វាក់តូរីយ៉ែល {n}! ជាផលគុណចំនួនគត់ធម្មជាតិពី 1 ដល់ {n}។",
        f"By definition, {n}! is the product of all positive integers from 1 to {n}.",
    )


def comb_factorial_cancel_explanation(a: int, b: int) -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        f"ពន្លាត {a}! ត្រឹម {b}! ដើម្បីសម្រួលកត្តារួម {b}! ចោល រួចគណនាផលគុណដែលនៅសល់។",
        f"Expand {a}! down to {b}! to cancel the common factor {b}!, then multiply the remaining factors.",
    )


def comb_arrangement_formula_explanation(n: int, k: int) -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        f"អនុវត្តរូបមន្តចម្លាស់ A_n^k = n! / (n - k)! ចំពោះ n = {n} និង k = {k} (0 ≤ k ≤ n)។",
        f"Apply the arrangement (permutation) formula A_n^k = n! / (n − k)! with n = {n} and k = {k}.",
    )


def comb_combination_formula_explanation(n: int, k: int) -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        f"អនុវត្តរូបមន្តបន្សំ C_n^k = n! / [k!(n - k)!] ចំពោះ n = {n} និង k = {k} (0 ≤ k ≤ n)។",
        f"Apply the combination formula C_n^k = n! / [k!(n − k)!] with n = {n} and k = {k}.",
    )


def comb_expr_eval_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "គណនាតម្លៃហ្វាក់តូរីយ៉ែល ចម្លាស់ ឬបន្សំនីមួយៗ រួចធ្វើប្រមាណវិធីដើម្បីរកតម្លៃចុងក្រោយ។",
        "Evaluate each factorial, arrangement, or combination term, then combine to get the exact integer result.",
    )


def comb_eq_domain_explanation(min_n: int) -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        f"កំណត់លក្ខខណ្ឌកំណត់ជាមុនសិន៖ n ត្រូវតែជាចំនួនគត់ធម្មជាតិ និង n ≥ {min_n}។",
        f"State the domain condition first: n must be a natural number with n ≥ {min_n}.",
    )


def comb_eq_expand_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "ពន្លាតរូបមន្ត A_n^k, C_n^k ឬផលធៀបហ្វាក់តូរីយ៉ែល ដើម្បីបម្លែងជាសមីការពហុធាតាម n។",
        "Expand the combinatorial terms using factorial formulas to form a polynomial equation in n.",
    )


def comb_eq_filter_roots_explanation(min_n: int) -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        f"ដោះស្រាយសមីការពហុធា រួចផ្ទៀងផ្ទាត់ឫសជាមួយលក្ខខណ្ឌ n ∈ ℕ, n ≥ {min_n} (យកឫសត្រឹមត្រូវ មិនយកឫសក្រៅលក្ខខណ្ឌ)។",
        f"Solve the polynomial equation and filter roots against n ∈ ℕ, n ≥ {min_n} (accept valid integer roots, reject others).",
    )


# TODO: Needs MoEYS verification
UNSUPPORTED_COMBINATORICS_KM = (
    "ទម្រង់លំហាត់ចម្លាស់-បន្សំ ឬហ្វាក់តូរីយ៉ែលនេះមិនទាន់គាំទ្រ ឬមិនត្រឹមត្រូវតាមលក្ខខណ្ឌ (0 ≤ k ≤ n) ទេ។"
)
UNSUPPORTED_COMBINATORICS_EN = (
    "This combinatorics expression or equation is invalid (check 0 ≤ k ≤ n, n ∈ ℕ) or not supported yet."
)


# ---------------------------------------------------------------------------
# Batch 4 — Trigonometric Equations (Grade 11–12 MoEYS)
# ---------------------------------------------------------------------------

def trig_isolate_explanation(fn_name: str) -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        f"ទាញរកអនុគមន៍ត្រីកោណមាត្រ {fn_name} ដាក់នៅអង្គខាងឆ្វេង ដើម្បីប្រៀបធៀបនឹងតម្លៃមុំពិសេស។",
        f"Isolate the trigonometric function {fn_name} on the left-hand side to compare with standard angles.",
    )


def trig_no_solution_domain_explanation(fn_name: str) -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        f"ដោយ -1 ≤ {fn_name} ≤ 1 ជានិច្ច ចំពោះតម្លៃដែលមានតម្លៃដាច់ខាតធំជាង 1 សមីការគ្មានឫសពិតទេ (S = ∅)។",
        f"Since −1 ≤ {fn_name} ≤ 1 for all real arguments, a right-hand side with |c| > 1 has no real solution (S = ∅).",
    )


def trig_general_form_explanation(fn_name: str) -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    if fn_name == "sin":
        return (
            "អនុវត្តរូបមន្តសមីការ sin u = sin α ⇔ u = α + 2kπ ឬ u = π - α + 2kπ (k ∈ ℤ)។",
            "Apply the general sine equation rule: sin u = sin α ⇔ u = α + 2kπ or u = π − α + 2kπ (k ∈ ℤ).",
        )
    if fn_name == "cos":
        return (
            "អនុវត្តរូបមន្តសមីការ cos u = cos α ⇔ u = α + 2kπ ឬ u = -α + 2kπ (k ∈ ℤ)។",
            "Apply the general cosine equation rule: cos u = cos α ⇔ u = α + 2kπ or u = −α + 2kπ (k ∈ ℤ).",
        )
    if fn_name == "tan":
        return (
            "អនុវត្តរូបមន្តសមីការ tan u = tan α ⇔ u = α + kπ (k ∈ ℤ, លក្ខខណ្ឌ cos u ≠ 0)។",
            "Apply the tangent equation rule: tan u = tan α ⇔ u = α + kπ (k ∈ ℤ, with cos u ≠ 0).",
        )
    return (
        "អនុវត្តរូបមន្តសមីការ cot u = cot α ⇔ u = α + kπ (k ∈ ℤ, លក្ខខណ្ឌ sin u ≠ 0)។",
        "Apply the cotangent equation rule: cot u = cot α ⇔ u = α + kπ (k ∈ ℤ, with sin u ≠ 0).",
    )


def trig_special_case_explanation(fn_name: str) -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        f"នេះជាករណីពិសេសនៃ {fn_name} (ស្មើ 0, 1 ឬ -1) ដែលអាចសរសេរឫសទូទៅតែមួយគ្រួសារយ៉ាងខ្លី (k ∈ ℤ)។",
        f"This is a special value of {fn_name} (0, 1, or −1), which simplifies to a single concise general solution family (k ∈ ℤ).",
    )


def trig_isolate_x_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "ទាញរក x ដោយចែកទាំងមុំ និងខួប (2kπ ឬ kπ) នឹងមេគុណរបស់ x (k ∈ ℤ)។",
        "Solve for x by dividing both the angle term and the period (2kπ or kπ) by the coefficient of x (k ∈ ℤ).",
    )


def trig_pythagorean_rewrite_explanation(from_fn: str, to_fn: str) -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        f"ប្រើអត្តសញ្ញាណ sin²u + cos²u = 1 ដើម្បីជំនួស {from_fn}²u = 1 - {to_fn}²u ឱ្យនៅសល់អនុគមន៍តែមួយប្រភេទ។",
        f"Use sin²u + cos²u = 1 to replace {from_fn}²u = 1 − {to_fn}²u so the equation uses a single trig function.",
    )


def trig_quad_sub_explanation(fn_name: str, bounded: bool) -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    if bounded:
        return (
            f"តាង t = {fn_name} (លក្ខខណ្ឌ -1 ≤ t ≤ 1) ដើម្បីដោះស្រាយសមីការដឺក្រេទី ២ តាម t ហើយបដិសេធឫស |t| > 1។",
            f"Substitute t = {fn_name} (with −1 ≤ t ≤ 1), solve the quadratic in t, and reject any root with |t| > 1.",
        )
    return (
        f"តាង t = {fn_name} ដើម្បីដោះស្រាយសមីការដឺក្រេទី ២ តាម t រួចទាញរក x វិញ។",
        f"Substitute t = {fn_name}, solve the quadratic in t, and solve each branch back for x.",
    )


def trig_div_cos_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "ដោយ cos u = 0 មិនមែនជាឫស ចែកអង្គទាំងពីរនឹង cos u ≠ 0 ដើម្បីបម្លែងទៅជាសមីការតាម tan u។",
        "Since cos u = 0 is not a solution, divide both sides by cos u ≠ 0 to reduce to a tangent equation.",
    )


# TODO: Needs MoEYS verification
UNSUPPORTED_TRIG_EQ_KM = (
    "ទម្រង់សមីការត្រីកោណមាត្រនេះមិនទាន់គាំទ្រទេ។ សូមសាកល្បងសមីការមូលដ្ឋាន ឬសមីការដឺក្រេទី ២ ចំពោះ sin, cos, tan, cot។"
)
UNSUPPORTED_TRIG_EQ_EN = (
    "This trigonometric equation form is not supported yet. Try basic or quadratic equations in sin, cos, tan, or cot."
)


# ---------------------------------------------------------------------------
# Batch 4 — Sequences & Finite Sums (Grade 11–12 MoEYS)
# ---------------------------------------------------------------------------

def seq_sigma_formula_explanation(kind_km: str, kind_en: str) -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        f"អនុវត្តរូបមន្តផលបូកស៊ីកម៉ា ({kind_km}) ដើម្បីគណនាផលបូកកំណត់ដោយផ្ទាល់។",
        f"Apply the closed-form sigma sum formula ({kind_en}) to evaluate the finite sum.",
    )


def seq_sigma_expand_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "ជំនួសតម្លៃសន្ទស្សន៍ពីគោលក្រោមដល់គោលលើ ដើម្បីពន្លាតតួនីមួយៗ រួចបូកបញ្ចូលគ្នា។",
        "Substitute each index from the lower bound to the upper bound, expand every term, and add them.",
    )


def seq_arith_un_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "អនុវត្តរូបមន្តតួទូទៅនៃស្វ៊ីតនព្វន្ត៖ u_n = u₁ + (n - 1)d។",
        "Apply the arithmetic sequence general-term formula: u_n = u₁ + (n − 1)d.",
    )


def seq_arith_sn_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "អនុវត្តរូបមន្តផលបូក n តួដំបូងនៃស្វ៊ីតនព្វន្ត៖ S_n = (n/2)(u₁ + u_n) = (n/2)[2u₁ + (n - 1)d]។",
        "Apply the arithmetic partial sum formula: S_n = (n/2)(u₁ + u_n) = (n/2)[2u₁ + (n − 1)d].",
    )


def seq_geom_un_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "អនុវត្តរូបមន្តតួទូទៅនៃស្វ៊ីតធរណីមាត្រ៖ u_n = u₁ · q^(n - 1)។",
        "Apply the geometric sequence general-term formula: u_n = u₁ · q^(n − 1).",
    )


def seq_geom_sn_explanation(is_q_one: bool) -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    if is_q_one:
        return (
            "ចំពោះករណីពិសេស q = 1 គ្រប់តួស្មើគ្នានឹង u₁ ដូច្នេះ S_n = n · u₁។",
            "In the special case q = 1, every term equals u₁, so S_n = n · u₁.",
        )
    return (
        "អនុវត្តរូបមន្តផលបូក n តួដំបូងនៃស្វ៊ីតធរណីមាត្រ (q ≠ 1)៖ S_n = u₁ · (1 - qⁿ) / (1 - q)។",
        "Apply the geometric partial sum formula (q ≠ 1): S_n = u₁ · (1 − qⁿ) / (1 − q).",
    )


# TODO: Needs MoEYS verification
UNSUPPORTED_SEQUENCE_KM = (
    "ទម្រង់ស្វ៊ីត ឬផលបូកស៊ីកម៉ានេះមិនទាន់គាំទ្រទេ (គាំទ្រផលបូកកំណត់ ស្វ៊ីតនព្វន្ត និងស្វ៊ីតធរណីមាត្រ)។"
)
UNSUPPORTED_SEQUENCE_EN = (
    "This sequence or summation form is not supported yet (finite sigma sums, arithmetic, and geometric sequences are supported)."
)


# ---------------------------------------------------------------------------
# Wave 2 — Pure MoEYS BacII Upgrades (Trig Eq, ODEs, Exp/Log, Complex Numbers)
# ---------------------------------------------------------------------------

def trig_double_angle_explanation(identity_label: str) -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        f"ប្រើរូបមន្តមុំឌុប {identity_label} ដើម្បីបម្លែងឱ្យមានមុំដូចគ្នា រួចដាក់ជាផលគុណកត្តា ឬដោះស្រាយសមីការដឺក្រេទី ២។",
        f"Apply the double-angle identity {identity_label} to unify the angle, then factor or solve the quadratic.",
    )


def trig_cofunction_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "ប្រើរូបមន្តមុំបំពេញ cos(α) = sin(π/2 - α) ដើម្បីបម្លែងសមីការទៅជារាង sin(A) = sin(B)។",
        "Apply the co-function identity cos(α) = sin(π/2 − α) to rewrite as sin(A) = sin(B).",
    )


def trig_linear_ab_explanation(r_tex: str) -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        f"ចែកអង្គទាំងពីរនឹង R = √(a² + b²) = {r_tex} ដើម្បីបម្លែង a·sin(u) + b·cos(u) = c ទៅជា sin(u ± α) = c/R។",
        f"Divide both sides by R = √(a² + b²) = {r_tex} to rewrite a·sin(u) + b·cos(u) = c as sin(u ± α) = c/R.",
    )


def trig_sum_to_product_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "អនុវត្តរូបមន្តបម្លែងផលបូក/ផលដកទៅជាផលគុណ រួចឱ្យកត្តានីមួយៗស្មើ 0។",
        "Apply the sum-to-product identity and set each trigonometric factor equal to 0.",
    )


def ode_homogeneous_part_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "ដោះស្រាយសមីការអូម៉ូសែនភ្ជាប់ (E₀) ដើម្បីរកចម្លើយទូទៅ y₀។",
        "Solve the associated homogeneous equation (E₀) first to obtain y₀.",
    )


def ode_particular_uc_explanation(form_desc: str) -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        f"រកចម្លើយពិសេស y_p តាមវិធីមេគុណមិនកំណត់ ({form_desc}) រួចជំនួសចូលសមីការដើម្បីផ្ទឹមមេគុណ។",
        f"Find a particular solution y_p using undetermined coefficients ({form_desc}) and match coefficients.",
    )


def ode_general_sum_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "ចម្លើយទូទៅនៃសមីការឌីផេរ៉ង់ស្យែលមិនអូម៉ូសែនគឺ y = y₀ + y_p។",
        "The general solution of the non-homogeneous ODE is y = y₀ + y_p.",
    )


def ode_ivp_sub_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "ជំនួសលក្ខខណ្ឌដើមចូលក្នុងចម្លើយទូទៅ (និង y' បើជាលំដាប់ទី ២) ដើម្បីកំណត់តម្លៃថេរ រួចទាញរកចម្លើយពិសេស។",
        "Substitute the initial condition(s) into the general solution (and y' for 2nd-order) to find the constants.",
    )


def exp_shifted_rewrite_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "ប្រើលក្ខណៈស្វ័យគុណ a^(x+k) = a^k · a^x ដើម្បីបម្លែងទៅជាសមីការដឺក្រេទី ២ តាម t = a^x (t > 0)។",
        "Rewrite using a^(x+k) = a^k · a^x so the equation becomes quadratic in t = a^x (t > 0).",
    )


def exp_diff_base_ln_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "ដោយគោលទាំងពីរខុសគ្នា និងវិជ្ជមាន បំពាក់ ln ទាំងសងខាងដើម្បីទម្លាក់ស្វ័យគុណ រួចដោះស្រាយរក x។",
        "Since the two positive bases differ, apply ln to both sides to bring down the exponents and solve for x.",
    )


def exp_quad_ineq_sub_explanation(base_tex: str) -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        f"តាង t = {base_tex} (t > 0) ដោះស្រាយវិសមីការដឺក្រេទី ២ តាម t រួចប្រសព្វនឹងលក្ខខណ្ឌ t > 0។",
        f"Substitute t = {base_tex} (t > 0), solve the quadratic inequality in t, and intersect with t > 0.",
    )


def log_change_base_explanation(base_tex: str) -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        f"ប្រើរូបមន្តប្ដូរគោល log_(a^k)(u) = (1/k) log_a(u) ដើម្បីឱ្យមានគោលដូចគ្នា {base_tex}។",
        f"Apply the change-of-base identity log_(a^k)(u) = (1/k) log_a(u) to unify all logarithms to base {base_tex}.",
    )


def log_quad_ineq_sub_explanation(log_tex: str) -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        f"តាង t = {log_tex} ដោះស្រាយវិសមីការដឺក្រេទី ២ តាម t រួចបម្លែងត្រឡប់ទៅរក x និងប្រសព្វនឹងលក្ខខណ្ឌ x > 0។",
        f"Substitute t = {log_tex}, solve the quadratic inequality in t, convert back to x, and intersect with x > 0.",
    )


def complex_sqrt_system_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "តាង z = x + yi (x, y ∈ ℝ) ជាឫសការ៉េនៃ a + bi នោះយើងបានប្រព័ន្ធ x² - y² = a, x² + y² = √(a² + b²), និង 2xy = b។",
        "Let z = x + yi (x, y ∈ ℝ) be a square root of a + bi to form the MoEYS system x² − y² = a, x² + y² = |a + bi|, 2xy = b.",
    )


def complex_sqrt_signs_explanation(b_pos: bool) -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    if b_pos:
        return (
            "ដោយ 2xy = b > 0 នោះ x និង y មានសញ្ញាដូចគ្នា ដូច្នេះទាញបានឫសការ៉េទាំងពីរ។",
            "Since 2xy = b > 0, x and y have the same sign, giving both complex square roots.",
        )
    return (
        "ដោយ 2xy = b < 0 នោះ x និង y មានសញ្ញាផ្ទុយគ្នា ដូច្នេះទាញបានឫសការ៉េទាំងពីរ។",
        "Since 2xy = b < 0, x and y have opposite signs, giving both complex square roots.",
    )


def complex_conj_eq_setup_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "តាង z = x + yi ⇒ z̄ = x - yi (x, y ∈ ℝ) ជំនួសចូលសមីការ រួចផ្ទឹមផ្នែកពិត និងផ្នែកនិម្មិត។",
        "Let z = x + yi ⇒ z̄ = x − yi (x, y ∈ ℝ), substitute into the equation, and equate real and imaginary parts.",
    )


# ---------------------------------------------------------------------------
# Batch 5A — Conic Sections (Grade 12 MoEYS)
# ---------------------------------------------------------------------------

def conic_given_explanation(conic_name_km: str, conic_name_en: str) -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        f"សមីការដែលបានឱ្យជាសមីការនៃ{conic_name_km}។ យើងបម្លែងទៅជាទម្រង់ស្តង់ដា ដើម្បីទាញរកធាតុសំខាន់ៗ។",
        f"The given equation represents a {conic_name_en}. Convert to standard canonical form to read off its geometric elements.",
    )


def conic_group_complete_square_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "ផ្ដុំតួតាម x និងតាម y ទាញមេគុណរួម រួចបំពេញជាការ៉េ (a ± b)² ដើម្បីបង្កើតទម្រង់ស្តង់ដា។",
        "Group x and y terms, factor out leading coefficients, and complete the square to obtain canonical form.",
    )


def conic_standard_form_explanation(conic_name_km: str, conic_name_en: str) -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        f"ចែកអង្គទាំងពីរនឹងអង្គខាងស្តាំដើម្បីទទួលបានសមីការទម្រង់ស្តង់ដានៃ{conic_name_km}។",
        f"Divide both sides by the right-hand constant to get the standard canonical equation of the {conic_name_en}.",
    )


def conic_parabola_params_explanation(is_horizontal: bool) -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    if is_horizontal:
        return (
            "ផ្ទឹមនឹងទម្រង់ស្តង់ដា (y - k)² = 4p(x - h) ដើម្បីរកកំពូល S(h, k), ប៉ារ៉ាម៉ែត្រ p, កំណុំ F(h + p, k), បន្ទាត់ប្រាប់ទិស x = h - p និងអ័ក្សឆ្លុះ y = k។",
            "Compare with (y − k)² = 4p(x − h) to extract vertex S(h, k), parameter p, focus F(h + p, k), directrix x = h − p, and axis y = k.",
        )
    return (
        "ផ្ទឹមនឹងទម្រង់ស្តង់ដា (x - h)² = 4p(y - k) ដើម្បីរកកំពូល S(h, k), ប៉ារ៉ាម៉ែត្រ p, កំណុំ F(h, k + p), បន្ទាត់ប្រាប់ទិស y = k - p និងអ័ក្សឆ្លុះ x = h។",
        "Compare with (x − h)² = 4p(y − k) to extract vertex S(h, k), parameter p, focus F(h, k + p), directrix y = k − p, and axis x = h.",
    )


def conic_ellipse_params_explanation(is_horizontal: bool) -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    axis_km = "អ័ក្សធំស្របអ័ក្ស Ox" if is_horizontal else "អ័ក្សធំស្របអ័ក្ស Oy"
    axis_en = "horizontal major axis (parallel to Ox)" if is_horizontal else "vertical major axis (parallel to Oy)"
    return (
        f"ដោយ {axis_km} យើងទាញបានផ្ចិត I(h, k), a, b និងគណនា c = √(a² - b²) និងអ៊ិចសង់ទ្រីស៊ីតេ e = c/a។",
        f"With a {axis_en}, extract center I(h, k), semi-axes a and b, focal distance c = √(a² − b²), and eccentricity e = c/a.",
    )


def conic_hyperbola_params_explanation(is_horizontal: bool) -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    axis_km = "អ័ក្សពិតស្របអ័ក្ស Ox" if is_horizontal else "អ័ក្សពិតស្របអ័ក្ស Oy"
    axis_en = "horizontal transverse axis" if is_horizontal else "vertical transverse axis"
    return (
        f"ដោយ {axis_km} យើងទាញបានផ្ចិត I(h, k), a, b គណនា c = √(a² + b²), អ៊ិចសង់ទ្រីស៊ីតេ e = c/a និងសមីការអាស៊ីមតូត។",
        f"With a {axis_en}, extract center I(h, k), a and b, compute c = √(a² + b²), eccentricity e = c/a, and asymptotes.",
    )


def conic_circle_params_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "ផ្ទឹមនឹងទម្រង់ស្តង់ដា (x - h)² + (y - k)² = R² ដើម្បីទាញរកផ្ចិត I(h, k) និងកាំ R = √(R²) > 0។",
        "Compare with (x − h)² + (y − k)² = R² to extract center I(h, k) and radius R > 0.",
    )


# TODO: Needs MoEYS verification
UNSUPPORTED_CONIC_KM = (
    "សមីការកោនិចនេះមិនទាន់គាំទ្រ ឬមានតួ xy បង្វិល។ សូមបញ្ចូលសមីការប៉ារ៉ាបូល អេលីប អ៊ីពែបូល ឬរង្វង់ស្របអ័ក្ស។"
)
UNSUPPORTED_CONIC_EN = (
    "This conic equation is not supported (or contains a rotated xy term). Enter an axis-aligned parabola, ellipse, hyperbola, or circle."
)
UNSUPPORTED_CONIC_CIRCLE_EMPTY_KM = (
    "សមីការនេះមិនមែនជារង្វង់ទេ ព្រោះអង្គខាងស្តាំ R² ≤ 0 (ជាសំណុំទទេ ∅ ឬចំណុចតែមួយ)។"
)
UNSUPPORTED_CONIC_CIRCLE_EMPTY_EN = (
    "This equation is not a valid circle because R² ≤ 0 (empty set or a single degenerate point)."
)
UNSUPPORTED_CONIC_ELLIPSE_EMPTY_KM = (
    "សមីការនេះមិនមែនជាអេលីបទេ ព្រោះអង្គខាងស្តាំ ≤ 0 (ជាសំណុំទទេ ∅ ឬចំណុចតែមួយ)។"
)
UNSUPPORTED_CONIC_ELLIPSE_EMPTY_EN = (
    "This equation is not a valid ellipse because the right-hand side is ≤ 0 (empty set or single degenerate point)."
)
UNSUPPORTED_CONIC_HYPERBOLA_DEGEN_KM = (
    "សមីការនេះជាអ៊ីពែបូលបាក់ទ្រង់ទ្រាយ (បន្ទាត់ប្រសព្វពីរ) ព្រោះអង្គខាងស្តាំស្មើ 0។"
)
UNSUPPORTED_CONIC_HYPERBOLA_DEGEN_EN = (
    "This equation is a degenerate hyperbola (a pair of intersecting lines) because the right-hand side equals 0."
)


# ---------------------------------------------------------------------------
# Batch 5A — 3D Vectors & Space Geometry (Grade 12 MoEYS)
# ---------------------------------------------------------------------------

def vec3d_dot_formula_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "ផលគុណស្កាលែនៃវ៉ិចទ័រពីរក្នុងលំហគឺ u⃗·v⃗ = x₁x₂ + y₁y₂ + z₁z₂។ បើលទ្ធផលស្មើ 0 នោះវ៉ិចទ័រទាំងពីរកែងគ្នា (u⃗ ⊥ v⃗)។",
        "The 3D dot product is u·v = x₁x₂ + y₁y₂ + z₁z₂. If the result is 0, the vectors are perpendicular (u ⊥ v).",
    )


def vec3d_cross_formula_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "គណនាផលគុណវ៉ិចទ័រ u⃗ × v⃗ តាមដេទែមីណង់លំដាប់ ២×២ ទាំងបីកូអរដោនេ។",
        "Compute the cross product u × v using the three 2×2 minor determinants.",
    )


def vec3d_magnitude_formula_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "ប្រវែង (ណម) នៃវ៉ិចទ័រ u⃗ = (a, b, c) គឺ ‖u⃗‖ = √(a² + b² + c²)។",
        "The magnitude (norm) of u = (a, b, c) is ‖u‖ = √(a² + b² + c²).",
    )


def vec3d_angle_formula_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "គណនាមុំ θ រវាងវ៉ិចទ័រពីរមិនសូន្យតាមរូបមន្ត cos θ = (u⃗·v⃗) / (‖u⃗‖‖v⃗‖) រួចទាញរក θ ∈ [0, π]។",
        "Compute the angle θ between two non-zero vectors via cos θ = (u·v)/(‖u‖‖v‖) and deduce θ ∈ [0, π].",
    )


def vec3d_vectors_from_points_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "គណនាកូអរដោនេវ៉ិចទ័រ AB→ = (x_B - x_A, y_B - y_A, z_B - z_A) និង AC→ = (x_C - x_A, y_C - y_A, z_C - z_A)។",
        "Compute direction vectors AB = B − A and AC = C − A by subtracting coordinates.",
    )


def vec3d_triangle_area_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "ក្រឡាផ្ទៃត្រីកោណ ABC ស្មើពាក់កណ្តាលណមនៃផលគុណវ៉ិចទ័រ៖ S_ABC = (1/2)‖AB→ × AC→‖។",
        "The area of triangle ABC equals half the magnitude of the cross product: S_ABC = (1/2)‖AB × AC‖.",
    )


def vec3d_plane_point_normal_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "ប្លង់ (P) កាត់តាមចំណុច M(x₀, y₀, z₀) និងមានវ៉ិចទ័រណរម៉ាល់ n⃗ = (a, b, c) មានសមីការ a(x - x₀) + b(y - y₀) + c(z - z₀) = 0។",
        "A plane through M(x₀, y₀, z₀) with normal n = (a, b, c) has equation a(x − x₀) + b(y − y₀) + c(z − z₀) = 0.",
    )


def vec3d_plane_gcd_simplify_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "សម្រួលវ៉ិចទ័រណរម៉ាល់ ឬសមីការប្លង់ដោយចែកនឹងតួចែករួមធំបំផុត ដើម្បីបានទម្រង់ ax + by + cz + d = 0 ស្អាតបំផុត។",
        "Simplify the normal vector or plane equation by dividing out the GCD to obtain the cleanest ax + by + cz + d = 0 form.",
    )


def vec3d_distance_formula_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "ចម្ងាយពីចំណុច M(x₀, y₀, z₀) ទៅប្លង់ (P): ax + by + cz + d = 0 គឺ d(M, (P)) = |ax₀ + by₀ + cz₀ + d| / √(a² + b² + c²)។",
        "The distance from M(x₀, y₀, z₀) to plane ax + by + cz + d = 0 is |ax₀ + by₀ + cz₀ + d| / √(a² + b² + c²).",
    )


# TODO: Needs MoEYS verification
UNSUPPORTED_VEC3D_KM = (
    "ទម្រង់លំហាត់វ៉ិចទ័រ ឬធរណីមាត្រក្នុងលំហនេះមិនទាន់គាំទ្រទេ។ សូមសាកល្បង u⃗·v⃗, u⃗×v⃗, ‖u⃗‖, ∠, S_ABC, សមីការប្លង់ ឬ d(M, P)។"
)
UNSUPPORTED_VEC3D_EN = (
    "This 3D vector or space geometry format is not supported yet. Try dot/cross product, magnitude, angle, triangle area, plane equation, or point-to-plane distance."
)
UNSUPPORTED_VEC3D_ZERO_VECTOR_KM = (
    "មិនអាចគណនាបានទេ ព្រោះមានវ៉ិចទ័រសូន្យ 0⃗ = (0, 0, 0)។"
)
UNSUPPORTED_VEC3D_ZERO_VECTOR_EN = (
    "Cannot compute with a zero vector (0, 0, 0)."
)
UNSUPPORTED_VEC3D_COLLINEAR_PLANE_KM = (
    "ចំណុចទាំងបីរត់ត្រង់គ្នា (AB→ × AC→ = 0⃗) ដូច្នេះមិនអាចកំណត់សមីការប្លង់តែមួយបានទេ។"
)
UNSUPPORTED_VEC3D_COLLINEAR_PLANE_EN = (
    "The three points are collinear (AB × AC = 0), so they do not determine a unique plane."
)
UNSUPPORTED_VEC3D_DIM_MISMATCH_KM = (
    "វិមាត្រនៃចំណុច ឬវ៉ិចទ័រមិនត្រូវគ្នាទេ (មិនអាចលាយ 2D និង 3D ក្នុងលំហាត់តែមួយបានឡើយ)។"
)
UNSUPPORTED_VEC3D_DIM_MISMATCH_EN = (
    "Point/vector dimensions do not match (cannot mix 2D and 3D coordinates in the same problem)."
)
UNSUPPORTED_VEC3D_CROSS_2D_KM = (
    "ផលគុណវ៉ិចទ័រ (u⃗ × v⃗) កំណត់សម្រាប់តែវ៉ិចទ័រក្នុងលំហ 3D ប៉ុណ្ណោះ។"
)
UNSUPPORTED_VEC3D_CROSS_2D_EN = (
    "Cross product (u × v) is only defined for 3D vectors."
)


def vec3d_missing_label_error(label: str) -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        f"រកមិនឃើញនិយមន័យនៃចំណុច ឬវ៉ិចទ័រ '{label}' ក្នុងប្រធានលំហាត់ទេ។",
        f"Point or vector '{label}' is not defined in the problem.",
    )


def vec3d_linear_comb_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "គុណចំនួនពិតនឹងកូអរដោនេនីមួយៗនៃវ៉ិចទ័រ រួចបូក ឬដកតាមអ័ក្សរៀងគ្នា។",
        "Multiply each vector component by its scalar coefficient, then add or subtract component-wise.",
    )


def vec3d_midpoint_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "កូអរដោនេចំណុចកណ្តាលនៃអង្កត់ AB គឺមធ្យមភាគនៃកូអរដោនេចំណុចចុងទាំងពីរ។",
        "The midpoint of segment AB is the average of the coordinates of endpoints A and B.",
    )


def vec3d_parallelogram_vertex_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "ក្នុងប្រលេឡូក្រាម ABCD គេមានជ្រុងឈមស្រប និងស្មើគ្នា នោះ AB→ = DC→។",
        "In parallelogram ABCD, opposite directed sides are equal: AB = DC.",
    )


def vec3d_right_triangle_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "ត្រីកោណកែងត្រង់កំពូលមួយ លុះត្រាតែផលគុណស្កាលែនៃវ៉ិចទ័រជ្រុងទាំងពីរចេញពីកំពូលនោះស្មើ 0។",
        "A triangle is right-angled at a vertex if and only if the dot product of the two edge vectors from that vertex is 0.",
    )


def vec3d_collinear_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "ចំណុចបី A, B, C រត់ត្រង់ជួរ លុះត្រាតែវ៉ិចទ័រ AB→ និង AC→ សមាមាត្រគ្នា (ឬ AB→ × AC→ = 0⃗ ក្នុងលំហ 3D)។",
        "Three points A, B, C are collinear if and only if AB and AC are parallel (AB × AC = 0 in 3D).",
    )


def vec3d_parallelogram_area_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "ក្រឡាផ្ទៃប្រលេឡូក្រាមស្មើណមនៃផលគុណវ៉ិចទ័រនៃជ្រុងជាប់គ្នាពីរ៖ S = ‖AB→ × AD→‖។",
        "The area of a parallelogram equals the magnitude of the cross product of two adjacent side vectors.",
    )


UNSUPPORTED_VEC3D_ONLY_3D_KM = (
    "ប្រមាណវិធីធរណីមាត្រក្នុងលំហនេះកំណត់សម្រាប់តែវិមាត្រ 3D ប៉ុណ្ណោះ។"
)
UNSUPPORTED_VEC3D_ONLY_3D_EN = (
    "This space geometry operation is only defined in 3D."
)
UNSUPPORTED_VEC3D_INVALID_RADIUS_KM = (
    "កាំស្វ៊ែរ R ត្រូវតែជាចំនួនពិតវិជ្ជមានដាច់ខាត (R > 0)។"
)
UNSUPPORTED_VEC3D_INVALID_RADIUS_EN = (
    "Sphere radius R must be strictly positive (R > 0)."
)


def vec3d_line_equation_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "បន្ទាត់កាត់តាមចំណុច M(x₀, y₀, z₀) និងមានវ៉ិចទ័រប្រាប់ទិស u⃗ = (a, b, c) មានសមីការប៉ារ៉ាម៉ែត្រ x = x₀ + at, y = y₀ + bt, z = z₀ + ct (t ∈ ℝ)។",
        "A line through M(x₀, y₀, z₀) with direction vector u = (a, b, c) has parametric equations x = x₀ + at, y = y₀ + bt, z = z₀ + ct (t ∈ ℝ).",
    )


def vec3d_sphere_equation_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "ស្វ៊ែរ (S) ផ្ចិត I(a, b, c) កាំ R > 0 មានសមីការស្តង់ដា (x - a)² + (y - b)² + (z - c)² = R²។",
        "A sphere (S) with center I(a, b, c) and radius R > 0 has standard equation (x - a)² + (y - b)² + (z - c)² = R².",
    )


UNSUPPORTED_VEC3D_DEGENERATE_TRIANGLE_KM = (
    "បីចំណុចនេះរត់ត្រង់ជួរ ឬត្រួតស៊ីគ្នា មិនអាចបង្កើតជាត្រីកោណបានទេ។"
)
UNSUPPORTED_VEC3D_DEGENERATE_TRIANGLE_EN = (
    "These 3 points are collinear or coincident and do not form a non-degenerate triangle."
)


def vec3d_triangle_type_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "ប្រៀបធៀបប្រវែងជ្រុងទាំង ៣ (AB, AC, BC) និងផលគុណស្កាលែ ដើម្បីកំណត់ប្រភេទត្រីកោណ (សម័ង្ស, សមបាត, កែងសមបាត, កែង ឬសាមញ្ញ)។",
        "Compare all 3 side lengths (AB, AC, BC) and dot products to classify the triangle (equilateral, isosceles, right-isosceles, right, or scalene).",
    )


def vec3d_coplanar_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "បួនចំណុច A, B, C, D នៅក្នុងប្លង់តែមួយ លុះត្រាតែផលគុណចម្រុះ (AB × AC) · AD = 0។",
        "Four points A, B, C, D are coplanar if and only if the scalar triple product (AB × AC) · AD = 0.",
    )


def vec3d_tetrahedron_volume_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "មាឌតេត្រាអែត ABCD ស្មើនឹង V = (1/6)|(AB × AC) · AD| ឯកតាមាឌ។",
        "The volume of tetrahedron ABCD is V = (1/6)|(AB × AC) · AD| cubic units.",
    )


def vec3d_quadrilateral_type_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "ចតុកោណ ABCD ជាប្រលេឡូក្រាម លុះត្រាតែ AB = DC; បន្ថែម AB · AD = 0 បានចតុកោណកែង, AB = AD បានចតុកោណស្មើ, និងទាំងពីរបានការេ។",
        "Quadrilateral ABCD is a parallelogram iff AB = DC; adding AB · AD = 0 gives a rectangle, AB = AD gives a rhombus, and both give a square.",
    )


def vec3d_unit_vector_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "វ៉ិចទ័រឯកតាមានទិសដៅដូចវ៉ិចទ័រដើម និងមានណមស្មើ 1 ដោយចែកវ៉ិចទ័រនឹងណមរបស់វា û = u / ||u|| (u ≠ 0)។",
        "The unit vector shares the same direction with norm 1, computed by dividing the vector by its magnitude: û = u / ||u|| (u ≠ 0).",
    )


def vec3d_scalar_triple_product_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "ផលគុណចម្រុះនៃបីវ៉ិចទ័រគឺ [u, v, w] = (u × v) · w ដែលស្មើនឹងដេទែមីណង់នៃកូអរដោនេវ៉ិចទ័រទាំងបី។",
        "The scalar triple product [u, v, w] = (u × v) · w equals the 3×3 determinant of the three vectors.",
    )


def vec3d_parallelepiped_volume_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "មាឌប្រលេឡេពីប៉ែតដែលបង្កើតដោយបីវ៉ិចទ័រគឺ V = |(u × v) · w| ឯកតាមាឌ។",
        "The volume of the parallelepiped spanned by three vectors is V = |(u × v) · w| cubic units.",
    )


def vec3d_plane_relation_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "ប្រៀបធៀបវ៉ិចទ័រណរម៉ាល់ n₁ និង n₂៖ បើ n₁ × n₂ = 0 ប្លង់ស្របគ្នា (ឬត្រួតស៊ីគ្នា); បើ n₁ · n₂ = 0 ប្លង់កែងគ្នា។",
        "Compare plane normals n₁ and n₂: if n₁ × n₂ = 0 the planes are parallel (or coincident); if n₁ · n₂ = 0 they are perpendicular.",
    )


def vec3d_point_to_line_distance_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "ចម្ងាយពីចំណុច M ទៅបន្ទាត់ (d) កាត់តាម A និងមានវ៉ិចទ័រប្រាប់ទិស u គឺ d(M, d) = ||AM × u|| / ||u||។",
        "The distance from point M to line (d) through A with direction u is d(M, d) = ||AM × u|| / ||u||.",
    )


def vec3d_parallel_planes_distance_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "សម្រាប់ប្លង់ស្របគ្នាពីរ ax + by + cz + d₁ = 0 និង ax + by + cz + d₂ = 0 ចម្ងាយរវាងវាគឺ d = |d₁ - d₂| / √(a² + b² + c²)។",
        "For two parallel planes ax + by + cz + d₁ = 0 and ax + by + cz + d₂ = 0, the distance is d = |d₁ - d₂| / √(a² + b² + c²).",
    )


def vec3d_line_plane_intersection_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "ជំនួសសមីការប៉ារ៉ាម៉ែត្រនៃបន្ទាត់ (d) ទៅក្នុងសមីការប្លង់ (P) ដើម្បីរក t; បើ n · u = 0 បន្ទាត់ស្រប ឬស្ថិតក្នុងប្លង់។",
        "Substitute the parametric equations of line (d) into plane (P) to solve for t; if n · u = 0 the line is parallel to or contained in the plane.",
    )


# ---------------------------------------------------------------------------
# Batch 5B — Formula Probability (Grade 11–12 MoEYS & BacII)
# ---------------------------------------------------------------------------

def prob_given_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "សរសេរឡើងវិញនូវទិន្នន័យប្រូបាប៊ីលីតេដែលគេបានឱ្យក្នុងប្រធានលំហាត់។",
        "Restate the given probability values or expression from the problem.",
    )


def prob_combinatorial_count_explanation(is_sample_space: bool = False) -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    if is_sample_space:
        return (
            "គណនាចំនួនករណីអាចកើតទាំងអស់ n(Ω) ដោយប្រើរូបមន្តបន្សំ Cₙᵏ, ចម្លាស់ Aₙᵏ ឬហ្វាក់តូរីយ៉ែល n!។",
            "Compute the total number of possible outcomes n(Ω) using C(n,k), A(n,k), or factorials.",
        )
    return (
        "គណនាចំនួនករណីស្រប n(A) នៃព្រឹត្តិការណ៍ដោយប្រើរូបមន្តបន្សំ Cₙᵏ, ចម្លាស់ Aₙᵏ ឬហ្វាក់តូរីយ៉ែល n!។",
        "Compute the number of favorable outcomes n(A) using C(n,k), A(n,k), or factorials.",
    )


def prob_classical_formula_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "តាមនិយមន័យប្រូបាប៊ីលីតេបុរាណ P(A) = n(A) / n(Ω) ដែល n(Ω) > 0។",
        "By the classical probability definition, P(A) = n(A) / n(Ω) where n(Ω) > 0.",
    )


def prob_simplify_fraction_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "ជំនួសតម្លៃរួចសម្រួលប្រភាគឱ្យទៅជាប្រភាគមិនអាចសម្រួលបាន។",
        "Substitute the exact values and reduce the fraction to lowest terms.",
    )


def prob_complement_formula_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "ប្រូបាប៊ីលីតេនៃព្រឹត្តិការណ៍ផ្ទុយ Ā គឺ P(Ā) = 1 - P(A)។",
        "The probability of the complementary event Ā is P(Ā) = 1 − P(A).",
    )


def prob_union_formula_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "ប្រើរូបមន្តប្រជុំព្រឹត្តិការណ៍ពីរ៖ P(A ∪ B) = P(A) + P(B) - P(A ∩ B)។",
        "Apply the addition rule for two events: P(A ∪ B) = P(A) + P(B) − P(A ∩ B).",
    )


def prob_intersection_from_union_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "ទាញរកប្រូបាប៊ីលីតេប្រសព្វពីរូបមន្តប្រជុំ៖ P(A ∩ B) = P(A) + P(B) - P(A ∪ B)។",
        "Rearrange the union rule to solve for the intersection: P(A ∩ B) = P(A) + P(B) − P(A ∪ B).",
    )


def prob_conditional_condition_explanation(cond_event: str) -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        f"ពិនិត្យលក្ខខណ្ឌ P({cond_event}) > 0 ដើម្បីឱ្យប្រូបាប៊ីលីតេមានលក្ខខណ្ឌកំណត់បាន។",
        f"Verify P({cond_event}) > 0 so the conditional probability is well-defined.",
    )


def prob_conditional_formula_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "តាមរូបមន្តប្រូបាប៊ីលីតេមានលក្ខខណ្ឌ៖ P(A | B) = P(A ∩ B) / P(B)។",
        "Apply the conditional probability formula: P(A | B) = P(A ∩ B) / P(B).",
    )


def prob_product_rule_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "តាមរូបមន្តផលគុណប្រូបាប៊ីលីតេ៖ P(A ∩ B) = P(B) · P(A | B)។",
        "Apply the product rule: P(A ∩ B) = P(B) · P(A | B).",
    )


def prob_total_formula_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "អនុវត្តរូបមន្តប្រូបាប៊ីលីតេសរុបដោយបំបែកតាមព្រឹត្តិការណ៍ A និង Ā៖ P(B) = P(A)P(B|A) + P(Ā)P(B|Ā)។",
        "Apply the Law of Total Probability over A and Ā: P(B) = P(A)P(B|A) + P(Ā)P(B|Ā).",
    )


def prob_bayes_formula_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "អនុវត្តរូបមន្តបៃយ៉េស (Bayes)៖ P(A | B) = [P(A) · P(B | A)] / P(B)។",
        "Apply Bayes' theorem: P(A | B) = [P(A) · P(B | A)] / P(B).",
    )


def prob_binomial_params_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "កំណត់ប៉ារ៉ាម៉ែត្រនៃបំណែងចែកទ្វេធា X ~ B(n, p)៖ ចំនួនសាកល្បង n, ប្រូបាប៊ីលីតេជោគជ័យ p និង q = 1 - p។",
        "Identify the binomial parameters X ~ B(n, p): number of trials n, success probability p, and failure probability q = 1 − p.",
    )


def prob_binomial_formula_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "តាមរូបមន្តបំណែងចែកទ្វេធា (Bernoulli/Binomial)៖ P(X = k) = Cₙᵏ pᵏ (1 - p)ⁿ⁻ᵏ។",
        "Use the binomial probability formula: P(X = k) = C(n, k) p^k (1 − p)^(n−k).",
    )


def prob_binomial_at_least_one_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "ប្រើព្រឹត្តិការណ៍ផ្ទុយសម្រាប់ «យ៉ាងតិច ១»៖ P(X ≥ 1) = 1 - P(X = 0) = 1 - (1 - p)ⁿ។",
        "Use the complement rule for 'at least one': P(X ≥ 1) = 1 − P(X = 0) = 1 − (1 − p)^n.",
    )


def prob_binomial_cumulative_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "បូកប្រូបាប៊ីលីតេនៃករណីនីមួយៗ P(X = j) ក្នុងចន្លោះដែលសួរ រួចសម្រួលជាប្រភាគច្បាស់លាស់។",
        "Sum the exact binomial probabilities P(X = j) over the required range and simplify.",
    )


# TODO: Needs MoEYS verification
UNSUPPORTED_PROBABILITY_KM = (
    "ទម្រង់លំហាត់ប្រូបាប៊ីលីតេនេះមិនទាន់គាំទ្រទេ។ សូមសាកល្បង P(A) ជាបន្សំ, P(Ā), P(A∪B), P(A|B), Bayes ឬ X ~ B(n, p)។"
)
UNSUPPORTED_PROBABILITY_EN = (
    "This probability problem format is not supported yet. Try combinatorial P(A), complement, union/intersection, conditional/Bayes, or binomial X ~ B(n, p)."
)
UNSUPPORTED_PROB_RANGE_KM = (
    "លក្ខខណ្ឌប្រូបាប៊ីលីតេមិនត្រឹមត្រូវ៖ តម្លៃប្រូបាប៊ីលីតេត្រូវតែស្ថិតក្នុងចន្លោះ 0 ≤ P ≤ 1។"
)
UNSUPPORTED_PROB_RANGE_EN = (
    "Invalid probability domain: every probability must satisfy 0 ≤ P ≤ 1."
)
UNSUPPORTED_PROB_COMB_DOMAIN_KM = (
    "លក្ខខណ្ឌបន្សំ/ចម្លាស់មិនត្រឹមត្រូវ៖ ត្រូវតែ 0 ≤ k ≤ n ហើយ n(Ω) > 0។"
)
UNSUPPORTED_PROB_COMB_DOMAIN_EN = (
    "Invalid combinatorics domain: must satisfy 0 ≤ k ≤ n and n(Ω) > 0."
)
UNSUPPORTED_PROB_ZERO_DENOM_KM = (
    "លក្ខខណ្ឌមិនត្រឹមត្រូវ៖ ប្រូបាប៊ីលីតេភាគបែងស្មើ 0 មិនអាចចែកនឹង 0 បានទេ។"
)
UNSUPPORTED_PROB_ZERO_DENOM_EN = (
    "Invalid condition: the conditioning event has probability 0 (division by zero)."
)
UNSUPPORTED_PROB_INCONSISTENT_KM = (
    "ទិន្នន័យប្រូបាប៊ីលីតេមិនស៊ីគ្នាទេ (ឧ. P(A ∩ B) > P(A), P(A ∩ B) > P(B) ឬ P(A ∪ B) មិនស្ថិតក្នុង [max(P(A), P(B)), 1])។"
)
UNSUPPORTED_PROB_INCONSISTENT_EN = (
    "Inconsistent probability values (e.g., P(A ∩ B) exceeds P(A) or P(B), or P(A ∪ B) is outside [max(P(A), P(B)), 1])."
)
UNSUPPORTED_PROB_BINOMIAL_DOMAIN_KM = (
    "លក្ខខណ្ឌបំណែងចែកទ្វេធាមិនត្រឹមត្រូវ៖ ត្រូវតែ n ជាចំនួនគត់ធម្មជាតិ (1 ≤ n ≤ 30), 0 ≤ p ≤ 1, 0 ≤ k ≤ n ជាចំនួនគត់ និងផលបូកមិនលើស 10 តួ។"
)
UNSUPPORTED_PROB_BINOMIAL_DOMAIN_EN = (
    "Invalid binomial parameters: require integer n (1 ≤ n ≤ 30), 0 ≤ p ≤ 1, integer 0 ≤ k ≤ n, and at most 10 summed terms."
)


# ---------------------------------------------------------------------------
# Batch 5B — Matrices (Grade 11–12 MoEYS / Foundation)
# ---------------------------------------------------------------------------

def matrix_given_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "កំណត់ម៉ាទ្រីសដែលគេបានឱ្យក្នុងប្រធានលំហាត់។",
        "State the given matrix or matrices from the problem.",
    )


def matrix_dim_condition_add_explanation(rows: int, cols: int) -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        f"លក្ខខណ្ឌទំហំម៉ាទ្រីស៖ ម៉ាទ្រីសទាំងពីរមានទំហំ {rows}×{cols} ដូចគ្នា ទើបអាចបូក ឬដកធាតុត្រូវគ្នាបាន។",
        f"Dimension condition: both matrices have the same size {rows}×{cols}, so entrywise addition/subtraction is valid.",
    )


def matrix_add_sub_compute_explanation(is_sub: bool) -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    if is_sub:
        return (
            "ដកធាតុដែលនៅទីតាំងដូចគ្នាមួយទល់មួយ រួចសម្រួលតម្លៃនីមួយៗ។",
            "Subtract corresponding entries position by position and simplify.",
        )
    return (
        "បូកធាតុដែលនៅទីតាំងដូចគ្នាមួយទល់មួយ រួចសម្រួលតម្លៃនីមួយៗ។",
        "Add corresponding entries position by position and simplify.",
    )


def matrix_scalar_mul_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "គុណចំនួនថេរ k ជាមួយគ្រប់ធាតុទាំងអស់នៃម៉ាទ្រីស រួចសម្រួល។",
        "Multiply the scalar k into every entry of the matrix and simplify.",
    )


def matrix_dim_condition_mul_explanation(m: int, p: int, n: int) -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        f"លក្ខខណ្ឌទំហំម៉ាទ្រីស៖ ចំនួនជួរឈរនៃ A ({p}) ស្មើចំនួនជួរដេកនៃ B ({p}) ដូច្នេះផលគុណមានទំហំ {m}×{n}។",
        f"Dimension condition: cols(A) = {p} equals rows(B) = {p}, so the product has size {m}×{n}.",
    )


def matrix_mul_compute_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "គុណជួរដេកនៃម៉ាទ្រីសទី ១ ជាមួយជួរឈរនៃម៉ាទ្រីសទី ២ រួចបូកផលគុណនីមួយៗដើម្បីបានធាតុ cᵢⱼ។",
        "Take the dot product of each row of the first matrix with each column of the second matrix.",
    )


def matrix_transpose_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "ប្តូរជួរដេកទៅជាជួរឈរ (និងជួរឈរទៅជាជួរដេក) ដើម្បីបានម៉ាទ្រីសត្រង់ស្ប៉ូសេ Aᵀ។",
        "Swap rows and columns to obtain the transpose matrix A^T.",
    )


def matrix_det_2x2_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "ដេទែមីណង់ម៉ាទ្រីសការ៉េ ២×២ គឺ det(A) = ad - bc (ផលគុណអង្កត់ទ្រូងមេដកអង្កត់ទ្រូងរង)។",
        "For a 2×2 matrix, the determinant is det(A) = ad − bc.",
    )


def matrix_det_3x3_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "ពន្លាតដេទែមីណង់ ៣×៣ តាមជួរដេកទី ១ ដោយប្រើសញ្ញាឆ្លាស់ (+, -, +) និងដេទែមីណង់រង ២×២។",
        "Expand the 3×3 determinant along the first row with alternating signs (+, −, +) and 2×2 minors.",
    )


def matrix_inv_condition_explanation(is_singular: bool) -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    if is_singular:
        return (
            "ដោយ det(A) = 0 នោះម៉ាទ្រីស A មិនមានម៉ាទ្រីសច្រាស A⁻¹ ទេ។",
            "Since det(A) = 0, the matrix A is singular and has no inverse A⁻¹.",
        )
    return (
        "ដោយ det(A) ≠ 0 នោះម៉ាទ្រីស A មានម៉ាទ្រីសច្រាស A⁻¹ តែមួយគត់។",
        "Since det(A) ≠ 0, the matrix A is invertible and has a unique inverse A⁻¹.",
    )


def matrix_inv_2x2_formula_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "ប្រើរូបមន្តម៉ាទ្រីសច្រាស ២×២៖ ប្តូរទីតាំង a និង d, ប្តូរសញ្ញា b និង c រួចគុណនឹង 1 / det(A)។",
        "For a 2×2 inverse, swap a and d, negate b and c, and multiply by 1 / det(A).",
    )


def matrix_inv_3x3_cofactor_explanation() -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        "គណនាម៉ាទ្រីសកូហ្វាក់ទ័រ C ដែល Cᵢⱼ = (-1)ⁱ⁺ʲ Mᵢⱼ រួចយកត្រង់ស្ប៉ូសេ Cᵀ (ម៉ាទ្រីសជាប់) និងគុណនឹង 1/det(A)។",
        "Compute the cofactor matrix C with Cᵢⱼ = (−1)^(i+j) Mᵢⱼ, transpose to get the adjugate C^T, and scale by 1/det(A).",
    )


def matrix_linear_system_explanation(is_singular: bool) -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    if is_singular:
        return (
            "ដោយ det(A) = 0 ម៉ាទ្រីស A គ្មានម៉ាទ្រីសច្រាស ដូច្នេះសមីការ AX = B គ្មានចម្លើយតែមួយទេ។",
            "Since det(A) = 0, A is not invertible, so AX = B does not have a unique solution.",
        )
    return (
        "គុណអង្គទាំងពីរពីខាងឆ្វេងនឹង A⁻¹ ដើម្បីបាន X = A⁻¹B រួចគណនាផលគុណម៉ាទ្រីស។",
        "Left-multiply both sides by A⁻¹ to get X = A⁻¹B, then compute the matrix product.",
    )


# TODO: Needs MoEYS verification
UNSUPPORTED_MATRIX_KM = (
    "ទម្រង់លំហាត់ម៉ាទ្រីសនេះមិនទាន់គាំទ្រទេ។ សូមបញ្ចូលម៉ាទ្រីសទំហំ 1×1 ដល់ 3×3 (បូក ដក គុណ ត្រង់ស្ប៉ូសេ det, A⁻¹ ឬ AX = B)។"
)
UNSUPPORTED_MATRIX_EN = (
    "This matrix problem format is not supported yet. Enter 1×1 to 3×3 matrices for addition, subtraction, multiplication, transpose, determinant, inverse, or AX = B."
)
UNSUPPORTED_MATRIX_DIM_MISMATCH_KM = (
    "លក្ខខណ្ឌទំហំម៉ាទ្រីសមិនត្រឹមត្រូវ៖ ទំហំម៉ាទ្រីសមិនអាចអនុវត្តប្រមាណវិធីនេះបានទេ។"
)
UNSUPPORTED_MATRIX_DIM_MISMATCH_EN = (
    "Matrix dimension condition failed: the matrix dimensions are incompatible for this operation."
)
UNSUPPORTED_MATRIX_NOT_SQUARE_KM = (
    "លក្ខខណ្ឌទំហំម៉ាទ្រីសមិនត្រឹមត្រូវ៖ ប្រមាណវិធីនេះត្រូវការម៉ាទ្រីសការ៉េទំហំ 2×2 ឬ 3×3។"
)
UNSUPPORTED_MATRIX_NOT_SQUARE_EN = (
    "Matrix dimension condition failed: this operation requires a square 2×2 or 3×3 matrix."
)

# TODO: Needs MoEYS verification
MATRIX_INLINE_SAME_DIM_KM = "ព្រោះមានទំហំដូចគ្នា"
MATRIX_INLINE_SAME_DIM_EN = "Same dimensions"


def matrix_inline_mul_dim_note(name_a: str, name_b: str, inner_dim: int) -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        f"ព្រោះជួរឈរ {name_a} = ជួរដេក {name_b} = {inner_dim}",
        f"Since cols({name_a}) = rows({name_b}) = {inner_dim}",
    )


def matrix_dim_mismatch_add_sub(
    rows_a: int, cols_a: int, rows_b: int, cols_b: int
) -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        f"លក្ខខណ្ឌទំហំម៉ាទ្រីសមិនត្រឹមត្រូវ៖ មិនអាចបូក ឬដកម៉ាទ្រីសទំហំ {rows_a}×{cols_a} និង {rows_b}×{cols_b} បានទេ (ត្រូវតែមានទំហំដូចគ្នា)។",
        f"Matrix dimension condition failed: cannot add/subtract a {rows_a}×{cols_a} matrix and a {rows_b}×{cols_b} matrix (sizes must match).",
    )


def matrix_dim_mismatch_mul(
    rows_a: int, cols_a: int, rows_b: int, cols_b: int
) -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        f"លក្ខខណ្ឌទំហំម៉ាទ្រីសមិនត្រឹមត្រូវ៖ មិនអាចគុណម៉ាទ្រីសទំហំ {rows_a}×{cols_a} ជាមួយ {rows_b}×{cols_b} បានទេ (ចំនួនជួរឈរ A ត្រូវស្មើចំនួនជួរដេក B)។",
        f"Matrix dimension condition failed: cannot multiply a {rows_a}×{cols_a} matrix by a {rows_b}×{cols_b} matrix (cols(A) must equal rows(B)).",
    )


def matrix_dim_mismatch_linear_system(
    rows_a: int, cols_a: int, rows_b: int, cols_b: int
) -> tuple[str, str]:
    # TODO: Needs MoEYS verification
    return (
        f"លក្ខខណ្ឌទំហំម៉ាទ្រីសមិនត្រឹមត្រូវ៖ ក្នុងសមីការ AX = B ម៉ាទ្រីស A ទំហំ {rows_a}×{cols_a} និង B ទំហំ {rows_b}×{cols_b} ត្រូវតែមានចំនួនជួរដេកស្មើគ្នា។",
        f"Matrix dimension condition failed: in AX = B, A ({rows_a}×{cols_a}) and B ({rows_b}×{cols_b}) must have the same number of rows.",
    )


def matrix_no_inverse_latex(name_a: str) -> str:
    # TODO: Needs MoEYS verification
    return rf"\text{{គ្មានម៉ាទ្រីសច្រាស ព្រោះ }} \det({name_a}) = 0"


def matrix_no_unique_solution_latex(name_a: str) -> str:
    # TODO: Needs MoEYS verification
    return rf"\text{{គ្មានចម្លើយតែមួយ ព្រោះ }} \det({name_a}) = 0"



