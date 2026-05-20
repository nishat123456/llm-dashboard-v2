const BASE = "";

async function loadModels() {
  try {
    const res = await fetch(`${BASE}/models`);
    const { models } = await res.json();
    const sel = document.getElementById("model-select");
    sel.innerHTML = `<option value="">— select model —</option>`;
    models.forEach(m => {
      const opt = document.createElement("option");
      opt.value = m;
      opt.textContent = m;
      sel.appendChild(opt);
    });
  } catch (e) {
    console.error("Failed to load models", e);
  }
}

async function loadStats() {
  const model = document.getElementById("model-select").value;
  const grid = document.getElementById("stats-grid");
  const noData = document.getElementById("no-data");
  grid.style.display = "none";
  noData.style.display = "none";

  if (!model) return;

  try {
    const res = await fetch(`${BASE}/stats/${encodeURIComponent(model)}`);
    if (res.status === 404) { noData.style.display = "block"; return; }
    const d = await res.json();

    const cards = [
      { label: "Total Requests", value: d.total_requests.toLocaleString(), sub: "" },
      { label: "Avg Latency", value: `${d.avg_latency_ms} ms`, sub: `p95: ${d.p95_latency_ms} ms` },
      { label: "Success Rate", value: `${(d.success_rate * 100).toFixed(1)}%`, sub: "" },
      { label: "Prompt Tokens", value: d.total_prompt_tokens.toLocaleString(), sub: "total" },
      { label: "Completion Tokens", value: d.total_completion_tokens.toLocaleString(), sub: "total" },
      { label: "Provider", value: d.provider, sub: d.model_name },
    ];

    grid.innerHTML = cards.map(c => `
      <div class="stat-card">
        <div class="stat-label">${c.label}</div>
        <div class="stat-value">${c.value}</div>
        ${c.sub ? `<div class="stat-sub">${c.sub}</div>` : ""}
      </div>
    `).join("");

    grid.style.display = "grid";
  } catch (e) {
    console.error("Failed to load stats", e);
  }
}

document.getElementById("ingest-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const status = document.getElementById("ingest-status");
  status.textContent = "Sending…";
  status.className = "";

  const payload = {
    model_name: document.getElementById("f-model").value.trim(),
    provider: document.getElementById("f-provider").value,
    prompt_tokens: parseInt(document.getElementById("f-prompt").value),
    completion_tokens: parseInt(document.getElementById("f-completion").value),
    latency_ms: parseFloat(document.getElementById("f-latency").value),
    success: document.getElementById("f-success").value === "true",
    timestamp: Date.now() / 1000,
  };

  try {
    const res = await fetch(`${BASE}/ingest`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (res.ok) {
      status.textContent = "Queued to Kafka.";
      status.className = "ok";
    } else {
      const err = await res.json();
      status.textContent = `Error: ${JSON.stringify(err.detail)}`;
      status.className = "err";
    }
  } catch (err) {
    status.textContent = `Network error: ${err.message}`;
    status.className = "err";
  }
});

document.getElementById("load-btn").addEventListener("click", loadStats);
document.getElementById("refresh-models-btn").addEventListener("click", loadModels);

loadModels();
