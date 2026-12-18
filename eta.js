/* Field-magnitude explorer.
 *
 * Reads data/eta_sweep.json (built by tools/build_eta_data.py from the paper's
 * own measurement rows) and draws two panels against eta: the rate, and the
 * PSNR inside and outside the region the field points at.
 *
 * Both panels keep a FIXED y range taken from the union of the two protocols,
 * so switching the protocol shows the real difference in scale instead of
 * rescaling it away. Rate and quality never share an axis.
 */
(function () {
  "use strict";

  var C = {
    att:  "#b4530a",   // attended region
    bg:   "#1668b8",   // background
    rate: "#434a5c",   // single series: no legend needed
    grid: "#e4e6ec",
    axis: "#767d91",
    ink:  "#15171c"
  };

  var root = document.getElementById("eta-explorer");
  if (!root) return;

  var state = { proto: "sparse", i: 0, data: null };

  fetch("data/eta_sweep.json")
    .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
    .then(function (d) {
      state.data = d;
      state.i = d.series[state.proto].length - 1;   // open at full strength
      build();
      render();
    })
    .catch(function (e) {
      root.innerHTML = '<p class="knob-fallback">The explorer could not load its ' +
        'measurements (' + e.message + '). The same numbers are in the paper.</p>';
    });

  // ---- fixed scales, from both protocols -------------------------------

  function allPoints() {
    var out = [];
    Object.keys(state.data.series).forEach(function (p) {
      out = out.concat(state.data.series[p]);
    });
    return out;
  }

  function scales() {
    var pts = allPoints();
    var rateMax = Math.max.apply(null, pts.map(function (p) { return p.bpp; }));
    var ps = pts.map(function (p) { return p.psnr_att; })
                .concat(pts.map(function (p) { return p.psnr_bg; }));
    var lo = Math.floor(Math.min.apply(null, ps) - 1);
    var hi = Math.ceil(Math.max.apply(null, ps) + 1);
    return { rate: [0, rateMax * 1.05], psnr: [lo, hi] };
  }

  // ---- markup -----------------------------------------------------------

  function build() {
    var protos = Object.keys(state.data.series);
    root.innerHTML =
      '<div class="knob-head">' +
        '<div class="knob-protos" role="group" aria-label="Field protocol">' +
          protos.map(function (p) {
            return '<button type="button" class="knob-proto" data-proto="' + p + '">' +
                   p + '</button>';
          }).join("") +
        '</div>' +
        '<label class="knob-slider">' +
          '<span class="knob-eta">&eta; <b id="eta-val">1.00</b></span>' +
          '<input type="range" id="eta-range" min="0" max="1" step="1" value="0" ' +
                 'aria-label="Field magnitude eta">' +
        '</label>' +
      '</div>' +
      '<p class="knob-note" id="eta-proto-note"></p>' +
      '<div class="knob-stats" id="eta-stats"></div>' +
      '<div class="knob-charts">' +
        '<figure class="knob-panel"><figcaption>Rate &mdash; bits per pixel</figcaption>' +
          '<div id="eta-rate"></div></figure>' +
        '<figure class="knob-panel"><figcaption>PSNR &mdash; ' +
          '<span class="key" style="color:' + C.att + '">&#9679; attended region</span> ' +
          '<span class="key" style="color:' + C.bg + '">&#9679; background</span>' +
          '</figcaption><div id="eta-psnr"></div></figure>' +
      '</div>';

    root.querySelectorAll(".knob-proto").forEach(function (b) {
      b.addEventListener("click", function () {
        state.proto = b.dataset.proto;
        var n = state.data.series[state.proto].length;
        state.i = Math.min(state.i, n - 1);
        render();
      });
    });
    document.getElementById("eta-range").addEventListener("input", function (e) {
      state.i = +e.target.value;
      render();
    });
  }

  // ---- drawing ----------------------------------------------------------

  var W = 480, H = 300, M = { t: 14, r: 14, b: 38, l: 52 };

  function px(v, dom) {
    return M.l + (v - dom[0]) / (dom[1] - dom[0]) * (W - M.l - M.r);
  }
  function py(v, dom) {
    return H - M.b - (v - dom[0]) / (dom[1] - dom[0]) * (H - M.t - M.b);
  }
  function esc(s) { return String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;"); }

  function ticks(dom, n) {
    var out = [], step = (dom[1] - dom[0]) / n;
    for (var k = 0; k <= n; k++) out.push(dom[0] + k * step);
    return out;
  }

  function panel(series, ydom, fmt) {
    var xd = [0, 1], s = [];
    s.push('<svg viewBox="0 0 ' + W + ' ' + H + '" role="img" ' +
           'preserveAspectRatio="xMidYMid meet">');

    ticks(ydom, 4).forEach(function (t) {
      var y = py(t, ydom);
      s.push('<line x1="' + M.l + '" y1="' + y + '" x2="' + (W - M.r) + '" y2="' + y +
             '" stroke="' + C.grid + '" stroke-width="1"/>');
      s.push('<text x="' + (M.l - 8) + '" y="' + (y + 4) + '" text-anchor="end" ' +
             'font-size="12" fill="' + C.axis + '">' + fmt(t) + '</text>');
    });
    [0, 0.25, 0.5, 0.75, 1].forEach(function (t) {
      var x = px(t, xd);
      s.push('<text x="' + x + '" y="' + (H - M.b + 20) + '" text-anchor="middle" ' +
             'font-size="12" fill="' + C.axis + '">' + t + '</text>');
    });
    s.push('<text x="' + ((M.l + W - M.r) / 2) + '" y="' + (H - 4) +
           '" text-anchor="middle" font-size="12" fill="' + C.axis + '">field magnitude η</text>');

    series.forEach(function (ser) {
      var d = ser.points.map(function (p, k) {
        return (k ? "L" : "M") + px(p.x, xd).toFixed(1) + " " + py(p.y, ydom).toFixed(1);
      }).join(" ");
      s.push('<path d="' + d + '" fill="none" stroke="' + ser.color +
             '" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>');
      ser.points.forEach(function (p, k) {
        var cur = k === state.i;
        s.push('<circle cx="' + px(p.x, xd).toFixed(1) + '" cy="' + py(p.y, ydom).toFixed(1) +
               '" r="' + (cur ? 6 : 3.5) + '" fill="' + ser.color +
               '" stroke="#fff" stroke-width="2"><title>' +
               esc("η = " + p.x.toFixed(2) + "  →  " + ser.label + " " + fmt(p.y)) +
               '</title></circle>');
      });
    });
    s.push("</svg>");
    return s.join("");
  }

  function render() {
    var d = state.data, pts = d.series[state.proto], sc = scales();
    var cur = pts[state.i], floor = pts[0];

    root.querySelectorAll(".knob-proto").forEach(function (b) {
      b.setAttribute("aria-pressed", String(b.dataset.proto === state.proto));
      b.classList.toggle("is-on", b.dataset.proto === state.proto);
    });

    var r = document.getElementById("eta-range");
    r.max = pts.length - 1;
    r.value = state.i;
    document.getElementById("eta-val").textContent = cur.eta.toFixed(2);
    document.getElementById("eta-proto-note").textContent =
      state.proto + " — " + d.protocols[state.proto] + ".";

    function delta(v, base, dp, unit) {
      var x = v - base;
      if (Math.abs(x) < 0.005) return '<span class="d flat">no change</span>';
      return '<span class="d ' + (x > 0 ? "up" : "down") + '">' +
             (x > 0 ? "+" : "−") + Math.abs(x).toFixed(dp) + " " + unit + "</span>";
    }
    document.getElementById("eta-stats").innerHTML =
      tile("rate", cur.bpp.toFixed(4) + " bpp", delta(cur.bpp, floor.bpp, 4, "bpp")) +
      tile("attended PSNR", cur.psnr_att.toFixed(2) + " dB",
           delta(cur.psnr_att, floor.psnr_att, 2, "dB")) +
      tile("background PSNR", cur.psnr_bg.toFixed(2) + " dB",
           delta(cur.psnr_bg, floor.psnr_bg, 2, "dB"));

    document.getElementById("eta-rate").innerHTML = panel(
      [{ label: "bpp", color: C.rate,
         points: pts.map(function (p) { return { x: p.eta, y: p.bpp }; }) }],
      sc.rate, function (v) { return v.toFixed(2); });

    document.getElementById("eta-psnr").innerHTML = panel(
      [{ label: "attended", color: C.att,
         points: pts.map(function (p) { return { x: p.eta, y: p.psnr_att }; }) },
       { label: "background", color: C.bg,
         points: pts.map(function (p) { return { x: p.eta, y: p.psnr_bg }; }) }],
      sc.psnr, function (v) { return v.toFixed(0); });
  }

  function tile(label, value, note) {
    return '<div class="tile"><span class="tl">' + label + '</span>' +
           '<span class="tv">' + value + '</span>' + note + "</div>";
  }
})();
