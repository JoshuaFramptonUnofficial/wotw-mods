"use strict";
(() => {
  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  // Old addresses from the one-page site (posted on Discord) still land in the right place.
  const legacy = { "#mods": "/mods/", "#download": "/mods/project-05-revive/#download", "#install": "/mods/project-05-revive/#install" };
  if (location.pathname === "/" && legacy[location.hash]) location.replace(legacy[location.hash]);

  // Copy buttons (the SHA-256).
  document.querySelectorAll("[data-copy]").forEach(button => {
    button.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(button.dataset.copy);
        const label = button.innerHTML;
        button.textContent = "Copied";
        setTimeout(() => { button.innerHTML = label; }, 1600);
      } catch { /* clipboard refused: the value is still on the page */ }
    });
  });

  // Pressing Download starts the file and opens the "what next" steps in place.
  const steps = document.getElementById("next-steps");
  document.querySelectorAll("[data-download]").forEach(link => {
    link.addEventListener("click", () => {
      if (!steps) return;
      steps.hidden = false;
      steps.scrollIntoView({ behavior: reduceMotion ? "auto" : "smooth", block: "nearest" });
    });
  });

  // "Open in Redline": a web page can't tell whether Redline is installed, so the offer to
  // download it always shows in place after the click.
  document.querySelectorAll("[data-open-in-redline]").forEach(link => {
    link.addEventListener("click", () => {
      const offer = document.getElementById(link.dataset.openInRedline);
      if (offer) setTimeout(() => { offer.hidden = false; }, 900);
    });
  });

  // The glow behind the hero fades out as the page scrolls down.
  const backdrop = document.querySelector(".hero-backdrop");
  if (backdrop) {
    const hero = backdrop.parentElement;
    let fadeQueued = false;
    const fade = () => {
      fadeQueued = false;
      const progress = Math.min(Math.max(window.scrollY / (hero.offsetHeight * 0.8), 0), 1);
      backdrop.style.setProperty("--hero-fade", String(1 - progress));
    };
    window.addEventListener("scroll", () => { if (!fadeQueued) { fadeQueued = true; requestAnimationFrame(fade); } }, { passive: true });
    window.addEventListener("resize", fade);
    fade();
  }

  // The rows of mod pictures slide sideways as the page scrolls.
  const rows = [...document.querySelectorAll(".strip-row")];
  if (rows.length && !reduceMotion) {
    let queued = false;
    const move = () => {
      queued = false;
      const y = window.scrollY;
      rows.forEach(row => {
        const dir = Number(row.dataset.dir);
        const span = row.scrollWidth / 2;
        const shift = ((y * 0.35) % span);
        row.style.transform = `translate3d(${dir > 0 ? -shift : shift - span / 2}px, 0, 0)`;
      });
    };
    window.addEventListener("scroll", () => { if (!queued) { queued = true; requestAnimationFrame(move); } }, { passive: true });
    move();
  }
})();
