/* Sunnyday background layer for paramat3d.com (loop and safety rules from the sunn3d.com kit).
   Reads <html data-sdt-bg="consensus|plain|still"> and draws a decorative, aria-hidden layer behind
   the page. One canvas loop capped at 30 fps, paused in hidden tabs, device pixel ratio capped at 2,
   a still frame under prefers-reduced-motion, fainter under 720 px.
   "still" is drawn by CSS alone (for pages served with script-src 'none'); theme/make_still.py
   writes those stills from the same geometry. */
(function () {
  "use strict";
  var root = document.documentElement;
  var reduced = window.matchMedia("(prefers-reduced-motion: reduce)");
  var layer = null;
  var stop = function () {};
  var BLUE = "99, 169, 232";
  var LIME = "151, 215, 0";

  function canvasLoop(host, frame) {
    var canvas = document.createElement("canvas");
    var ctx = canvas.getContext("2d");
    var w = 0, h = 0, id = 0, last = 0, t = 0;
    host.appendChild(canvas);

    function resize() {
      var dpr = Math.min(window.devicePixelRatio || 1, 2);
      w = window.innerWidth;
      h = window.innerHeight;
      canvas.width = Math.floor(w * dpr);
      canvas.height = Math.floor(h * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    }
    function tick(now) {
      if (last && now - last < 32) { id = requestAnimationFrame(tick); return; }  // ~30 fps is plenty for slow motion
      var dt = last ? Math.min((now - last) / 1000, 0.1) : 0;
      last = now;
      t += dt;
      ctx.clearRect(0, 0, w, h);
      frame(ctx, w, h, t);
      if (!reduced.matches && !document.hidden) id = requestAnimationFrame(tick);
    }
    function start() {
      cancelAnimationFrame(id);
      last = 0;
      resize();
      tick(performance.now());
    }
    function onVisible() { if (!document.hidden) start(); }

    window.addEventListener("resize", start);
    document.addEventListener("visibilitychange", onVisible);
    reduced.addEventListener("change", start);
    start();
    return function () {
      cancelAnimationFrame(id);
      window.removeEventListener("resize", start);
      document.removeEventListener("visibilitychange", onVisible);
      reduced.removeEventListener("change", start);
    };
  }

  function hash(i, j) {
    var s = Math.sin(i * 127.1 + j * 311.7) * 43758.5453;
    return s - Math.floor(s);
  }

  /* Cross-source consensus: thin lines (independent sources) run in a gentle diagonal ribbon.
     They fan out where they disagree and draw together where they agree; a lime line marks the
     consensus, and the point of agreement travels slowly along the ribbon. */
  function consensus(host) {
    return canvasLoop(host, function (ctx, w, h, t) {
      var small = w < 720;
      var n = small ? 7 : 11;
      var top = small ? 0.2 : 0.3;
      var x0 = -0.06 * w, y0 = h * (small ? 0.8 : 0.76), x1 = 1.06 * w, y1 = h * (small ? 0.24 : 0.28);
      var len = Math.hypot(x1 - x0, y1 - y0), ux = (x1 - x0) / len, uy = (y1 - y0) / len;
      var px = -uy, py = ux;
      var spreadMax = Math.min(w, h) * (small ? 0.2 : 0.17);
      var knot = ((t * 0.03 + 0.6) % 1.5) - 0.25;
      var STEPS = 90;
      function spread(s) {
        var g = Math.exp(-((s - knot) * (s - knot)) / 0.03);
        return { width: spreadMax * (1 - 0.82 * g), agree: g };
      }
      var dots = [];
      ctx.lineWidth = 1;
      for (var k = 0; k < n; k++) {
        var off = (k / (n - 1) - 0.5) * 2;
        ctx.strokeStyle = "rgba(" + BLUE + ", " + (top * (0.55 + 0.45 * (1 - Math.abs(off)))).toFixed(3) + ")";
        ctx.beginPath();
        for (var i = 0; i <= STEPS; i++) {
          var s = i / STEPS, sp = spread(s);
          var wob = Math.sin(s * 8 + t * 0.35 + k * 1.7) * 0.22 + Math.sin(s * 15 - t * 0.23 + k * 0.9) * 0.1;
          var d = sp.width * (off + wob * (1 - sp.agree));
          var x = x0 + ux * s * len + px * d, y = y0 + uy * s * len + py * d;
          if (i) ctx.lineTo(x, y); else ctx.moveTo(x, y);
        }
        ctx.stroke();
        // one reading travels along each source line
        var rs = (hash(k, 3) + t * 0.018) % 1, rsp = spread(rs);
        var rw = Math.sin(rs * 8 + t * 0.35 + k * 1.7) * 0.22 + Math.sin(rs * 15 - t * 0.23 + k * 0.9) * 0.1;
        var rd = rsp.width * (off + rw * (1 - rsp.agree));
        dots.push(x0 + ux * rs * len + px * rd, y0 + uy * rs * len + py * rd);
      }
      ctx.fillStyle = "rgba(194, 212, 224, " + (small ? 0.4 : 0.55) + ")";
      ctx.beginPath();
      for (var q = 0; q < dots.length; q += 2) {
        ctx.moveTo(dots[q] + 1.4, dots[q + 1]);
        ctx.arc(dots[q], dots[q + 1], 1.4, 0, Math.PI * 2);
      }
      ctx.fill();
      // the consensus line: lime, visible only where the sources agree (one stroke, alpha by gradient)
      var reach = 0.31;  // where the agreement weight falls below 0.05
      var sa = Math.max(0, knot - reach), sb = Math.min(1, knot + reach);
      if (sb > sa) {
        var ax = x0 + ux * sa * len, ay = y0 + uy * sa * len, bx = x0 + ux * sb * len, by = y0 + uy * sb * len;
        var grad = ctx.createLinearGradient(ax, ay, bx, by), peak = small ? 0.5 : 0.7;
        for (var c = 0; c <= 12; c++) {
          var sc = sa + (sb - sa) * (c / 12);
          grad.addColorStop(c / 12, "rgba(" + LIME + ", " + (peak * spread(sc).agree).toFixed(3) + ")");
        }
        ctx.strokeStyle = grad;
        ctx.lineWidth = 1.4;
        ctx.beginPath();
        ctx.moveTo(ax, ay);
        ctx.lineTo(bx, by);
        ctx.stroke();
      }
    });
  }

  var MODES = { consensus: consensus };

  function mount(mode) {
    stop();
    stop = function () {};
    if (layer) layer.remove();
    layer = null;
    if (root.getAttribute("data-sdt-theme") !== "dark" || !MODES[mode]) return;
    layer = document.createElement("div");
    layer.className = "sdt-bg sdt-bg--" + mode;
    layer.setAttribute("aria-hidden", "true");
    document.body.insertBefore(layer, document.body.firstChild);
    stop = MODES[mode](layer);
  }

  window.sdtBg = { set: function (mode) { root.setAttribute("data-sdt-bg", mode); mount(mode); } };
  mount(root.getAttribute("data-sdt-bg"));
})();
