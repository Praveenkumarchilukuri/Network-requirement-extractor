document.addEventListener("DOMContentLoaded", () => {
  let sampleSpecs = [];
  let currentSpec = null;
  let currentExportFormat = "json";

  // Elements
  const sampleSelect = document.getElementById("sample-select");
  const specText = document.getElementById("spec-text");
  const charCount = document.getElementById("char-count");
  const extractMethod = document.getElementById("extract-method");
  const llmProvider = document.getElementById("llm-provider");
  const btnExtract = document.getElementById("btn-extract");
  const btnClear = document.getElementById("btn-clear");
  const emptyState = document.getElementById("empty-state");
  const resultsContainer = document.getElementById("results-container");
  const confidenceBadge = document.getElementById("confidence-badge");
  const latencyBadge = document.getElementById("latency-badge");
  const exportCodeBlock = document.getElementById("export-code-block");
  const btnCopyExport = document.getElementById("btn-copy-export");
  const btnDownloadExport = document.getElementById("btn-download-export");
  const btnAutoRepair = document.getElementById("btn-auto-repair");
  const repairContainer = document.getElementById("repair-action-container");
  const btnRunBenchmark = document.getElementById("btn-run-benchmark");

  // Tab Navigation
  document.querySelectorAll(".nav-tab").forEach(tab => {
    tab.addEventListener("click", () => {
      document.querySelectorAll(".nav-tab").forEach(t => t.classList.remove("active"));
      document.querySelectorAll(".tab-content").forEach(c => c.classList.remove("active"));
      tab.classList.add("active");
      const target = document.getElementById(`tab-${tab.dataset.tab}`);
      if (target) target.classList.add("active");
    });
  });

  // Character Counter
  specText.addEventListener("input", () => {
    charCount.textContent = specText.value.length;
  });

  // Load Samples
  async function loadSamples() {
    try {
      const res = await fetch("/api/v1/samples");
      if (res.ok) {
        sampleSpecs = await res.json();
        sampleSelect.innerHTML = '<option value="">-- Select a Pre-Annotated Real-World Spec --</option>';
        sampleSpecs.forEach((s, idx) => {
          const opt = document.createElement("option");
          opt.value = idx;
          opt.textContent = `[${s.category}] ${s.title}`;
          sampleSelect.appendChild(opt);
        });
      }
    } catch (e) {
      console.error("Failed to load samples", e);
    }
  }
  loadSamples();

  sampleSelect.addEventListener("change", () => {
    const idx = sampleSelect.value;
    if (idx !== "" && sampleSpecs[idx]) {
      specText.value = sampleSpecs[idx].raw_text;
      charCount.textContent = specText.value.length;
    }
  });

  btnClear.addEventListener("click", () => {
    specText.value = "";
    charCount.textContent = "0";
    sampleSelect.value = "";
    resultsContainer.classList.add("hidden");
    emptyState.classList.remove("hidden");
  });

  // Extract Requirements
  btnExtract.addEventListener("click", async () => {
    const text = specText.value.trim();
    if (!text) {
      alert("Please enter or select a specification text to extract.");
      return;
    }

    btnExtract.disabled = true;
    btnExtract.innerHTML = '<span class="status-dot"></span> Extracting...';

    try {
      const res = await fetch("/api/v1/extract", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          text: text,
          method: extractMethod.value,
          provider: llmProvider.value
        })
      });

      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || "Extraction failed");
      }

      currentSpec = await res.json();
      renderResults(currentSpec);
    } catch (err) {
      alert("Extraction error: " + err.message);
    } finally {
      btnExtract.disabled = false;
      btnExtract.innerHTML = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"></polygon></svg> Extract Requirements';
    }
  });

  function renderResults(spec) {
    emptyState.classList.add("hidden");
    resultsContainer.classList.remove("hidden");

    // Badges
    confidenceBadge.textContent = `Confidence: ${(spec.metadata.confidence_score * 100).toFixed(0)}%`;
    latencyBadge.textContent = `Processed in ${spec.metadata.processing_time_ms} ms`;

    // Render Cards
    document.getElementById("val-traffic-class").textContent = spec.traffic_profile.traffic_class || "N/A";
    document.getElementById("val-priority").textContent = spec.traffic_profile.priority || "MEDIUM";
    document.getElementById("val-flow-dir").textContent = spec.traffic_profile.flow_direction || "BIDIRECTIONAL";
    document.getElementById("val-dscp").textContent = spec.traffic_profile.dscp || "None (Default)";

    document.getElementById("val-guaranteed-bw").textContent = spec.bandwidth.guaranteed_mbps !== null ? `${spec.bandwidth.guaranteed_mbps} Mbps` : "Unconstrained";
    document.getElementById("val-peak-bw").textContent = spec.bandwidth.peak_mbps !== null ? `${spec.bandwidth.peak_mbps} Mbps` : "None";
    document.getElementById("val-burst-size").textContent = spec.bandwidth.burst_size_kb !== null ? `${spec.bandwidth.burst_size_kb} KB` : "N/A";

    document.getElementById("val-latency").textContent = spec.latency.max_one_way_latency_ms !== null ? `${spec.latency.max_one_way_latency_ms} ms` : "Unconstrained";
    document.getElementById("val-rtt").textContent = spec.latency.max_rtt_ms !== null ? `${spec.latency.max_rtt_ms} ms` : "N/A";
    document.getElementById("val-jitter").textContent = spec.latency.max_jitter_ms !== null ? `${spec.latency.max_jitter_ms} ms` : "N/A";

    document.getElementById("val-packet-loss").textContent = spec.reliability.max_packet_loss_percent !== null ? `${spec.reliability.max_packet_loss_percent}%` : "Best Effort";
    document.getElementById("val-availability").textContent = spec.reliability.availability_percent !== null ? `${spec.reliability.availability_percent}%` : "Standard";

    document.getElementById("val-ip-version").textContent = spec.protocols.ip_version || "IPv4";
    document.getElementById("val-transports").textContent = spec.protocols.transport_protocol ? spec.protocols.transport_protocol.join(", ") : "TCP";
    document.getElementById("val-app-proto").textContent = spec.protocols.application_protocol || "Unspecified";
    document.getElementById("val-ports").textContent = spec.protocols.destination_ports && spec.protocols.destination_ports.length > 0 ? spec.protocols.destination_ports.join(", ") : "Standard";

    document.getElementById("val-encryption").textContent = spec.security.encryption || "NONE";
    document.getElementById("val-redundancy").textContent = spec.topology.redundancy || "NONE";
    document.getElementById("val-mtu").textContent = `${spec.topology.mtu_bytes || 1500} bytes`;
    document.getElementById("val-vpn").textContent = spec.security.vpn_isolation ? "Mandatory" : "Not Required";

    // Validation Box
    renderValidationBox(spec.validation);

    // Update Export View
    updateExportView();
  }

  function renderValidationBox(val) {
    const alertBox = document.getElementById("validation-alert");
    const valIcon = document.getElementById("validation-icon");
    const valTitle = document.getElementById("validation-title");
    const msgList = document.getElementById("validation-messages");
    msgList.innerHTML = "";

    if (!val.is_valid || (val.errors && val.errors.length > 0)) {
      alertBox.className = "validation-alert-box alert-danger";
      valIcon.textContent = "✕";
      valTitle.textContent = `Specification Errors Detected (${val.errors.length})`;
      val.errors.forEach(e => {
        const li = document.createElement("li");
        li.textContent = e;
        msgList.appendChild(li);
      });
      repairContainer.classList.remove("hidden");
    } else if (val.warnings && val.warnings.length > 0) {
      alertBox.className = "validation-alert-box alert-warning";
      valIcon.textContent = "⚠";
      valTitle.textContent = `Specification Warnings (${val.warnings.length})`;
      val.warnings.forEach(w => {
        const li = document.createElement("li");
        li.textContent = w;
        msgList.appendChild(li);
      });
      repairContainer.classList.add("hidden");
    } else {
      alertBox.className = "validation-alert-box alert-success";
      valIcon.textContent = "✓";
      valTitle.textContent = "All Schema & Semantic Rules Passed (Clean)";
      const li = document.createElement("li");
      li.textContent = "Constraints, units, jitter bounds, and redundancy targets validated successfully.";
      msgList.appendChild(li);
      repairContainer.classList.add("hidden");
    }
  }

  // Auto-Repair Button
  btnAutoRepair.addEventListener("click", async () => {
    if (!currentSpec) return;
    try {
      const res = await fetch("/api/v1/auto-repair", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(currentSpec)
      });
      if (res.ok) {
        currentSpec = await res.json();
        renderResults(currentSpec);
      }
    } catch (e) {
      console.error("Auto-repair failed", e);
    }
  });

  // Export View Tabs
  document.querySelectorAll(".export-tab").forEach(tab => {
    tab.addEventListener("click", () => {
      document.querySelectorAll(".export-tab").forEach(t => t.classList.remove("active"));
      tab.classList.add("active");
      currentExportFormat = tab.dataset.fmt;
      updateExportView();
    });
  });

  async function updateExportView() {
    if (!currentSpec) return;
    try {
      const res = await fetch("/api/v1/export", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          spec: currentSpec,
          format: currentExportFormat
        })
      });
      if (res.ok) {
        const text = await res.text();
        exportCodeBlock.textContent = text;
      }
    } catch (e) {
      console.error("Export failed", e);
    }
  }

  // Copy & Download
  btnCopyExport.addEventListener("click", () => {
    navigator.clipboard.writeText(exportCodeBlock.textContent);
    btnCopyExport.textContent = "Copied!";
    setTimeout(() => { btnCopyExport.textContent = "Copy"; }, 1500);
  });

  btnDownloadExport.addEventListener("click", () => {
    const text = exportCodeBlock.textContent;
    const ext = currentExportFormat === "yang" ? "yang" : (currentExportFormat === "yaml" ? "yaml" : "json");
    const blob = new Blob([text], { type: "text/plain" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `network-requirement-spec.${ext}`;
    a.click();
    URL.revokeObjectURL(url);
  });

  // Benchmark Runner
  btnRunBenchmark.addEventListener("click", async () => {
    btnRunBenchmark.disabled = true;
    btnRunBenchmark.innerHTML = '<span class="status-dot"></span> Running Benchmark Suite...';

    try {
      const res = await fetch("/api/v1/evaluate?method=hybrid", {
        method: "POST"
      });
      if (!res.ok) throw new Error(`Benchmark run failed with status ${res.status}`);
      const data = await res.json();
      renderBenchmarkResults(data);
    } catch (err) {
      alert("Benchmark Error: " + err.message);
    } finally {
      btnRunBenchmark.disabled = false;
      btnRunBenchmark.innerHTML = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polygon points="5 3 19 12 5 21 5 3"></polygon></svg> Run Full Benchmark Suite';
    }
  });

  function renderBenchmarkResults(rep) {
    document.getElementById("kpi-compliance").textContent = `${(rep.schema_compliance_rate * 100).toFixed(1)}%`;
    document.getElementById("kpi-f1").textContent = rep.overall_f1.toFixed(3);
    document.getElementById("kpi-numeric-f1").textContent = rep.numeric_tolerance_f1.toFixed(3);
    document.getElementById("kpi-categorical-f1").textContent = rep.categorical_f1.toFixed(3);
    document.getElementById("kpi-latency").textContent = `${rep.avg_latency_ms} ms`;

    // Per-Field Table
    const fieldBody = document.getElementById("benchmark-field-rows");
    fieldBody.innerHTML = "";
    for (const [fname, score] of Object.entries(rep.per_field_metrics)) {
      const tr = document.createElement("tr");
      tr.innerHTML = `
        <td><strong>${fname}</strong></td>
        <td>${(score.precision * 100).toFixed(1)}%</td>
        <td>${(score.recall * 100).toFixed(1)}%</td>
        <td><strong style="color: var(--primary);">${score.f1_score.toFixed(3)}</strong></td>
        <td>${score.total_evaluated}</td>
        <td><span class="badge ${score.f1_score >= 0.9 ? 'alert-success' : 'alert-warning'}">${score.f1_score >= 0.9 ? 'EXCELLENT' : 'GOOD'}</span></td>
      `;
      fieldBody.appendChild(tr);
    }

    // Sample Table
    const sampleBody = document.getElementById("benchmark-sample-rows");
    sampleBody.innerHTML = "";
    rep.sample_evaluations.forEach(s => {
      const tr = document.createElement("tr");
      tr.innerHTML = `
        <td><code>${s.spec_id}</code></td>
        <td>${s.title}</td>
        <td><span class="badge badge-secondary">${s.category}</span></td>
        <td>${(s.sample_precision * 100).toFixed(1)}%</td>
        <td>${(s.sample_recall * 100).toFixed(1)}%</td>
        <td><strong style="color: var(--primary);">${s.sample_f1.toFixed(3)}</strong></td>
        <td>${s.processing_time_ms} ms</td>
      `;
      sampleBody.appendChild(tr);
    });
  }
});
