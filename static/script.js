// =========================================================
// FraudGuard - the JavaScript that makes the page interactive
// 1. Fills example data when you click an example button
// 2. Shows the "balance mismatch" live while you type
// 3. Sends the form to the server (/api/predict) and shows the answer
// =========================================================

const form = document.getElementById("txForm");
const submitBtn = document.getElementById("submitBtn");
const formError = document.getElementById("formError");
const diffValue = document.getElementById("diffValue");

const resultEmpty = document.getElementById("resultEmpty");
const resultFull = document.getElementById("resultFull");
const gaugeFill = document.getElementById("gaugeFill");
const probValue = document.getElementById("probValue");
const verdict = document.getElementById("verdict");
const verdictIcon = document.getElementById("verdictIcon");
const verdictTitle = document.getElementById("verdictTitle");
const verdictText = document.getElementById("verdictText");
const thresholdValue = document.getElementById("thresholdValue");
const diffResult = document.getElementById("diffResult");

const GAUGE_LENGTH = 267.04; // length of the half circle in the SVG

// Example transactions (taken from the style of the PaySim dataset)
const EXAMPLES = {
  safe: {
    type: "PAYMENT", step: 1, amount: 9839.64,
    oldbalanceOrg: 170136.0, newbalanceOrig: 160296.36,
    oldbalanceDest: 0, newbalanceDest: 0,
  },
  fraud: {
    type: "TRANSFER", step: 1, amount: 181.0,
    oldbalanceOrg: 181.0, newbalanceOrig: 0,
    oldbalanceDest: 0, newbalanceDest: 0,
  },
};

const money = (n) =>
  Number(n).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 });

// ---------- 1. Example buttons ----------
document.querySelectorAll("[data-example]").forEach((btn) => {
  btn.addEventListener("click", () => {
    const data = EXAMPLES[btn.dataset.example];
    for (const [name, value] of Object.entries(data)) {
      form.elements[name].value = value;
      form.elements[name].classList.remove("invalid");
    }
    formError.textContent = "";
    updateDiff();
  });
});

// ---------- 2. Live balance mismatch ----------
function updateDiff() {
  const v = (n) => parseFloat(form.elements[n].value) || 0;
  const diff = v("newbalanceOrig") - (v("oldbalanceOrg") - v("amount"));
  diffValue.textContent = money(diff);
  diffValue.classList.toggle("nonzero", Math.abs(diff) > 0.009);
}
form.addEventListener("input", updateDiff);

// ---------- 3. Send to the server ----------
form.addEventListener("submit", async (event) => {
  event.preventDefault(); // stop the page from reloading
  formError.textContent = "";

  // Simple check: every number box must be filled
  let ok = true;
  form.querySelectorAll("input").forEach((input) => {
    const bad = input.value === "" || Number(input.value) < 0;
    input.classList.toggle("invalid", bad);
    if (bad) ok = false;
  });
  if (!ok) {
    formError.textContent = "Please fill every box with a number (0 or more).";
    return;
  }

  const payload = Object.fromEntries(new FormData(form).entries());

  submitBtn.disabled = true;
  submitBtn.classList.add("loading");

  try {
    const response = await fetch("/api/predict", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "Something went wrong.");
    showResult(data);
  } catch (err) {
    formError.textContent = err.message;
  } finally {
    submitBtn.disabled = false;
    submitBtn.classList.remove("loading");
  }
});

function showResult(data) {
  const pct = data.fraud_probability * 100;
  const isFraud = data.is_fraud;

  resultEmpty.hidden = true;
  resultFull.hidden = false;

  // Gauge: color + how full
  gaugeFill.style.stroke = isFraud ? "var(--fraud)" : pct > 20 ? "var(--warn)" : "var(--safe)";
  gaugeFill.style.strokeDashoffset = GAUGE_LENGTH; // reset, then animate
  requestAnimationFrame(() => {
    gaugeFill.style.strokeDashoffset = GAUGE_LENGTH * (1 - data.fraud_probability);
  });

  probValue.textContent = pct < 0.1 && pct > 0 ? "<0.1%" : pct.toFixed(1) + "%";

  // Verdict box (re-trigger the little pop animation)
  verdict.classList.remove("is-fraud");
  void verdict.offsetWidth;
  verdict.style.animation = "none";
  void verdict.offsetWidth;
  verdict.style.animation = "";

  if (isFraud) {
    verdict.classList.add("is-fraud");
    verdictIcon.textContent = "!";
    verdictTitle.textContent = "Looks like fraud";
    verdictText.textContent = "This pattern is similar to fraud cases the model learned from. A real bank would stop and review it.";
  } else {
    verdictIcon.textContent = "✓";
    verdictTitle.textContent = "Looks safe";
    verdictText.textContent = "This transaction looks like a normal one to the model.";
  }

  thresholdValue.textContent = (data.threshold * 100).toFixed(0) + "%";
  diffResult.textContent = money(data.origin_diff);

  // On phones, scroll down so the answer is visible
  if (window.innerWidth < 860) {
    document.getElementById("result").scrollIntoView({ behavior: "smooth", block: "start" });
  }
}

updateDiff();
