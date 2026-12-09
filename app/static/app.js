// Mobile sidebar drawer
var sidebar = document.getElementById("sidebar");
var sidebarToggle = document.getElementById("sidebar-toggle");
var sidebarClose = document.getElementById("sidebar-close");
var sidebarBackdrop = document.getElementById("sidebar-backdrop");

var closeSidebar = function () {
  if (sidebar) { sidebar.classList.remove("open"); }
  if (sidebarBackdrop) { sidebarBackdrop.classList.remove("open"); }
  if (sidebarToggle) { sidebarToggle.setAttribute("aria-expanded", "false"); }
};

if (sidebar && sidebarToggle) {
  sidebarToggle.addEventListener("click", function () {
    var open = sidebar.classList.toggle("open");
    if (sidebarBackdrop) { sidebarBackdrop.classList.toggle("open", open); }
    sidebarToggle.setAttribute("aria-expanded", String(open));
  });
}
if (sidebarClose) { sidebarClose.addEventListener("click", closeSidebar); }
if (sidebarBackdrop) { sidebarBackdrop.addEventListener("click", closeSidebar); }

// Dark / light theme toggle
var themeBtn = document.getElementById("theme-toggle");
if (themeBtn) {
  var syncThemeLabel = function () {
    var dark = document.documentElement.getAttribute("data-theme") === "dark";
    var lbl = themeBtn.querySelector(".theme-label");
    if (lbl) {
      lbl.textContent = dark ? "Light" : "Dark";
    } else {
      themeBtn.textContent = dark ? "Light Mode" : "Dark Mode";
    }
  };
  syncThemeLabel();

  themeBtn.addEventListener("click", function () {
    var isDark = document.documentElement.getAttribute("data-theme") === "dark";
    var next = isDark ? "light" : "dark";
    if (next === "dark") {
      document.documentElement.setAttribute("data-theme", "dark");
    } else {
      document.documentElement.removeAttribute("data-theme");
    }
    try { localStorage.setItem("sw-theme", next); } catch (e) {}
    syncThemeLabel();
  });
}

// Dismiss flash notifications
document.querySelectorAll(".flash-close").forEach(function (btn) {
  btn.addEventListener("click", function () {
    var flash = btn.closest(".flash");
    if (flash) { flash.remove(); }
  });
});

// Delete confirmation
document.querySelectorAll("form[action*='/delete']").forEach(function (form) {
  form.addEventListener("submit", function (e) {
    if (!confirm("Delete this item? This cannot be undone.")) {
      e.preventDefault();
    }
  });
});

// Product edit modal
var editModal = document.getElementById("edit-modal");
var editForm = document.getElementById("edit-product-form");
if (editModal && editForm) {
  var closeModal = function () {
    editModal.classList.remove("open");
    editModal.setAttribute("aria-hidden", "true");
  };

  document.querySelectorAll("[data-edit-product]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      editForm.action = btn.dataset.editUrl || "";
      document.getElementById("edit-name").value = btn.dataset.name || "";
      document.getElementById("edit-category").value = btn.dataset.category || "";
      document.getElementById("edit-min-stock").value = btn.dataset.minStock || "0";
      document.getElementById("edit-unit-price").value = btn.dataset.unitPrice || "0";
      editModal.classList.add("open");
      editModal.setAttribute("aria-hidden", "false");
      document.getElementById("edit-name").focus();
    });
  });

  editModal.querySelectorAll("[data-close-modal]").forEach(function (el) {
    el.addEventListener("click", closeModal);
  });
  editModal.addEventListener("click", function (e) {
    if (e.target === editModal) { closeModal(); }
  });
  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape" && editModal.classList.contains("open")) { closeModal(); }
  });
}

// Supplier edit modal
var supModal = document.getElementById("edit-supplier-modal");
var supForm = document.getElementById("edit-supplier-form");
if (supModal && supForm) {
  var closeSupModal = function () {
    supModal.classList.remove("open");
    supModal.setAttribute("aria-hidden", "true");
  };

  document.querySelectorAll("[data-edit-supplier]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      supForm.action = btn.dataset.editUrl || "";
      document.getElementById("edit-sup-name").value = btn.dataset.name || "";
      document.getElementById("edit-sup-contact").value = btn.dataset.contact || "";
      document.getElementById("edit-sup-email").value = btn.dataset.email || "";
      supModal.classList.add("open");
      supModal.setAttribute("aria-hidden", "false");
      document.getElementById("edit-sup-name").focus();
    });
  });

  supModal.querySelectorAll("[data-close-modal]").forEach(function (el) {
    el.addEventListener("click", closeSupModal);
  });
  supModal.addEventListener("click", function (e) {
    if (e.target === supModal) { closeSupModal(); }
  });
}

// Password visibility toggle on login/register
var togglePassword = document.getElementById("toggle-password");
var passwordInput = document.getElementById("password-input");
if (togglePassword && passwordInput) {
  togglePassword.addEventListener("click", function () {
    var show = passwordInput.type === "password";
    passwordInput.type = show ? "text" : "password";
    togglePassword.textContent = show ? "Hide" : "Show";
  });
}

// Document upload filename preview
var docInput = document.getElementById("document-input");
var docName = document.getElementById("document-filename");
var uploadZone = document.getElementById("upload-zone");
if (docInput && docName && uploadZone) {
  docInput.addEventListener("change", function () {
    if (docInput.files && docInput.files.length > 0) {
      docName.textContent = "Selected: " + docInput.files[0].name;
      uploadZone.classList.add("has-file");
    } else {
      docName.textContent = "Click to browse or drop a file here";
      uploadZone.classList.remove("has-file");
    }
  });
}

// Chart.js visualizations on Dashboard and Reports
if (typeof Chart !== "undefined") {
  var dashScript = document.getElementById("dashboard-chart-data");
  if (dashScript) {
    var dashData = JSON.parse(dashScript.textContent);
    var dashStockEl = document.getElementById("dashStockChart");
    var dashTrendEl = document.getElementById("dashTrendChart");
    if (dashStockEl) {
      new Chart(dashStockEl, {
        type: "bar",
        data: {
          labels: dashData.topLabels,
          datasets: [{
            label: "Available Qty",
            data: dashData.topValues,
            backgroundColor: "#3b82f6",
            borderRadius: 6
          }]
        },
        options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } } }
      });
    }
    if (dashTrendEl) {
      new Chart(dashTrendEl, {
        type: "line",
        data: {
          labels: dashData.trendLabels,
          datasets: [
            { label: "Stock IN", data: dashData.trendIn, borderColor: "#16a34a", tension: 0.3 },
            { label: "Stock OUT", data: dashData.trendOut, borderColor: "#dc2626", tension: 0.3 }
          ]
        },
        options: { responsive: true, maintainAspectRatio: false }
      });
    }
  }

  var repScript = document.getElementById("reports-chart-data");
  if (repScript) {
    var repData = JSON.parse(repScript.textContent);
    var repStockEl = document.getElementById("stockLevelsChart");
    var repLowEl = document.getElementById("lowStockChart");
    var repTrendEl = document.getElementById("movementTrendsChart");
    if (repStockEl) {
      new Chart(repStockEl, {
        type: "bar",
        data: {
          labels: repData.productLabels,
          datasets: [
            { label: "Available", data: repData.productQuantities, backgroundColor: "#2563eb", borderRadius: 5 },
            { label: "Min Threshold", data: repData.productMins, backgroundColor: "#f59e0b", borderRadius: 5 }
          ]
        },
        options: { responsive: true, maintainAspectRatio: false }
      });
    }
    if (repLowEl) {
      new Chart(repLowEl, {
        type: "doughnut",
        data: {
          labels: ["Healthy", "Low Stock"],
          datasets: [{
            data: [repData.healthyCount, repData.lowCount],
            backgroundColor: ["#16a34a", "#f59e0b"]
          }]
        },
        options: { responsive: true, maintainAspectRatio: false }
      });
    }
    if (repTrendEl) {
      new Chart(repTrendEl, {
        type: "bar",
        data: {
          labels: repData.trendLabels,
          datasets: [
            { label: "Stock IN", data: repData.trendIn, backgroundColor: "#16a34a", borderRadius: 4 },
            { label: "Stock OUT", data: repData.trendOut, backgroundColor: "#dc2626", borderRadius: 4 }
          ]
        },
        options: { responsive: true, maintainAspectRatio: false }
      });
    }
  }
}
