importScripts("https://cdn.jsdelivr.net/pyodide/v0.27.7/full/pyodide.js");
async function start() {
  const py = await loadPyodide();
  const response = await fetch("grounding.py");
  if (!response.ok) throw new Error("Checker not found");
  py.runPython(await response.text());
  py.runPython(`
import json
def review(payload):
    try:
        return json.dumps(audit(*json.loads(payload)))
    except ValueError as error:
        return json.dumps({"error": str(error)})
`);
  const review = py.globals.get("review");
  self.onmessage = ({data}) => self.postMessage(JSON.parse(review(JSON.stringify(data))));
  self.postMessage("ready");
}
start().catch(() => self.postMessage({failed: true, error: "Could not load the checker. Reload to retry."}));
