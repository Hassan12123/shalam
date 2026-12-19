(function () {
  var grid = document.getElementById("grid"), none = document.getElementById("none");
  var pills = document.querySelectorAll("#filters .pill");
  function apply(cat, push) {
    var shown = 0;
    pills.forEach(function (p) { p.classList.toggle("on", p.dataset.cat === cat); });
    grid.querySelectorAll(".pcard").forEach(function (c) {
      var ok = cat === "all" || c.dataset.cat === cat;
      c.hidden = !ok;
      if (ok) { c.style.setProperty("--i", shown++); c.classList.remove("pop"); void c.offsetWidth; c.classList.add("pop"); }
    });
    none.hidden = shown > 0;
    if (push) history.replaceState(null, "", cat === "all" ? "/products" : "/products?cat=" + cat);
  }
  pills.forEach(function (p) { p.addEventListener("click", function () { apply(p.dataset.cat, true); }); });
  apply(grid.dataset.active, false);
  var on = document.querySelector('#filters .pill.on'); if (on && on.scrollIntoView) on.scrollIntoView({inline: 'center', block: 'nearest'});
})();
