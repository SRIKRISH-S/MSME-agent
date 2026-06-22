/**
 * MSME Order + Inventory Agent — Frontend Application
 * Connects to FastAPI backend at localhost:8000
 * Handles order processing, inventory display, and order history.
 */

// ============================================================
// Configuration
// ============================================================

const API_BASE = "https://msme-agent-l22d.onrender.com";

// ============================================================
// State
// ============================================================

let isProcessing = false;
let lastResult = null;

// ============================================================
// Initialization
// ============================================================

document.addEventListener("DOMContentLoaded", () => {
  initTabs();
  loadSampleOrders();
  checkApiHealth();
  loadInventory();
  loadHistory();
});

// ============================================================
// Tab Navigation
// ============================================================

function initTabs() {
  const tabBtns = document.querySelectorAll(".tab-btn");
  tabBtns.forEach((btn) => {
    btn.addEventListener("click", () => {
      const target = btn.dataset.tab;

      // Update active tab button
      tabBtns.forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");

      // Show target content
      document.querySelectorAll(".tab-content").forEach((c) => c.classList.remove("active"));
      document.getElementById(`content-${target}`).classList.add("active");

      // Refresh data when switching tabs
      if (target === "inventory") loadInventory();
      if (target === "reorders") loadReorders();
      if (target === "history") loadHistory();
      if (target === "analytics") loadAnalytics();
    });
  });
}

// ============================================================
// API Health Check
// ============================================================

async function checkApiHealth() {
  const badge = document.getElementById("badge-api-status");
  try {
    const res = await fetch(`${API_BASE}/`);
    if (res.ok) {
      badge.textContent = "API Connected";
      badge.className = "badge badge-live";
    } else {
      throw new Error("Not OK");
    }
  } catch {
    badge.textContent = "API Offline";
    badge.className = "badge badge-live";
    badge.style.background = "rgba(244, 63, 94, 0.12)";
    badge.style.color = "#f43f5e";
    badge.style.borderColor = "rgba(244, 63, 94, 0.2)";
  }
}

// ============================================================
// Sample Orders
// ============================================================

async function loadSampleOrders() {
  const container = document.getElementById("sample-orders");

  try {
    const res = await fetch(`${API_BASE}/api/sample-orders`);
    if (res.ok) {
      const data = await res.json();
      renderSampleOrders(container, data.samples);
      return;
    }
  } catch {
    // API not available, use built-in fallback
  }

  // Fallback samples
  const fallback = [
    { id: 1, label: "Simple Order", text: "I need 10 kg rice, 5 litres oil, and 2 kg sugar please" },
    { id: 2, label: "Shortage Trigger", text: "Please send 100 kg rice, 50 kg sugar, 20 kg tea, and 15 kg ghee urgently" },
    { id: 3, label: "Hindi-English", text: "Bhai 15 kg atta, 10 litre tel, aur 5 kg cheeni bhej do jaldi" },
    { id: 4, label: "WhatsApp Style", text: "hello bhaiya.. mujhe 8kg dal chahiye, 3kg haldi, 12 sabun, aur 20 packet biscuit" },
    { id: 5, label: "Bulk Order", text: "Need: rice 25kg, wheat flour 20kg, oil 15L, sugar 10kg, salt 8kg, tea 5kg, dal 10kg" },
  ];
  renderSampleOrders(container, fallback);
}

function renderSampleOrders(container, samples) {
  container.innerHTML = samples
    .map(
      (s) => `
    <button class="sample-btn" onclick="loadSample('${escapeHtml(s.text)}')" title="${escapeHtml(s.text)}">
      <span class="sample-label">${escapeHtml(s.label)}</span>
      <span class="sample-text">${escapeHtml(s.text)}</span>
    </button>
  `
    )
    .join("");
}

function loadSample(text) {
  document.getElementById("order-input").value = text;
  document.getElementById("order-input").focus();
  showToast("info", "📋 Sample loaded — click Analyze to process");
}

// ============================================================
// Core: Analyze Order
// ============================================================

async function analyzeOrder() {
  const input = document.getElementById("order-input");
  const orderText = input.value.trim();

  if (!orderText) {
    showToast("error", "Please enter an order message first.");
    input.focus();
    return;
  }

  if (orderText.length < 3) {
    showToast("error", "Order text is too short. Enter at least 3 characters.");
    return;
  }

  if (isProcessing) return;
  isProcessing = true;

  const btn = document.getElementById("btn-analyze");
  btn.disabled = true;
  btn.innerHTML = '<span class="spinner"></span> Processing...';

  // Show pipeline card with "running" states immediately
  showPipelineRunning();

  try {
    const res = await fetch(`${API_BASE}/api/process-order`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ order_text: orderText }),
    });

    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `HTTP ${res.status}`);
    }

    const result = await res.json();
    lastResult = result;

    renderResults(result);
    showToast("success", `✅ Order #${result.order_id} processed in ${result.total_duration_ms}ms`);
  } catch (err) {
    showToast("error", `❌ ${err.message}`);
    hidePipeline();
  } finally {
    isProcessing = false;
    btn.disabled = false;
    btn.innerHTML = "🚀 Analyze Order";
  }
}

// ============================================================
// Show Pipeline Steps (running state)
// ============================================================

function showPipelineRunning() {
  document.getElementById("empty-state").style.display = "none";
  document.getElementById("pipeline-card").style.display = "";

  const stepNames = [
    "Parse Order (LLM)",
    "Check Inventory",
    "Detect Shortages",
    "Generate Purchase Request",
    "Update Inventory",
    "Generate Summary (LLM)",
  ];

  const stepsContainer = document.getElementById("pipeline-steps");
  stepsContainer.innerHTML = stepNames
    .map(
      (name, i) => `
    <div class="step-row running" style="animation-delay: ${i * 0.08}s" id="step-live-${i + 1}">
      <div class="step-icon running">⏳</div>
      <span class="step-name">${name}</span>
      <span class="step-detail">Waiting...</span>
      <span class="step-time">—</span>
    </div>
  `
    )
    .join("");
}

function hidePipeline() {
  document.getElementById("pipeline-card").style.display = "none";
  document.getElementById("empty-state").style.display = "";
}

// ============================================================
// Render Full Results
// ============================================================

function renderResults(result) {
  // --- Stats Row ---
  renderStats(result);

  // --- Pipeline Steps ---
  renderPipelineSteps(result.steps, result.total_duration_ms);

  // --- Confidence & Priority Meters ---
  renderMeters(result);

  // --- Items Table ---
  renderItemsTable(result.inventory_check || result.fulfilled_items || []);

  // --- Purchase Request ---
  renderPurchaseRequest(result.purchase_request);

  // --- Summary ---
  renderSummary(result.summary);
}

// ============================================================
// Stats Row
// ============================================================

function renderStats(result) {
  const statsRow = document.getElementById("stats-row");
  const items = result.inventory_check || result.fulfilled_items || [];
  const totalItems = items.length;
  const inStock = items.filter((i) => i.status === "in_stock").length;
  const shortages = items.filter((i) => i.status === "shortage").length;
  const notFound = items.filter((i) => i.status === "not_found").length;

  // Compute scores
  const scores = computeScores(result);

  const hasFulfilled = items.some(i => i.status !== "not_found" && (i.requested - (i.shortage || 0)) > 0);
  let invoiceCardHtml = "";
  if (result.status !== "error" && result.status !== "no_items_found" && hasFulfilled) {
    invoiceCardHtml = `
      <div class="stat-card clickable" onclick="showInvoice(${result.order_id})" style="cursor: pointer; border-color: rgba(16, 185, 129, 0.35); background: rgba(16, 185, 129, 0.08);">
        <div class="stat-value emerald">📄</div>
        <div class="stat-label" style="color: var(--accent-emerald); font-weight: 600;">View Invoice</div>
      </div>
    `;
  }

  statsRow.innerHTML = `
    <div class="stat-card">
      <div class="stat-value indigo">${totalItems}</div>
      <div class="stat-label">Items Parsed</div>
    </div>
    <div class="stat-card">
      <div class="stat-value emerald">${inStock}</div>
      <div class="stat-label">In Stock</div>
    </div>
    <div class="stat-card">
      <div class="stat-value amber">${shortages}</div>
      <div class="stat-label">Shortages</div>
    </div>
    <div class="stat-card">
      <div class="stat-value rose">${notFound}</div>
      <div class="stat-label">Not Found</div>
    </div>
    <div class="stat-card">
      <div class="stat-value sky">${result.total_duration_ms}ms</div>
      <div class="stat-label">Pipeline Time</div>
    </div>
    ${invoiceCardHtml}
  `;
  statsRow.style.display = "";
}

// ============================================================
// Pipeline Steps (completed)
// ============================================================

function renderPipelineSteps(steps, totalMs) {
  const container = document.getElementById("pipeline-steps");
  document.getElementById("pipeline-total-time").textContent = `${totalMs}ms total`;

  container.innerHTML = steps
    .map(
      (step, i) => `
    <div class="step-row ${step.status}" style="animation-delay: ${i * 0.1}s">
      <div class="step-icon ${step.status}">
        ${getStepIcon(step.status)}
      </div>
      <span class="step-name">${escapeHtml(step.step_name)}</span>
      <span class="step-detail">${escapeHtml(step.detail)}</span>
      <span class="step-time">${step.duration_ms}ms</span>
    </div>
  `
    )
    .join("");

  document.getElementById("pipeline-card").style.display = "";
}

function getStepIcon(status) {
  switch (status) {
    case "completed": return "✅";
    case "warning": return "⚠️";
    case "running": return "⏳";
    case "skipped": return "⏭️";
    case "error": return "❌";
    default: return "⏳";
  }
}

// ============================================================
// Confidence & Priority Scores
// ============================================================

function computeScores(result) {
  const items = result.inventory_check || result.fulfilled_items || [];
  const totalItems = items.length || 1;

  // Confidence: how many items were found in inventory
  const foundItems = items.filter((i) => i.status !== "not_found").length;
  const confidence = Math.round((foundItems / totalItems) * 100);

  // Priority: based on shortage severity
  const shortages = items.filter((i) => i.shortage > 0);
  let priority = 0;
  if (shortages.length === 0) {
    priority = 10; // Low priority — everything in stock
  } else {
    const shortageRatio = shortages.length / totalItems;
    const totalShortageCost = result.shortage_report?.total_shortage_cost || 0;
    priority = Math.min(100, Math.round(shortageRatio * 60 + Math.min(totalShortageCost / 200, 40)));
  }

  // Reorder score
  const reorder = priority > 50 ? "URGENT" : priority > 25 ? "RECOMMENDED" : "NOT NEEDED";

  return { confidence, priority, reorder };
}

function renderMeters(result) {
  const scores = computeScores(result);
  const meterRow = document.getElementById("meter-row");

  meterRow.innerHTML = `
    <div class="meter">
      <div class="meter-label">Extraction Confidence</div>
      <div class="meter-bar">
        <div class="meter-fill indigo" style="width: 0%;" data-target="${scores.confidence}"></div>
      </div>
      <div class="meter-value" style="color: var(--accent-indigo);">${scores.confidence}%</div>
    </div>
    <div class="meter">
      <div class="meter-label">Priority Score</div>
      <div class="meter-bar">
        <div class="meter-fill ${scores.priority > 50 ? "rose" : scores.priority > 25 ? "amber" : "emerald"}"
             style="width: 0%;" data-target="${scores.priority}"></div>
      </div>
      <div class="meter-value" style="color: ${scores.priority > 50 ? "var(--accent-rose)" : scores.priority > 25 ? "var(--accent-amber)" : "var(--accent-emerald)"};">
        ${scores.priority}/100
      </div>
    </div>
    <div class="meter">
      <div class="meter-label">Reorder Recommendation</div>
      <div class="meter-bar">
        <div class="meter-fill ${scores.reorder === "URGENT" ? "rose" : scores.reorder === "RECOMMENDED" ? "amber" : "emerald"}"
             style="width: 0%;" data-target="${scores.reorder === "URGENT" ? 100 : scores.reorder === "RECOMMENDED" ? 60 : 20}"></div>
      </div>
      <div class="meter-value" style="color: ${scores.reorder === "URGENT" ? "var(--accent-rose)" : scores.reorder === "RECOMMENDED" ? "var(--accent-amber)" : "var(--accent-emerald)"};">
        ${scores.reorder}
      </div>
    </div>
  `;

  document.getElementById("meters-card").style.display = "";

  // Animate meter fills
  requestAnimationFrame(() => {
    setTimeout(() => {
      document.querySelectorAll(".meter-fill[data-target]").forEach((el) => {
        el.style.width = `${el.dataset.target}%`;
      });
    }, 100);
  });
}

// ============================================================
// Items Table
// ============================================================

function renderItemsTable(items) {
  const tbody = document.getElementById("items-tbody");

  if (!items || items.length === 0) {
    document.getElementById("items-card").style.display = "none";
    return;
  }

  tbody.innerHTML = items
    .map(
      (item) => `
    <tr>
      <td class="item-name">${escapeHtml(item.item)}</td>
      <td>${item.requested} ${escapeHtml(item.unit || "")}</td>
      <td>${item.available}</td>
      <td>${item.fulfilled ?? Math.min(item.requested, item.available)}</td>
      <td>${item.shortage > 0 ? item.shortage : "—"}</td>
      <td>
        <span class="status-badge status-${item.status}">
          ${getStatusEmoji(item.status)} ${formatStatus(item.status)}
        </span>
      </td>
    </tr>
  `
    )
    .join("");

  document.getElementById("items-card").style.display = "";
}

function getStatusEmoji(status) {
  switch (status) {
    case "in_stock": return "✅";
    case "shortage": return "⚠️";
    case "not_found": return "❌";
    default: return "❓";
  }
}

function formatStatus(status) {
  return status.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
}

// ============================================================
// Purchase Request
// ============================================================

function renderPurchaseRequest(pr) {
  if (!pr) {
    document.getElementById("pr-card").style.display = "none";
    return;
  }

  document.getElementById("pr-header").innerHTML = `
    <div>
      <span style="font-weight: 600; color: var(--text-secondary);">PR #${pr.pr_id}</span>
      <span class="pr-total" style="margin-left: 12px;">₹${pr.total_estimated_cost.toLocaleString("en-IN")}</span>
    </div>
    <span class="pr-status ${pr.needs_approval ? "needs-approval" : "auto-approved"}">
      ${pr.needs_approval ? "🔒 Needs Approval" : "✅ Auto Approved"}
    </span>
  `;

  document.getElementById("pr-items").innerHTML = pr.items
    .map(
      (item) => `
    <div class="pr-item">
      <span class="pr-item-name">${escapeHtml(item.item_name)}</span>
      <span class="pr-item-qty">${item.quantity_needed} ${escapeHtml(item.unit)}</span>
      <span class="pr-item-cost">₹${item.estimated_cost.toLocaleString("en-IN")}</span>
    </div>
  `
    )
    .join("");

  document.getElementById("pr-card").style.display = "";
}

// ============================================================
// Summary
// ============================================================

function renderSummary(summary) {
  if (!summary) {
    document.getElementById("summary-card").style.display = "none";
    return;
  }

  document.getElementById("summary-text").textContent = summary;
  document.getElementById("summary-card").style.display = "";
}

// ============================================================
// Clear Results
// ============================================================

function clearResults() {
  document.getElementById("order-input").value = "";
  document.getElementById("stats-row").style.display = "none";
  document.getElementById("pipeline-card").style.display = "none";
  document.getElementById("meters-card").style.display = "none";
  document.getElementById("items-card").style.display = "none";
  document.getElementById("pr-card").style.display = "none";
  document.getElementById("summary-card").style.display = "none";
  document.getElementById("empty-state").style.display = "";
  lastResult = null;
  showToast("info", "🧹 Results cleared");
}

// ============================================================
// Inventory Tab
// ============================================================

async function loadInventory() {
  const grid = document.getElementById("inventory-grid");
  grid.innerHTML = '<p style="color: var(--text-muted); font-size: 0.82rem;">Loading...</p>';

  try {
    const res = await fetch(`${API_BASE}/api/inventory`);
    if (!res.ok) throw new Error("Failed to load");
    const data = await res.json();
    const items = data.items || [];

    if (items.length === 0) {
      grid.innerHTML = '<p style="color: var(--text-muted);">No inventory items found. Run seed_data.py to populate.</p>';
      return;
    }

    grid.innerHTML = items
      .map((item) => {
        const isLow = item.quantity <= item.reorder_level;
        return `
      <div class="inv-card ${isLow ? "low-stock" : ""}" id="inv-card-${escapeHtml(item.item_name)}">
        <div class="inv-name">${escapeHtml(item.item_name)}</div>
        <div class="inv-qty-display">
          <span class="inv-qty ${isLow ? "low" : ""}" id="inv-qty-label-${escapeHtml(item.item_name)}">${item.quantity}</span>
          <span class="inv-unit">${escapeHtml(item.unit)}</span>
        </div>
        <div class="inv-edit-controls" id="inv-controls-${escapeHtml(item.item_name)}">
          <button class="inv-btn inv-btn-minus" onclick="adjustStock('${escapeHtml(item.item_name)}', -1)" title="Decrease by 1">−</button>
          <input type="number" class="inv-qty-input" id="inv-input-${escapeHtml(item.item_name)}" 
            value="${item.quantity}" min="0" 
            onchange="markDirty('${escapeHtml(item.item_name)}')"
            onkeydown="if(event.key==='Enter') saveStock('${escapeHtml(item.item_name)}')">
          <button class="inv-btn inv-btn-plus" onclick="adjustStock('${escapeHtml(item.item_name)}', 1)" title="Increase by 1">+</button>
        </div>
        <button class="inv-save-btn" id="inv-save-${escapeHtml(item.item_name)}" onclick="saveStock('${escapeHtml(item.item_name)}')" title="Save new quantity">
          💾 Save
        </button>
        <div class="inv-price">₹${item.unit_price}/${item.unit}</div>
        <span class="inv-category">${escapeHtml(item.category)}</span>
        ${isLow ? '<div style="margin-top: 6px; font-size: 0.68rem; color: var(--accent-amber);">⚠️ Low Stock (reorder at ' + item.reorder_level + ')</div>' : ""}
      </div>
    `;
      })
      .join("");
  } catch {
    grid.innerHTML = '<p style="color: var(--accent-rose); font-size: 0.82rem;">⚠️ Could not load inventory — is the backend running?</p>';
  }
}


function adjustStock(itemName, delta) {
  const input = document.getElementById(`inv-input-${itemName}`);
  if (!input) return;
  const newVal = Math.max(0, parseInt(input.value || "0") + delta);
  input.value = newVal;
  markDirty(itemName);
}


function markDirty(itemName) {
  const saveBtn = document.getElementById(`inv-save-${itemName}`);
  const card = document.getElementById(`inv-card-${itemName}`);
  if (saveBtn) {
    saveBtn.classList.add("dirty");
  }
  if (card) {
    card.classList.add("editing");
  }
}


async function saveStock(itemName) {
  const input = document.getElementById(`inv-input-${itemName}`);
  const saveBtn = document.getElementById(`inv-save-${itemName}`);
  const label = document.getElementById(`inv-qty-label-${itemName}`);

  if (!input) return;

  const newQty = parseInt(input.value || "0");
  if (isNaN(newQty) || newQty < 0) {
    showToast("error", "❌ Invalid quantity — must be 0 or more.");
    return;
  }

  // Show saving state
  saveBtn.innerHTML = '<span class="spinner"></span>';
  saveBtn.disabled = true;

  try {
    const res = await fetch(`${API_BASE}/api/inventory`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ item_name: itemName, quantity: newQty }),
    });

    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `HTTP ${res.status}`);
    }

    const result = await res.json();

    // Update the displayed quantity label
    if (label) {
      label.textContent = newQty;
      // Update low stock styling
      const card = document.getElementById(`inv-card-${itemName}`);
      if (card) {
        card.classList.remove("editing");
        // Flash success
        card.classList.add("save-success");
        setTimeout(() => card.classList.remove("save-success"), 1500);
      }
    }

    saveBtn.classList.remove("dirty");
    showToast("success", `✅ ${itemName} updated to ${newQty} units`);

    // Reload to get fresh reorder-level colors
    setTimeout(() => loadInventory(), 800);

  } catch (err) {
    showToast("error", `❌ Failed to update ${itemName}: ${err.message}`);
  } finally {
    saveBtn.innerHTML = "💾 Save";
    saveBtn.disabled = false;
  }
}

// ============================================================
// History Tab
// ============================================================

async function loadHistory() {
  const list = document.getElementById("history-list");
  list.innerHTML = '<p style="color: var(--text-muted); font-size: 0.82rem;">Loading...</p>';

  try {
    const res = await fetch(`${API_BASE}/api/orders?limit=20`);
    if (!res.ok) throw new Error("Failed");
    const data = await res.json();
    const orders = data.orders || [];

    if (orders.length === 0) {
      list.innerHTML = '<p style="color: var(--text-muted);">No orders processed yet. Try analyzing an order!</p>';
      return;
    }

    list.innerHTML = orders
      .map(
        (order) => {
          const isProcessable = order.status !== "error" && order.status !== "no_items_found";
          const invoiceBtn = isProcessable
            ? `<button class="btn btn-secondary" style="padding: 4px 8px; font-size: 0.68rem; margin-left: 8px; border-radius: var(--radius-sm); border-color: rgba(99, 102, 241, 0.2);" onclick="event.stopPropagation(); showInvoice(${order.id})">📄 Invoice</button>`
            : "";
          return `
            <div class="history-item" onclick="loadOrderToInput('${escapeHtml(order.order_text)}')" title="Click to re-analyze">
              <span class="history-id">#${order.id}</span>
              <span class="history-text">${escapeHtml(order.order_text)}</span>
              <div style="display: flex; align-items: center; gap: 8px; margin-left: auto;">
                <span class="history-status status-badge status-${order.status === "completed" ? "in-stock" : order.status === "completed_with_shortages" ? "shortage" : "not-found"}">
                  ${order.status === "completed" ? "✅" : order.status === "completed_with_shortages" ? "⚠️" : "❌"} ${formatStatus(order.status)}
                </span>
                ${invoiceBtn}
                <span class="history-time">${formatTime(order.created_at)}</span>
              </div>
            </div>
          `;
        }
      )
      .join("");
  } catch {
    list.innerHTML = '<p style="color: var(--accent-rose); font-size: 0.82rem;">⚠️ Could not load history.</p>';
  }
}

function loadOrderToInput(text) {
  document.getElementById("order-input").value = text;
  // Switch to dashboard tab
  document.querySelector('[data-tab="dashboard"]').click();
  showToast("info", "📋 Order loaded — click Analyze to re-process");
}

// ============================================================
// Utility Functions
// ============================================================

function escapeHtml(str) {
  if (!str) return "";
  const div = document.createElement("div");
  div.textContent = str;
  return div.innerHTML;
}

function formatTime(isoStr) {
  if (!isoStr) return "";
  try {
    const d = new Date(isoStr);
    return d.toLocaleTimeString("en-IN", { hour: "2-digit", minute: "2-digit" });
  } catch {
    return isoStr;
  }
}

// ============================================================
// Toast Notifications
// ============================================================

function showToast(type, message) {
  const container = document.getElementById("toast-container");
  const toast = document.createElement("div");
  toast.className = `toast ${type}`;
  toast.innerHTML = `<span>${message}</span>`;
  container.appendChild(toast);

  setTimeout(() => {
    toast.style.transition = "opacity 0.3s, transform 0.3s";
    toast.style.opacity = "0";
    toast.style.transform = "translateX(40px)";
    setTimeout(() => toast.remove(), 300);
  }, 4000);
}

// ============================================================
// Keyboard Shortcut: Ctrl+Enter to analyze
// ============================================================

document.addEventListener("keydown", (e) => {
  if ((e.ctrlKey || e.metaKey) && e.key === "Enter") {
    e.preventDefault();
    analyzeOrder();
  }
});

// ============================================================
// Analytics Tab Logic
// ============================================================

async function loadAnalytics() {
  const kpiContainer = document.getElementById("analytics-kpis");
  const topItemsChart = document.getElementById("top-items-chart");
  const categoryChart = document.getElementById("category-chart");

  kpiContainer.innerHTML = '<p style="color: var(--text-muted); font-size: 0.82rem;">Loading...</p>';
  topItemsChart.innerHTML = '<p style="color: var(--text-muted); font-size: 0.82rem;">Loading...</p>';
  categoryChart.innerHTML = '<p style="color: var(--text-muted); font-size: 0.82rem;">Loading...</p>';

  try {
    const res = await fetch(`${API_BASE}/api/analytics`);
    if (!res.ok) throw new Error("Failed to load analytics");
    const data = await res.json();

    // Render KPIs
    kpiContainer.innerHTML = `
      <div class="card" style="padding: 16px;">
        <div style="font-size: 0.72rem; color: var(--text-muted); text-transform: uppercase; font-weight: 600;">Success Rate</div>
        <div style="font-size: 1.8rem; font-weight: 800; color: var(--accent-emerald); margin: 6px 0;">${data.orders.success_rate}%</div>
        <div style="font-size: 0.68rem; color: var(--text-muted);">${data.orders.completed} of ${data.orders.total} orders processed successfully</div>
      </div>
      <div class="card" style="padding: 16px;">
        <div style="font-size: 0.72rem; color: var(--text-muted); text-transform: uppercase; font-weight: 600;">Total Stock Value</div>
        <div style="font-size: 1.8rem; font-weight: 800; color: var(--accent-indigo); margin: 6px 0;">₹${data.inventory.total_stock_value.toLocaleString("en-IN")}</div>
        <div style="font-size: 0.68rem; color: var(--text-muted);">${data.inventory.total_items} unique items in catalog</div>
      </div>
      <div class="card" style="padding: 16px;">
        <div style="font-size: 0.72rem; color: var(--text-muted); text-transform: uppercase; font-weight: 600;">Inventory Health</div>
        <div style="font-size: 1.8rem; font-weight: 800; color: ${data.inventory.health_score > 75 ? "var(--accent-emerald)" : "var(--accent-amber)"}; margin: 6px 0;">${data.inventory.health_score}%</div>
        <div style="font-size: 0.68rem; color: var(--text-muted);">${data.inventory.low_stock_count} items low / out of stock</div>
      </div>
      <div class="card" style="padding: 16px;">
        <div style="font-size: 0.72rem; color: var(--text-muted); text-transform: uppercase; font-weight: 600;">Reorder Funding</div>
        <div style="font-size: 1.8rem; font-weight: 800; color: var(--accent-amber); margin: 6px 0;">₹${data.purchase_requests.total_value.toLocaleString("en-IN")}</div>
        <div style="font-size: 0.68rem; color: var(--text-muted);">${data.purchase_requests.pending_approval} PRs pending human approval</div>
      </div>
    `;

    // Render Top Ordered Items Chart
    const maxRequested = data.top_items.length > 0 ? Math.max(...data.top_items.map(i => i.total_requested)) : 1;
    if (data.top_items.length === 0) {
      topItemsChart.innerHTML = '<p style="color: var(--text-muted);">No sales data available yet.</p>';
    } else {
      topItemsChart.innerHTML = `
        <div class="bar-chart-container">
          ${data.top_items.map(item => {
            const pct = maxRequested > 0 ? Math.round((item.total_requested / maxRequested) * 100) : 0;
            return `
              <div class="chart-bar-row">
                <span class="chart-bar-label" title="${item.item}">${item.item}</span>
                <div class="chart-bar-track">
                  <div class="chart-bar-fill" style="width: ${pct}%;"></div>
                </div>
                <span class="chart-bar-value">${item.total_requested} units</span>
              </div>
            `;
          }).join("")}
        </div>
      `;
    }

    // Render Category Breakdown Chart
    const maxValue = data.categories.length > 0 ? Math.max(...data.categories.map(c => c.value)) : 1;
    if (data.categories.length === 0) {
      categoryChart.innerHTML = '<p style="color: var(--text-muted);">No category data available.</p>';
    } else {
      categoryChart.innerHTML = `
        <div class="bar-chart-container">
          ${data.categories.map(c => {
            const pct = maxValue > 0 ? Math.round((c.value / maxValue) * 100) : 0;
            return `
              <div class="chart-bar-row">
                <span class="chart-bar-label" title="${c.category}">${c.category}</span>
                <div class="chart-bar-track">
                  <div class="chart-bar-fill violet" style="width: ${pct}%;"></div>
                </div>
                <span class="chart-bar-value">₹${Math.round(c.value).toLocaleString("en-IN")}</span>
              </div>
            `;
          }).join("")}
        </div>
      `;
    }
  } catch (err) {
    kpiContainer.innerHTML = `<p style="color: var(--accent-rose); font-size: 0.82rem;">⚠️ Failed to load analytics dashboard: ${err.message}</p>`;
  }
}

// ============================================================
// Invoice & Receipt Handling
// ============================================================

let currentInvoiceData = null;

async function showInvoice(orderId) {
  const modal = document.getElementById("invoice-modal");
  const modalBody = document.getElementById("invoice-modal-body");

  modalBody.innerHTML = '<p style="color: var(--text-muted); font-size: 0.82rem; text-align: center; padding: 20px;">Generating receipt...</p>';
  modal.classList.add("active");

  try {
    const res = await fetch(`${API_BASE}/api/orders/${orderId}/invoice`);
    if (!res.ok) throw new Error("Could not load invoice data");
    const data = await res.json();
    currentInvoiceData = data;

    const dateStr = new Date(data.created_at).toLocaleDateString("en-IN", {
      day: "2-digit",
      month: "short",
      year: "numeric",
      hour: "2-digit",
      minute: "2-digit"
    });

    const itemsHtml = data.items.length > 0 
      ? data.items.map((item, idx) => `
          <tr>
            <td>${idx + 1}. ${escapeHtml(item.item_name)}</td>
            <td>${item.qty} ${escapeHtml(item.unit)}</td>
            <td class="text-right">₹${item.unit_price.toFixed(2)}</td>
            <td class="text-right">₹${item.total.toFixed(2)}</td>
          </tr>
        `).join("")
      : `<tr><td colspan="4" style="text-align: center; color: var(--text-muted); padding: 12px 0;">No items fulfilled in this order.</td></tr>`;

    modalBody.innerHTML = `
      <div class="receipt">
        <div class="receipt-header">
          <div class="receipt-store">APNA KIRANA STORE</div>
          <div class="receipt-address">Shop No. 12, Main Bazar, New Delhi - 110001<br>GSTIN: 07AAAAA1111A1Z1</div>
          <div class="receipt-info">
            <div>
              <strong>Order ID:</strong> #${data.order_id}<br>
              <strong>Date:</strong> ${dateStr}
            </div>
            <div style="text-align: right;">
              <strong>Receipt No:</strong> ${data.invoice_number}<br>
              <strong>Status:</strong> ${data.status.toUpperCase()}
            </div>
          </div>
        </div>

        <table class="receipt-table">
          <thead>
            <tr>
              <th>Item</th>
              <th>Qty</th>
              <th class="text-right">Rate</th>
              <th class="text-right">Amount</th>
            </tr>
          </thead>
          <tbody>
            ${itemsHtml}
          </tbody>
        </table>

        <div class="receipt-summary">
          <div class="receipt-summary-row">
            <span>Subtotal</span>
            <span>₹${data.subtotal.toFixed(2)}</span>
          </div>
          <div class="receipt-summary-row">
            <span>CGST (9%)</span>
            <span>₹${data.cgst.toFixed(2)}</span>
          </div>
          <div class="receipt-summary-row">
            <span>SGST (9%)</span>
            <span>₹${data.sgst.toFixed(2)}</span>
          </div>
          <div class="receipt-summary-row total">
            <span>Grand Total</span>
            <span>₹${data.grand_total.toFixed(2)}</span>
          </div>
        </div>

        <div class="receipt-footer">
          <div class="receipt-msg">Thank you for your business!</div>
          <div>Powered by Google Gemini + UiPath Agent</div>
        </div>
      </div>
    `;
  } catch (err) {
    modalBody.innerHTML = `<p style="color: var(--accent-rose); font-size: 0.82rem; text-align: center; padding: 20px;">⚠️ Error: ${err.message}</p>`;
  }
}

function closeInvoiceModal() {
  document.getElementById("invoice-modal").classList.remove("active");
  currentInvoiceData = null;
}

function printReceipt() {
  if (!currentInvoiceData) return;

  const dateStr = new Date(currentInvoiceData.created_at).toLocaleDateString("en-IN", {
    day: "2-digit",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit"
  });

  const itemsHtml = currentInvoiceData.items.map((item, idx) => `
    <tr>
      <td style="padding: 6px 0; border-bottom: 1px solid #eee;">${idx + 1}. ${escapeHtml(item.item_name)}</td>
      <td style="padding: 6px 0; border-bottom: 1px solid #eee;">${item.qty} ${escapeHtml(item.unit)}</td>
      <td style="padding: 6px 0; border-bottom: 1px solid #eee; text-align: right;">₹${item.unit_price.toFixed(2)}</td>
      <td style="padding: 6px 0; border-bottom: 1px solid #eee; text-align: right;">₹${item.total.toFixed(2)}</td>
    </tr>
  `).join("");

  const printWindow = window.open("", "_blank", "width=600,height=800");
  printWindow.document.write(`
    <html>
      <head>
        <title>Receipt - ${currentInvoiceData.invoice_number}</title>
        <style>
          body { font-family: 'Helvetica Neue', Helvetica, Arial, sans-serif; padding: 20px; color: #333; }
          .receipt { max-width: 450px; margin: 0 auto; padding: 20px; border: 1px solid #ddd; border-radius: 8px; }
          .header { text-align: center; border-bottom: 1px dashed #ccc; padding-bottom: 15px; margin-bottom: 15px; }
          .store { font-size: 18px; font-weight: bold; margin-bottom: 5px; }
          .address { font-size: 12px; color: #666; }
          .info { display: flex; justify-content: space-between; font-size: 11px; color: #666; margin-top: 10px; }
          table { width: 100%; border-collapse: collapse; font-size: 13px; margin: 15px 0; }
          th { text-align: left; border-bottom: 2px solid #333; padding-bottom: 5px; }
          .summary { border-top: 1px dashed #ccc; padding-top: 10px; font-size: 13px; }
          .row { display: flex; justify-content: space-between; margin-bottom: 5px; }
          .total { font-size: 16px; font-weight: bold; border-top: 1px solid #333; padding-top: 10px; margin-top: 5px; }
          .footer { text-align: center; margin-top: 25px; font-size: 11px; color: #999; border-top: 1px solid #eee; padding-top: 10px; }
        </style>
      </head>
      <body>
        <div class="receipt">
          <div class="header">
            <div class="store">APNA KIRANA STORE</div>
            <div class="address">Shop No. 12, Main Bazar, New Delhi - 110001<br>GSTIN: 07AAAAA1111A1Z1</div>
            <div class="info">
              <div>
                <strong>Order ID:</strong> #${currentInvoiceData.order_id}<br>
                <strong>Date:</strong> ${dateStr}
              </div>
              <div style="text-align: right;">
                <strong>Receipt No:</strong> ${currentInvoiceData.invoice_number}<br>
                <strong>Status:</strong> ${currentInvoiceData.status.toUpperCase()}
              </div>
            </div>
          </div>
          <table>
            <thead>
              <tr>
                <th>Item</th>
                <th>Qty</th>
                <th style="text-align: right;">Rate</th>
                <th style="text-align: right;">Amount</th>
              </tr>
            </thead>
            <tbody>
              ${itemsHtml}
            </tbody>
          </table>
          <div class="summary">
            <div class="row">
              <span>Subtotal</span>
              <span>₹${currentInvoiceData.subtotal.toFixed(2)}</span>
            </div>
            <div class="row">
              <span>CGST (9%)</span>
              <span>₹${currentInvoiceData.cgst.toFixed(2)}</span>
            </div>
            <div class="row">
              <span>SGST (9%)</span>
              <span>₹${currentInvoiceData.sgst.toFixed(2)}</span>
            </div>
            <div class="row total">
              <span>Grand Total</span>
              <span>₹${currentInvoiceData.grand_total.toFixed(2)}</span>
            </div>
          </div>
          <div class="footer">
            <div style="font-weight: bold; margin-bottom: 5px;">Thank you for shopping with us!</div>
            <div>Powered by Google Gemini + UiPath Agent</div>
          </div>
        </div>
        <script>
          window.onload = function() {
            window.print();
            setTimeout(function() { window.close(); }, 500);
          };
        </script>
      </body>
    </html>
  `);
  printWindow.document.close();
}

// ============================================================
// Reorders & Approvals Tab Logic
// ============================================================

async function loadReorders() {
  const list = document.getElementById("reorders-list");
  list.innerHTML = '<p style="color: var(--text-muted); font-size: 0.82rem;">Loading purchase requests...</p>';

  try {
    const res = await fetch(`${API_BASE}/api/purchase-requests?limit=20`);
    if (!res.ok) throw new Error("Failed to load purchase requests");
    const data = await res.json();
    const prs = data.purchase_requests || [];

    if (prs.length === 0) {
      list.innerHTML = '<p style="color: var(--text-muted); font-size: 0.82rem;">No purchase requests found.</p>';
      return;
    }

    list.innerHTML = prs
      .map((pr) => {
        const itemsSummary = pr.items
          .map((i) => `• ${escapeHtml(i.item_name)} (${i.quantity_needed} ${escapeHtml(i.unit)} @ ₹${i.unit_price})`)
          .join("<br>");
        
        let statusBadge = "";
        let actionBtn = "";

        if (pr.status === "needs_approval") {
          statusBadge = `<span class="pr-status-badge pr-status-pending">🔒 Needs Approval</span>`;
          actionBtn = `<button class="btn btn-primary" style="padding: 6px 14px; font-size: 0.72rem; border-radius: var(--radius-sm);" onclick="approveReorder(${pr.id})">✅ Approve & Replenish</button>`;
        } else if (pr.status === "approved") {
          statusBadge = `<span class="pr-status-badge pr-status-approved">✅ Approved</span>`;
          actionBtn = `<button class="btn btn-secondary" style="padding: 6px 14px; font-size: 0.72rem; border-radius: var(--radius-sm);" disabled>Replenished</button>`;
        } else {
          statusBadge = `<span class="pr-status-badge pr-status-auto">⚡ Auto Approved</span>`;
          actionBtn = `<button class="btn btn-secondary" style="padding: 6px 14px; font-size: 0.72rem; border-radius: var(--radius-sm);" disabled>Replenished</button>`;
        }

        const dateStr = new Date(pr.created_at).toLocaleDateString("en-IN", {
          day: "2-digit",
          month: "short",
          year: "numeric",
          hour: "2-digit",
          minute: "2-digit"
        });

        return `
          <div class="reorder-card" id="reorder-card-${pr.id}">
            <div class="reorder-info">
              <div class="reorder-meta">
                <span class="reorder-id">PR #${pr.id}</span>
                <span>Order ID: #${pr.order_id}</span>
                <span>${dateStr}</span>
              </div>
              <div class="reorder-items-summary" style="margin-top: 6px;">
                ${itemsSummary}
              </div>
            </div>
            <div class="reorder-actions">
              <div class="reorder-amount">₹${pr.total_estimated_cost.toLocaleString("en-IN")}</div>
              ${statusBadge}
              ${actionBtn}
            </div>
          </div>
        `;
      })
      .join("");
  } catch (err) {
    list.innerHTML = `<p style="color: var(--accent-rose); font-size: 0.82rem;">⚠️ Error: ${err.message}</p>`;
  }
}

async function approveReorder(prId) {
  const card = document.getElementById(`reorder-card-${prId}`);
  try {
    const res = await fetch(`${API_BASE}/api/purchase-requests/${prId}/approve`, {
      method: "PUT",
    });

    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `HTTP ${res.status}`);
    }

    showToast("success", `✅ PR #${prId} approved and stock replenished!`);
    
    // Add success flash effect
    if (card) {
      card.style.borderColor = "var(--accent-emerald)";
      card.style.background = "rgba(16, 185, 129, 0.05)";
    }
    
    setTimeout(() => {
      loadReorders();
    }, 800);
  } catch (err) {
    showToast("error", `❌ Failed to approve PR: ${err.message}`);
  }
}

// ============================================================
// Voice Input Simulation (Web Speech API)
// ============================================================

let recognition = null;
let isListening = false;

function initVoiceInput() {
  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRecognition) {
    console.warn("Speech Recognition not supported in this browser.");
    return;
  }

  recognition = new SpeechRecognition();
  recognition.continuous = false;
  recognition.interimResults = false;
  recognition.lang = 'hi-IN'; // Supports Hindi/English/Hinglish transcription

  recognition.onstart = () => {
    isListening = true;
    const btn = document.getElementById("btn-voice");
    if (btn) {
      btn.innerHTML = '🛑 Stop Listening';
      btn.classList.add("pulse-red");
    }
    showToast("info", "🎤 Listening... Speak order details (English/Hindi/Hinglish).");
  };

  recognition.onend = () => {
    isListening = false;
    const btn = document.getElementById("btn-voice");
    if (btn) {
      btn.innerHTML = '🎤 Speak Order';
      btn.classList.remove("pulse-red");
    }
  };

  recognition.onerror = (e) => {
    console.error("Speech recognition error", e.error);
    showToast("error", `Speech Recognition error: ${e.error}`);
    isListening = false;
    const btn = document.getElementById("btn-voice");
    if (btn) {
      btn.innerHTML = '🎤 Speak Order';
      btn.classList.remove("pulse-red");
    }
  };

  recognition.onresult = (event) => {
    const transcript = event.results[0][0].transcript;
    const input = document.getElementById("order-input");
    if (input) {
      input.value = (input.value.trim() + " " + transcript).trim();
      input.focus();
    }
    showToast("success", `📝 Transcribed: "${transcript}"`);
  };
}

function toggleVoiceInput() {
  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRecognition) {
    showToast("error", "❌ Speech recognition is not supported in this browser (Chrome/Edge recommended).");
    return;
  }

  if (!recognition) {
    initVoiceInput();
  }

  if (isListening) {
    recognition.stop();
  } else {
    try {
      recognition.start();
    } catch (err) {
      console.error(err);
      isListening = false;
    }
  }
}

// ============================================================
// WhatsApp Invoice Sharing
// ============================================================

function shareWhatsApp() {
  if (!currentInvoiceData) {
    showToast("error", "No invoice loaded to share.");
    return;
  }

  const data = currentInvoiceData;
  const dateStr = new Date(data.created_at).toLocaleDateString("en-IN", {
    day: "2-digit",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit"
  });

  const itemsText = data.items.map((item, idx) => 
    `*${idx + 1}. ${item.item_name}*: ${item.qty} ${item.unit} @ ₹${item.unit_price.toFixed(2)} = ₹${item.total.toFixed(2)}`
  ).join("\n");

  const message = `*APNA KIRANA STORE*
Shop No. 12, Main Bazar, New Delhi
------------------------------------------
*Invoice*: ${data.invoice_number}
*Order ID*: #${data.order_id}
*Date*: ${dateStr}
------------------------------------------
*Items Fulfilled*:
${itemsText}

*Subtotal*: ₹${data.subtotal.toFixed(2)}
*CGST (9%)*: ₹${data.cgst.toFixed(2)}
*SGST (9%)*: ₹${data.sgst.toFixed(2)}
*Grand Total*: *₹${data.grand_total.toFixed(2)}*
------------------------------------------
Thank you for shopping with us!
Powered by Gemini + UiPath Automation`;

  const url = `https://api.whatsapp.com/send?text=${encodeURIComponent(message)}`;
  window.open(url, '_blank');
}
