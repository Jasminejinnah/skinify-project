// Wrap everything to avoid errors if some elements are missing
window.addEventListener("DOMContentLoaded", () => {
  // ---------- Top nav tabs (Skin Analyzer / Routine Planner / Tips) ----------
  const tabButtons = document.querySelectorAll(".top-nav .pill");
  const tabSections = {
    analyzer: document.getElementById("tab-analyzer"),
    routine: document.getElementById("tab-routine"),
    tips: document.getElementById("tab-tips"),
  };

  tabButtons.forEach((btn) => {
    btn.addEventListener("click", () => {
      const target = btn.dataset.tab; // "analyzer", "routine", "tips"

      // change active pill
      tabButtons.forEach((b) => b.classList.remove("active-pill"));
      btn.classList.add("active-pill");

      // show only selected section
      Object.entries(tabSections).forEach(([name, section]) => {
        if (!section) return;
        section.classList.toggle("active-tab", name === target);
      });
    });
  });

  // ---------- Manual recommendation elements ----------
  const form = document.getElementById("skin-form");
  const skinTypeSelect = document.getElementById("skinType");
  const infoText = document.getElementById("info-text");
  const errorText = document.getElementById("error-text");
  const productGrid = document.getElementById("product-grid");

  // ---------- Photo upload elements ----------
  const imageInput = document.getElementById("imageInput");
  const analyzeBtn = document.getElementById("analyzeBtn");
  const photoError = document.getElementById("photo-error");
  const photoInfo = document.getElementById("photo-info");
  const imagePreviewWrapper = document.getElementById("image-preview-wrapper");
  const imagePreview = document.getElementById("imagePreview");

  // ---------- Summary / routine elements ----------
  const analyzeSummary = document.getElementById("analyze-summary");
  const summarySkinType = document.getElementById("summary-skin-type");
  const summaryIssues = document.getElementById("summary-issues");
  const routineMorning = document.getElementById("routine-morning");
  const routineNight = document.getElementById("routine-night");

  if (!productGrid) {
    console.error(
      "productGrid element not found. Check id='product-grid' in HTML."
    );
    return;
  }

  // ----------------------------------------
  // Helper: render products grouped by category
  // ----------------------------------------
  function renderProducts(products) {
    productGrid.innerHTML = "";

    if (!products || products.length === 0) {
      const p = document.createElement("p");
      p.className = "info-text";
      p.textContent = "No products found for this skin type / concern.";
      productGrid.appendChild(p);
      return;
    }

    // Group by category
    const groups = {};
    const order = ["cleanser", "serum", "moisturizer", "sunscreen"];

    products.forEach((p) => {
      const cat = (p.category || "other").toLowerCase();
      if (!groups[cat]) groups[cat] = [];
      groups[cat].push(p);
    });

    const allCategories = [
      ...order,
      ...Object.keys(groups).filter((c) => !order.includes(c)),
    ];

    allCategories.forEach((cat) => {
      const items = groups[cat];
      if (!items || items.length === 0) return;

      // Category Section
      const section = document.createElement("div");
      section.className = "category-section";

      const title = document.createElement("h4");
      title.className = "category-title";

      let text = cat.charAt(0).toUpperCase() + cat.slice(1);
      if (cat === "cleanser") text = "🧼 Cleanser";
      else if (cat === "serum") text = "💧 Serum";
      else if (cat === "moisturizer") text = "🫧 Moisturizer";
      else if (cat === "sunscreen") text = "☀️ Sunscreen";

      title.textContent = text;
      section.appendChild(title);

      // Product Cards Grid
      const grid = document.createElement("div");
      grid.className = "category-grid";

      items.forEach((p) => {
        const card = document.createElement("div");
        card.className = "product-card";

        card.innerHTML = `
          <h3>${p.name || "Unnamed Product"}</h3>
          ${p.brand ? `<p class="brand">${p.brand}</p>` : ""}
          ${p.concern ? `<p><strong>Concern:</strong> ${p.concern}</p>` : ""}
          ${
            p.ingredients
              ? `<p><strong>Key ingredients:</strong> ${p.ingredients}</p>`
              : ""
          }
          ${p.usage ? `<p><strong>How to use:</strong> ${p.usage}</p>` : ""}
          ${p.price ? `<p class="price">${p.price}</p>` : ""}
        `;

        grid.appendChild(card);
      });

      section.appendChild(grid);
      productGrid.appendChild(section);
    });
  }

  // ---------- Clear summary box ----------
  function clearSummary() {
    if (!analyzeSummary) return;
    analyzeSummary.style.display = "none";
    if (summarySkinType) summarySkinType.textContent = "";
    if (summaryIssues) summaryIssues.textContent = "";
    if (routineMorning) routineMorning.innerHTML = "";
    if (routineNight) routineNight.innerHTML = "";
  }

  // ----------------------------------------
  // 1. Manual Recommendation (GET /recommend)
  // ----------------------------------------
  if (form) {
    form.addEventListener("submit", async (e) => {
      e.preventDefault();

      const skinType = (skinTypeSelect?.value || "").trim();

      if (!skinType) {
        if (errorText) {
          errorText.style.display = "block";
          errorText.textContent = "Please select your skin type.";
        }
        if (infoText) infoText.textContent = "";
        productGrid.innerHTML = "";
        clearSummary();
        return;
      }

      if (errorText) errorText.style.display = "none";
      if (infoText) infoText.textContent = "Loading recommendations...";
      productGrid.innerHTML = "";
      clearSummary();

      try {
        const response = await fetch(
          `http://localhost:5000/recommend?skin_type=${encodeURIComponent(
            skinType
          )}`
        );

        const data = await response.json();
        const products = data.products || [];

        if (infoText) {
          infoText.textContent = `Showing ${products.length} product(s) for "${skinType}" skin.`;
        }

        renderProducts(products);
      } catch (err) {
        console.error(err);
        if (infoText) infoText.textContent = "";
        if (errorText) {
          errorText.style.display = "block";
          errorText.textContent =
            "Cannot connect to backend. Is Python server running?";
        }
      }
    });
  }

  // ----------------------------------------
  // 2. Image Preview
  // ----------------------------------------
  if (imageInput) {
    imageInput.addEventListener("change", () => {
      const file = imageInput.files[0];
      if (!file) {
        if (imagePreviewWrapper) imagePreviewWrapper.style.display = "none";
        return;
      }

      const reader = new FileReader();
      reader.onload = (e) => {
        if (imagePreview) {
          imagePreview.src = e.target.result;
        }
        if (imagePreviewWrapper) {
          imagePreviewWrapper.style.display = "block";
        }
      };
      reader.readAsDataURL(file);
    });
  }

  // ----------------------------------------
  // 3. Photo Analyze (POST /analyze)
  // ----------------------------------------
  if (analyzeBtn) {
    analyzeBtn.addEventListener("click", async (e) => {
      e.preventDefault();

      const file = imageInput?.files?.[0];

      if (!file) {
        if (photoError) {
          photoError.style.display = "block";
          photoError.textContent = "Please select a photo first.";
        }
        if (photoInfo) photoInfo.style.display = "none";
        return;
      }

      if (photoError) photoError.style.display = "none";
      if (photoInfo) {
        photoInfo.style.display = "block";
        photoInfo.textContent = "Analyzing your skin... please wait.";
      }
      if (infoText) infoText.textContent = "";
      clearSummary();
      productGrid.innerHTML = "";

      const formData = new FormData();
      formData.append("image", file);

      try {
        const response = await fetch("http://localhost:5000/analyze", {
          method: "POST",
          body: formData,
        });

        const data = await response.json();

        const skinType = data.skin_type || "unknown";
        const issues = data.issues || [];
        const routine = data.routine || {};
        const products = data.products || [];

        // Update info
        if (photoInfo) {
          photoInfo.textContent = `Analysis completed. Detected skin type: "${skinType}".`;
        }
        if (infoText) {
          infoText.textContent = `Showing ${products.length} product(s) for detected skin type.`;
        }

        // Show summary
        if (analyzeSummary) analyzeSummary.style.display = "block";
        if (summarySkinType) summarySkinType.textContent = skinType;
        if (summaryIssues) {
          summaryIssues.textContent =
            issues.length > 0 ? issues.join(", ") : "Not clearly detected.";
        }

        // Morning routine
        if (routineMorning) {
          routineMorning.innerHTML = "";
          if (Array.isArray(routine.morning)) {
            routine.morning.forEach((step) => {
              const li = document.createElement("li");
              li.textContent = step;
              routineMorning.appendChild(li);
            });
          }
        }

        // Night routine
        if (routineNight) {
          routineNight.innerHTML = "";
          if (Array.isArray(routine.night)) {
            routine.night.forEach((step) => {
              const li = document.createElement("li");
              li.textContent = step;
              routineNight.appendChild(li);
            });
          }
        }

        // render products
        renderProducts(products);
      } catch (err) {
        console.error(err);
        if (photoInfo) photoInfo.style.display = "none";
        if (photoError) {
          photoError.style.display = "block";
          photoError.textContent =
            "Cannot connect to backend /analyze. Is Python server running?";
        }
      }
    });
  }
});
