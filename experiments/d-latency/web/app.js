// Experiment D on a phone: the on-device stages of the design, timed message by message.
// Same stages, sample and model file as experiments/d-latency/run.py on the desktop:
//   rules      normalisation, patterns and check digits (rules.js, a port of common/rules.py)
//   ner        the NER model (newmean-pii-small, onnx/model_q4.onnx, model release 1.1.0) through
//              the model publisher's SDK, with onnxruntime-web or the SDK's own WebAssembly engine
//   tokenise   merging rule and model spans and writing typed surrogates
//   assemble   building the context as sent (recent turns, summary, items, message)
//   restore    filling slots and surrogates in a reply
// Stages that take well under a millisecond are repeated until 5 ms have passed and averaged,
// because phone browsers round the clock (Safari to 1 ms). The first repetition is a warm-up and
// is left out of the percentiles, as on the desktop.
import { createRedactor, VERSION, MODEL_VERSION } from "./vendor/newmean-pii/index.js";
import { detect as ruleDetect, merge, redact } from "./rules.js";

const PAGE_VERSION = "1.1.1";
const params = new URLSearchParams(location.search);
const ORT_WASM = params.get("ort") || "https://cdn.jsdelivr.net/npm/onnxruntime-web@1.31.1/dist/";
const $ = (id) => document.getElementById(id);
const log = (s) => { $("log").textContent += s + "\n"; };

// numpy.percentile, linear interpolation (common/stats.py)
function percentile(xs, q) {
  if (!xs.length) return NaN;
  const a = [...xs].sort((x, y) => x - y);
  const h = (a.length - 1) * q / 100, lo = Math.floor(h), hi = Math.ceil(h);
  return a[lo] + (a[hi] - a[lo]) * (h - lo);
}
function timerResolution() {
  let min = Infinity, last = performance.now();
  for (let i = 0; i < 200000 && min > 0.001; i++) {
    const t = performance.now();
    if (t > last) { min = Math.min(min, t - last); last = t; }
  }
  return min;
}
/** Mean time of one call of f, repeating until at least `budget` ms have passed. */
function timed(f, budget = 5) {
  let n = 0, out;
  const t0 = performance.now();
  let t = t0;
  do { out = f(); n++; t = performance.now(); } while (t - t0 < budget);
  return [out, (t - t0) / n, n];
}

async function deviceInfo() {
  const d = {
    label: $("device").value.trim(),
    user_agent: navigator.userAgent,
    hardware_concurrency: navigator.hardwareConcurrency ?? null,
    device_memory_gb: navigator.deviceMemory ?? null,
    screen: `${screen.width}x${screen.height}@${devicePixelRatio}`,
    secure_context: isSecureContext,
    cross_origin_isolated: !!globalThis.crossOriginIsolated,
    timer_resolution_ms: timerResolution(),
  };
  try {
    if (navigator.userAgentData?.getHighEntropyValues) {
      d.ua_data = await navigator.userAgentData.getHighEntropyValues(["model", "platform", "platformVersion", "architecture"]);
    }
  } catch { /* not offered */ }
  try { if (navigator.getBattery) { const b = await navigator.getBattery(); d.battery = { level: b.level, charging: b.charging }; } } catch { /* not offered */ }
  return d;
}

let result = null;

async function run() {
  $("start").disabled = true;
  $("log").textContent = "";
  $("out").hidden = true;
  const repeats = Number($("repeats").value);
  const limit = Number($("messages").value);
  const engines = [...document.querySelectorAll("input[name=engine]:checked")].map((e) => e.value);
  if (!$("device").value.trim()) { alert("Please name the device first (for example: iPhone 13, iOS 18.2)."); $("start").disabled = false; return; }
  let wake = null;
  try { wake = await navigator.wakeLock?.request("screen"); } catch { /* keep the screen on by hand */ }

  const sample = await (await fetch("sample.json")).json();
  const msgs = sample.messages.slice(0, limit);
  const reply = "Physiotherapy is covered up to {{fact:physio_limit}} a year, [NAME_1]; you have {{fact:physio_wait}} to wait.";
  const vault = { "[NAME_1]": "Chan Tai Man" };
  const render = (s) => s.replace(/\{\{fact:([a-z_]+)\}\}/g, (_, k) => sample.facts[k]);
  const device = await deviceInfo();
  log(`Device: ${device.label} · ${device.hardware_concurrency ?? "?"} cores · clock step ${device.timer_resolution_ms.toFixed(3)} ms`);

  result = {
    experiment: "D", kind: "phone", page_version: PAGE_VERSION, started_at: new Date().toISOString(),
    served_from: location.origin, model_url_override: params.get("model"), ort_override: params.get("ort"),
    sdk: { package: "@newmean-ai/pii", version: VERSION, model_version: MODEL_VERSION },
    settings: { messages: msgs.length, repeats, warmup_repeats: 1, sample_seed: sample.seed, engines, sub_ms_budget_ms: 5 },
    device, engines: {},
  };

  const total = engines.length * repeats * msgs.length;
  let done = 0;
  for (const engine of engines) {
    log(`\nLoading the model (${engine}) …`);
    const t0 = performance.now();
    const r = await createRedactor({
      size: "small", variant: "q4", engine,
      // the Cache API and the browser's SHA-256 need a secure (https) page; served over the local network,
      // serve.py checks the files' SHA-256 before serving them
      cache: isSecureContext,
      ...(params.get("model") ? { modelUrl: params.get("model") } : {}),
      ...(engine === "onnxruntime" ? { wasmPaths: ORT_WASM, threads: 1 } : {}),
    });
    const loadMs = performance.now() - t0;
    const t1 = performance.now();
    await r.detect(msgs[0]);
    const firstMs = performance.now() - t1;
    log(`  loaded in ${(loadMs / 1000).toFixed(1)} s (files verified: ${r.info.verified}); first message ${firstMs.toFixed(0)} ms`);
    const heap0 = performance.memory?.usedJSHeapSize ?? null;
    const rows = [];
    for (let rep = 0; rep < repeats; rep++) {
      for (let i = 0; i < msgs.length; i++) {
        const text = msgs[i];
        const [ruleSpans, tRules] = timed(() => ruleDetect(text));
        const a = performance.now();
        const modelSpans = await r.detect(text);
        const tNer = performance.now() - a;
        const spans = modelSpans.map((s) => ({ start: s.start, end: s.end, label: s.label, source: "model" }));
        const [red, tTok] = timed(() => redact(text, merge(ruleSpans, spans)));
        const recent = msgs.slice(Math.max(0, i - 10), i);
        const [, tAsm] = timed(() => JSON.stringify({ recent, summary: "x".repeat(1000), items: Array(5).fill("a"), message: red }));
        const [, tRes] = timed(() => { let s = render(reply); for (const [k, v] of Object.entries(vault)) s = s.split(k).join(v); return s; });
        rows.push({ repeat: rep, i, chars: text.length, tokens: r.lastRun?.tokens ?? null, rules_ms: tRules, ner_ms: tNer, ner_engine_ms: r.lastRun?.ms ?? null,
          tokenise_ms: tTok, assemble_ms: tAsm, restore_ms: tRes, total_ms: tRules + tNer + tTok + tAsm + tRes });
        if (++done % 25 === 0) { $("bar").value = done / total; $("status").textContent = `${engine}: repetition ${rep + 1} of ${repeats}, message ${i + 1} of ${msgs.length}`; }
      }
    }
    const kept = rows.filter((x) => x.repeat > 0);
    const summary = {};
    for (const k of ["rules_ms", "ner_ms", "tokenise_ms", "assemble_ms", "restore_ms", "total_ms"]) {
      const xs = kept.map((x) => x[k]);
      summary[k] = { p50: percentile(xs, 50), p95: percentile(xs, 95) };
    }
    result.engines[engine] = {
      info: { model_url: r.info.modelUrl, files: r.info.files, verified: r.info.verified, package_version: r.info.packageVersion },
      load_ms: loadMs, first_message_ms: firstMs, js_heap_bytes_before: heap0, js_heap_bytes_after: performance.memory?.usedJSHeapSize ?? null,
      summary, rows,
    };
    await r.dispose();
    log(`  ${engine}: on-device total p50 ${summary.total_ms.p50.toFixed(1)} ms, p95 ${summary.total_ms.p95.toFixed(1)} ms (model p95 ${summary.ner_ms.p95.toFixed(1)} ms)`);
  }
  result.finished_at = new Date().toISOString();
  try { await wake?.release(); } catch { /* already released */ }
  $("bar").value = 1;
  $("status").textContent = "Done.";
  showResult();
  $("start").disabled = false;
}

function showResult() {
  const rowsHtml = [];
  for (const [engine, e] of Object.entries(result.engines)) {
    for (const [k, v] of Object.entries(e.summary)) {
      rowsHtml.push(`<tr><td>${engine}</td><td>${k.replace("_ms", "")}</td><td>${v.p50 < 1 ? v.p50.toFixed(3) : v.p50.toFixed(1)}</td><td>${v.p95 < 1 ? v.p95.toFixed(3) : v.p95.toFixed(1)}</td></tr>`);
    }
  }
  $("table").innerHTML = `<tr><th>Engine</th><th>Stage</th><th>p50 ms</th><th>p95 ms</th></tr>${rowsHtml.join("")}`;
  $("out").hidden = false;
}

function fileName(ext = "json") {
  const label = (result.device.label || "device").replace(/[^A-Za-z0-9]+/g, "-").replace(/^-|-$/g, "");
  return `d-phone-${label}-${result.started_at.slice(0, 16).replace(/[:T]/g, "")}.${ext}`;
}
function download() {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([JSON.stringify(result)], { type: "application/json" }));
  a.download = fileName();
  document.body.appendChild(a);
  a.click();
  a.remove();
  $("status").textContent = `Saved ${a.download} to this device's downloads.`;
}
// Browsers share only some file types (Chrome on Android refuses .json), and desktop browsers often
// share no files at all. Try the .json file, then the same content as a .txt file, then download.
async function share() {
  if (!result) return;
  const text = JSON.stringify(result);
  const candidates = [new File([text], fileName("json"), { type: "application/json" }),
                      new File([text], fileName("txt"), { type: "text/plain" })];
  const file = navigator.share && navigator.canShare ? candidates.find((f) => navigator.canShare({ files: [f] })) : null;
  if (!file) {
    download();
    $("status").textContent += " (This browser cannot share files, so the results were downloaded instead.)";
    return;
  }
  try {
    await navigator.share({ files: [file], title: file.name });
    $("status").textContent = `Shared ${file.name}.`;
  } catch (e) {
    if (e?.name === "AbortError") { $("status").textContent = "Sharing cancelled."; return; }
    download();
    $("status").textContent += ` (Sharing failed: ${e?.message ?? e}; downloaded instead.)`;
  }
}

$("start").onclick = () => run().catch((e) => { log(`\nERROR: ${e?.stack ?? e}`); $("start").disabled = false; });
$("download").onclick = download;
$("share").onclick = () => { share(); };
log(`Page ${PAGE_VERSION} · SDK ${VERSION} · model ${MODEL_VERSION} · ${isSecureContext ? "secure" : "NOT secure (files cannot be verified)"} context`);
