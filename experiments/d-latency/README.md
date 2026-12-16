# Experiment D — On-device latency

| | |
|---|---|
| Hypothesis | H4 (Chapter 3) |
| Bar for "supported" | On mid-range iOS and Android devices, the on-device stages (redaction, context assembly, restoring surrogates) take at most 150 ms at p95 in total and at most 10% of median end-to-end latency, with on-device models of at most 25 MB. Set 2026-12-09; see Chapter 3, *Success criteria* |
| Stages | rules (normalisation, patterns, check digits) · NER model · merging and surrogates · context assembly · restoring slots and surrogates |
| Model | `newmean-pii-small`, `onnx/model_q4.onnx` (7.1 MB), model release 1.1.0; SHA-256 `1cbd7e8e…01ad9e4d` |
| End-to-end | on-device stages + the median model call of Experiment B (strategy *facts*) |

## Desktop indication (decision D5)

`run.py` times the stages on a desktop CPU with ONNX Runtime on one thread, over 500 messages of the
dataset repeated five times (the first is a warm-up). Results: `results/20261210-155715-6a99b0e/`.

## Phones

`web/` is a page that runs the same stages in the phone's browser, over the same 500 messages
(`web/sample.json`, written by `web/make_sample.py`):

- the rule layer, ported to JavaScript (`web/rules.js`); `web/test/` checks that it gives exactly the
  Python rule layer's detections and redactions on 1,054 texts;
- the NER model through its publisher's SDK, [`@newmean-ai/pii`](https://www.npmjs.com/package/@newmean-ai/pii)
  1.7.3 (Apache-2.0, vendored in `web/vendor/newmean-pii/` with its licence and notice), with two engines:
  onnxruntime-web 1.31.1 (ONNX Runtime, as on the desktop; used for H4's verdict) and the SDK's own
  WebAssembly engine (reported beside it). The SDK downloads the model from its published location
  and checks it against the published SHA-256, the same file as the desktop run;
- merging, context assembly and restoring, as in `run.py`.

Stages that take well under a millisecond are repeated until 5 ms have passed and averaged, because
phone browsers round the clock (Safari to 1 ms). The model call is timed once per message.

**Run it.** The page is served by GitHub Pages from this repository:
<https://shuurai.github.io/thesis-governing-ai-chat-in-regulated-environments/experiments/d-latency/web/>.
On each phone: open it in the default browser, name the device, keep the screen on, press *Start*
(about 10 minutes), then *Share results* or *Download results*. Put the files in one folder under
`results/` and run:

```bash
python experiments/d-latency/analyse_phones.py experiments/d-latency/results/<folder>
```

**Or serve it from your computer** to phones on the same Wi-Fi, with the model and onnxruntime-web
served locally too (no access to Hugging Face or jsDelivr needed):

```bash
python3 experiments/d-latency/web/serve.py      # prints the address to open on each phone
```

It checks the model files in `models/newmean-pii-small/` against their published SHA-256 first
(a page served over plain http cannot do this in the browser), fetches onnxruntime-web 1.31.1 once
with npm into `web/.local/ort/`, and serves only the page and those files: nothing else in the
repository is reachable. `?model=<folder/>` and `?ort=<folder/>` are the page's options for this.

## Limits

A browser is not an app's native runtime. The page measures the path an app's web view would take
(WebAssembly), which decision D5 anticipated; a native build (Core ML, LiteRT, ONNX Runtime Mobile)
may be faster. Memory use is reported only where the browser exposes it (Chrome's JavaScript heap).
