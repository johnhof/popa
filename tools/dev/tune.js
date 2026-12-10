// Preview-only (injected by tools/serve.py, never deployed): sliders for the
// landing page's washes and photo colour. "Send to Claude" saves the values to
// tools/tuning.json, where they can be copied into public/index.html.
(async () => {
  if (!document.querySelector(".hero")) return;
  const root = document.documentElement;
  const knobs = [
    ["--yellow-near", "Yellow behind links", 0, 1],
    ["--yellow-far", "Yellow across photo", 0, 1],
    ["--charcoal-near", "Charcoal behind links", 0, 1],
    ["--charcoal-far", "Charcoal across photo", 0, 1],
    ["--photo-gray", "Photo colour", 0, 1, true], // shown as colour amount, stored as gray
  ];
  const css = getComputedStyle(root);
  const value = {};
  for (const [v] of knobs) value[v] = parseFloat(css.getPropertyValue(v));
  const saved = await fetch("/__dev/tune").then((r) => (r.ok ? r.json() : {})).catch(() => ({}));
  Object.assign(value, saved);

  const style = document.createElement("style");
  style.textContent = `
    .dev-tune {
      position: fixed; left: 50%; bottom: 1rem; z-index: 50; translate: -50% 0;
      width: min(26rem, calc(100vw - 2rem)); padding: 0.9rem 1rem 1rem;
      background: rgba(20, 20, 18, 0.92); color: #f4f3ef; border-radius: 10px;
      font: 400 12px/1.3 "Geist", sans-serif; box-shadow: 0 8px 30px rgba(0, 0, 0, 0.45);
      text-transform: none; letter-spacing: 0;
    }
    .dev-tune.min > :not(.head) { display: none; }
    .dev-tune .head { display: flex; justify-content: space-between; align-items: center; gap: 0.6rem; margin-bottom: 0.6rem; }
    .dev-tune.min .head { margin: 0; }
    .dev-tune b { font-weight: 600; letter-spacing: 0.08em; text-transform: uppercase; font-size: 11px; }
    .dev-tune label { display: grid; grid-template-columns: 10.5rem 1fr 2.6rem; align-items: center; gap: 0.6rem; padding: 0.25rem 0; }
    .dev-tune output { text-align: right; font-variant-numeric: tabular-nums; color: #ffe451; }
    .dev-tune input[type=range] { width: 100%; accent-color: #ffe451; }
    .dev-tune .row { display: flex; gap: 0.5rem; margin-top: 0.7rem; flex-wrap: wrap; }
    .dev-tune button {
      font: inherit; color: inherit; background: #3d3e39; border: 1px solid #5a5b54;
      border-radius: 6px; padding: 0.4rem 0.7rem; cursor: pointer;
    }
    .dev-tune button.go { background: #ffe451; color: #20201d; border-color: #ffe451; font-weight: 600; }
    .dev-tune button[aria-pressed=true] { border-color: #ffe451; color: #ffe451; }
    .dev-tune .said { align-self: center; color: #b9b7ae; }
    /* Hold both halves open while tuning, so the sliders' effect is visible. */
    .dev-hold .half .hero { opacity: 1 !important; transform: none !important; }
    .dev-hold .half .links { opacity: 1 !important; translate: 0 0 !important; }
  `;
  document.head.append(style);

  const panel = document.createElement("div");
  panel.className = "dev-tune";
  panel.innerHTML = `
    <div class="head"><b>Tune colours</b><span><button type="button" data-act="hold" aria-pressed="false">Show both</button> <button type="button" data-act="min">Hide</button></span></div>
    ${knobs.map(([v, label, min, max, invert]) => `
      <label><span>${label}</span><input type="range" min="${min}" max="${max}" step="0.01" data-var="${v}" ${invert ? "data-invert" : ""}><output></output></label>`).join("")}
    <div class="row"><button type="button" class="go" data-act="send">Send to Claude</button><button type="button" data-act="reset">Reset</button><span class="said"></span></div>`;
  document.body.append(panel);
  // Keep panel clicks from reaching the halves underneath.
  ["click", "pointerdown", "pointerup"].forEach((t) => panel.addEventListener(t, (e) => e.stopPropagation()));

  const inputs = [...panel.querySelectorAll("input")];
  const apply = () => {
    for (const i of inputs) {
      const v = value[i.dataset.var];
      i.value = i.hasAttribute("data-invert") ? 1 - v : v;
      root.style.setProperty(i.dataset.var, v);
      i.nextElementSibling.textContent = `${Math.round(i.value * 100)}%`;
    }
  };
  const defaults = { ...value };
  for (const [v] of knobs) defaults[v] = parseFloat(css.getPropertyValue(v)); // page's own values
  apply();
  inputs.forEach((i) => i.addEventListener("input", () => {
    value[i.dataset.var] = i.hasAttribute("data-invert") ? +(1 - i.value).toFixed(2) : +(+i.value).toFixed(2);
    apply();
    panel.querySelector(".said").textContent = "";
  }));

  panel.querySelector("[data-act=min]").onclick = (e) => {
    panel.classList.toggle("min");
    e.target.textContent = panel.classList.contains("min") ? "Show" : "Hide";
  };
  panel.querySelector("[data-act=hold]").onclick = (e) => {
    const on = document.body.classList.toggle("dev-hold");
    e.target.setAttribute("aria-pressed", on);
  };
  panel.querySelector("[data-act=reset]").onclick = () => {
    for (const [v] of knobs) { root.style.removeProperty(v); value[v] = parseFloat(getComputedStyle(root).getPropertyValue(v)); }
    apply();
  };
  panel.querySelector("[data-act=send]").onclick = async () => {
    const r = await fetch("/__dev/tune", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(value) });
    panel.querySelector(".said").textContent = r.ok ? "Saved. Tell Claude." : "Couldn't save.";
  };
})();
