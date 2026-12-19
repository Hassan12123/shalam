(function () {
  var D = JSON.parse(document.getElementById("data").textContent);
  var NS = "http://www.w3.org/2000/svg", COL = {Pending:"#ffa91f",Processing:"#8b6dff",Shipped:"#38bdf8",Delivered:"#34d399",Cancelled:"#f87171"};
  function el(n, a, p) { var e = document.createElementNS(NS, n); for (var k in a) e.setAttribute(k, a[k]); if (p) p.appendChild(e); return e; }

  // ---- Line / area chart with hover tooltip
  var host = document.getElementById("line"), metric = "revenue";
  var tip = document.createElement("div"); tip.className = "tip"; host.appendChild(tip);
  function line() {
    var old = host.querySelector("svg"); if (old) old.remove();
    var W = 800, H = 260, P = {l: 44, r: 10, t: 14, b: 28}, pts = D.chart;
    var max = Math.max.apply(null, pts.map(function (p) { return p[metric]; }));
    max = max <= 0 ? 4 : Math.ceil(max * 1.2);
    var svg = el("svg", {viewBox: "0 0 " + W + " " + H, preserveAspectRatio: "none"}); host.insertBefore(svg, tip);
    var defs = el("defs", {}, svg), g = el("linearGradient", {id: "ag", x1: 0, y1: 0, x2: 0, y2: 1}, defs);
    el("stop", {offset: 0, "stop-color": "#ffa91f", "stop-opacity": .55}, g); el("stop", {offset: 1, "stop-color": "#6a4cff", "stop-opacity": 0}, g);
    var x = function (i) { return P.l + i * (W - P.l - P.r) / (pts.length - 1); };
    var y = function (v) { return H - P.b - v / max * (H - P.t - P.b); };
    for (var i = 0; i <= 4; i++) {
      var v = max * i / 4, yy = y(v);
      el("line", {x1: P.l, x2: W - P.r, y1: yy, y2: yy, stroke: "rgba(255,255,255,.1)"}, svg);
      var t = el("text", {x: P.l - 8, y: yy + 4, "text-anchor": "end", fill: "#a8a5c8", "font-size": 12}, svg);
      t.textContent = metric === "revenue" && v >= 1000 ? (v / 1000).toFixed(v % 1000 ? 1 : 0) + "k" : Math.round(v);
    }
    pts.forEach(function (p, i) { if (i % 2 === 0 || pts.length < 8) { var t = el("text", {x: x(i), y: H - 6, "text-anchor": "middle", fill: "#a8a5c8", "font-size": 12}, svg); t.textContent = p.label; } });
    var d = pts.map(function (p, i) { return (i ? "L" : "M") + x(i) + " " + y(p[metric]); }).join(" ");
    el("path", {d: d + " L" + x(pts.length - 1) + " " + (H - P.b) + " L" + x(0) + " " + (H - P.b) + "Z", fill: "url(#ag)"}, svg);
    var path = el("path", {d: d, fill: "none", stroke: "#ffa91f", "stroke-width": 3, "stroke-linejoin": "round", "stroke-linecap": "round"}, svg);
    if (!window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      var len = path.getTotalLength(); path.style.strokeDasharray = len; path.style.strokeDashoffset = len;
      path.getBoundingClientRect(); path.style.transition = "stroke-dashoffset 1.2s cubic-bezier(.2,.8,.2,1)"; path.style.strokeDashoffset = 0;
    }
    var dot = el("circle", {r: 6, fill: "#ffa91f", stroke: "#1b1340", "stroke-width": 3, opacity: 0}, svg);
    var hit = el("rect", {x: P.l, y: 0, width: W - P.l - P.r, height: H, fill: "transparent"}, svg);
    function at(ev) {
      var r = svg.getBoundingClientRect(), px = (ev.clientX - r.left) / r.width * W;
      var i = Math.max(0, Math.min(pts.length - 1, Math.round((px - P.l) / ((W - P.l - P.r) / (pts.length - 1)))));
      var p = pts[i]; dot.setAttribute("cx", x(i)); dot.setAttribute("cy", y(p[metric])); dot.setAttribute("opacity", 1);
      tip.style.left = (x(i) / W * r.width) + "px"; tip.style.top = (y(p[metric]) / H * r.height) + "px"; tip.style.opacity = 1;
      tip.innerHTML = p.label + ": <b>" + (metric === "revenue" ? "Rs. " + p.revenue.toLocaleString("en-US") : p.orders + (p.orders === 1 ? " order" : " orders")) + "</b>";
    }
    hit.addEventListener("pointermove", at); hit.addEventListener("pointerdown", at);
    hit.addEventListener("pointerleave", function () { dot.setAttribute("opacity", 0); tip.style.opacity = 0; });
  }
  document.querySelectorAll("#metric button").forEach(function (b) {
    b.addEventListener("click", function () {
      document.querySelectorAll("#metric button").forEach(function (o) { o.classList.toggle("on", o === b); });
      metric = b.dataset.m; line();
    });
  });
  line();

  // ---- Donut of order statuses
  var st = D.status, keys = Object.keys(st), total = keys.reduce(function (s, k) { return s + st[k]; }, 0);
  var dn = el("svg", {viewBox: "0 0 120 120"}, document.getElementById("donut")), lg = document.getElementById("legend");
  document.getElementById("donut").appendChild(dn);
  var R = 46, C = 2 * Math.PI * R, off = 0;
  el("circle", {cx: 60, cy: 60, r: R, fill: "none", stroke: "rgba(255,255,255,.08)", "stroke-width": 16}, dn);
  keys.forEach(function (k) {
    var len = st[k] / total * C;
    var c = el("circle", {cx: 60, cy: 60, r: R, fill: "none", stroke: COL[k] || "#999", "stroke-width": 16, "stroke-dasharray": "0 " + C, "stroke-dashoffset": -off, transform: "rotate(-90 60 60)"}, dn);
    setTimeout(function () { c.style.transition = "stroke-dasharray 1s cubic-bezier(.2,.8,.2,1)"; c.setAttribute("stroke-dasharray", Math.max(len - 2, 0.1) + " " + C); }, 80);
    off += len;
    var li = document.createElement("li"); li.innerHTML = '<i style="background:' + (COL[k] || "#999") + '"></i>' + k + "<b>" + st[k] + "</b>"; lg.appendChild(li);
  });
  var tx = el("text", {x: 60, y: 66, "text-anchor": "middle", fill: "#fff", "font-size": 22, "font-weight": 800}, dn); tx.textContent = total;

  // ---- Category bars
  var cats = D.cats, cm = Math.max.apply(null, cats.map(function (c) { return c.value; }).concat([1])), box = document.getElementById("cats");
  cats.forEach(function (c) {
    var r = document.createElement("div"); r.className = "bar-row";
    r.innerHTML = "<div><span style='display:inline;height:auto;background:none'>" + c.label + "</span><b>Rs. " + c.value.toLocaleString("en-US") + "</b></div><span><i></i></span>";
    box.appendChild(r); var i = r.querySelector("i"); setTimeout(function () { i.style.width = (c.value / cm * 100) + "%"; }, 120);
  });
})();
