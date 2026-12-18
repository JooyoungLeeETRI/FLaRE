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
  function swap(stage, src, tagHtml) {
    var b = stage.querySelector(".cmp-b"), tag = stage.querySelector(".cmp-tag-r");
    tag.innerHTML = tagHtml;
    stage.classList.add("is-loading");
    stage._want = src;
    var im = new Image();
    im.onload = function () {
      if (stage._want !== src) return;
      b.src = src; stage.classList.remove("is-loading");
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

  fetch("data/samples.json").then(function (r) { return r.json(); }).then(function (d) {
    // ---- teaser: choose the codec on the right ----
    var t = document.querySelector("#cmp-teaser .cmp-stage");
    buttons(document.querySelector("#cmp-teaser .cmp-opts"),
      d.teaser.codecs.map(function (c) {
        return { html: c.label + "<small>" + c.bpp.toFixed(3) + "</small>" };
      }),
      function (i) {
        var c = d.teaser.codecs[i];
        swap(t, c.src, c.label + " &middot; <b>" + c.bpp.toFixed(3) + " bpp</b>" +
                       (c.note ? " <small>(" + c.note + ")</small>" : ""));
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
