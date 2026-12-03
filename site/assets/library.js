// The library's family filter: show one family, or all of them. Without this script every family shows, and the
// buttons stay hidden.
(function () {
  var group = document.querySelector(".filters");
  if (!group) return;
  var buttons = Array.prototype.slice.call(group.querySelectorAll("button"));
  var families = Array.prototype.slice.call(document.querySelectorAll(".family"));
  function show(id) {
    buttons.forEach(function (b) { b.setAttribute("aria-pressed", String(b.dataset.filter === id)); });
    families.forEach(function (f) { f.hidden = id !== "all" && f.dataset.family !== id; });
  }
  group.addEventListener("click", function (e) {
    var b = e.target.closest("button");
    if (b) show(b.dataset.filter);
  });
  group.hidden = false;
})();
