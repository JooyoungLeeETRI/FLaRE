// Smoke test for eta.js, run from the repository root:
//
//     node tools/eta_smoke.js
//
// There is no browser in the build environment, so this stubs just enough DOM
// for eta.js to run, then asserts on the markup it produces: that every element
// it addresses exists, that no value came out NaN or undefined, and that
// exactly one point is highlighted on the rate panel. It prints the stat-tile
// text so the numbers can be read against the paper.
const fs = require("fs");
const data = JSON.parse(fs.readFileSync("data/eta_sweep.json", "utf8"));

function El(id) {
  return {
    id, innerHTML: "", textContent: "", value: "", max: "", dataset: {},
    _attrs: {}, _cls: new Set(),
    setAttribute(k, v) { this._attrs[k] = v; },
    classList: { toggle: () => {}, add: () => {}, remove: () => {} },
    addEventListener(ev, fn) { (this._h ||= {})[ev] = fn; },
    querySelectorAll(sel) { return store.buttons; },
  };
}
const store = { els: {}, buttons: [] };
function get(id) { return (store.els[id] ||= El(id)); }

const root = get("eta-explorer");
root.querySelectorAll = () => store.buttons;

global.document = {
  getElementById: (id) => (id === "eta-explorer" ? root : get(id)),
};
global.fetch = () => Promise.resolve({ ok: true, json: () => Promise.resolve(data) });

// after build() writes root.innerHTML, create the buttons the code looks for
const realSet = Object.getOwnPropertyDescriptor(root, "innerHTML");
let built = false;
Object.defineProperty(root, "innerHTML", {
  get() { return this._h2 || ""; },
  set(v) {
    this._h2 = v;
    if (!built && v.indexOf("knob-proto") !== -1) {
      built = true;
      store.buttons = ["sparse", "uniform"].map((p) => ({
        dataset: { proto: p },
        setAttribute: () => {},
        classList: { toggle: () => {} },
        addEventListener: () => {},
      }));
      store.buttons.forEach = Array.prototype.forEach.bind(store.buttons);
    }
  },
});

eval(fs.readFileSync("eta.js", "utf8"));

setTimeout(() => {
  const fail = (m) => { console.log("FAIL:", m); process.exitCode = 1; };
  const html = root.innerHTML;
  if (!html) return fail("root was never populated");
  ["eta-val", "eta-range", "eta-stats", "eta-rate", "eta-psnr", "eta-proto-note"]
    .forEach((id) => { if (html.indexOf(id) === -1) fail("markup missing #" + id); });

  const stats = store.els["eta-stats"].innerHTML;
  const rate  = store.els["eta-rate"].innerHTML;
  const psnr  = store.els["eta-psnr"].innerHTML;
  console.log("eta shown      :", store.els["eta-val"].textContent);
  console.log("proto note     :", store.els["eta-proto-note"].textContent);
  console.log("slider max     :", store.els["eta-range"].max);
  console.log("stat tiles     :", (stats.match(/class="tile"/g) || []).length);
  console.log("stats text     :", stats.replace(/<[^>]+>/g, " ").replace(/\s+/g, " ").trim());
  console.log("rate svg paths :", (rate.match(/<path /g) || []).length,
              "| points:", (rate.match(/<circle /g) || []).length);
  console.log("psnr svg paths :", (psnr.match(/<path /g) || []).length,
              "| points:", (psnr.match(/<circle /g) || []).length);
  if (/NaN|undefined/.test(rate + psnr + stats)) fail("NaN or undefined in the output");
  const big = (rate.match(/r="6"/g) || []).length;
  if (big !== 1) fail("expected exactly one highlighted point on the rate panel, got " + big);
  console.log(process.exitCode ? "\nSMOKE TEST FAILED" : "\nsmoke test passed");
}, 50);
