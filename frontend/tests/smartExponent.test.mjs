import { describe, it } from "node:test";
import assert from "node:assert/strict";
import {
  POWER_TEMPLATE,
  SQUARE_TEMPLATE,
  applySmartExponentToText,
  hasAttachableBaseBeforeCursor,
  insertTemplateIntoMathfield,
  resolveSmartExponentInsert,
} from "../src/lib/smartExponent.ts";

describe("hasAttachableBaseBeforeCursor", () => {
  it("recognizes attachable base tokens (variables, digits, constants, closing groups)", () => {
    assert.equal(hasAttachableBaseBeforeCursor("x"), true);
    assert.equal(hasAttachableBaseBeforeCursor("2x"), true);
    assert.equal(hasAttachableBaseBeforeCursor("5"), true);
    assert.equal(hasAttachableBaseBeforeCursor("e"), true);
    assert.equal(hasAttachableBaseBeforeCursor("\\pi"), true);
    assert.equal(hasAttachableBaseBeforeCursor("(x+1)"), true);
    assert.equal(hasAttachableBaseBeforeCursor("\\left(x+1\\right)"), true);
    assert.equal(hasAttachableBaseBeforeCursor("[x-2]"), true);
    assert.equal(hasAttachableBaseBeforeCursor("\\frac{1}{2}"), true);
    assert.equal(hasAttachableBaseBeforeCursor("\\sqrt{x}"), true);
    assert.equal(hasAttachableBaseBeforeCursor("|x|"), true);
  });

  it("rejects empty input, operators, opening delimiters, and empty placeholders", () => {
    assert.equal(hasAttachableBaseBeforeCursor(""), false);
    assert.equal(hasAttachableBaseBeforeCursor("   "), false);
    assert.equal(hasAttachableBaseBeforeCursor("x+"), false);
    assert.equal(hasAttachableBaseBeforeCursor("x-"), false);
    assert.equal(hasAttachableBaseBeforeCursor("2\\times "), false);
    assert.equal(hasAttachableBaseBeforeCursor("2\\div "), false);
    assert.equal(hasAttachableBaseBeforeCursor("x="), false);
    assert.equal(hasAttachableBaseBeforeCursor("x<"), false);
    assert.equal(hasAttachableBaseBeforeCursor("x\\le "), false);
    assert.equal(hasAttachableBaseBeforeCursor("("), false);
    assert.equal(hasAttachableBaseBeforeCursor("["), false);
    assert.equal(hasAttachableBaseBeforeCursor("x,"), false);
    assert.equal(hasAttachableBaseBeforeCursor("\\placeholder{}"), false);
    assert.equal(hasAttachableBaseBeforeCursor("\\begin{cases}"), false);
    assert.equal(hasAttachableBaseBeforeCursor("\\lim_{x \\to 0}"), false);
  });
});

describe("resolveSmartExponentInsert", () => {
  it("x + □² attaches ^2 directly with cursor after exponent", () => {
    assert.deepEqual(resolveSmartExponentInsert(SQUARE_TEMPLATE, "x"), {
      latex: "^2",
      selectionMode: "after",
      isSmartExponent: true,
    });
  });

  it("(x+1) + □² attaches ^2 directly with cursor after exponent", () => {
    assert.deepEqual(resolveSmartExponentInsert(SQUARE_TEMPLATE, "(x+1)"), {
      latex: "^2",
      selectionMode: "after",
      isSmartExponent: true,
    });
  });

  it("x+ + □² inserts base placeholder + ^2 with cursor inside base slot", () => {
    assert.deepEqual(resolveSmartExponentInsert(SQUARE_TEMPLATE, "x+"), {
      latex: "#0^2",
      selectionMode: "placeholder",
      isSmartExponent: true,
    });
  });

  it("empty + □² inserts base placeholder + ^2 with cursor inside base slot", () => {
    assert.deepEqual(resolveSmartExponentInsert(SQUARE_TEMPLATE, ""), {
      latex: "#0^2",
      selectionMode: "placeholder",
      isSmartExponent: true,
    });
  });

  it("x + □^□ attaches exponent placeholder to x", () => {
    assert.deepEqual(resolveSmartExponentInsert(POWER_TEMPLATE, "x"), {
      latex: "^{#?}",
      selectionMode: "placeholder",
      isSmartExponent: true,
    });
  });

  it("x+ + □^□ inserts base placeholder + exponent placeholder", () => {
    assert.deepEqual(resolveSmartExponentInsert(POWER_TEMPLATE, "x+"), {
      latex: "#0^{#?}",
      selectionMode: "placeholder",
      isSmartExponent: true,
    });
  });

  it("leaves non-exponent templates untouched", () => {
    assert.deepEqual(resolveSmartExponentInsert("\\frac{#0}{#?}", "x"), {
      latex: "\\frac{#0}{#?}",
      selectionMode: "placeholder",
      isSmartExponent: false,
    });
  });
});

describe("insertTemplateIntoMathfield", () => {
  it("passes smart snippet and selectionMode to MathLive target", () => {
    const calls = [];
    const fakeMathfield = {
      value: "x^2",
      position: 1,
      selectionIsCollapsed: true,
      focus() {},
      getValue() {
        return "x";
      },
      insert(s, options) {
        calls.push({ s, options });
        return true;
      },
    };

    const next = insertTemplateIntoMathfield(fakeMathfield, SQUARE_TEMPLATE);
    assert.equal(next, "x^2");
    assert.deepEqual(calls, [
      {
        s: "^2",
        options: { selectionMode: "after", focus: true, feedback: false },
      },
    ]);
  });
});

describe("applySmartExponentToText (fallback path)", () => {
  it("behaves consistently with MathLive smart exponent rules", () => {
    assert.equal(applySmartExponentToText("x", SQUARE_TEMPLATE), "x^2");
    assert.equal(applySmartExponentToText("(x+1)", SQUARE_TEMPLATE), "(x+1)^2");
    assert.equal(
      applySmartExponentToText("x+", SQUARE_TEMPLATE),
      "x+\\placeholder{}^{2}"
    );
    assert.equal(
      applySmartExponentToText("", SQUARE_TEMPLATE),
      "\\placeholder{}^{2}"
    );
    assert.equal(
      applySmartExponentToText("x", POWER_TEMPLATE),
      "x^{\\placeholder{}}"
    );
    assert.equal(
      applySmartExponentToText("x+", POWER_TEMPLATE),
      "x+\\placeholder{}^{\\placeholder{}}"
    );
  });
});
