document.addEventListener("DOMContentLoaded", () => {
  // DOM Elements
  const dropZone = document.getElementById("drop-zone");
  const fileInput = document.getElementById("file-input");
  const uploadPlaceholder = document.getElementById("upload-placeholder");
  const previewContainer = document.getElementById("preview-container");
  const imagePreview = document.getElementById("image-preview");
  const scanBtn = document.getElementById("scan-btn");
  const scanningLaser = document.getElementById("scanning-laser");

  const uploadPanel = document.getElementById("upload-panel");
  const resultsPanel = document.getElementById("results-panel");
  const errorMessage = document.getElementById("error-message");

  // Results DOM
  const predictedClassEl = document.getElementById("predicted-class");
  const confidenceBadge = document.getElementById("confidence-badge");
  const probabilityBars = document.getElementById("probability-bars");
  const summarizeBtn = document.getElementById("summarize-btn");
  const aiSummaryBox = document.getElementById("ai-summary-box");
  const aiSummaryText = document.getElementById("ai-summary-text");
  const llmLoader = document.getElementById("llm-loader");

  let currentFile = null;
  let currentPredictionData = null; // Store data for the LLM

  // --- DRAG AND DROP LOGIC ---
  dropZone.addEventListener("dragover", (e) => {
    e.preventDefault();
    dropZone.classList.add("dragover");
  });

  dropZone.addEventListener("dragleave", () => {
    dropZone.classList.remove("dragover");
  });

  dropZone.addEventListener("drop", (e) => {
    e.preventDefault();
    dropZone.classList.remove("dragover");
    if (e.dataTransfer.files.length) {
      handleFile(e.dataTransfer.files[0]);
    }
  });

  fileInput.addEventListener("change", function () {
    if (this.files.length) {
      handleFile(this.files[0]);
    }
  });

  function handleFile(file) {
    if (!file.type.startsWith("image/")) {
      showError("Please upload a valid image file (JPG, PNG).");
      return;
    }

    currentFile = file;
    errorMessage.classList.add("hidden");

    // Show Image Preview
    const reader = new FileReader();
    reader.onload = (e) => {
      imagePreview.src = e.target.result;
      uploadPlaceholder.classList.add("hidden");
      previewContainer.classList.remove("hidden");
      scanBtn.classList.remove("hidden");

      // Reset UI if uploading a new image after a previous scan
      resultsPanel.classList.add("hidden");
      uploadPanel.classList.remove("active-scan");
      aiSummaryBox.classList.add("hidden");
      scanningLaser.classList.add("hidden");
    };
    reader.readAsDataURL(file);
  }

  function showError(msg) {
    errorMessage.textContent = msg;
    errorMessage.classList.remove("hidden");
  }

  // --- API CALL TO PYTORCH BACKEND ---
  scanBtn.addEventListener("click", async () => {
    if (!currentFile) return;

    // UI Scanning State
    scanBtn.disabled = true;
    scanBtn.textContent = "Scanning...";
    scanningLaser.classList.remove("hidden"); // Turn on laser
    errorMessage.classList.add("hidden");

    // Prepare Data
    const formData = new FormData();
    formData.append("file", currentFile);

    try {
      // Make sure your FastAPI server is running!
      const response = await fetch("/predict", {
        method: "POST",
        body: formData,
      });

      if (!response.ok)
        throw new Error("Backend server error. Is FastAPI running?");

      const result = await response.json();
      currentPredictionData = result; // Save for LLM

      // Update UI with results
      displayResults(result);
    } catch (error) {
      showError(error.message);
    } finally {
      // Reset Scanning UI
      scanBtn.disabled = false;
      scanBtn.textContent = "Initialize Neural Scan";
      scanningLaser.classList.add("hidden"); // Turn off laser
    }
  });

  function displayResults(data) {
    // Trigger Layout Split Animation
    uploadPanel.classList.add("active-scan");
    resultsPanel.classList.remove("hidden");
    setTimeout(() => resultsPanel.classList.add("visible"), 50);

    // Update Primary Text
    predictedClassEl.textContent = data.class_name;
    confidenceBadge.textContent = `${data.confidence}% Confidence`;

    // Change badge color based on severity (Optional, logic based on melanoma/bcc)
    if (data.class_index === 1 || data.class_index === 6) {
      confidenceBadge.style.color = "#EF4444"; // Red for Cancerous
      confidenceBadge.style.backgroundColor = "rgba(239, 68, 68, 0.2)";
      document.querySelector(".primary-diagnosis").style.borderLeftColor =
        "#EF4444";
    } else {
      confidenceBadge.style.color = "var(--med-emerald)";
      confidenceBadge.style.backgroundColor = "rgba(16, 185, 129, 0.2)";
      document.querySelector(".primary-diagnosis").style.borderLeftColor =
        "var(--med-emerald)";
    }

    // Build Probability Chart dynamically
    probabilityBars.innerHTML = "";

    // Sort probabilities highest to lowest
    const sortedProbs = Object.entries(data.all_probabilities).sort(
      (a, b) => b[1] - a[1],
    );

    sortedProbs.forEach(([className, prob]) => {
      // Clean up name for display (e.g. "Melanoma (mel)" -> "Melanoma")
      const shortName = className.split("(")[0].trim();

      const row = document.createElement("div");
      row.className = "prob-row-dynamic";

      // If it's the highest probability, color it Cyan, otherwise muted
      const barColor =
        className === data.class_name ? "var(--med-cyan)" : "var(--text-muted)";

      row.innerHTML = `
                <span class="prob-label">${shortName}</span>
                <div class="prob-track">
                    <div class="prob-fill" style="width: 0%; background: ${barColor}"></div>
                </div>
                <span class="prob-percent">${prob}%</span>
            `;
      probabilityBars.appendChild(row);

      // Animate the bar filling up
      setTimeout(() => {
        row.querySelector(".prob-fill").style.width = `${prob}%`;
      }, 100);
    });
  }

  // --- API CALL TO HUGGING FACE (LLM) ---
  summarizeBtn.addEventListener("click", async () => {
    if (!currentPredictionData) return;

    aiSummaryBox.classList.remove("hidden");
    llmLoader.classList.remove("hidden");
    aiSummaryText.textContent = "";
    summarizeBtn.disabled = true;

    try {
      const response = await fetch("/summarize", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(currentPredictionData),
      });

      if (!response.ok) throw new Error("Hugging Face API failed.");

      const result = await response.json();

      // Format Markdown to HTML
      let formattedText = result.summary
        .replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>") // Make text bold
        .replace(/\n/g, "<br>"); // Convert newlines to breaks

      llmLoader.classList.add("hidden");
      aiSummaryText.innerHTML = formattedText; // Use innerHTML instead of textContent
    } catch (error) {
      llmLoader.classList.add("hidden");
      aiSummaryText.textContent =
        "Error communicating with AI. Please check API keys.";
    } finally {
      summarizeBtn.disabled = false;
    }
  });
});
