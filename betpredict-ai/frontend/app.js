const form = document.querySelector("#prediction-form");
const errorBox = document.querySelector("#form-error");
const resultPanel = document.querySelector("#result-panel");
const dateInput = form.elements.match_date;
dateInput.value = new Date().toISOString().slice(0, 10);

document.querySelectorAll(".nav-link").forEach((button) => {
  button.addEventListener("click", () => {
    document.querySelectorAll(".nav-link").forEach((item) => item.classList.remove("active"));
    document.querySelectorAll(".view").forEach((view) => view.classList.remove("active"));
    button.classList.add("active");
    document.getElementById(button.dataset.view).classList.add("active");
    if (button.dataset.view === "history-view") loadHistory();
  });
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  errorBox.textContent = "";
  resultPanel.classList.add("hidden");
  const button = form.querySelector("button[type=submit]");
  button.disabled = true;
  button.querySelector("span").textContent = "ANALYZING FIXTURE...";
  try {
    const response = await fetch("/api/predict", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(Object.fromEntries(new FormData(form))),
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "Unable to generate a signal.");
    document.querySelector("#signal-text").textContent = data.signal;
    document.querySelector("#result-match").textContent = `${data.match} · ${data.league}`;
    document.querySelector("#reason-text").textContent = data.reason;
    resultPanel.classList.remove("hidden");
  } catch (error) {
    errorBox.textContent = error.message || "Could not reach the API. Is the server running?";
  } finally {
    button.disabled = false;
    button.querySelector("span").textContent = "GENERATE SIGNAL";
  }
});

async function loadHistory() {
  const body = document.querySelector("#history-body");
  body.innerHTML = '<tr><td colspan="4" class="empty-state">Loading signals…</td></tr>';
  try {
    const response = await fetch("/api/history");
    if (!response.ok) throw new Error("Could not load signal history.");
    const data = await response.json();
    document.querySelector("#win-rate").textContent = data.win_rate === null ? "—" : `${data.win_rate}%`;
    document.querySelector("#settled-count").textContent = data.settled;
    if (!data.signals.length) {
      body.innerHTML = '<tr><td colspan="4" class="empty-state">No signals yet. Generate one to get started.</td></tr>';
      return;
    }
    body.replaceChildren(...data.signals.map((entry) => {
      const row = document.createElement("tr");
      const values = [entry.match, entry.signal, entry.result, new Date(entry.created_at).toLocaleDateString()];
      values.forEach((value, index) => {
        const cell = document.createElement("td");
        cell.textContent = value;
        if (index === 2) cell.className = `result-${value.toLowerCase()}`;
        row.append(cell);
      });
      return row;
    }));
  } catch (error) {
    body.innerHTML = `<tr><td colspan="4" class="empty-state">${escapeHtml(error.message)}</td></tr>`;
  }
}

function escapeHtml(value) {
  const element = document.createElement("span");
  element.textContent = value;
  return element.innerHTML;
}

document.querySelector("#refresh-history").addEventListener("click", loadHistory);
document.querySelector("#train-button").addEventListener("click", async (event) => {
  const button = event.currentTarget;
  const status = document.querySelector("#train-status");
  button.disabled = true;
  status.textContent = "Training on sample data…";
  try {
    const response = await fetch("/api/train", { method: "POST" });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "Training failed.");
    status.textContent = `Training complete · ${data.rows} fictional fixtures · ${data.model_family}`;
  } catch (error) {
    status.textContent = error.message || "Training failed.";
  } finally {
    button.disabled = false;
  }
});
