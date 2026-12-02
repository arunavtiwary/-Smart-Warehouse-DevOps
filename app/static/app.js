
document.querySelectorAll("form[action*='/delete']").forEach(function (form) {
  form.addEventListener("submit", function (e) {
    if (!confirm("Delete this product?")) { e.preventDefault(); }
  });
});


var box = document.getElementById("search");
if (box) {
  box.addEventListener("input", function () {
    var q = box.value.toLowerCase();
    document.querySelectorAll("table tr").forEach(function (row, i) {
      if (i === 0) { return; }
      row.style.display = row.textContent.toLowerCase().includes(q) ? "" : "none";
    });
  });
}


if (document.querySelector(".stats")) {
  setTimeout(function () { location.reload(); }, 30000);
}