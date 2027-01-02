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
      link.addEventListener("click", () => setOpen(false));
    });
    picker.querySelectorAll("button[data-copy]").forEach(button => button.addEventListener("click", async () => {
      try { await navigator.clipboard.writeText(button.dataset.copy); } catch { return; }
      const label = button.querySelector("small");
      if (label) { const old = label.textContent; label.textContent = "Copied"; setTimeout(() => { label.textContent = old; }, 1600); }
    }));
    document.addEventListener("click", event => { if (!picker.contains(event.target)) setOpen(false); });
    document.addEventListener("keydown", event => { if (event.key === "Escape") { setOpen(false); trigger.focus(); } });
  });

  // Pop-ups: the cross, Close and a click beside the box close them.
  const canPop = typeof HTMLDialogElement === "function";
  document.querySelectorAll("dialog.ask").forEach(dialog => {
    dialog.querySelectorAll("[data-dl-close]").forEach(button => button.addEventListener("click", () => dialog.close()));
    dialog.addEventListener("click", event => { if (event.target === dialog) dialog.close(); });
  });

  // On a phone neither the installer nor "Open in Redline" does anything: offer to send the page to the PC instead.
  const onPhone = /Android|iPhone|iPad|iPod/i.test(navigator.userAgent) || (/Macintosh/.test(navigator.userAgent) && navigator.maxTouchPoints > 1);
  const phone = document.getElementById("on-phone");
  if (onPhone && phone && canPop) {
    const send = phone.querySelector("[data-phone-send]");
    const label = phone.querySelector("[data-phone-label]");
    const file = phone.querySelector("[data-phone-file]");
    const share = typeof navigator.share === "function";
    const first = share ? "Send the link" : label.textContent;
    label.textContent = first;
    let address = "";
    document.addEventListener("click", event => {
      const link = event.target.closest("a[data-dl-dialog], a[data-open-in-redline]");
      if (!link || link === file) return;
      event.preventDefault();
      event.stopPropagation();
      const installer = link.dataset.dlDialog === "dl-redline";
      const mod = link.closest(".mod-card")?.querySelector("a.tile");
      address = installer ? `${location.origin}/download/` : mod ? mod.href : location.origin + location.pathname;
      file.hidden = !link.dataset.dlDialog;
      if (!file.hidden) file.href = link.href;
      label.textContent = first;
      link.closest("dialog")?.close();
      phone.showModal();
    }, true); // before the links' own listeners
    send.addEventListener("click", async () => {
      try {
        if (share) { await navigator.share({ url: address }); return; }
        await navigator.clipboard.writeText(address);
        label.textContent = "Copied";
      } catch { /* closed without sharing, or refused */ }
    });
  }

  // A download link: the browser fetches the file, and the pop-up says what comes next, with the same file by hand.
  // Registered on the page, so that a question asked first (mods.js) can hold the click back.
  if (canPop) document.addEventListener("click", event => {
    const link = event.target.closest("a[data-dl-dialog]");
    if (!link || event.defaultPrevented || event.button !== 0 || event.ctrlKey || event.metaKey || event.shiftKey) return;
    const dialog = document.getElementById(link.dataset.dlDialog);
    if (!dialog) return;
    dialog.querySelector("[data-dl-manual]").href = link.href;
    const zip = /\.zip$/i.test(new URL(link.href).pathname);
    // Only a pop-up that has steps for both kinds of file changes with the file.
    if (dialog.querySelector("[data-dl-plain]")) {
      dialog.querySelectorAll("[data-dl-plain]").forEach(part => { part.hidden = zip; });
      dialog.querySelectorAll("[data-dl-zip]").forEach(part => { part.hidden = !zip; });
    }
    if (!dialog.open) dialog.showModal();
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
