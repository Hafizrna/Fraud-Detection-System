// FraudGuard AI dashboard
// Sends transaction data to the FastAPI /predict endpoint and updates the UI.

// Change this if the FastAPI server runs on a different host or port.
const API_BASE_URL = "http://127.0.0.1:8000";
const PREDICT_URL = `${API_BASE_URL}/predict`;
const HEALTH_URL = `${API_BASE_URL}/health`;

const FIELD_IDS = [
  "type",
  "amount",
  "oldbalanceOrg",
  "newbalanceOrig",
  "oldbalanceDest",
  "newbalanceDest",
];

const RING_CIRCUMFERENCE = 2 * Math.PI * 48;

const form = document.getElementById("transactionForm");
const analyzeBtn = document.getElementById("analyzeBtn");
const btnText = document.getElementById("btnText");
const btnSpinner = document.getElementById("btnSpinner");
const apiStatus = document.getElementById("apiStatus");
const apiStatusText = document.getElementById("apiStatusText");

document.addEventListener("DOMContentLoaded", () => {
  checkApiHealth();
  form.addEventListener("submit", analyzeTransaction);
});

async function checkApiHealth() {
  try {
    const response = await fetch(HEALTH_URL);
    const data = await response.json();
    if (response.ok && data.model_loaded) {
      setApiStatus(true, "API Connected");
    } else {
      setApiStatus(false, "API Unavailable");
    }
  } catch (error) {
    setApiStatus(false, "API Disconnected");
  }
}

function setApiStatus(connected, label) {
  apiStatus.classList.toggle("connected", connected);
  apiStatus.classList.toggle("disconnected", !connected);
  apiStatusText.textContent = label;
}

function validateForm() {
  clearFieldErrors();
  let isValid = true;

  const type = document.getElementById("type").value;
  if (!type) {
    showFieldError("type", "Please select a transaction type.");
    isValid = false;
  }

  FIELD_IDS.slice(1).forEach((fieldId) => {
    const input = document.getElementById(fieldId);
    const value = input.value.trim();

    if (value === "") {
      showFieldError(fieldId, "This field is required.");
      isValid = false;
      return;
    }

    const amount = Number(value);
    if (Number.isNaN(amount)) {
      showFieldError(fieldId, "Please enter a valid number.");
      isValid = false;
    } else if (amount < 0) {
      showFieldError(fieldId, "Value must be 0 or greater.");
      isValid = false;
    }
  });

  return isValid;
}

function showFieldError(fieldId, message) {
  const field = document.getElementById(fieldId).closest(".field");
  const error = document.getElementById(`error-${fieldId}`);
  field.classList.add("has-error");
  error.textContent = message;
}

function clearFieldErrors() {
  FIELD_IDS.forEach((fieldId) => {
    document.getElementById(fieldId).closest(".field").classList.remove("has-error");
    document.getElementById(`error-${fieldId}`).textContent = "";
  });
}

function getFormData() {
  return {
    type: document.getElementById("type").value,
    amount: Number(document.getElementById("amount").value),
    oldbalanceOrg: Number(document.getElementById("oldbalanceOrg").value),
    newbalanceOrig: Number(document.getElementById("newbalanceOrig").value),
    oldbalanceDest: Number(document.getElementById("oldbalanceDest").value),
    newbalanceDest: Number(document.getElementById("newbalanceDest").value),
  };
}

async function analyzeTransaction(event) {
  event.preventDefault();
  hideError();

  if (!validateForm()) {
    return;
  }

  const transaction = getFormData();
  showLoading();

  try {
    const response = await fetch(PREDICT_URL, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(transaction),
    });

    if (!response.ok) {
      throw await buildApiError(response);
    }

    const result = await response.json();
    if (!isValidResult(result)) {
      throw new Error("invalid-response");
    }

    updateDashboard(result, transaction);
    resetFormFields();
    setApiStatus(true, "API Connected");
    hideError();
  } catch (error) {
    console.error("Analyze failed:", error);
    showError(getFriendlyError(error));
    if (isNetworkError(error)) {
      setApiStatus(false, "API Disconnected");
    }
  } finally {
    hideLoading();
  }
}

function isValidResult(result) {
  return (
    result &&
    typeof result.prediction === "string" &&
    typeof result.fraud_probability === "number" &&
    typeof result.risk_level === "string" &&
    Array.isArray(result.risk_factors)
  );
}

async function buildApiError(response) {
  const error = new Error(`http-${response.status}`);
  error.status = response.status;
  try {
    error.payload = await response.json();
  } catch (parseError) {
    error.payload = null;
  }
  return error;
}

function isNetworkError(error) {
  if (!error) {
    return false;
  }
  const message = String(error.message || "").toLowerCase();
  return (
    error.name === "TypeError" ||
    error.name === "NetworkError" ||
    message.includes("failed to fetch") ||
    message.includes("networkerror") ||
    message.includes("load failed")
  );
}

function getFriendlyError(error) {
  if (isNetworkError(error)) {
    return "Unable to connect to the Fraud Detection API. Please make sure the FastAPI server is running at http://127.0.0.1:8000, then refresh this page.";
  }

  if (error && error.status === 422) {
    return "The transaction details could not be validated. Please check the form values and try again.";
  }

  if (error && error.status === 503) {
    return "The fraud detection model is not loaded. Please restart the FastAPI server and try again.";
  }

  if (error && (error.status === 500 || error.status === 400)) {
    return "The server could not complete this analysis. Please review the transaction values and try again.";
  }

  if (error && error.message === "invalid-response") {
    return "The API returned an unexpected response. Please refresh the page and try analyzing the transaction again.";
  }

  return "Unable to analyze this transaction right now. Refresh the page, keep the FastAPI server running, then try again.";
}

function updateDashboard(result, transaction) {
  updatePredictionStatus(result.risk_level, result.fraud_probability);
  updateRiskMeter(result.risk_level, result.fraud_probability);
  updateProbability(result.fraud_probability, result.risk_level);
  updateAssessment(result.fraud_probability, result.risk_level, result.risk_factors);
  updateTransactionSummary(transaction);
}

function updatePredictionStatus(riskLevel, probability) {
  const card = document.getElementById("predictionCard");
  const kicker = document.getElementById("predictionKicker");
  const title = document.getElementById("predictionTitle");
  const message = document.getElementById("predictionMessage");
  const percent = (Math.max(0, Math.min(probability, 1)) * 100).toFixed(2);
  const isHigh = riskLevel === "HIGH";
  const isMedium = riskLevel === "MEDIUM";

  card.classList.toggle("fraud", isHigh);
  card.classList.toggle("safe", riskLevel === "LOW");
  kicker.textContent = "Model risk assessment";

  if (isHigh) {
    title.textContent = "HIGH RISK — REVIEW REQUIRED";
    message.textContent =
      `The model predicted a ${percent}% fraud probability. This is a risk score from Logistic Regression, not confirmed fraud. Review this transaction before proceeding.`;
  } else if (isMedium) {
    title.textContent = "MEDIUM RISK — REVIEW RECOMMENDED";
    message.textContent =
      `The model predicted a ${percent}% fraud probability. This is a risk assessment, not proof of fraud. Additional verification is recommended.`;
  } else {
    title.textContent = "LOW RISK — MODEL ASSESSMENT";
    message.textContent =
      `The model predicted a ${percent}% fraud probability. This is a model risk score, not a confirmation that the transaction is legitimate.`;
  }
}

function updateRiskMeter(riskLevel, probability = 0) {
  const score = Math.round(Math.max(0, Math.min(probability, 1)) * 100);
  const card = document.getElementById("riskScoreCard");
  const arc = document.getElementById("scoreArc");
  const scoreValue = document.getElementById("scoreValue");
  const badgeText = document.getElementById("riskBadgeText");
  const labels = {
    LOW: "Low risk",
    MEDIUM: "Medium risk",
    HIGH: "High risk",
  };

  if (!card || !arc || !scoreValue || !badgeText) {
    return;
  }

  card.dataset.level = riskLevel || "";
  badgeText.textContent = labels[riskLevel] || "Awaiting analysis";
  scoreValue.textContent = String(score);
  arc.style.strokeDashoffset = String(RING_CIRCUMFERENCE * (1 - score / 100));

  document.querySelectorAll(".score-legend li").forEach((item) => {
    item.classList.toggle("is-active", item.dataset.legend === riskLevel);
  });
}

function updateProbability(probability, riskLevel) {
  const percent = Math.max(0, Math.min(probability, 1)) * 100;
  const barEl = document.getElementById("probabilityBar");
  const trackEl = document.getElementById("probabilityTrack");
  const hintEl = document.getElementById("probabilityHint");

  if (!barEl || !trackEl || !hintEl) {
    return;
  }

  barEl.style.width = `${percent}%`;
  trackEl.setAttribute("aria-valuenow", String(Math.round(percent)));
  hintEl.textContent = getProbabilityHint(probability, riskLevel);
}

function getProbabilityHint(probability, riskLevel) {
  if (riskLevel === "HIGH" || probability >= 0.7) {
    return "High model-predicted fraud probability — review required";
  }
  if (riskLevel === "MEDIUM" || probability >= 0.3) {
    return "Moderate model-predicted fraud probability";
  }
  return "Low model-predicted fraud probability";
}

function updateAssessment(probability, riskLevel, riskFactors) {
  const percent = (probability * 100).toFixed(2);
  let body = "";

  if (riskLevel === "LOW") {
    body =
      `The Logistic Regression model assigned a ${percent}% fraud probability (Low). This is a predicted risk score, not confirmed fraud.`;
  } else if (riskLevel === "MEDIUM") {
    body =
      `The Logistic Regression model assigned a ${percent}% fraud probability (Medium). This is a predicted risk score, not confirmed fraud. Additional review is recommended.`;
  } else {
    body =
      `The Logistic Regression model assigned a ${percent}% fraud probability (High). This is a predicted risk score, not confirmed fraud. Review is required before proceeding.`;
  }

  document.getElementById("assessmentText").textContent =
    `${body} Main contributing features from the trained model:`;
  renderRiskFactors(riskFactors);
}

function renderRiskFactors(riskFactors) {
  const list = document.getElementById("riskFactorList");
  if (!list) {
    return;
  }

  list.innerHTML = "";
  if (!Array.isArray(riskFactors) || riskFactors.length === 0) {
    return;
  }

  riskFactors.forEach((factor) => {
    const item = document.createElement("li");
    const increases = factor.effect === "increases_risk";
    item.className = increases ? "factor-up" : "factor-down";
    const direction = increases
      ? "increased the predicted fraud risk"
      : "decreased the predicted fraud risk";
    item.textContent = `${factor.feature} ${direction} (learned model weight).`;
    list.appendChild(item);
  });
}

function updateTransactionSummary(transaction) {
  document.getElementById("summaryType").textContent = transaction.type;
  document.getElementById("summaryAmount").textContent = formatNumber(transaction.amount);
  document.getElementById("summaryOldOrg").textContent = formatNumber(transaction.oldbalanceOrg);
  document.getElementById("summaryNewOrig").textContent = formatNumber(transaction.newbalanceOrig);
  document.getElementById("summaryOldDest").textContent = formatNumber(transaction.oldbalanceDest);
  document.getElementById("summaryNewDest").textContent = formatNumber(transaction.newbalanceDest);
}

function formatNumber(value) {
  return new Intl.NumberFormat("en-US", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(value);
}

function resetFormFields() {
  const typeField = document.getElementById("type");
  typeField.selectedIndex = 0;
  FIELD_IDS.slice(1).forEach((fieldId) => {
    document.getElementById(fieldId).value = "";
  });
  clearFieldErrors();
}

function showLoading() {
  analyzeBtn.disabled = true;
  btnText.textContent = "Analyzing Transaction...";
  btnSpinner.hidden = false;
  setFormDisabled(true);
}

function hideLoading() {
  analyzeBtn.disabled = false;
  btnText.textContent = "Analyze Transaction";
  btnSpinner.hidden = true;
  setFormDisabled(false);
}

function setFormDisabled(disabled) {
  FIELD_IDS.forEach((fieldId) => {
    document.getElementById(fieldId).disabled = disabled;
  });
}

function showError(message) {
  const banner = document.getElementById("errorBanner");
  banner.hidden = false;
  banner.textContent = message;
}

function hideError() {
  const banner = document.getElementById("errorBanner");
  banner.hidden = true;
  banner.textContent = "";
}

function clearResults() {
  const card = document.getElementById("predictionCard");
  card.classList.remove("fraud", "safe");
  document.getElementById("predictionKicker").textContent = "Model risk assessment";
  document.getElementById("predictionTitle").textContent = "Waiting for analysis";
  document.getElementById("predictionMessage").textContent =
    "Fill in the transaction form and click Analyze Transaction to see the model risk score. The score is a probability from the trained model, not confirmed fraud.";
  updateRiskMeter("", 0);
  updateProbability(0, "");
  document.getElementById("probabilityHint").textContent =
    "Probability will appear here after analysis.";
  const factorList = document.getElementById("riskFactorList");
  if (factorList) {
    factorList.innerHTML = "";
  }
}
