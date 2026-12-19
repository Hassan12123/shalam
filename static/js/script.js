(function () {
  var reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  // Quantity steppers on the product page
  document.querySelectorAll(".qty").forEach(function (q) {
    var input = q.querySelector("input");
    q.querySelectorAll("button").forEach(function (b) {
      b.addEventListener("click", function () {
        var v = (parseInt(input.value, 10) || 1) + parseInt(b.dataset.d, 10);
        var max = parseInt(input.max, 10) || 99;
        input.value = Math.min(max, Math.max(1, v));
      });
    });
  });

  // Hero: product cards drift with the pointer (and with touch on phones)
  var stage = document.getElementById("stage");
  if (stage && !reduce) {
    var layers = stage.querySelectorAll("[data-depth]");
    var move = function (x, y) {
      layers.forEach(function (l) {
        var d = parseFloat(l.dataset.depth) / 100;
        l.style.setProperty("--tx", (x * d * 26).toFixed(1) + "px");
        l.style.setProperty("--ty", (y * d * 20).toFixed(1) + "px");
      });
    };
    window.addEventListener("pointermove", function (e) {
      move(e.clientX / window.innerWidth - 0.5, e.clientY / window.innerHeight - 0.5);
    });
  }

  // Time saver calculator
  var trips = document.getElementById("trips"), mins = document.getElementById("mins");
  if (trips && mins) {
    var hrs = document.getElementById("hrs"), yr = document.getElementById("yr");
    var shown = parseFloat(hrs.dataset.n);
    var tick = function () {
      document.getElementById("o-trips").textContent = trips.value;
      document.getElementById("o-mins").textContent = mins.value;
      var target = trips.value * mins.value / 60;
      var yearly = target * 12;
      yr.textContent = "That is about " + Math.round(yearly) + " hours a year, or " + (yearly / 24).toFixed(1).replace(".0", "") + " full days.";
      var from = shown, t0 = performance.now();
      (function step(t) {
        var k = reduce ? 1 : Math.min(1, (t - t0) / 450);
        shown = from + (target - from) * (1 - Math.pow(1 - k, 3));
        hrs.textContent = shown.toFixed(shown % 1 < 0.05 || shown % 1 > 0.95 ? 0 : 1);
        if (k < 1) requestAnimationFrame(step);
      })(t0);
    };
    trips.addEventListener("input", tick); mins.addEventListener("input", tick); tick();
  }

  // Cards ease in as they enter the screen
  if ("IntersectionObserver" in window && !reduce) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add("in"); io.unobserve(e.target); } });
    }, { rootMargin: "0px 0px -8% 0px" });
    document.querySelectorAll(".pcard, .cat, .steps li").forEach(function (el, i) {
      el.classList.add("rv"); el.style.setProperty("--d", (i % 4) * 70 + "ms"); io.observe(el);
    });
  }
})();
