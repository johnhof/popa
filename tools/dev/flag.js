// Preview-only (injected by tools/serve.py, never deployed): an X on each
// rotating hero flags the photo on screen for deletion. Flags are kept in
// tools/flagged.txt; tools/prune_flagged.py removes them and renumbers the rest.
(async () => {
  const heroes = document.querySelectorAll(".hero[data-photos]");
  if (!heroes.length) return;
  let flagged = new Set(await (await fetch("/__dev/flags")).json());

  const style = document.createElement("style");
  style.textContent = `
    .dev-flag {
      position: absolute; top: 1rem; right: 1rem; z-index: 5;
      display: flex; align-items: center; gap: 0.5rem;
      padding: 0; border: 0; background: none; cursor: pointer;
      font: 500 11px/1 "Geist", sans-serif; letter-spacing: 0.1em; text-transform: uppercase;
      color: #fff; opacity: 0; pointer-events: none; transition: opacity 0.3s;
    }
    .half.on .dev-flag { opacity: 1; pointer-events: auto; }
    .dev-flag i {
      display: grid; place-items: center; width: 2.25rem; height: 2.25rem; border-radius: 50%;
      background: rgba(0, 0, 0, 0.45); border: 1px solid rgba(255, 255, 255, 0.6);
    }
    .dev-flag svg { width: 1rem; height: 1rem; }
    .dev-flag span { opacity: 0; transition: opacity 0.2s; }
    .dev-flag:hover span, .dev-flag.is-flagged span { opacity: 1; }
    .dev-flag.is-flagged i { background: #d93b2b; border-color: #d93b2b; }
    .dev-flag:focus-visible { outline: 2px solid #fff; outline-offset: 3px; }
  `;
  document.head.append(style);

  heroes.forEach((hero) => {
    const img = hero.querySelector("img");
    const half = hero.closest(".half");
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "dev-flag";
    btn.innerHTML = '<span></span><i><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18"/></svg></i>';
    half.append(btn);

    const path = () => new URL(img.src, location.href).pathname;
    const sync = () => {
      const on = flagged.has(path());
      btn.classList.toggle("is-flagged", on);
      btn.setAttribute("aria-pressed", on);
      btn.setAttribute("aria-label", on ? "Flagged for deletion. Click to keep this photo." : "Flag this photo for deletion");
      btn.querySelector("span").textContent = on ? "Flagged" : "Flag";
    };
    new MutationObserver(sync).observe(img, { attributes: true, attributeFilter: ["src"] });
    sync();

    btn.addEventListener("click", async (e) => {
      e.stopPropagation(); // not a step or a close
      const r = await fetch("/__dev/flag", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ path: path() }),
      });
      if (r.ok) flagged = new Set(await r.json());
      sync();
    });
  });
})();
