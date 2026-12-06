"use strict";
(() => {
  const data = window.WOTW_MODS;
  const catalog = window.WOTW_CATALOG;
  if (!data || !catalog || !Array.isArray(data.mods) || !data.mods.length) return;
  const grid = document.getElementById("mod-grid");
  const search = document.getElementById("mod-search");
  const category = document.getElementById("category");
  const clear = document.getElementById("clear-filters");
  const panel = document.getElementById("selected-mod");
  const viewer = document.getElementById("screenshot-viewer");
  const fullImage = viewer.querySelector("img");
  const viewerCredit = viewer.querySelector(".credit");
  viewer.addEventListener("click", event => {
    if (event.target === viewer) viewer.close();
  });
  let selected = data.mods[0].id;
  function element(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text) node.textContent = text;
    return node;
  }
  function paragraphs(container, values) {
    container.replaceChildren();
    (values || []).forEach(text => container.append(element("p", "", text)));
  }
  function editionPicker(mod, release) {
    const wrap = element("div", "edition-picker");
    const label = element("label", "", "Edition");label.htmlFor = "edition-select";
    const select = element("select");select.id = "edition-select";
    release.downloads.forEach((item, index) => {
      const option = element("option", "", item.label);option.value = String(index);select.append(option);
    });
    const link = element("a", "button", `Download ${release.version}`);
    function update() {
      const item = release.downloads[Number(select.value)];
      link.href = catalog.https(item.url);
      link.setAttribute("aria-label", `Download ${item.label} version ${release.version}`);
    }
    select.addEventListener("change", update);update();
    wrap.append(label, select, link);
    return wrap;
  }
  function download(mod, release, label) {
    const link = element("a", "button", label || "Download");
    if (catalog.available(release)) {
      link.href = catalog.https(release.downloadUrl);
      link.setAttribute("aria-label", `Download ${mod.name} version ${release.version}`);
    } else { link.textContent = "Download coming soon"; link.setAttribute("aria-disabled", "true"); }
    return link;
  }
  [...new Set(data.mods.flatMap(mod => mod.categories || []))].sort().forEach(name => {
    const option = element("option", "", name);option.value = name;category.append(option);
  });
  const carousel = document.getElementById("carousel");
  const track = document.getElementById("gallery");
  const galleryCount = document.getElementById("gallery-count");
  const prevButton = document.getElementById("gallery-prev");
  const nextButton = document.getElementById("gallery-next");
  function slideIndex() { return track.clientWidth ? Math.round(track.scrollLeft / track.clientWidth) : 0; }
  function updateCarousel() {
    const total = track.children.length, index = slideIndex();
    galleryCount.textContent = total > 1 ? `${index + 1} / ${total}` : "";
    prevButton.hidden = nextButton.hidden = total < 2;
    prevButton.disabled = index <= 0;nextButton.disabled = index >= total - 1;
    const frame = track.querySelector("iframe");
    if (frame && index !== 0 && frame.contentWindow) frame.contentWindow.postMessage('{"event":"command","func":"pauseVideo","args":""}', "*");
  }
  function goTo(index) {
    const total = track.children.length;
    track.scrollTo({ left: Math.max(0, Math.min(total - 1, index)) * track.clientWidth, behavior: "smooth" });
  }
  prevButton.addEventListener("click", () => goTo(slideIndex() - 1));
  nextButton.addEventListener("click", () => goTo(slideIndex() + 1));
  track.addEventListener("scroll", updateCarousel, { passive: true });
  window.addEventListener("resize", updateCarousel);
  document.addEventListener("keydown", event => {
    if (event.key !== "ArrowLeft" && event.key !== "ArrowRight") return;
    if (event.altKey || event.ctrlKey || event.metaKey || event.shiftKey || viewer.open) return;
    const target = event.target;
    if (target && target.closest && target.closest("input, select, textarea")) return;
    const box = carousel.getBoundingClientRect();
    if (box.bottom < 0 || box.top > window.innerHeight) return;
    event.preventDefault();
    goTo(slideIndex() + (event.key === "ArrowRight" ? 1 : -1));
  });
  function renderMod(mod) {
    const latest = catalog.latest(mod);
    panel.hidden = false;
    document.getElementById("mod-title").textContent = mod.name;
    document.getElementById("mod-category").textContent = (mod.categories || []).join(" / ");
    document.getElementById("mod-summary").textContent = mod.summary;
    document.getElementById("mod-author").textContent = mod.author || data.creator;
    document.getElementById("mod-version").textContent = latest ? latest.version : "Not released";
    document.getElementById("mod-requirements").textContent = latest ? `${latest.platform} · Game build ${latest.gameBuild}` : "Compatibility to be announced";
    const hero = download(mod, latest, latest ? `Download ${latest.version}` : "Download coming soon");
    if (latest && latest.downloads && catalog.available(latest)) { hero.href = "#download";hero.removeAttribute("aria-label");hero.textContent = `Download ${latest.version}`; }
    hero.id = "hero-download";document.getElementById("hero-download").replaceWith(hero);
    const list = document.getElementById("release-list");
    const previous = document.getElementById("previous-release-list");
    const changes = document.getElementById("changelog");
    list.replaceChildren();previous.replaceChildren();changes.replaceChildren();
    (mod.releases || []).forEach(release => {
      const row = element("article", "release");const copy = element("div");
      copy.append(element("h3", "", `Version ${release.version}`), element("p", "", `Game build ${release.gameBuild} · ${release.platform}`));
      row.append(copy);
      if (catalog.available(release) && release.downloads && release.downloads.length > 1) row.append(editionPicker(mod, release));
      else if (catalog.available(release)) row.append(download(mod, release));
      else row.append(element("span", "status", "Not yet published"));
      (release === latest ? list : previous).append(row);
      if (release === latest && release.editions) {
        const box = element("div", "editions");box.append(element("h3", "", release.editionsTitle || "Editions"));
        release.editions.forEach(text => box.append(element("p", "", text)));list.append(box);
      }
      const entry = element("div");entry.append(element("h3", "", `Version ${release.version}`));
      (release.changes || []).forEach(text => entry.append(text.startsWith("# ") ? element("h4", "", text.slice(2)) : element("p", "", text)));changes.append(entry);
    });
    document.getElementById("previous-releases").hidden = !previous.children.length;
    if (!list.children.length) list.append(element("p", "small", "Downloads will appear here when published."));
    const patches = (mod.patches || []).filter(patch => catalog.available(patch));
    patches.forEach(patch => {
      const row = element("article", "release");const copy = element("div");
      copy.append(element("h3", "", `Patch ${patch.version}`), element("p", "", `Requires version ${patch.requiresVersion}`));
      row.append(copy, download(mod, patch, "Download patch"));list.append(row);
    });
    const track = document.getElementById("gallery");track.replaceChildren();
    if (typeof mod.youtubeVideoId === "string" && /^[a-zA-Z0-9_-]{11}$/.test(mod.youtubeVideoId)) {
      const slide = element("div", "slide slide-video");
      const frame = element("iframe");frame.src = `https://www.youtube-nocookie.com/embed/${mod.youtubeVideoId}?enablejsapi=1`;
      frame.title = `${mod.name} gameplay and installation`;frame.loading = "lazy";frame.allowFullscreen = true;
      frame.referrerPolicy = "strict-origin-when-cross-origin";frame.allow = "encrypted-media; picture-in-picture; fullscreen";
      slide.append(frame);track.append(slide);
    }
    (mod.screenshots || []).forEach(item => {
      if (!item.src || !item.alt || !/^\.\/assets\/(?:(?:images|revive)\/)?[a-z0-9._-]+$/i.test(item.src)) return;
      const figure = element("figure", "slide");const img = element("img");img.src = item.src;img.alt = item.alt;img.loading = "lazy";
      const expand = element("button", "screenshot-expand");
      expand.type = "button";
      expand.setAttribute("aria-label", "Expand screenshot: " + item.alt);
      expand.append(img);
      expand.addEventListener("click", () => {
        fullImage.src = item.src;
        fullImage.alt = item.alt;
        viewerCredit.textContent = item.credit ? `Screenshot by ${item.credit}` : "";
        viewer.showModal();
      });
      figure.append(expand);
      if (item.credit) figure.append(element("span", "credit", `Screenshot by ${item.credit}`));
      if (item.caption) figure.append(element("figcaption", "", item.caption));track.append(figure);
    });
    if (!track.children.length) for (let i = 0; i < 3; i++) {
      const space = element("div", "slide image-placeholder", "Screenshot");space.setAttribute("aria-label", "Space reserved for a gameplay screenshot");track.append(space);
    }
    track.scrollLeft = 0;updateCarousel();
    const steps = document.getElementById("install-steps");steps.replaceChildren();
    (mod.installation || []).forEach(text => steps.append(element("li", "", text.replaceAll("{name}", mod.name))));
    paragraphs(document.getElementById("compatibility"), [...(mod.compatibility || []), ...(mod.knownIssues || [])]);
    paragraphs(document.getElementById("save-notes"), mod.saveNotes);
  }
  function select(id, navigate) {
    const mod = data.mods.find(item => item.id === id);
    if (!mod) return;
    selected = id;renderMod(mod);
    grid.querySelectorAll("[data-mod]").forEach(link => {
      if (link.dataset.mod === id) link.setAttribute("aria-current", "true");else link.removeAttribute("aria-current");
    });
    if (navigate) {
      history.replaceState(null, "", `#mod=${encodeURIComponent(id)}`);
      panel.scrollIntoView({block:"start",behavior:"auto"});
      document.getElementById("mod-title").focus({preventScroll:true});
    }
  }
  function renderCatalog() {
    const matches = catalog.filter(data.mods, search.value, category.value);
    grid.replaceChildren();
    document.getElementById("result-count").textContent = `${matches.length} ${matches.length === 1 ? "mod" : "mods"}`;
    document.getElementById("no-results").hidden = matches.length > 0;
    clear.hidden = !search.value && !category.value;
    matches.forEach(mod => {
      const release = catalog.latest(mod);const card = element("a", "mod-card");card.href = `#mod=${encodeURIComponent(mod.id)}`;card.dataset.mod = mod.id;
      card.append(element("h3", "", mod.name), element("p", "card-summary", mod.summary));
      const meta = element("div", "card-meta");meta.append(element("span", "", release ? `Version ${release.version}` : "Coming soon"), element("span", "card-view", "View mod →"));card.append(meta);
      card.addEventListener("click", event => { event.preventDefault();select(mod.id, true); });grid.append(card);
    });
    if (!matches.length) { panel.hidden = true; return; }
    if (!matches.some(mod => mod.id === selected)) selected = matches[0].id;
    select(selected, false);
  }
  search.addEventListener("input", renderCatalog);category.addEventListener("change", renderCatalog);
  clear.addEventListener("click", () => { search.value = "";category.value = "";renderCatalog();search.focus(); });
  document.querySelectorAll('nav a[href="#download"], nav a[href="#install"]').forEach(link => link.addEventListener("click", () => {
    if (panel.hidden) { search.value = "";category.value = "";renderCatalog(); }
  }));
  const route = /^#mod=([a-z0-9-]+)$/.exec(location.hash);
  if (route && data.mods.some(mod => mod.id === route[1])) selected = route[1];
  renderCatalog();
  window.addEventListener("hashchange", () => {
    const match = /^#mod=([a-z0-9-]+)$/.exec(location.hash);
    if (match && data.mods.some(mod => mod.id === match[1])) { search.value = "";category.value = "";renderCatalog();select(match[1], false); }
  });
})();

(() => {
  const btn = document.getElementById("teaser-btn");
  const modal = document.getElementById("teaser-modal");
  if (!btn || !modal) return;
  btn.addEventListener("click", () => modal.showModal());
  modal.addEventListener("click", (e) => {
    if (e.target === modal) modal.close();
  });
})();
