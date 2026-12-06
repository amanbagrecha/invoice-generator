from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

_APP_DIR = os.path.dirname(os.path.abspath(__file__))
if _APP_DIR not in sys.path:
    sys.path.insert(0, _APP_DIR)

import invoice as backend  # noqa: E402
import tools  # noqa: E402

DEFAULT_DEST = os.path.join("~", "Fused", "Invoices")
CHROME_TIMEOUT_S = 45
CHROME_CANDIDATES = (
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
    "/Applications/Google Chrome Canary.app/Contents/MacOS/Google Chrome Canary",
)
CHROME_NAMES = ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser",
                "microsoft-edge", "brave-browser", "chrome")

SHIM = """<script>
window.fused = (() => {
  const R = __DATA__;
  const params = new URLSearchParams({ edit: R.client + "/" + R.doc.id });
  return {
    env: "local",
    autoReload() {},
    async runPython(py, p) {
      if (p.action === "health") return { ok: true };
      if (p.action === "load_invoice") return { doc: R.doc, attach_dir: R.attach_dir };
      if (p.action === "save_invoice") return { ok: true, id: R.doc.id, modified: R.doc.modified };
      throw new Error("not available while exporting: " + (p.action || py));
    },
    params: {
      get: (k) => params.get(k),
      getAll: (k) => params.getAll(k),
      set() {},
      onChange() {},
    },
    rawUrl: (p) => "file://" + String(p).split("/").map(encodeURIComponent).join("/"),
  };
})();
</script>
"""


def _find_chrome():
    override = os.environ.get("CHROME_PATH", "")
    if override and os.path.isfile(override):
        return override
    for path in CHROME_CANDIDATES:
        if os.path.isfile(path):
            return path
    for name in CHROME_NAMES:
        found = shutil.which(name)
        if found:
            return found
    raise RuntimeError("PDF export needs Google Chrome, Chromium, Microsoft Edge or Brave installed "
                       "(or CHROME_PATH pointing at one)")


def _print_page(slug, doc, attach_dir, number):
    with open(os.path.join(_APP_DIR, "index.html"), encoding="utf-8") as f:
        html = f.read()
    data = json.dumps({"client": slug, "doc": doc, "attach_dir": attach_dir}, ensure_ascii=False)
    shim = SHIM.replace("__DATA__", data.replace("</", "<\\/"))
    head = html.find("<head>")
    if head < 0:
        raise RuntimeError("index.html has no <head>; cannot build the print page")
    head += len("<head>")
    html = html[:head] + "\n" + shim + html[head:]
    title = number.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return re.sub(r"<title>.*?</title>", f"<title>{title}</title>", html, count=1, flags=re.S)


def _render_pdf(page_html):
    chrome = _find_chrome()
    with tempfile.TemporaryDirectory(prefix="invoice-pdf-") as tmp:
        src = os.path.join(tmp, "invoice.html")
        out = os.path.join(tmp, "invoice.pdf")
        with open(src, "w", encoding="utf-8") as f:
            f.write(page_html)
        cmd = [
            chrome, "--headless", "--disable-gpu", "--no-first-run", "--no-default-browser-check",
            "--disable-extensions", "--use-mock-keychain", "--password-store=basic", "--hide-scrollbars",
            f"--user-data-dir={os.path.join(tmp, 'profile')}",
            "--allow-file-access-from-files", "--run-all-compositor-stages-before-draw",
            "--virtual-time-budget=10000", "--no-pdf-header-footer", "--print-to-pdf-no-header",
            f"--print-to-pdf={out}", "file://" + src,
        ]
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=CHROME_TIMEOUT_S)
        except subprocess.TimeoutExpired:
            raise RuntimeError(f"headless browser did not finish within {CHROME_TIMEOUT_S} s") from None
        if not os.path.isfile(out) or os.path.getsize(out) == 0:
            tail = (proc.stderr or proc.stdout or "").strip().splitlines()[-5:]
            raise RuntimeError("headless browser produced no PDF: " + (" | ".join(tail) or f"exit {proc.returncode}"))
        with open(out, "rb") as f:
            return f.read()


def _file_stem(number):
    stem = re.sub(r"[\\/:*?\"<>|\x00-\x1f]+", "-", number).strip(" .-")
    return stem or "invoice"


def _write_new(dest, stem, data):
    n = 1
    while True:
        name = f"{stem}.pdf" if n == 1 else f"{stem}-{n}.pdf"
        path = os.path.join(dest, name)
        try:
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
        except FileExistsError:
            n += 1
            continue
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        return path


def export_pdf(invoice, client="", dest_dir=""):
    slug, doc = tools._locate(invoice, client)
    attach_dir = backend._attach_dir(slug, doc["id"])
    number = str(doc["number"]).strip() or doc["id"]
    data = _render_pdf(_print_page(slug, doc, attach_dir, number))
    dest = os.path.abspath(os.path.expanduser((dest_dir or "").strip() or DEFAULT_DEST))
    os.makedirs(dest, exist_ok=True)
    path = _write_new(dest, _file_stem(number), data)
    size = os.path.getsize(path)
    totals = tools._totals(doc)
    return {"path": path, "size": size, "size_kb": round(size / 1024, 1), "dir": dest,
            "invoice": number, "id": doc["id"], "client": slug, "client_name": tools._client_name(slug),
            "total": totals["total"], "currency": totals["currency"]}


def main(invoice: str, client: str = "", dest_dir: str = ""):
    return export_pdf(invoice, client, dest_dir)
