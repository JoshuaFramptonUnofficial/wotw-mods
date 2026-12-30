"use strict";
// The Mods list and the mod pages. Everything here is extra: the pages read and download fine without it.
(() => {
  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  // Download menus: one open at a time, and a click elsewhere or Escape closes them.
  const menus = [...document.querySelectorAll("details.dl-menu")];
  menus.forEach(menu => menu.addEventListener("toggle", () => {
    if (menu.open) menus.forEach(other => { if (other !== menu) other.open = false; });
  }));
  document.addEventListener("click", event => {
    menus.forEach(menu => { if (menu.open && !menu.contains(event.target)) menu.open = false; });
  });
  document.addEventListener("keydown", event => {
    if (event.key !== "Escape") return;
    menus.forEach(menu => {
      if (!menu.open) return;
      menu.open = false;
      menu.querySelector("summary").focus();
    });
  });

  // A mod that runs better with OpenRH: say so before the plain download starts.
  document.querySelectorAll("[data-ask]").forEach(box => {
    const dialog = document.getElementById(box.dataset.ask);
    if (!dialog || typeof dialog.showModal !== "function") return;
    const file = dialog.querySelector("[data-ask-file]");
    box.querySelectorAll("a[href]").forEach(link => link.addEventListener("click", event => {
      event.preventDefault();
      file.href = link.href;
      dialog.showModal();
    }));
    dialog.querySelector("[data-ask-close]").addEventListener("click", () => dialog.close());
    dialog.addEventListener("click", event => { if (event.target === dialog) dialog.close(); });
    file.addEventListener("click", () => dialog.close());
  });

  // The video loads from YouTube only after a click. Without JavaScript the link opens youtube.com.
  document.querySelectorAll("a[data-youtube]").forEach(link => {
    link.addEventListener("click", event => {
      const id = link.dataset.youtube;
      if (!/^[A-Za-z0-9_-]{11}$/.test(id)) return;
      event.preventDefault();
      const frame = document.createElement("iframe");
      frame.src = `https://www.youtube-nocookie.com/embed/${id}?autoplay=1`;
      frame.title = link.dataset.title || "Video";
      frame.allow = "autoplay; encrypted-media; picture-in-picture; fullscreen";
      frame.allowFullscreen = true;
      frame.referrerPolicy = "strict-origin-when-cross-origin";
      const box = document.createElement("div");
      box.className = "slide-pic";
      box.append(frame);
      link.replaceWith(box);
      frame.focus();
    });
  });

  // Gallery arrows.
  document.querySelectorAll("[data-gallery]").forEach(gallery => {
    const track = gallery.querySelector(".gallery-track");
    const nav = gallery.querySelector(".gallery-nav");
    if (!track || !nav || track.children.length < 2) return;
    const prev = nav.querySelector("[data-gallery-prev]");
    const next = nav.querySelector("[data-gallery-next]");
    nav.hidden = false;
    const step = () => track.children[0].getBoundingClientRect().width + (parseFloat(getComputedStyle(track).columnGap) || 0);
    const update = () => {
      prev.disabled = track.scrollLeft <= 4;
      next.disabled = track.scrollLeft >= track.scrollWidth - track.clientWidth - 4;
    };
    const go = dir => track.scrollBy({ left: dir * step(), behavior: reduceMotion ? "auto" : "smooth" });
    prev.addEventListener("click", () => go(-1));
    next.addEventListener("click", () => go(1));
    track.addEventListener("scroll", update, { passive: true });
    window.addEventListener("resize", update);
    update();
  });

  // Screenshot popup. Without JavaScript the link opens the picture itself.
  const dialog = document.querySelector("[data-lightbox-dialog]");
  const shots = [...document.querySelectorAll("a[data-lightbox]")];
  if (dialog && shots.length && typeof dialog.showModal === "function") {
    const img = dialog.querySelector("[data-lb-img]");
    const caption = dialog.querySelector("[data-lb-caption]");
    const prev = dialog.querySelector("[data-lb-prev]");
    const next = dialog.querySelector("[data-lb-next]");
    let index = 0;
    const show = i => {
      index = (i + shots.length) % shots.length;
      const link = shots[index];
      const pic = link.querySelector("img");
      img.src = link.getAttribute("href");
      img.alt = pic ? pic.alt : "";
      const credit = link.dataset.credit ? `Screenshot by ${link.dataset.credit}` : "";
      caption.textContent = [credit, `${index + 1} / ${shots.length}`].filter(Boolean).join("  ·  ");
    };
    prev.hidden = next.hidden = shots.length < 2;
    shots.forEach((link, i) => link.addEventListener("click", event => {
      if (event.button !== 0 || event.ctrlKey || event.metaKey || event.shiftKey) return;
      event.preventDefault();
      show(i);
      dialog.showModal();
    }));
    prev.addEventListener("click", () => show(index - 1));
    next.addEventListener("click", () => show(index + 1));
    dialog.querySelector("[data-lb-close]").addEventListener("click", () => dialog.close());
    // a click anywhere but the picture or a button closes it
    dialog.addEventListener("click", event => {
      if (!event.target.closest("img, button")) dialog.close();
    });
    dialog.addEventListener("keydown", event => {
      if (event.key === "ArrowLeft") show(index - 1);
      if (event.key === "ArrowRight") show(index + 1);
    });
    // swipe on a phone
    let startX = null;
    dialog.addEventListener("touchstart", event => { startX = event.touches[0].clientX; }, { passive: true });
    dialog.addEventListener("touchend", event => {
      if (startX === null) return;
      const dx = event.changedTouches[0].clientX - startX;
      startX = null;
      if (Math.abs(dx) > 48) show(index + (dx < 0 ? 1 : -1));
    });
    dialog.addEventListener("close", () => img.removeAttribute("src"));
  }

  // Search: only on the page when there are more than 12 mods.
  const search = document.querySelector("[data-mod-search]");
  if (search) {
    const row = document.querySelector("[data-mod-search-row]");
    const none = document.getElementById("mod-none");
    const cards = [...document.querySelectorAll(".mod-card[data-search]")];
    if (row) row.hidden = false;
    search.addEventListener("input", () => {
      const words = search.value.trim().toLowerCase().split(/\s+/).filter(Boolean);
      let shown = 0;
      cards.forEach(card => {
        const hit = words.every(word => card.dataset.search.includes(word));
        card.hidden = !hit;
        if (hit) shown++;
      });
      if (none) none.hidden = shown > 0;
    });
  }

  // Privacy-friendly mod view ping: tab-session only, no cookies or persistent storage, respects Do Not Track.
  const modHead = document.querySelector("[data-listing-id]");
  if (modHead) {
    const listingId = modHead.dataset.listingId || "";
    const dnt = navigator.doNotTrack === "1" || window.doNotTrack === "1";
    if (!dnt && /^[a-z0-9][a-z0-9._-]{0,63}$/.test(listingId)) {
      let alreadyPinged = false;
      const key = `redline:viewed:${listingId}`;
      try {
        alreadyPinged = sessionStorage.getItem(key) === "1";
        if (!alreadyPinged) sessionStorage.setItem(key, "1");
      } catch {
        // Ignore storage errors (private mode / disabled storage).
      }
      if (!alreadyPinged && typeof fetch === "function") {
        try {
          fetch("https://api.wotwmods.download/metrics/ping", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ event: "mod_view", source: "web", listingId }),
            keepalive: true,
            mode: "cors",
          }).catch(() => {});
        } catch {
          // Silently ignore network or browser errors.
        }
      }
    }
  }
})();
