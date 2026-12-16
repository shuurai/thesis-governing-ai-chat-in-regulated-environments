// The rule layer of the redaction pipeline (Chapter 5, Steps 0 and 1), ported line by line from
// experiments/common/rules.py and the check-digit functions of experiments/common/identifiers.py,
// so that the phone measures the same work as the desktop run. check-rules.mjs compares the two.

const ZERO_WIDTH = new Set(["​", "‌", "‍", "⁠", "﻿", "­"]);
const BIDI = new Set(["‎", "‏"]);
for (let c = 0x202a; c < 0x202f; c++) BIDI.add(String.fromCodePoint(c));
for (let c = 0x2066; c < 0x206a; c++) BIDI.add(String.fromCodePoint(c));
const LOOKALIKE = { O: "0", o: "0", l: "1", I: "1", "|": "1" };
const WORD_DIGITS = { zero: "0", oh: "0", one: "1", two: "2", three: "3", four: "4", five: "5", six: "6", seven: "7", eight: "8", nine: "9" };
const isDigit = (c) => /^\p{Nd}$/u.test(c);
const isAlpha = (s) => s.length > 0 && /^\p{L}+$/u.test(s);
const isDigits = (s) => s.length > 0 && /^\p{Nd}+$/u.test(s);
const alnumUpper = (t) => [...t.toUpperCase()].filter((c) => /[\p{L}\p{N}]/u.test(c)).join("");

// ── check digits (identifiers.py) ───────────────────────────────────────────
export function luhnOk(text) {
  const d = [...text].filter(isDigit).map(Number);
  if (d.length < 12) return false;
  let total = 0;
  d.reverse().forEach((n, i) => {
    if (i % 2 === 1) { n *= 2; if (n > 9) n -= 9; }
    total += n;
  });
  return total % 10 === 0;
}
export function ibanOk(iban) {
  let s = iban.split(/\s+/).join("").toUpperCase();
  if (s.length < 15 || !isAlpha(s.slice(0, 2)) || !isDigits(s.slice(2, 4))) return false;
  s = s.slice(4) + s.slice(0, 4);
  let num = "";
  for (const c of s) {
    const v = parseInt(c, 36);
    if (Number.isNaN(v)) return false;
    num += String(v);
  }
  let r = 0;
  for (const ch of num) r = (r * 10 + Number(ch)) % 97;
  return r === 1;
}
const hkidValue = (c) => (c === " " ? 36 : isDigit(c) ? Number(c) : c.codePointAt(0) - 55);
function hkidCheck(prefix, digits) {
  let p = prefix.toUpperCase();
  if (p.length === 1) p = " " + p;
  const chars = [...(p + digits)];
  let total = 0;
  for (let i = 0; i < Math.min(chars.length, 8); i++) total += hkidValue(chars[i]) * (9 - i);
  const r = (11 - (total % 11)) % 11;
  return r === 10 ? "A" : String(r);
}
export function hkidOk(text) {
  const s = alnumUpper(text);
  if (s.length !== 8 && s.length !== 9) return false;
  const prefix = s.slice(0, -7), digits = s.slice(-7, -1), check = s.slice(-1);
  if (!isAlpha(prefix) || !isDigits(digits)) return false;
  return hkidCheck(prefix, digits) === check;
}
function policyCheck(body) {
  let total = 0;
  for (let i = 0; i < Math.min(body.length, 8); i++) total += Number(body[i]) * (9 - i);
  const r = (11 - (total % 11)) % 11;
  return r === 10 ? "X" : String(r);
}
export function policyOk(text) {
  const s = alnumUpper(text);
  if (!(s.startsWith("NW") && s.length === 11 && isDigits(s.slice(2, 10)))) return false;
  return policyCheck(s.slice(2, 10)) === s[10];
}

// ── normalise ───────────────────────────────────────────────────────────────
const WORDS = Object.keys(WORD_DIGITS).join("|");
const WORD_RUN = new RegExp(`\\b(?:${WORDS})\\b(?:[\\s-]+\\b(?:${WORDS})\\b){5,}`, "gi");

/** Normalised text (as an array of code points) and, for each, its UTF-16 index in the input. */
export function normalise(text) {
  let out = [], idx = [];
  let i = 0;
  for (const ch of text) {
    if (!ZERO_WIDTH.has(ch) && !BIDI.has(ch)) {
      for (const c of ch.normalize("NFKC")) { out.push(c); idx.push(i); }
    }
    i += ch.length;
  }
  let s = out.join("");
  // spelled-out digits; positions here are code-point positions in `out`
  const cpOf = (str) => [...str];
  const matches = [...s.matchAll(WORD_RUN)].reverse();
  let cps = out;
  for (const m of matches) {
    const start = cpOf(s.slice(0, m.index)).length;
    const end = start + cpOf(m[0]).length;
    const digits = (m[0].match(/[A-Za-z]+/g) || []).map((w) => WORD_DIGITS[w.toLowerCase()]).join("");
    const startMap = idx[start], endMap = idx[end - 1];
    cps = [...cps.slice(0, start), ...digits, ...cps.slice(end)];
    idx = [...idx.slice(0, start), ...Array(digits.length - 1).fill(startMap), endMap, ...idx.slice(end)];
    s = cps.join("");
  }
  const chars = [...cps];
  for (let k = 0; k < chars.length; k++) {
    const c = chars[k];
    if (c in LOOKALIKE) {
      const left = k > 0 ? chars[k - 1] : "";
      const right = k + 1 < chars.length ? chars[k + 1] : "";
      if (left && right && isDigit(left) && isDigit(right)) chars[k] = LOOKALIKE[c];
    }
  }
  return { chars, idx };
}

// ── patterns ────────────────────────────────────────────────────────────────
const SEP = "[\\s\\-.]?";
export const PATTERNS = [
  ["EMAIL", /[A-Za-z0-9._%+-]+\s?@\s?[A-Za-z0-9.-]+\.[A-Za-z]{2,}/g, null],
  ["IBAN", /\b[A-Z]{2}\d{2}(?:\s?[A-Z0-9]{4}){3,7}(?:\s?[A-Z0-9]{1,4})?\b/g, ibanOk],
  ["CARD", new RegExp(`(?<!\\d)(?:\\d${SEP}){12,18}\\d(?!\\d)`, "g"), luhnOk],
  ["POLICY_NO", /\bN\s?W(?:\s?-?\s?\d){8}\s?-?\s?[0-9X]\b/gi, policyOk],
  ["HKID", /\b[A-Z](?:\s?[A-Z])?(?:\s?\d){6}\s?\(?\s?[0-9A]\s?\)?(?![\dA-Za-z])/g, hkidOk],
  ["CLAIM_NO", /\bCL[\s-]?\d{7}\b/gi, null],
  ["PHONE", /(?:\+\s?8\s?5\s?2[\s-]?[569](?:\s?\d){3}[\s-]?(?:\s?\d){4}|(?<!\d)(?<!\d\s)(?<!\d-)[569](?:\s?\d){3}[\s-]?(?:\s?\d){4})(?![\s-]?\d)/g, null],
  ["DOB", /\b(?:\d{1,2}[/.-]\d{1,2}[/.-](?:19|20)\d{2}|(?:19|20)\d{2}-\d{2}-\d{2}|\d{1,2}\s(?:January|February|March|April|May|June|July|August|September|October|November|December)\s(?:19|20)\d{2})\b/gi, null],
];

/** Rule-layer detections, as spans on the original text (UTF-16 offsets). */
export function detect(text) {
  const { chars, idx } = normalise(text);
  const norm = chars.join("");
  // map UTF-16 offsets of `norm` to code-point positions
  const cpAt = new Int32Array(norm.length + 1);
  let cp = 0, u = 0;
  for (const c of chars) { for (let k = 0; k < c.length; k++) cpAt[u + k] = cp; u += c.length; cp++; }
  cpAt[u] = cp;
  const taken = new Uint8Array(chars.length);
  const found = [];
  for (const [label, rx, check] of PATTERNS) {
    for (const m of norm.matchAll(rx)) {
      const a = cpAt[m.index], b = cpAt[m.index + m[0].length];
      let busy = false;
      for (let k = a; k < b; k++) if (taken[k]) { busy = true; break; }
      if (busy) continue;
      if (check && !check(m[0])) continue;
      taken.fill(1, a, b);
      const endChar = text.codePointAt(idx[b - 1]) > 0xffff ? 2 : 1;
      found.push({ start: idx[a], end: idx[b - 1] + endChar, label, source: "rule" });
    }
  }
  return found.sort((x, y) => x.start - y.start);
}

/** Union of overlapping spans; a rule label wins over a model label. */
export function merge(...lists) {
  const spans = lists.flat().map((s, i) => ({ ...s, _i: i })).sort((x, y) => x.start - y.start || y.end - x.end || x._i - y._i);
  const out = [];
  for (const s of spans) {
    const last = out[out.length - 1];
    if (last && s.start < last.end) {
      const label = last.source === "rule" || s.source !== "rule" ? last.label : s.label;
      const source = last.source === "rule" || s.source === "rule" ? "rule" : last.source;
      out[out.length - 1] = { start: last.start, end: Math.max(last.end, s.end), label, source };
    } else out.push({ start: s.start, end: s.end, label: s.label, source: s.source });
  }
  return out;
}

/** Replace each span with a typed surrogate ([PHONE_1] ...). */
export function redact(text, spans) {
  const counters = {}, seen = {};
  const out = [];
  let last = 0;
  for (const s of [...spans].sort((x, y) => x.start - y.start)) {
    const key = `${s.label}:${text.slice(s.start, s.end)}`;
    if (!(key in seen)) { counters[s.label] = (counters[s.label] || 0) + 1; seen[key] = `[${s.label}_${counters[s.label]}]`; }
    out.push(text.slice(last, s.start), seen[key]);
    last = s.end;
  }
  out.push(text.slice(last));
  return out.join("");
}
