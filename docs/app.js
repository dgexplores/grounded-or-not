const el = id => document.getElementById(id);
const samples = [
  "Unused tickets are refundable within 14 days of purchase, but booking fees are refundable.",
  "Unused tickets are eligible for a refund within 14 days of purchase. Refunds reach the original payment method within 5 working days.",
  "Unused tickets are refundable within 5 days of purchase. Customers get free parking.",
  "Booking fees are refundable.",
  "Customers get free parking."
];
let worker, timer;
function clearResults() {
  el("results").replaceChildren();
  el("download").hidden = true;
  el("status").textContent = "Check the answer to see its claims here.";
}
function choose() {
  clearResults();
  if (el("sample").selectedIndex === 5) return;
  el("policy").value = "Unused tickets are refundable within 14 days of purchase.\nBooking fees are not refundable.\nRefunds reach the original payment method within 5 business days.";
  el("answer").value = samples[el("sample").selectedIndex];
  el("lines").value = "";
}
function card(label, text, detail, warning, match) {
  const box = document.createElement("article");
  const title = document.createElement("b");
  title.textContent = label;
  if (warning) title.className = "warn";
  const note = document.createElement("p");
  note.textContent = detail;
  box.append(title, text, note);
  if (match) {
    box.dataset.line = match.line;
    const button = document.createElement("button");
    button.className = "source";
    const heading = document.createElement("strong");
    heading.textContent = (warning ? "Review" : "Evidence") + " · Line " + match.line + " ↗";
    button.append(heading, match.text);
    box.append(button);
    box.onclick = () => {
      const policy = el("policy");
      const lines = policy.value.split("\n");
      const offset = lines.slice(0, match.line - 1).reduce((sum, line) => sum + line.length + 1, 0);
      document.querySelectorAll("article.active").forEach(item => item.classList.remove("active"));
      box.classList.add("active");
      policy.focus({preventScroll: true});
      policy.setSelectionRange(offset, offset + lines[match.line - 1].length);
      policy.scrollIntoView({block: "nearest"});
    };
  }
  el("results").append(box);
}
function render({claims, missing}) {
  el("download").hidden = false;
  el("download").onclick = () => {
    const file = new Blob([JSON.stringify({claims, missing}, null, 2)], {type: "application/json"});
    const link = document.createElement("a");
    link.href = URL.createObjectURL(file);
    link.download = "policy-review.json";
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 1000);
  };
  const count = claims.filter(c => c.verdict === "supported").length;
  el("status").textContent = count + " of " + claims.length + " claims supported · " + missing.length + " required statements missing";
  for (const c of claims) {
    const match = c.evidence || c.closest_match;

    card(c.verdict, c.claim, c.reason, !c.evidence, match);
  }
  for (const m of missing) card("Missing · Line " + m.line, m.text, "Required but not verified in this answer.", true, m);
}
let corrected = false;
function resetComparison() {
  corrected = false;
  el("phrase").textContent = "Booking fees are refundable.";
  el("flip").textContent = "Add “not” and compare →";
}
el("flip").onclick = () => {
  if (corrected) {
    resetComparison();
  } else {
    corrected = true;
    const word = document.createElement("mark");
    word.textContent = "not";
    el("phrase").replaceChildren("Booking fees are ", word, " refundable.");
    el("flip").textContent = "Remove “not” and compare →";
  }
  el("sample").selectedIndex = 0;
  choose();
  if (corrected) {
    el("answer").value = samples[0].replace("fees are refundable", "fees are not refundable");
    el("sample").selectedIndex = 5;
  }
  run();
};
function busy(value) {
  el("flip").disabled = value;
  for (const control of el("form").elements) control.disabled = value;
  el("submit").textContent = value ? "Checking…" : "Check answer →";
}
function fail() {
  clearTimeout(timer);
  worker.terminate();
  busy(false);
  el("status").textContent = "Checker unavailable. Check your connection and reload this page.";
  el("submit").textContent = "Reload checker";
  el("submit").onclick = event => { event.preventDefault(); location.reload(); };
}
function run() {
  clearResults();
  const lines = el("lines").value.trim();
  if (lines && !/^\d+(\s*,\s*\d+)*$/.test(lines)) {
    el("status").textContent = "Enter line numbers separated by commas.";
    return;
  }
  busy(true);
  timer = setTimeout(fail, 10000);
  worker.postMessage([el("policy").value, el("answer").value, lines ? lines.split(",").map(Number) : []]);
}
choose();
el("sample").onchange = () => {
  resetComparison();
  el("compare").style.display = el("sample").selectedIndex === 0 ? "" : "none";
  el("compare").hidden = false;
  choose();
  if (el("sample").selectedIndex !== 5) run();
};
el("flip").title = "Loads the ticket example and replaces both inputs";
for (const id of ["policy", "answer", "lines"]) el(id).oninput = () => {
  clearResults();
  corrected = false;
  if (id !== "lines") {
    el("sample").selectedIndex = 5;
    el("compare").hidden = true;
    el("compare").style.display = "none";
  }
};
el("form").onsubmit = event => { event.preventDefault(); run(); };
worker = new Worker("worker.js");
timer = setTimeout(fail, 60000);
worker.onerror = fail;
worker.onmessage = ({data}) => {
  if (data.failed) return fail();
  clearTimeout(timer);
  busy(false);
  if (data === "ready") {
    if (el("sample").selectedIndex !== 5) run();
  } else if (data.error) el("status").textContent = data.error;
  else {
    render(data);
    if (el("sample").selectedIndex === 0 || corrected) {
      if (el("phrase").firstChild?.textContent.includes(" · ")) el("phrase").firstChild.remove();
      el("phrase").prepend(data.claims[1]?.verdict === "supported" ? "✓ Supported · " : "× Unsupported · ");
    }
  }
};
