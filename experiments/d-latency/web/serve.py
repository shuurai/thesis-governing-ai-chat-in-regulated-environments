"""Serve the phone page of Experiment D from this computer to phones on the same network, with the
model and onnxruntime-web served locally too, so the phones need no access to Hugging Face or jsDelivr.

    python experiments/d-latency/web/serve.py            # then open the printed address on each phone

Before serving it checks that the model files are the ones the desktop run and the SDK use (their
published SHA-256), because a page served over plain http cannot check them in the browser. It needs:
  models/newmean-pii-small/onnx/model_q4.onnx and tokenizer.web.json  (already used by Experiment A)
  onnxruntime-web 1.31.1 in experiments/d-latency/web/.local/ort/      (fetched with npm on first run)
"""
from __future__ import annotations

import argparse
import hashlib
import http.server
import mimetypes
import shutil
import socket
import subprocess
import sys
import tarfile
import tempfile
import urllib.parse
from functools import partial
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
MODEL = ROOT / "models" / "newmean-pii-small"
ORT_DIR = HERE / ".local" / "ort"
ORT_VERSION = "1.31.1"
ORT_FILES = ["ort.wasm.min.mjs", "ort-wasm-simd-threaded.mjs", "ort-wasm-simd-threaded.wasm"]
PINNED = {  # @newmean-ai/pii 1.7.3, model release 1.1.0
    "onnx/model_q4.onnx": "1cbd7e8e4d840db3d919838fc9dc4496a324af40016508faf71ba2d001ad9e4d",
    "tokenizer.web.json": "11838f41d00124e43170c8f4e6d025ac5ea301ffee40bc0508b1a412c4fbf11d",
}


def check_model() -> None:
    for rel, want in PINNED.items():
        p = MODEL / rel
        if not p.exists():
            sys.exit(f"Missing {p.relative_to(ROOT)}: download the model as for Experiment A (models/README or the model card).")
        got = hashlib.sha256(p.read_bytes()).hexdigest()
        if got != want:
            sys.exit(f"{p.relative_to(ROOT)} is not the published file (SHA-256 {got[:12]}…, expected {want[:12]}…).")
        print(f"  ok  {p.relative_to(ROOT)}  sha256 {got[:12]}…")


def ensure_ort() -> None:
    if all((ORT_DIR / f).exists() for f in ORT_FILES):
        return
    if not shutil.which("npm"):
        sys.exit("npm is needed once to fetch onnxruntime-web; install Node.js, or put "
                 f"{', '.join(ORT_FILES)} from onnxruntime-web {ORT_VERSION}/dist in {ORT_DIR.relative_to(ROOT)}/")
    print(f"Fetching onnxruntime-web {ORT_VERSION} with npm (once) …")
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["npm", "pack", f"onnxruntime-web@{ORT_VERSION}", "--silent"], cwd=tmp, check=True)
        tgz = next(Path(tmp).glob("onnxruntime-web-*.tgz"))
        ORT_DIR.mkdir(parents=True, exist_ok=True)
        with tarfile.open(tgz) as t:
            for f in ORT_FILES:
                member = t.getmember(f"package/dist/{f}")
                src = t.extractfile(member)
                (ORT_DIR / f).write_bytes(src.read())
    print(f"  saved in {ORT_DIR.relative_to(ROOT)}/")


def lan_addresses() -> list[str]:
    out = set()
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("192.0.2.1", 9))  # no packet is sent; picks the interface used for the local network
        out.add(s.getsockname()[0])
        s.close()
    except OSError:
        pass
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ip = info[4][0]
            if not ip.startswith("127."):
                out.add(ip)
    except OSError:
        pass
    return sorted(out)


# Only these are served; everything else in the repository (including .env.local) answers 404.
ALLOWED_PREFIXES = ("/experiments/d-latency/web/",)
ALLOWED_FILES = {f"/models/newmean-pii-small/{rel}" for rel in PINNED}


def allowed(url_path: str) -> bool:
    path = urllib.parse.unquote(url_path.split("?", 1)[0].split("#", 1)[0])
    if ".." in path or path.endswith("/") or "/." in path.replace("/.local/ort/", "/"):
        return False
    return path in ALLOWED_FILES or (path.startswith(ALLOWED_PREFIXES) and not path.endswith((".py", ".mjs.map")))


class Handler(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        if not allowed(self.path):
            self.send_error(404)
            return
        super().do_GET()

    def do_HEAD(self):
        if not allowed(self.path):
            self.send_error(404)
            return
        super().do_HEAD()

    def list_directory(self, path):
        self.send_error(404)
        return None

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, fmt, *args):  # one short line per file
        sys.stderr.write(f"  {self.address_string()} {fmt % args}\n")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8800)
    a = ap.parse_args()
    print("Checking the model files …")
    check_model()
    ensure_ort()
    mimetypes.add_type("text/javascript", ".mjs")
    mimetypes.add_type("text/javascript", ".js")
    mimetypes.add_type("application/wasm", ".wasm")
    query = "?model=/models/newmean-pii-small/&ort=/experiments/d-latency/web/.local/ort/"
    page = "/experiments/d-latency/web/index.html"
    print("\nOpen on each phone (same Wi-Fi as this computer):")
    for ip in lan_addresses() or ["<this computer's address>"]:
        print(f"  http://{ip}:{a.port}{page}{query}")
    print("If the phone cannot connect, allow incoming connections for Python in the firewall settings.\nCtrl-C to stop.\n")
    server = http.server.ThreadingHTTPServer(("0.0.0.0", a.port), partial(Handler, directory=str(ROOT)))
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
