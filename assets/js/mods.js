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
})();
