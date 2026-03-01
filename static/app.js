/* Ballet Pose Analyzer — Frontend JavaScript */

(function () {
  "use strict";

  // ---------------------------------------------------------------------------
  // Constants
  // ---------------------------------------------------------------------------
  const IMAGE_EXTS = ["jpg", "jpeg", "png"];
  const VIDEO_EXTS = ["mp4"];
  const IMAGE_MAX  = 5  * 1024 * 1024;  // 5 MB
  const VIDEO_MAX  = 10 * 1024 * 1024;  // 10 MB

  const METRIC_LABELS = {
    posture:        "Posture & Alignment",
    turnout:        "Turnout",
    arm_position:   "Arm Position (Port de bras)",
    leg_extension:  "Leg Extension",
    head_position:  "Head Position",
    balance:        "Balance",
  };

  const STATUS_ICON = {
    good:              "✅",
    needs_improvement: "⚠️",
    not_detected:      "❓",
  };

  // ---------------------------------------------------------------------------
  // State
  // ---------------------------------------------------------------------------
  let selectedFile = null;
  let selectedType = null; // "image" | "video"

  // ---------------------------------------------------------------------------
  // Element references
  // ---------------------------------------------------------------------------
  const dropZone      = document.getElementById("drop-zone");
  const fileInput     = document.getElementById("file-input");
  const previewArea   = document.getElementById("preview-area");
  const previewImg    = document.getElementById("preview-img");
  const previewVideoInfo = document.getElementById("preview-video-info");
  const previewFilename  = document.getElementById("preview-filename");
  const clearBtn      = document.getElementById("clear-btn");
  const analyzeBtn    = document.getElementById("analyze-btn");
  const btnText       = document.getElementById("btn-text");
  const btnSpinner    = document.getElementById("btn-spinner");
  const errorBox      = document.getElementById("error-box");
  const resultsPanel  = document.getElementById("results");
  const scoreValue    = document.getElementById("score-value");
  const scoreCirlce   = document.getElementById("score-circle");
  const gradeBadge    = document.getElementById("grade-badge");
  const metricsGrid   = document.getElementById("metrics-grid");
  const suggestionsList = document.getElementById("suggestions-list");
  const videoStats    = document.getElementById("video-stats");
  const framesStat    = document.getElementById("frames-stat");
  const consistencyStat = document.getElementById("consistency-stat");

  // ---------------------------------------------------------------------------
  // Drop Zone — click & drag
  // ---------------------------------------------------------------------------
  dropZone.addEventListener("click", () => fileInput.click());
  dropZone.addEventListener("keydown", (e) => {
    if (e.key === "Enter" || e.key === " ") fileInput.click();
  });

  dropZone.addEventListener("dragover", (e) => {
    e.preventDefault();
    dropZone.classList.add("dragover");
  });

  dropZone.addEventListener("dragleave", () => dropZone.classList.remove("dragover"));

  dropZone.addEventListener("drop", (e) => {
    e.preventDefault();
    dropZone.classList.remove("dragover");
    const files = e.dataTransfer.files;
    if (files.length > 0) handleFile(files[0]);
  });

  fileInput.addEventListener("change", () => {
    if (fileInput.files.length > 0) handleFile(fileInput.files[0]);
  });

  // ---------------------------------------------------------------------------
  // Clear
  // ---------------------------------------------------------------------------
  clearBtn.addEventListener("click", resetState);

  // ---------------------------------------------------------------------------
  // Analyze
  // ---------------------------------------------------------------------------
  analyzeBtn.addEventListener("click", runAnalysis);

  // ---------------------------------------------------------------------------
  // File handling
  // ---------------------------------------------------------------------------
  function handleFile(file) {
    const ext = fileExtension(file.name);

    if (IMAGE_EXTS.includes(ext)) {
      if (file.size > IMAGE_MAX) {
        showError("Image file exceeds 5 MB limit.");
        return;
      }
      selectedFile = file;
      selectedType = "image";
      showImagePreview(file);
    } else if (VIDEO_EXTS.includes(ext)) {
      if (file.size > VIDEO_MAX) {
        showError("Video file exceeds 10 MB limit.");
        return;
      }
      selectedFile = file;
      selectedType = "video";
      showVideoPreview(file);
    } else {
      showError(`Unsupported file type ".${ext}". Please upload JPG, PNG, or MP4.`);
      return;
    }

    hideError();
    hideResults();
    analyzeBtn.disabled = false;
  }

  function showImagePreview(file) {
    const url = URL.createObjectURL(file);
    previewImg.src = url;
    previewImg.classList.remove("hidden");
    previewVideoInfo.classList.add("hidden");
    previewArea.classList.remove("hidden");
  }

  function showVideoPreview(file) {
    previewFilename.textContent = file.name;
    previewVideoInfo.classList.remove("hidden");
    previewImg.classList.add("hidden");
    previewArea.classList.remove("hidden");
  }

  function resetState() {
    selectedFile = null;
    selectedType = null;
    fileInput.value = "";
    previewImg.src = "";
    previewImg.classList.add("hidden");
    previewVideoInfo.classList.add("hidden");
    previewArea.classList.add("hidden");
    analyzeBtn.disabled = true;
    hideError();
    hideResults();
  }

  // ---------------------------------------------------------------------------
  // Analysis request
  // ---------------------------------------------------------------------------
  async function runAnalysis() {
    if (!selectedFile) return;

    setLoading(true);
    hideError();
    hideResults();

    const endpoint = selectedType === "image" ? "/analyze/image" : "/analyze/video";
    const form = new FormData();
    form.append("file", selectedFile);

    try {
      const resp = await fetch(endpoint, { method: "POST", body: form });
      const data = await resp.json();

      if (!resp.ok) {
        showError(data.error || `Server error ${resp.status}`);
        return;
      }

      renderResults(data, selectedType);
    } catch (err) {
      showError("Network error — is the server running?");
    } finally {
      setLoading(false);
    }
  }

  // ---------------------------------------------------------------------------
  // Render results
  // ---------------------------------------------------------------------------
  function renderResults(data, type) {
    // Score gauge
    const score = data.score ?? 0;
    scoreValue.textContent = score;
    gradeBadge.textContent = data.grade || "N/A";

    // Conic gradient for score circle (360 * score/100 degrees)
    const deg = Math.round((score / 100) * 360);
    scoreCirlce.style.background =
      `conic-gradient(var(--accent) ${deg}deg, var(--surface2) ${deg}deg)`;

    // Video extras
    if (type === "video" && data.frame_count !== undefined) {
      framesStat.textContent      = `Frames analyzed: ${data.frames_analyzed} / ${data.frame_count}`;
      consistencyStat.textContent = `Consistency: ${data.consistency}%`;
      videoStats.classList.remove("hidden");
    } else {
      videoStats.classList.add("hidden");
    }

    // Metrics
    metricsGrid.innerHTML = "";
    const feedback = data.feedback || {};
    for (const [key, val] of Object.entries(feedback)) {
      const label  = METRIC_LABELS[key] || key;
      const status = val.status || "not_detected";
      const icon   = STATUS_ICON[status] || "❓";
      const card   = document.createElement("div");
      card.className = `metric-card ${status}`;
      card.innerHTML = `
        <div class="metric-header">
          <span class="metric-icon">${icon}</span>
          <span>${label}</span>
        </div>
        <div class="metric-comment">${escHtml(val.comment || "")}</div>
        ${val.score != null ? `<div class="metric-score">Score: ${val.score}</div>` : ""}
      `;
      metricsGrid.appendChild(card);
    }

    // Suggestions
    suggestionsList.innerHTML = "";
    const suggestions = data.suggestions || [];
    if (suggestions.length === 0) {
      const li = document.createElement("li");
      li.textContent = "Great work — no specific suggestions at this time!";
      suggestionsList.appendChild(li);
    } else {
      suggestions.forEach((s) => {
        const li = document.createElement("li");
        li.textContent = s;
        suggestionsList.appendChild(li);
      });
    }

    resultsPanel.classList.remove("hidden");
    resultsPanel.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  // ---------------------------------------------------------------------------
  // UI helpers
  // ---------------------------------------------------------------------------
  function setLoading(on) {
    analyzeBtn.disabled = on;
    btnText.textContent = on ? "Analyzing..." : "Analyze Pose";
    btnSpinner.classList.toggle("hidden", !on);
  }

  function showError(msg) {
    errorBox.textContent = msg;
    errorBox.classList.remove("hidden");
  }

  function hideError() {
    errorBox.classList.add("hidden");
    errorBox.textContent = "";
  }

  function hideResults() {
    resultsPanel.classList.add("hidden");
  }

  function fileExtension(name) {
    const parts = name.split(".");
    return parts.length > 1 ? parts[parts.length - 1].toLowerCase() : "";
  }

  function escHtml(str) {
    return str.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  }
})();
