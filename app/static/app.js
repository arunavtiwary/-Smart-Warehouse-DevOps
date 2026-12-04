// Mobile navigation toggle
var navToggle = document.getElementById("nav-toggle");
var siteNav = document.getElementById("site-nav");
if (navToggle && siteNav) {
  navToggle.addEventListener("click", function () {
    var isOpen = siteNav.classList.toggle("open");
    navToggle.setAttribute("aria-expanded", String(isOpen));
  });
}

// Dismiss flash notifications
document.querySelectorAll(".flash-close").forEach(function (btn) {
  btn.addEventListener("click", function () {
    var flash = btn.closest(".flash");
    if (flash) {
      flash.remove();
    }
  });
});

// Delete confirmation
document.querySelectorAll("form[action*='/delete']").forEach(function (form) {
  form.addEventListener("submit", function (e) {
    if (!confirm("Delete this product? This cannot be undone.")) {
      e.preventDefault();
    }
  });
});

// Live search filter on product table
var searchBox = document.getElementById("search");
if (searchBox) {
  var productRows = document.querySelectorAll("tbody tr[data-product-row]");
  var emptySearchRow = document.getElementById("no-search-results");
  var countBadge = document.getElementById("product-count");

  searchBox.addEventListener("input", function () {
    var q = searchBox.value.trim().toLowerCase();
    var visibleCount = 0;

    productRows.forEach(function (row) {
      var match = row.textContent.toLowerCase().includes(q);
      row.style.display = match ? "" : "none";
      if (match) {
        visibleCount += 1;
      }
    });

    if (emptySearchRow) {
      emptySearchRow.style.display = visibleCount === 0 && productRows.length > 0 ? "" : "none";
    }
    if (countBadge) {
      countBadge.textContent = String(visibleCount);
    }
  });
}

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
    if (e.target === editModal) {
      closeModal();
    }
  });

  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape" && editModal.classList.contains("open")) {
      closeModal();
    }
  });
}

// Password visibility toggle on login
var togglePassword = document.getElementById("toggle-password");
var passwordInput = document.getElementById("password-input");
if (togglePassword && passwordInput) {
  togglePassword.addEventListener("click", function () {
    var show = passwordInput.type === "password";
    passwordInput.type = show ? "text" : "password";
    togglePassword.textContent = show ? "Hide" : "Show";
  });
}

// S3 document upload filename preview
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

// Periodic dashboard refresh when tab is visible
if (document.querySelector(".stats")) {
  setTimeout(function () {
    if (!document.hidden) {
      location.reload();
    }
  }, 30000);
}
