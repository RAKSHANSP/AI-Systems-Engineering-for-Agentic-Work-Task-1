/* Shared App Utilities, LocalStorage Compare Tray, Dashboard, Browse Products, and History */

(function () {
  const TRAY_KEY = "smart_comparator_tray_v1";
  let dashboardChartInstance = null;

  function escapeHtml(value) {
    return String(value ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function formatInr(amount) {
    if (amount === null || amount === undefined || Number(amount) <= 0) {
      return "Not provided";
    }
    return "₹" + Number(amount).toLocaleString("en-IN");
  }

  async function apiJson(url, options = {}) {
    const resp = await fetch(url, {
      headers: { "Content-Type": "application/json", ...(options.headers || {}) },
      ...options,
    });
    const data = await resp.json();
    if (!resp.ok) {
      throw new Error(data.error || `Request failed with HTTP ${resp.status}`);
    }
    return data;
  }

  // =========================================================
  // LocalStorage Compare Tray (2-4 products)
  // =========================================================
  const AppTray = {
    getTray() {
      try {
        const raw = localStorage.getItem(TRAY_KEY);
        const parsed = raw ? JSON.parse(raw) : [];
        return Array.isArray(parsed) ? parsed : [];
      } catch {
        return [];
      }
    },
    saveTray(items) {
      localStorage.setItem(TRAY_KEY, JSON.stringify(items.slice(0, 4)));
      this.renderSidebar();
    },
    addProduct(product) {
      const tray = this.getTray();
      if (tray.some((item) => item.id === product.id)) {
        return { ok: false, message: `'${product.name}' is already in the compare tray.` };
      }
      if (tray.length >= 4) {
        return { ok: false, message: "Maximum 4 products allowed in the compare tray." };
      }
      tray.push({
        id: product.id,
        name: product.name,
        category: product.category,
        price: product.price,
      });
      this.saveTray(tray);
      return { ok: true, message: `Added '${product.name}' to compare tray.` };
    },
    removeProduct(productId) {
      const tray = this.getTray().filter((item) => item.id !== productId);
      this.saveTray(tray);
    },
    clearTray() {
      localStorage.removeItem(TRAY_KEY);
      this.renderSidebar();
      if (window.ComparisonPage && document.getElementById("compareTrayChips")) {
        window.ComparisonPage.renderTray();
      }
    },
    renderSidebar() {
      const tray = this.getTray();
      const badge = document.getElementById("trayCountBadge");
      const listEl = document.getElementById("sidebarTrayList");
      if (badge) badge.textContent = `${tray.length} / 4`;
      if (!listEl) return;

      if (!tray.length) {
        listEl.innerHTML = "Select 2–4 products to compare.";
        return;
      }
      listEl.innerHTML = tray
        .map(
          (p) =>
            `<div class="flex-between" style="margin-bottom:0.25rem;">
              <span style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap;max-width:165px;">• ${escapeHtml(p.name)}</span>
              <button type="button" style="background:none;border:none;color:#fda4af;cursor:pointer;font-size:0.78rem;" onclick="window.AppTray.removeProduct('${escapeHtml(p.id)}')">✕</button>
            </div>`
        )
        .join("");
    },
  };

  window.AppUtils = { escapeHtml, formatInr, apiJson };
  window.AppTray = AppTray;

  // =========================================================
  // Dashboard Loader
  // =========================================================
  window.loadDashboard = async function () {
    try {
      const data = await apiJson("/api/dashboard");
      document.getElementById("kpiProducts").textContent = data.total_products;
      document.getElementById("kpiCategories").textContent = data.total_categories;
      document.getElementById("kpiComparisons").textContent = data.total_comparisons;

      const wfContainer = document.getElementById("workflowCardsContainer");
      const routes = ["/chaining", "/routing", "/parallelization"];
      wfContainer.innerHTML = data.available_workflows
        .map(
          (wf, idx) => `
          <div class="glass-card" style="padding:0.85rem 1rem;">
            <div class="flex-between">
              <strong>${escapeHtml(wf.name)}</strong>
              <a href="${routes[idx] || "/compare"}" class="btn btn-outline btn-sm">Open →</a>
            </div>
            <div style="font-size:0.84rem;color:#94a3b8;margin-top:0.25rem;">${escapeHtml(wf.description)}</div>
            <div style="font-size:0.75rem;color:#5eead4;margin-top:0.25rem;">POST ${escapeHtml(wf.endpoint)}</div>
          </div>`
        )
        .join("");

      const recentEl = document.getElementById("recentComparisonsContainer");
      if (!data.recent_comparisons.length) {
        recentEl.innerHTML = `<p style="color:#94a3b8;margin:0.5rem 0 0;">No comparisons recorded yet. Run Compare Products or a Workflow to see history here.</p>`;
      } else {
        recentEl.innerHTML = `
          <div class="table-wrap mt-1">
            <table class="data-table">
              <thead><tr><th>Workflow</th><th>Products</th><th>Winner</th><th>Categories</th></tr></thead>
              <tbody>
                ${data.recent_comparisons
                  .map(
                    (h) => `
                    <tr>
                      <td><span class="pill">${escapeHtml(h.workflow || "Comparison")}</span></td>
                      <td>${escapeHtml((h.product_names || []).join(", "))}</td>
                      <td><strong style="color:#6ee7b7;">${escapeHtml(h.recommended_product || "--")}</strong></td>
                      <td>${escapeHtml((h.categories || []).join(", "))}</td>
                    </tr>`
                  )
                  .join("")}
              </tbody>
            </table>
          </div>`;
      }

      const canvas = document.getElementById("categoryDistChart");
      if (canvas && window.Chart) {
        const labels = Object.keys(data.category_distribution || {});
        const values = Object.values(data.category_distribution || {});
        if (dashboardChartInstance) dashboardChartInstance.destroy();
        dashboardChartInstance = new window.Chart(canvas, {
          type: "doughnut",
          data: {
            labels,
            datasets: [
              {
                data: values,
                backgroundColor: ["#6366f1", "#14b8a6", "#f59e0b", "#38bdf8", "#a855f7", "#10b981"],
                borderWidth: 0,
              },
            ],
          },
          options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
              legend: { position: "right", labels: { color: "#cbd5e1" } },
            },
          },
        });
      }
    } catch (err) {
      console.error("Dashboard load error:", err);
    }
  };

  // =========================================================
  // Browse Products & Manual Product Form
  // =========================================================
  window.addManualSpecRow = function (key = "", val = "") {
    const container = document.getElementById("manualSpecRows");
    if (!container) return;
    const row = document.createElement("div");
    row.className = "flex-gap";
    row.innerHTML = `
      <input type="text" class="spec-key-input" placeholder="Spec Name (e.g., RAM, Battery)" value="${escapeHtml(key)}" style="flex:1;" />
      <input type="text" class="spec-val-input" placeholder="Value (e.g., 16 GB, 5000 mAh)" value="${escapeHtml(val)}" style="flex:1.4;" />
      <button type="button" class="btn btn-danger btn-sm" onclick="this.parentElement.remove()">Remove</button>
    `;
    container.appendChild(row);
  };

  window.loadProductsPage = async function () {
    const cat = document.getElementById("browseCategorySelect")?.value || "All";
    const search = document.getElementById("browseSearchInput")?.value || "";
    const grid = document.getElementById("productsGrid");
    if (!grid) return;

    const data = await apiJson(
      `/api/products?category=${encodeURIComponent(cat)}&search=${encodeURIComponent(search)}`
    );

    if (!data.products.length) {
      grid.innerHTML = `<div class="glass-card">No products matched your filter.</div>`;
      return;
    }

    grid.innerHTML = data.products
      .map((p) => {
        const specsEntries = Object.entries(p.specifications || {}).slice(0, 5);
        return `
        <div class="glass-card" style="display:flex;flex-direction:column;justify-content:space-between;">
          <div>
            <div class="flex-between mb-1">
              <span class="pill">${escapeHtml(p.category)}</span>
              <span class="pill ${p.is_sample ? "pill-amber" : "pill-emerald"}">${p.is_sample ? "Sample Data" : "Manual Entry"}</span>
            </div>
            <h3 style="margin:0.25rem 0;">${escapeHtml(p.name)}</h3>
            <div style="color:#94a3b8;font-size:0.82rem;margin-bottom:0.5rem;">
              Brand: ${escapeHtml(p.brand)} • Rating: ${p.rating ? `${p.rating}/5` : "Not provided"}
            </div>
            <div style="font-size:1.25rem;font-weight:800;color:#5eead4;margin-bottom:0.6rem;">
              ${escapeHtml(formatInr(p.price))}
            </div>
            <div style="font-size:0.82rem;color:#cbd5e1;margin-bottom:0.6rem;">
              ${specsEntries
                .map(([k, v]) => `<div><strong>${escapeHtml(k)}:</strong> ${escapeHtml(v)}</div>`)
                .join("")}
            </div>
          </div>
          <div class="flex-between mt-1">
            <span style="font-size:0.75rem;color:#94a3b8;">${escapeHtml(p.warranty || "Warranty not provided")}</span>
            <button type="button" class="btn btn-primary btn-sm" data-prod='${escapeHtml(JSON.stringify({ id: p.id, name: p.name, category: p.category, price: p.price }))}' onclick="window.handleAddTrayClick(this)">+ Compare</button>
          </div>
        </div>`;
      })
      .join("");
  };

  window.handleAddTrayClick = function (btn) {
    const prod = JSON.parse(btn.getAttribute("data-prod"));
    const res = AppTray.addProduct(prod);
    if (res.ok) {
      btn.textContent = "✓ Added";
      btn.classList.remove("btn-primary");
      btn.classList.add("btn-teal");
    } else {
      alert(res.message);
    }
  };

  window.submitManualProduct = async function (addToTray) {
    const msgBox = document.getElementById("manualProductMsg");
    msgBox.innerHTML = "";

    const specs = {};
    document.querySelectorAll("#manualSpecRows > div").forEach((row) => {
      const k = row.querySelector(".spec-key-input")?.value.trim();
      const v = row.querySelector(".spec-val-input")?.value.trim();
      if (k && v) specs[k] = v;
    });

    const payload = {
      name: document.getElementById("manName").value.trim(),
      category: document.getElementById("manCategory").value.trim(),
      brand: document.getElementById("manBrand").value.trim(),
      price: document.getElementById("manPrice").value.trim() || null,
      rating: document.getElementById("manRating").value.trim() || null,
      warranty: document.getElementById("manWarranty").value.trim(),
      features: document.getElementById("manFeatures").value.trim(),
      specifications: specs,
    };

    try {
      const data = await apiJson("/api/products/manual", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      if (addToTray) {
        AppTray.addProduct(data.product);
      }
      msgBox.innerHTML = `<div class="alert-box alert-info">✅ Saved '${escapeHtml(data.product.name)}' to local dataset.</div>`;
      document.getElementById("manName").value = "";
      document.getElementById("manPrice").value = "";
      document.getElementById("manFeatures").value = "";
      await window.loadProductsPage();
    } catch (err) {
      msgBox.innerHTML = `<div class="alert-box alert-error">❌ ${escapeHtml(err.message)}</div>`;
    }
  };

  window.initProductsPage = async function () {
    const catSelect = document.getElementById("browseCategorySelect");
    const catData = await apiJson("/api/products/categories");
    catData.categories.forEach((c) => {
      const opt = document.createElement("option");
      opt.value = c.name;
      opt.textContent = `${c.name} (${c.product_count})`;
      catSelect.appendChild(opt);
    });
    catSelect.addEventListener("change", window.loadProductsPage);
    document.getElementById("browseSearchInput").addEventListener("keyup", (e) => {
      if (e.key === "Enter") window.loadProductsPage();
    });

    window.addManualSpecRow("Processor", "");
    window.addManualSpecRow("RAM", "");
    window.addManualSpecRow("Battery", "");
    await window.loadProductsPage();
  };

  // =========================================================
  // History Page
  // =========================================================
  window.loadHistoryPage = async function () {
    const container = document.getElementById("historyContainer");
    if (!container) return;
    const data = await apiJson("/api/history");
    if (!data.history.length) {
      container.innerHTML = `<p style="color:#94a3b8;">No comparison history yet.</p>`;
      return;
    }

    container.innerHTML = data.history
      .map(
        (h) => `
        <div class="glass-card mb-1">
          <div class="flex-between">
            <div>
              <span class="pill">${escapeHtml(h.workflow || "Comparison")}</span>
              <strong style="margin-left:0.5rem;">Winner: ${escapeHtml(h.recommended_product)}</strong>
              <div style="font-size:0.82rem;color:#94a3b8;margin-top:0.25rem;">
                Products: ${escapeHtml((h.product_names || []).join(" vs "))} • ${escapeHtml(h.timestamp || "")}
              </div>
            </div>
            <button type="button" class="btn btn-danger btn-sm" onclick="window.deleteHistoryItem('${escapeHtml(h.id)}')">Delete</button>
          </div>
        </div>`
      )
      .join("");
  };

  window.deleteHistoryItem = async function (id) {
    await apiJson(`/api/history/${encodeURIComponent(id)}`, { method: "DELETE" });
    await window.loadHistoryPage();
  };

  document.addEventListener("DOMContentLoaded", () => {
    AppTray.renderSidebar();
  });
})();
