(function () {
  var reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  document.querySelectorAll(".count").forEach(function (el) {
    var n = parseInt(el.dataset.n, 10) || 0, t0 = performance.now();
    (function step(t) {
      var k = reduce ? 1 : Math.min(1, (t - t0) / 900);
      el.textContent = Math.round(n * (1 - Math.pow(1 - k, 3))).toLocaleString("en-US");
      if (k < 1) requestAnimationFrame(step);
    })(t0);
  });
  document.querySelectorAll("[data-confirm]").forEach(function (a) {
    a.addEventListener("click", function (e) { if (!confirm(a.dataset.confirm)) e.preventDefault(); });
  });
})();
