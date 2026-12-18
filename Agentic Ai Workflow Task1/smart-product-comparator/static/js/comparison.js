/* Dynamic Product Comparison Page Controller */

(function () {
  const { escapeHtml, apiJson } = window.AppUtils;
  let allCatalogProducts = [];
  let lastComparisonData = null;
  let scoreChartInstance = null;

  const ComparisonPage = {
    async init() {
      const data = await apiJson("/api/products");
      allCatalogProducts = data.products || [];

      const sel = document.getElementById("quickAddProductSelect");
      sel.innerHTML = allCatalogProducts
        .map((p) => `<option value="${escapeHtml(p.id)}">[${escapeHtml(p.category)}] ${escapeHtml(p.name)}</option>`)
        .join("");

      // Seed default 2 laptops if tray is empty for immediate usability
      if (window.AppTray.getTray().length === 0 && allCatalogProducts.length >= 2) {
        const laptops = allCatalogProducts.filter((p) => p.category === "Laptops").slice(0, 2);
        laptops.forEach((p) => window.AppTray.addProduct(p));
      }

      this.renderTray();
      this.syncWeights();
    },

    renderTray() {
      const tray = window.AppTray.getTray();
      const box = document.getElementById("compareTrayChips");
      if (!tray.length) {
        box.innerHTML = `<span style="color:#94a3b8;font-size:0.86rem;">No products selected. Add 2–4 products above.</span>`;
        return;
      }
      box.innerHTML = tray
        .map(
          (p) => `
          <span class="pill pill-teal" style="padding:0.35rem 0.75rem;">
            ${escapeHtml(p.name)}
            <button type="button" style="background:none;border:none;color:#fecdd3;cursor:pointer;font-weight:700;" onclick="window.ComparisonPage.removeFromTray('${escapeHtml(p.id)}')">✕</button>
          </span>`
        )
        .join("");
    },

    addFromSelect() {
      const id = document.getElementById("quickAddProductSelect").value;
      const prod = allCatalogProducts.find((p) => p.id === id);
      if (!prod) return;
      const res = window.AppTray.addProduct(prod);
      if (!res.ok) {
        document.getElementById("compareErrorBox").innerHTML = `<div class="alert-box alert-error">❌ ${escapeHtml(res.message)}</div>`;
      } else {
        document.getElementById("compareErrorBox").innerHTML = "";
        this.renderTray();
      }
    },

    removeFromTray(id) {
      window.AppTray.removeProduct(id);
      this.renderTray();
    },

    syncWeights() {
      const p = Number(document.getElementById("weightPrice").value);
      const perf = Number(document.getElementById("weightPerf").value);
      const feat = Number(document.getElementById("weightFeat").value);
      document.getElementById("weightPriceVal").textContent = p;
      document.getElementById("weightPerfVal").textContent = perf;
      document.getElementById("weightFeatVal").textContent = feat;

      const sum = p + perf + feat;
      const preview = document.getElementById("normalizedWeightPreview");
      if (sum > 0) {
        preview.textContent = `Effective Normalized Weights → Price: ${((p / sum) * 100).toFixed(1)}% | Performance: ${((perf / sum) * 100).toFixed(1)}% | Features: ${((feat / sum) * 100).toFixed(1)}%`;
      } else {
        preview.textContent = "At least one weight must be > 0%.";
      }
    },

    async runComparison() {
      const errBox = document.getElementById("compareErrorBox");
      errBox.innerHTML = "";
      const tray = window.AppTray.getTray();

      const payload = {
        product_ids: tray.map((p) => p.id),
        weights: {
          price: Number(document.getElementById("weightPrice").value),
          performance: Number(document.getElementById("weightPerf").value),
          features: Number(document.getElementById("weightFeat").value),
        },
        budget: document.getElementById("compareBudget").value || null,
      };

      try {
        lastComparisonData = await apiJson("/api/compare", {
          method: "POST",
          body: JSON.stringify(payload),
        });
        this.renderResults(lastComparisonData);
      } catch (err) {
        errBox.innerHTML = `<div class="alert-box alert-error">❌ ${escapeHtml(err.message)}</div>`;
      }
    },

    renderResults(data) {
      document.getElementById("compareResultsArea").style.display = "block";
      const scoring = data.scoring;
      const top = scoring.ranked_products[0];

      document.getElementById("compareWinnerBanner").innerHTML = `
        <div style="font-size:0.78rem;text-transform:uppercase;letter-spacing:0.08em;color:#6ee7b7;font-weight:700;">🏆 Best Overall Recommendation</div>
        <h2 style="margin:0.25rem 0;">${escapeHtml(scoring.best_product)} (${top.overall_score}/100)</h2>
        <p style="margin:0;color:#e2e8f0;font-size:0.9rem;">${escapeHtml(scoring.scoring_explanation)}</p>
      `;

      // Ranking table
      document.getElementById("compareRankingTable").innerHTML = `
        <div class="table-wrap">
          <table class="data-table">
            <thead><tr><th>Rank</th><th>Product</th><th>Overall</th><th>Price Score</th><th>Perf</th><th>Features</th><th>Budget</th></tr></thead>
            <tbody>
              ${scoring.ranked_products
                .map(
                  (r) => `
                  <tr>
                    <td><strong>#${r.rank}</strong></td>
                    <td>${escapeHtml(r.product_name)}</td>
                    <td><strong style="color:#5eead4;">${r.overall_score}/100</strong></td>
                    <td>${escapeHtml(r.price_score)}</td>
                    <td>${r.performance_score}</td>
                    <td>${r.feature_score}</td>
                    <td><span class="pill">${escapeHtml(r.budget_status)}</span></td>
                  </tr>`
                )
                .join("")}
            </tbody>
          </table>
        </div>`;

      // Chart.js Grouped Bar Chart
      const canvas = document.getElementById("compareScoresChart");
      if (canvas && window.Chart) {
        if (scoreChartInstance) scoreChartInstance.destroy();
        const labels = scoring.ranked_products.map((r) => r.product_name);
        scoreChartInstance = new window.Chart(canvas, {
          type: "bar",
          data: {
            labels,
            datasets: [
              {
                label: "Overall",
                data: scoring.ranked_products.map((r) => r.overall_score),
                backgroundColor: "#6366f1",
              },
              {
                label: "Performance",
                data: scoring.ranked_products.map((r) => r.performance_score),
                backgroundColor: "#14b8a6",
              },
              {
                label: "Features",
                data: scoring.ranked_products.map((r) => r.feature_score),
                backgroundColor: "#f59e0b",
              },
            ],
          },
          options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
              y: { beginAtZero: true, max: 100, ticks: { color: "#94a3b8" }, grid: { color: "rgba(148,163,184,0.12)" } },
              x: { ticks: { color: "#cbd5e1" }, grid: { display: false } },
            },
            plugins: { legend: { labels: { color: "#cbd5e1" } } },
          },
        });
      }

      this.renderMatrixOnly();
    },

    renderMatrixOnly() {
      if (!lastComparisonData) return;
      const matrix = lastComparisonData.comparison_matrix;
      const diffOnly = document.getElementById("diffOnlyToggle").checked;
      const productNames = matrix.products.map((p) => p.name);
      const rows = diffOnly ? matrix.rows.filter((r) => r.has_difference) : matrix.rows;

      document.getElementById("compareMatrixTable").innerHTML = `
        <table class="data-table">
          <thead>
            <tr>
              <th>Specification / Field</th>
              ${productNames.map((n) => `<th>${escapeHtml(n)}</th>`).join("")}
              <th>Leader</th>
            </tr>
          </thead>
          <tbody>
            ${rows
              .map(
                (r) => `
                <tr class="${r.has_difference ? "row-diff" : ""}">
                  <td><strong>${escapeHtml(r.field)}</strong>${r.note ? `<div style="font-size:0.74rem;color:#94a3b8;">${escapeHtml(r.note)}</div>` : ""}</td>
                  ${productNames.map((n) => `<td>${escapeHtml(r.values[n] ?? "Not provided")}</td>`).join("")}
                  <td><span class="pill pill-teal">${escapeHtml(r.leader)}</span></td>
                </tr>`
              )
              .join("")}
          </tbody>
        </table>`;
    },
  };

  window.ComparisonPage = ComparisonPage;
})();
