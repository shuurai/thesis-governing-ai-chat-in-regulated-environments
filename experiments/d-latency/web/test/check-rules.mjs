// Compares web/rules.js with the Python rule layer on the expected outputs written by Python.
import fs from "node:fs";
import { detect, redact } from "../rules.js";
const exp = JSON.parse(fs.readFileSync(process.argv[2] ?? new URL("rules-expected.json", import.meta.url), "utf8"));
let bad = 0;
for (const e of exp) {
  const sp = detect(e.t);
  const got = sp.map((s) => [s.label, e.t.slice(s.start, s.end)]);
  const red = redact(e.t, sp);
  if (JSON.stringify(got) !== JSON.stringify(e.spans) || red !== e.red) {
    if (bad++ < 5) console.log("DIFF", JSON.stringify(e.t).slice(0, 120), "\n  py", JSON.stringify(e.spans), "\n  js", JSON.stringify(got));
  }
}
console.log(`${exp.length} texts, ${exp.reduce((a, e) => a + e.spans.length, 0)} spans, ${bad} differences`);
process.exit(bad ? 1 : 0);
