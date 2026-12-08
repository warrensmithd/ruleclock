"""Build the claude.ai artifact: the demo page plus the ruleclock package, run in the browser.

    python web/build_artifact.py        # writes web/dist/index.html

The page loads Pyodide (Python compiled to WebAssembly), writes the package and the
fictional notices into its virtual disk, and calls ruleclock/api.py: the same code the
tests and the benchmark run. The model is Claude on the viewer's own account, through the
artifact's `sample` capability, so the page needs no server and no API key.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PACKAGE = ["__init__", "dates", "notices", "store", "query", "gate", "pipeline", "llm", "api"]
PYODIDE = "https://cdn.jsdelivr.net/pyodide/v0.27.7/full/pyodide.js"
SEARCH = ("Ruleclock checks when a regulation takes effect: code computes the date from fictional notices, "
          "Claude explains it, and a gate blocks any wrong date or status. Pick a scenario, force a model "
          "mistake, add your own notice, or test your own answer. A timeline of notices sits above three panels.")

PY_GLUE = '''
import json, sys
sys.path.insert(0, "/home/pyodide/rc")
from ruleclock import api
from ruleclock.llm import MockLLM
_mock = MockLLM()

def handle(path, body_json):
    body = json.loads(body_json)
    try:
        if path == "/v1/rules":
            out = api.rules(body)
        elif path == "/v1/check-notice":
            out = api.check_notice(body)
        elif path == "/v1/verify":
            out = api.verify(body)
        elif path == "/v1/config":
            out = api.config("claude")
        else:
            raise api.ApiError(f"unknown path {path}")
        return json.dumps({"ok": True, "data": out})
    except api.ApiError as e:
        return json.dumps({"ok": False, "error": str(e)})

async def handle_ask(body_json, complete):
    body = json.loads(body_json)
    used = {"mock": False}
    async def acomplete(system, user):
        text = await complete(system, user)
        if text is None:  # no Claude on this view: answer with the offline mock
            used["mock"] = True
            return _mock.complete(system, user)
        return str(text)
    try:
        out = await api.ask_async(body, acomplete, "claude")
    except api.ApiError as e:
        return json.dumps({"ok": False, "error": str(e)})
    if used["mock"]:
        out["provider"] = "mock"
    return json.dumps({"ok": True, "data": out})
'''

SHIM = '''<script src="%(pyodide)s"></script>
<script>
{
const SRC = JSON.parse(document.getElementById("rc-src").textContent);
const GLUE = %(glue)s;
const badge = () => document.getElementById("prov");
badge().textContent = "Loading Python";
let samplePromise = null;
const getSample = () => samplePromise ??= (window.claude && claude.use ? claude.use("sample").catch(() => null) : Promise.resolve(null));
const ready = (async () => {
  const py = await loadPyodide();
  await py.loadPackage(["pyyaml", "sqlite3"]);
  for (const [path, text] of Object.entries(SRC)) {
    const full = "/home/pyodide/rc/" + path;
    py.FS.mkdirTree(full.slice(0, full.lastIndexOf("/")));
    py.FS.writeFile(full, text);
  }
  py.runPython(GLUE);
  return py;
})();
async function complete(system, user) {
  const sample = await getSample();
  if (!sample) return null;
  try {
    const r = await sample(system + "\\n\\n" + user, {modelTier: "default", cache: false});
    return r.text;
  } catch (e) {
    if (e && e.code === "not_granted") return null;
    throw new Error(e && e.code === "rate_limited" ? "Claude is rate limited right now. Try again in a minute." : (e && e.message) || "Claude did not answer.");
  }
}
const unwrap = s => { const j = JSON.parse(s); if (!j.ok) throw new Error(j.error); return j.data; };
window.RULECLOCK = {
  async config() {
    const py = await ready;
    const cfg = unwrap(py.globals.get("handle")("/v1/config", "{}"));
    const live = !!(window.claude && claude.use);
    cfg.provider = live ? "claude" : "mock";
    cfg.provider_label = "Claude, on your account";
    return cfg;
  },
  async post(path, body) {
    const py = await ready;
    if (path !== "/v1/ask") return unwrap(py.globals.get("handle")(path, JSON.stringify(body)));
    const t0 = performance.now();
    const out = unwrap(await py.globals.get("handle_ask")(JSON.stringify(body), complete));
    out.ms = Math.round(performance.now() - t0);
    return out;
  }
};
}
</script>
'''


def build() -> Path:
    page = (ROOT / "ruleclock" / "static" / "index.html").read_text()
    src = {f"ruleclock/{m}.py": (ROOT / "ruleclock" / f"{m}.py").read_text() for m in PACKAGE}
    src.update({f"notices/{p.name}": p.read_text() for p in sorted((ROOT / "notices").glob("*.md"))})
    blob = json.dumps(src).replace("<", "\\u003c")
    shim = SHIM % {"pyodide": PYODIDE, "glue": json.dumps(PY_GLUE).replace("<", "\\u003c")}
    page = page.replace("</title>", f'</title>\n<meta name="claude:search" content="{SEARCH}">', 1)
    page = page.replace(
        "With a hosted model, the drafts are real.",
        "Here the code is the repo's own Python, running in your browser, and the drafts come from Claude "
        "on your account. The first visit loads about 10 MB.")
    marker = "<script>\n{\nconst $ ="
    assert marker in page, "demo page changed: update the build marker"
    page = page.replace(marker, f'<script type="application/json" id="rc-src">{blob}</script>\n{shim}{marker}', 1)
    out = ROOT / "web" / "dist" / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page)
    return out


if __name__ == "__main__":
    print(build())
