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

  const steps = document.getElementById("next-steps");

  // Download button: the menu offers the file for the visitor's system first, the recommended terminal line when
  // there is one, and the other files below. Without script the button is the Windows installer link.
  document.querySelectorAll("[data-dlx-picker]").forEach(picker => {
    const trigger = picker.querySelector("[data-dlx-trigger]");
    const menu = picker.querySelector("[data-dlx-menu]");
    const primary = picker.querySelector("[data-dlx-primary]");
    const items = [...picker.querySelectorAll("a[data-dlx-item]")];
    const size = document.querySelector("[data-dlx-size]");
    const sha = document.querySelector("[data-dlx-sha]");
    const copy = document.querySelector("[data-dlx-copy]");
    const setOpen = open => { menu.hidden = !open; trigger.setAttribute("aria-expanded", String(open)); };
    const ua = navigator.userAgent || "";
    const asked = new URLSearchParams(location.search).get("os");
    const system = asked === "windows" || asked === "linux" ? asked : /Android/i.test(ua) ? "" : /Windows/i.test(ua) ? "windows" : /Linux|X11|CrOS/i.test(ua) ? "linux" : "windows";
    const names = { windows: "Windows", linux: "Linux" };
    const file = items.find(i => i.dataset.os === system) || items[0];
    if (file) {
      primary.href = file.href;
      picker.querySelector("[data-dlx-primary-label]").textContent = "Download for " + (names[file.dataset.os] || "your system");
      picker.querySelector("[data-dlx-primary-note]").textContent = file.dataset.label + (file.dataset.size ? " \u00b7 " + file.dataset.size : "");
      file.closest("li").hidden = true;
      const mark = picker.querySelector(".dlx-primary-row .dlx-info");
      if (mark) mark.hidden = file.dataset.os !== "windows";
      if (size && file.dataset.size) size.textContent = file.dataset.size;
      if (sha && file.dataset.sha) sha.textContent = file.dataset.sha;
      if (copy && file.dataset.sha) copy.dataset.copy = file.dataset.sha;
    }
    picker.querySelectorAll(".dlx-term").forEach(t => { t.hidden = !file || t.dataset.os !== file.dataset.os; });
    trigger.addEventListener("click", event => { event.preventDefault(); setOpen(menu.hidden); });
    picker.querySelectorAll("a[href]").forEach(link => {
      if (link === trigger) return;
      link.addEventListener("click", () => { setOpen(false); if (steps) steps.hidden = false; });
    });
    picker.querySelectorAll("button[data-copy]").forEach(button => button.addEventListener("click", async () => {
      try { await navigator.clipboard.writeText(button.dataset.copy); } catch { return; }
      const label = button.querySelector("small");
      if (label) { const old = label.textContent; label.textContent = "Copied"; setTimeout(() => { label.textContent = old; }, 1600); }
    }));
    document.addEventListener("click", event => { if (!picker.contains(event.target)) setOpen(false); });
    document.addEventListener("keydown", event => { if (event.key === "Escape") { setOpen(false); trigger.focus(); } });
  });

  // Pressing Download starts the file and opens the "what next" steps in place.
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
