/* Comparison sliders: the teaser (pick a codec) and the eta sweep (pick a step).
   The split itself is a transparent range input writing the CSS variable --p. */
(function () {
  "use strict";

  function wire(stage) {
    var r = stage.querySelector(".cmp-range");
    r.addEventListener("input", function () { stage.style.setProperty("--p", r.value + "%"); });
  }
  document.querySelectorAll(".cmp-stage").forEach(wire);

  // Swap the right-hand image only once the new one has loaded, so the stage never blanks.
  function swap(stage, src, tagHtml, onReady) {
    var b = stage.querySelector(".cmp-b"), tag = stage.querySelector(".cmp-tag-r");
    tag.innerHTML = tagHtml;
    stage.classList.add("is-loading");
    stage._want = src;
    var im = new Image();
    im.onload = function () {
      if (stage._want !== src) return;
      b.src = src; stage.classList.remove("is-loading");
      if (onReady) onReady();
    };
    im.src = src;
  }

  function buttons(box, items, onPick, first) {
    box.innerHTML = items.map(function (it, i) {
      return '<button type="button" class="opt" data-i="' + i + '">' + it.html + "</button>";
    }).join("");
    var bs = box.querySelectorAll(".opt");
    function pick(i) {
      bs.forEach(function (b, k) { b.classList.toggle("is-on", k === i); b.setAttribute("aria-pressed", k === i); });
      onPick(i);
    }
    bs.forEach(function (b) { b.addEventListener("click", function () { pick(+b.dataset.i); }); });
    pick(first || 0);
  }

  fetch("data/samples.json?v=2db2da9").then(function (r) { return r.json(); }).then(function (d) {
    // ---- teaser: choose the codec on the right ----
    var t = document.querySelector("#cmp-teaser .cmp-stage");

    // Close-ups: each cell shows one region of the full image, placed by percentages, so no
    // separate crop files exist and the pixels are the same ones the slider shows.
    var W = d.teaser.w, H = d.teaser.h, line = t.querySelector(".cmp-line");
    function cell(src, r, cls) {
      var s = r[2] - r[0];
      return '<span class="crop ' + cls + '"><img src="' + src + '" alt="" style="width:' +
        (W / s * 100) + "%;left:" + (-r[0] / s * 100) + "%;top:" + (-r[1] / s * 100) + '%"></span>';
    }
    var cropBox = document.getElementById("teaser-crops");
    // Row labels sit in their own column; a second copy heads the second row on narrow screens.
    function rowLabels(i) {
      return '<div class="crop-labels' + (i ? " crop-labels-wrap" : "") + '"><span>GT</span><span>TESTED</span></div>';
    }
    cropBox.innerHTML = d.teaser.rois.map(function (r, i) {
      return (i % 3 === 0 ? rowLabels(i) : "") +
             '<div class="crop-pair">' + cell(d.teaser.gt, r, "crop-gt") +
             cell(d.teaser.codecs[0].src, r, "crop-rec") + "</div>";
    }).join("") + '<p class="crop-key">Tested: <span id="crop-name"></span></p>';
    var recs = cropBox.querySelectorAll(".crop-rec img"), cropName = document.getElementById("crop-name");
    d.teaser.rois.forEach(function (r) {
      var o = document.createElement("div"); o.className = "cmp-roi";
      o.style.cssText = "left:" + r[0] / W * 100 + "%;top:" + r[1] / H * 100 + "%;width:" +
        (r[2] - r[0]) / W * 100 + "%;height:" + (r[3] - r[1]) / H * 100 + "%";
      t.insertBefore(o, line);
    });
    buttons(document.querySelector("#cmp-teaser .cmp-opts"),
      d.teaser.codecs.map(function (c) {
        return { html: c.label + "<small>" + c.bpp.toFixed(3) + "</small>" };
      }),
      function (i) {
        var c = d.teaser.codecs[i];
        swap(t, c.src, c.label + " &middot; <b>" + c.bpp.toFixed(3) + " bpp</b>" +
                       (c.note ? " <small>(" + c.note + ")</small>" : ""),
          function () {
            recs.forEach(function (im) { im.src = c.src; });
            cropName.innerHTML = c.label + " &middot; " + c.bpp.toFixed(3) + " bpp";
          });
      });

    // ---- eta sweep: choose the scene and the step ----
    var e = document.querySelector("#cmp-eta .cmp-stage"), a = e.querySelector(".cmp-a");
    var range = document.getElementById("eta-range"), scene = 0;
    function show() {
      var sc = d.eta.scenes[scene], st = sc.steps[+range.value];
      document.getElementById("eta-val").textContent = st.eta.toFixed(1);
      document.getElementById("eta-bpp").textContent = st.bpp.toFixed(3);
      swap(e, st.src, "FLaRE, &eta; = " + st.eta.toFixed(1) + " &middot; <b>" + st.bpp.toFixed(3) + " bpp</b>");
    }
    range.addEventListener("input", show);
    buttons(document.getElementById("eta-scenes"),
      d.eta.scenes.map(function (s) { return { html: s.label }; }),
      function (i) {
        scene = i; var sc = d.eta.scenes[i];
        e.style.maxWidth = sc.w + "px";
        a.src = sc.gt; a.width = sc.w; a.height = sc.h;
        var b = e.querySelector(".cmp-b"); b.width = sc.w; b.height = sc.h;
        b.src = sc.steps[+range.value].src;
        show();
      });
  });
})();
