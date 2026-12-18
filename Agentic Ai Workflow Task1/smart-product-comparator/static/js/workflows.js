/* Workflow Controllers: Prompt Chaining, Intelligent Routing, and Parallelization */

(function () {
  const { escapeHtml, apiJson } = window.AppUtils;
  let activeWorkflowIds = [];
  let parallelChartInstance = null;

  const PRESETS = {
    smartphones: ["sm-galaxy-s24", "sm-pixel-8a"],
    laptops: ["lp-dell-inspiron-15", "lp-lenovo-ideapad-slim5", "lp-asus-tuf-f15"],
    cross: ["sm-oneplus-12r", "au-jbl-tune-770nc"],
  };

  const WorkflowPages = {
    initChaining() {
      const tray = window.AppTray.getTray();
      activeWorkflowIds = tray.length >= 2 ? tray.map((p) => p.id) : PRESETS.laptops;
      this.renderSelectedChips("chainSelectedInfo");
    },

    initParallelization() {
      const tray = window.AppTray.getTray();
      activeWorkflowIds = tray.length >= 2 ? tray.map((p) => p.id) : PRESETS.laptops;
      this.renderSelectedChips("parallelSelectedInfo");
    },

    initRouting() {
      const input = document.getElementById("routingQueryInput");
      if (input) {
        input.addEventListener("keyup", (e) => {
          if (e.key === "Enter") this.runRouting();
        });
      }
    },

    loadPreset(key, mode = "chaining") {
      activeWorkflowIds = PRESETS[key] || PRESETS.laptops;
      this.renderSelectedChips(mode === "parallel" ? "parallelSelectedInfo" : "chainSelectedInfo");
    },

    renderSelectedChips(targetId) {
      const el = document.getElementById(targetId);
      if (!el) return;
      el.innerHTML =
        `<span style="font-size:0.82rem;color:#94a3b8;">Selected Product IDs:</span>` +
        activeWorkflowIds.map((id) => `<span class="pill">${escapeHtml(id)}</span>`).join("");
    },

    async runPromptChaining() {
      const errBox = document.getElementById("chainErrorBox");
      errBox.innerHTML = "";
      try {
        const data = await apiJson("/api/workflows/prompt-chaining", {
          method: "POST",
          body: JSON.stringify({ product_ids: activeWorkflowIds }),
        });

        document.getElementById("chainResultsArea").style.display = "block";
        const rec = data.final_recommendation;
        document.getElementById("chainFinalCard").innerHTML = `
          <div style="font-size:0.78rem;text-transform:uppercase;color:#6ee7b7;font-weight:700;">⛓️ Prompt Chaining Final Output</div>
          <h2 style="margin:0.2rem 0;">Recommended: ${escapeHtml(rec.recommended_product)} (${rec.overall_score}/100)</h2>
          <p style="margin:0.35rem 0;color:#e2e8f0;">${escapeHtml(rec.why_selected)}</p>
          <div style="font-size:0.85rem;color:#bae6fd;"><strong>Alternatives:</strong> ${escapeHtml((rec.alternative_situations || []).join(" | "))}</div>
        `;

        document.getElementById("chainStagesContainer").innerHTML = data.stages
          .map(
            (st) => `
            <div class="glass-card stage-card">
              <div class="stage-header">
                <div>
                  <span class="pill">Stage ${st.sequence}/4</span>
                  <strong style="margin-left:0.4rem;">${escapeHtml(st.agent_name)}</strong>
                </div>
                <div class="flex-gap">
                  <span class="pill pill-emerald">✓ ${escapeHtml(st.status)}</span>
                  <span class="pill pill-teal">${st.duration_seconds}s</span>
                </div>
              </div>
              <div style="font-size:0.82rem;color:#94a3b8;margin-bottom:0.5rem;">
                <strong>Input Passed:</strong> ${escapeHtml(st.input_summary)}
              </div>
              <div class="json-box">${escapeHtml(JSON.stringify(st.output, null, 2))}</div>
            </div>`
          )
          .join("");
      } catch (err) {
        errBox.innerHTML = `<div class="alert-box alert-error">❌ ${escapeHtml(err.message)}</div>`;
      }
    },

    setRouteQuery(text) {
      document.getElementById("routingQueryInput").value = text;
      this.runRouting();
    },

    async runRouting() {
      const errBox = document.getElementById("routingErrorBox");
      errBox.innerHTML = "";
      const query = document.getElementById("routingQueryInput").value.trim();

      try {
        const data = await apiJson("/api/workflows/routing", {
          method: "POST",
          body: JSON.stringify({ query }),
        });

        document.getElementById("routingResultArea").style.display = "block";
        document.getElementById("routeCat").textContent = data.detected_category;
        document.getElementById("routeConf").textContent = `Confidence: ${data.confidence.toUpperCase()}`;
        document.getElementById("routeAgent").textContent = data.selected_agent;

        document.getElementById("routeIntents").innerHTML = (data.detected_intents || [])
          .map((i) => `<span class="pill pill-teal">${escapeHtml(i)}</span>`)
          .join("");

        document.getElementById("routeAnswerBanner").innerHTML = `
          <div style="font-size:0.78rem;text-transform:uppercase;color:#6ee7b7;font-weight:700;">🧭 Specialist Agent Response (${escapeHtml(data.selected_agent)})</div>
          <p style="margin:0.35rem 0 0;font-size:1rem;color:#f8fafc;">${escapeHtml(data.agent_response.answer)}</p>
        `;

        document.getElementById("routeRulesList").innerHTML = (data.matching_rules || [])
          .map((r) => `<span class="pill">${escapeHtml(r)}</span>`)
          .join("");

        document.getElementById("routeRankingTable").innerHTML = `
          <table class="data-table">
            <thead><tr><th>Product</th><th>Price</th><th>Score</th><th>Highlights</th></tr></thead>
            <tbody>
              ${(data.agent_response.ranking || [])
                .map(
                  (r) => `
                  <tr>
                    <td><strong>${escapeHtml(r.product_name)}</strong></td>
                    <td>${escapeHtml(r.price)}</td>
                    <td><strong style="color:#5eead4;">${r.score}/100</strong></td>
                    <td>${escapeHtml((r.highlights || []).join(", "))}</td>
                  </tr>`
                )
                .join("")}
            </tbody>
          </table>`;
      } catch (err) {
        errBox.innerHTML = `<div class="alert-box alert-error">❌ ${escapeHtml(err.message)}</div>`;
      }
    },

    async runParallelization() {
      const errBox = document.getElementById("parallelErrorBox");
      errBox.innerHTML = "";
      try {
        const data = await apiJson("/api/workflows/parallelization", {
          method: "POST",
          body: JSON.stringify({ product_ids: activeWorkflowIds }),
        });

        document.getElementById("parallelResultArea").style.display = "block";
        document.getElementById("parallelTelemetryRow").innerHTML = `
          <div class="glass-card">
            <div class="kpi-label">Execution Mode</div>
            <div class="kpi-value" style="font-size:1.05rem;">ThreadPoolExecutor</div>
            <div class="kpi-note">3 concurrent worker threads</div>
          </div>
          <div class="glass-card">
            <div class="kpi-label">Wall Clock Time</div>
            <div class="kpi-value">${data.total_wall_seconds}s</div>
            <div class="kpi-note">vs ${data.sum_of_agent_seconds}s sequential sum</div>
          </div>
          <div class="glass-card">
            <div class="kpi-label">Worker Threads</div>
            <div style="font-size:0.82rem;color:#cbd5e1;margin-top:0.35rem;">${escapeHtml((data.worker_threads || []).join(", "))}</div>
          </div>`;

        const agg = data.aggregated_result;
        document.getElementById("parallelAggregatorBanner").innerHTML = `
          <div style="font-size:0.78rem;text-transform:uppercase;color:#6ee7b7;font-weight:700;">⚡ Result Aggregator Recommendation</div>
          <h2 style="margin:0.2rem 0;">${escapeHtml(agg.recommended_product)} (${agg.overall_score}/100)</h2>
          <p style="margin:0;color:#e2e8f0;">${escapeHtml(agg.reasoning)}</p>
        `;

        const agentsList = [
          data.agents.price_analysis,
          data.agents.performance_analysis,
          data.agents.feature_quality_analysis,
        ];
        document.getElementById("parallelAgentsGrid").innerHTML = agentsList
          .map(
            (ag) => `
            <div class="glass-card">
              <div class="flex-between mb-1">
                <strong>${escapeHtml(ag.agent_name)}</strong>
                <span class="pill pill-emerald">${ag.duration_seconds}s</span>
              </div>
              <div style="font-size:0.76rem;color:#5eead4;margin-bottom:0.5rem;">Thread: ${escapeHtml(ag.thread_name)}</div>
              <p style="font-size:0.86rem;color:#cbd5e1;margin-top:0;">${escapeHtml(ag.summary)}</p>
              <div class="json-box" style="max-height:180px;">${escapeHtml(JSON.stringify(ag, null, 2))}</div>
            </div>`
          )
          .join("");

        document.getElementById("parallelRankingTable").innerHTML = `
          <table class="data-table">
            <thead><tr><th>Rank</th><th>Product</th><th>Overall</th><th>Price</th><th>Perf</th><th>Features</th></tr></thead>
            <tbody>
              ${agg.aggregated_ranking
                .map(
                  (r) => `
                  <tr>
                    <td>#${r.rank}</td>
                    <td><strong>${escapeHtml(r.product_name)}</strong></td>
                    <td><strong style="color:#5eead4;">${r.overall_score}/100</strong></td>
                    <td>${escapeHtml(r.price_score)}</td>
                    <td>${r.performance_score}</td>
                    <td>${r.feature_quality_score}</td>
                  </tr>`
                )
                .join("")}
            </tbody>
          </table>`;

        const canvas = document.getElementById("parallelScoresChart");
        if (canvas && window.Chart) {
          if (parallelChartInstance) parallelChartInstance.destroy();
          parallelChartInstance = new window.Chart(canvas, {
            type: "bar",
            data: {
              labels: agg.aggregated_ranking.map((r) => r.product_name),
              datasets: [
                { label: "Overall", data: agg.aggregated_ranking.map((r) => r.overall_score), backgroundColor: "#6366f1" },
                { label: "Performance", data: agg.aggregated_ranking.map((r) => r.performance_score), backgroundColor: "#14b8a6" },
                { label: "Feature/Quality", data: agg.aggregated_ranking.map((r) => r.feature_quality_score), backgroundColor: "#f59e0b" },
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
      } catch (err) {
        errBox.innerHTML = `<div class="alert-box alert-error">❌ ${escapeHtml(err.message)}</div>`;
      }
    },
  };

  window.WorkflowPages = WorkflowPages;
})();
