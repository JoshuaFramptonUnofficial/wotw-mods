"""Builds the website from src/ and data/ into the repo root, which is what GitHub Pages serves.

    python -I tools/build.py                   build the pages
    python -I tools/build.py --launch-preview  build with the launcher's release facts as marked placeholders
    python -I tools/build.py --check           build, then check the result (run before every publish)

Standard library only. Pages are src/pages/*.html with a small front matter, wrapped in src/layout.html.
In a page: {{site:key}} is a value from data/site.json, {{icon:name}} an inline icon, {{block:name}} a piece
built here. A value of null in site.json shows as "Coming soon"; {{PLAN13:NAME}} and {{LATER:NAME}} show as
amber placeholders, and --check fails while any remain.
"""
import html
import shutil
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
DATA = ROOT / "data"
sys.path.insert(0, str(ROOT / "tools"))

ICONS = {
    "download": '<path d="M12 15V3"/><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><path d="m7 10 5 5 5-5"/>',
    "arrow-right": '<path d="M5 12h14"/><path d="m12 5 7 7-7 7"/>',
    "chevron-down": '<path d="m6 9 6 6 6-6"/>',
    "refresh": '<path d="M3 12a9 9 0 0 1 9-9 9.75 9.75 0 0 1 6.74 2.74L21 8"/><path d="M21 3v5h-5"/><path d="M21 12a9 9 0 0 1-9 9 9.75 9.75 0 0 1-6.74-2.74L3 16"/><path d="M8 16H3v5"/>',
    "shield": '<path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/><path d="m9 12 2 2 4-4"/>',
    "bug": '<path d="m8 2 1.88 1.88"/><path d="M14.12 3.88 16 2"/><path d="M9 7.13v-1a3 3 0 1 1 6 0v1"/><path d="M12 20c-3.3 0-6-2.7-6-6v-3a4 4 0 0 1 4-4h4a4 4 0 0 1 4 4v3c0 3.3-2.7 6-6 6"/><path d="M12 20v-9"/><path d="M6.53 9C4.6 8.8 3 7.1 3 5"/><path d="M6 13H2"/><path d="M3 21c0-2.1 1.7-3.9 3.8-4"/><path d="M20.97 5c0 2.1-1.6 3.8-3.5 4"/><path d="M22 13h-4"/><path d="M17.2 17c2.1.1 3.8 1.9 3.8 4"/>',
    "layers": '<path d="M12.83 2.18a2 2 0 0 0-1.66 0L2.6 6.08a1 1 0 0 0 0 1.83l8.58 3.91a2 2 0 0 0 1.66 0l8.58-3.9a1 1 0 0 0 0-1.83Z"/><path d="m22 17.65-9.17 4.16a2 2 0 0 1-1.66 0L2 17.65"/><path d="m22 12.65-9.17 4.16a2 2 0 0 1-1.66 0L2 12.65"/>',
    "history": '<path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/><path d="M3 3v5h5"/><path d="M12 7v5l4 2"/>',
    "cloud-off": '<path d="m2 2 20 20"/><path d="M5.78 5.78A7 7 0 0 0 9 19h8.5a4.5 4.5 0 0 0 1.31-.19"/><path d="M21.53 16.5A4.5 4.5 0 0 0 17.5 10h-1.79A7 7 0 0 0 10 5.07"/>',
    "trash": '<path d="M3 6h18"/><path d="M19 6v14c0 1-1 2-2 2H7c-1 0-2-1-2-2V6"/><path d="M8 6V4c0-1 1-2 2-2h4c1 0 2 1 2 2v2"/>',
    "copy": '<rect width="14" height="14" x="8" y="8" rx="2" ry="2"/><path d="M4 16c-1.1 0-2-.9-2-2V4c0-1.1.9-2 2-2h10c1.1 0 2 .9 2 2"/>',
    "click": '<path d="M14 4.1 12 6"/><path d="m5.1 8-2.9-.8"/><path d="m6 12-1.9 2"/><path d="M7.2 2.2 8 5.1"/><path d="M9.04 9.69a.5.5 0 0 1 .65-.65l11 4.5a.5.5 0 0 1-.07.95l-4.35 1.04a1 1 0 0 0-.74.74l-1.04 4.35a.5.5 0 0 1-.95.07z"/>',
    "check-circle": '<circle cx="12" cy="12" r="10"/><path d="m9 12 2 2 4-4"/>',
    "check": '<path d="M20 6 9 17l-5-5"/>',
    "x": '<path d="M18 6 6 18"/><path d="m6 6 12 12"/>',
    "terminal": '<path d="m7 11 2-2-2-2"/><path d="M11 13h4"/><rect width="18" height="18" x="3" y="3" rx="2" ry="2"/>',
    "message": '<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>',
    "file-text": '<path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/><path d="M14 2v4a2 2 0 0 0 2 2h4"/><path d="M10 9H8"/><path d="M16 13H8"/><path d="M16 17H8"/>',
    "upload": '<path d="M12 3v12"/><path d="m17 8-5-5-5 5"/><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/>',
    "user-check": '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="m16 11 2 2 4-4"/>',
    "zap": '<path d="M4 14a1 1 0 0 1-.78-1.63l9.9-10.2a.5.5 0 0 1 .86.46l-1.92 6.02A1 1 0 0 0 13 10h7a1 1 0 0 1 .78 1.63l-9.9 10.2a.5.5 0 0 1-.86-.46l1.92-6.02A1 1 0 0 0 11 14z"/>',
    "bar-chart": '<path d="M3 3v16a2 2 0 0 0 2 2h16"/><path d="M18 17V9"/><path d="M13 17V5"/><path d="M8 17v-3"/>',
    "arrow-left": '<path d="m12 19-7-7 7-7"/><path d="M19 12H5"/>',
    "chevron-left": '<path d="m15 18-6-6 6-6"/>',
    "chevron-right": '<path d="m9 18 6-6-6-6"/>',
    "play": '<polygon points="6 3 20 12 6 21 6 3"/>',
    "external-link": '<path d="M15 3h6v6"/><path d="M10 14 21 3"/><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/>',
}
FILLED = {
    "windows": '<path d="M3 5.6 10.4 4.6v7H3zM11.4 4.4 21 3v8.6h-9.6zM3 12.5h7.4v7L3 18.5zM11.4 12.5H21V21l-9.6-1.4z"/>',
    "github": '<path d="M12 .3a12 12 0 0 0-3.8 23.38c.6.12.83-.26.83-.57L9 21.07c-3.34.72-4.04-1.61-4.04-1.61-.55-1.39-1.34-1.76-1.34-1.76-1.08-.74.09-.73.09-.73 1.2.09 1.84 1.24 1.84 1.24 1.07 1.83 2.8 1.3 3.49 1 .1-.78.42-1.31.76-1.61-2.67-.3-5.47-1.33-5.47-5.93 0-1.31.47-2.38 1.24-3.22-.14-.3-.54-1.52.1-3.18 0 0 1-.32 3.3 1.23a11.5 11.5 0 0 1 6 0c2.28-1.55 3.29-1.23 3.29-1.23.64 1.66.24 2.88.12 3.18a4.65 4.65 0 0 1 1.23 3.22c0 4.61-2.8 5.63-5.48 5.92.42.36.81 1.1.81 2.22l-.01 3.29c0 .32.21.7.82.57A12 12 0 0 0 12 .3"/>',
}

PLACEHOLDER = re.compile(r"\{\{(PLAN13|LATER):([A-Z0-9_]+)\}\}")


def esc(value):
    return html.escape(str(value), quote=True)


def icon(name, size=20):
    if name in FILLED:
        return f'<svg class="icon" width="{size}" height="{size}" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">{FILLED[name]}</svg>'
    return (f'<svg class="icon" width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
            f'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{ICONS[name]}</svg>')


def picture(base, alt, sizes="(max-width: 900px) 100vw, 50vw", cls="", lazy=True, dims=(1600, 900)):
    """base is a path without the -800.jpg / -1600.jpg ending."""
    loading = ' loading="lazy"' if lazy else ''
    c = f' class="{cls}"' if cls else ""
    return (f'<img{c} src="{base}-800.jpg" srcset="{base}-800.jpg 800w, {base}-1600.jpg 1600w" sizes="{sizes}" '
            f'alt="{esc(alt)}" width="{dims[0]}" height="{dims[1]}" decoding="async"{loading}>')


def jpeg_size(path):
    """(width, height) of a JPEG, read from its header."""
    data = path.read_bytes()
    i = 2
    while i + 9 < len(data):
        if data[i] != 0xFF:
            i += 1
            continue
        marker = data[i + 1]
        if marker in (0xC0, 0xC1, 0xC2):
            return int.from_bytes(data[i + 7:i + 9], "big"), int.from_bytes(data[i + 5:i + 7], "big")
        i += 2 + int.from_bytes(data[i + 2:i + 4], "big")
    raise ValueError(f"{path}: not a readable JPEG")


def launcher_picture(name, label, placeholder, lazy=True):
    """A picture of the real launcher window, assets/img/shots/<name>-800.jpg and -1600.jpg; the marked placeholder until it exists."""
    big = ROOT / "assets" / "img" / "shots" / f"{name}-1600.jpg"
    if not big.exists():
        return placeholder_frame(placeholder, label)
    return picture(f"/assets/img/shots/{name}", label, sizes="(max-width: 900px) 100vw, 60vw", dims=jpeg_size(big), lazy=lazy)


def placeholder_frame(name, label):
    return f'<div class="ph-frame" role="img" aria-label="{esc(label)}"><span>{{{{LATER:{name}}}}}</span><small>{esc(label)}</small></div>'


class Site:
    def __init__(self, launch_preview=False):
        self.data = json.loads((DATA / "site.json").read_text(encoding="utf-8"))
        if launch_preview:
            self.data["repoUrl"] = self.data["repoUrl"] or "{{PLAN13:REPO_URL}}"
            self.data["portalUrl"] = self.data["portalUrl"] or "{{PLAN13:PORTAL_URL}}"
            self.data["release"] = self.data["release"] or {
                "url": "{{PLAN13:INSTALLER_URL}}", "version": "{{PLAN13:VERSION}}", "size": "{{PLAN13:SIZE}}",
                "date": "{{PLAN13:DATE}}", "sha256": "{{PLAN13:SHA256}}"}
        self.mods = [json.loads(p.read_text(encoding="utf-8")) for p in sorted((DATA / "mods").glob("*.json"))]
        self.mods.sort(key=lambda m: (m.get("order", 99), m["name"]))
        # `"hidden": true` in a mod's data file keeps it off the site: no page, no list entry, no strip tile.
        self.hidden_ids = {m["id"] for m in self.mods if m.get("hidden")}
        self.mods = [m for m in self.mods if not m.get("hidden")]

    # ---- the pieces pages ask for with {{block:name}} ----

    def block_download_button(self, large=True):
        size = " btn-lg" if large else ""
        rel = self.data["release"]
        if not rel:
            return f'<span class="btn btn-soon{size}" aria-disabled="true">{icon("windows")}Download <span class="soon">Soon</span></span>'
        return (f'<a class="btn btn-red{size}" href="{esc(rel["url"])}" data-download>{icon("windows")}'
                f'Download for Windows</a>')

    def block_github_button(self, large=True):
        size = " btn-lg" if large else ""
        url = self.data["repoUrl"]
        if not url:
            return f'<span class="btn btn-plain btn-soon{size}" aria-disabled="true">{icon("github")}GitHub <span class="soon">Soon</span></span>'
        return f'<a class="btn btn-plain{size}" href="{esc(url)}" rel="noopener">{icon("github")}View on GitHub</a>'

    def block_portal_button(self):
        url = self.data["portalUrl"]
        if not url:
            return f'<span class="btn btn-soon btn-lg" aria-disabled="true">{icon("upload")}Creator portal <span class="soon">Soon</span></span>'
        return f'<a class="btn btn-red btn-lg" href="{esc(url)}" rel="noopener">{icon("upload")}Open the creator portal</a>'

    def block_hero_facts(self):
        rel = self.data["release"]
        parts = ["Free", "Windows 10 &amp; 11"]
        if rel:
            parts += [f'Beta {esc(rel["version"])}', esc(rel["size"])]
            parts.append(f'<button class="sha" type="button" data-copy="{esc(rel["sha256"])}" title="Copy the SHA-256">'
                         f'SHA-256 {icon("copy", 14)}</button>')
        else:
            parts.append("Beta coming soon")
        return '<p class="facts">' + '<span aria-hidden="true">·</span>'.join(f"<span>{p}</span>" for p in parts) + "</p>"

    def block_release_facts(self):
        rel = self.data["release"]
        if not rel:
            return '<p class="facts"><span>The first beta is coming soon.</span></p>'
        return (f'<dl class="release-facts"><div><dt>Version</dt><dd>Beta {esc(rel["version"])}</dd></div>'
                f'<div><dt>Size</dt><dd>{esc(rel["size"])}</dd></div><div><dt>Released</dt><dd>{esc(rel["date"])}</dd></div>'
                f'<div class="wide"><dt>SHA-256</dt><dd><code>{esc(rel["sha256"])}</code> '
                f'<button class="sha" type="button" data-copy="{esc(rel["sha256"])}">{icon("copy", 14)} Copy</button></dd></div></dl>')

    def block_film_strip(self):
        by_id = {m["id"]: m for m in self.mods}
        tiles = []
        for entry in self.data.get("strip", []):
            if entry["mod"] not in by_id:
                continue
            mod = by_id[entry["mod"]]
            shot = mod["screenshots"][entry.get("shot", 0)]
            tiles.append(
                f'<a class="tile" href="/mods/{esc(mod["id"])}/" tabindex="-1">'
                f'{picture(shot["src"], shot["alt"], sizes="360px", lazy=False)}'
                f'<span class="tile-top"><span class="tile-name">{esc(mod["name"])}</span>'
                f'<span class="tile-creator">{esc(mod["creator"])}</span></span></a>')
        if not tiles:
            return ""
        while len(tiles) < 8:
            tiles = tiles + tiles
        # the second row runs the other way round in a different order, so the same mod never sits right under itself for long
        backwards = tiles[::-1]
        rows = [tiles, backwards[3:] + backwards[:3]]
        out = ['<div class="strip" aria-hidden="true">']
        for i, row in enumerate(rows):
            out.append(f'<div class="strip-row" data-dir="{1 if i == 0 else -1}">{"".join(row + row)}</div>')
        out.append("</div>")
        return "".join(out)

    def block_featured_mod(self):
        mod = next((m for m in self.mods if m.get("featured")), None)
        if not mod:
            return ""
        rel = mod["releases"][0]
        cover = mod["screenshots"][0]
        return (
            f'<article class="featured">'
            f'<a class="featured-pic" href="/mods/{esc(mod["id"])}/">{picture(cover["src"], cover["alt"], sizes="(max-width: 1240px) 100vw, 1200px")}</a>'
            f'<div class="featured-body"><div>'
            f'<h3 class="mod-name">{esc(mod["name"])}</h3>'
            f'<p class="mod-meta">{esc(mod["creator"])}<span aria-hidden="true">·</span>{esc(rel["version"])}'
            f'<span aria-hidden="true">·</span>{esc(mod["tagline"])}</p></div>'
            f'<div class="featured-actions"><a class="btn btn-plain" href="/mods/{esc(mod["id"])}/">See the mod {icon("arrow-right", 18)}</a></div></div>'
            f'</article>')

    def block_launcher_picture_home(self):
        return launcher_picture("home", "Redline's Home screen with Project 05 Revive", "LAUNCHER_PICTURE_HOME", lazy=False)

    def block_launcher_picture_install(self):
        return launcher_picture("install", "A mod's page in Redline with the Install button", "LAUNCHER_PICTURE_INSTALL")

    def block_launcher_picture_updates(self):
        return launcher_picture("updates", "Redline downloading a mod", "LAUNCHER_PICTURE_UPDATES")

    def hero_backdrop(self, picture_path):
        """The blurred glow behind a hero, made from a picture (nothing when the picture does not exist yet)."""
        if not (ROOT / picture_path.lstrip("/")).exists():
            return ""
        return f'<div class="hero-backdrop" aria-hidden="true" style="background-image: url({picture_path})"></div>'

    def block_hero_backdrop_home(self):
        """The launcher picture itself, so the glow takes its colours from the mods on show."""
        return self.hero_backdrop("/assets/img/shots/home-800.jpg")

    def block_hero_backdrop_portal(self):
        """The portal picture is grey, so its glow would be dull: a Project 05 Revive picture is used instead."""
        return self.hero_backdrop("/assets/img/revive/shot-11-800.jpg")

    def block_source_line(self):
        url = self.data["repoUrl"]
        if not url:
            return "Redline is open source (GPL-3.0). The code goes public on GitHub with the first beta."
        return f'Redline is open source (GPL-3.0). <a href="{esc(url)}" rel="noopener">Read the code on GitHub</a>.'

    def block_launcher_picture_reports(self):
        return launcher_picture("reports", "Redline's bug report form", "LAUNCHER_PICTURE_REPORTS")

    def block_launcher_picture_versions(self):
        return launcher_picture("versions", "A mod's version history in Redline, with the game build each one was made for", "LAUNCHER_PICTURE_VERSIONS")

    def block_feature_game_versions(self):
        """Keeping a game version is the first update after launch and is not built yet: the block says "Soon"
        and has no picture until assets/img/shots/game-versions-1600.jpg exists (then take the label off)."""
        has_picture = (ROOT / "assets" / "img" / "shots" / "game-versions-1600.jpg").exists()
        text = ('<div><span class="feature-icon">' + icon("play") + '</span>'
                '<h3>Game update? Keep playing. <span class="soon">Soon</span></h3>'
                "<p>A Red Horizon update can break your mods overnight. Redline keeps a copy of the game version that works, so you pick it from the menu next to Play and carry on.</p>"
                "<p>You choose which versions to keep, and when your mods catch up, switch back.</p></div>")
        if not has_picture:
            return '<div class="feature flip no-pic">' + text + '</div>'
        pic = launcher_picture("game-versions", "Redline's game version menu next to Play", "LAUNCHER_PICTURE_GAME_VERSIONS")
        return '<div class="feature flip"><div class="feature-pic">' + pic + '</div>' + text + '</div>'

    def block_portal_picture(self):
        return launcher_picture("portal", "The creator portal's submit form", "PORTAL_PICTURE", lazy=False)

    def block_header_github(self):
        url = self.data["repoUrl"]
        if not url:
            return ""
        return f'<a class="icon-btn" href="{esc(url)}" rel="noopener" aria-label="Redline on GitHub" title="Redline on GitHub">{icon("github")}</a>'

    def block_header_download(self):
        return f'<a class="btn btn-plain btn-sm" href="/download/">{icon("download", 16)}Download</a>'

    def block_footer_github(self):
        url = self.data["repoUrl"]
        return f'<a href="{esc(url)}" rel="noopener">GitHub</a>' if url else ""

    # ---- assembling ----

    def render(self, text, context=None):
        def sub(match):
            kind, name = match.group(1), match.group(2)
            if kind == "site":
                value = self.data.get(name)
                if value is None:
                    raise KeyError(f"site.json has no value for {name}")
                return esc(value)
            if kind == "icon":
                return icon(name)
            if kind == "block":
                return getattr(self, "block_" + name.replace("-", "_"))()
            if kind == "page":
                return esc(context[name])
            raise KeyError(kind)
        return re.sub(r"\{\{(site|icon|block|page):([a-zA-Z0-9_-]+)\}\}", sub, text)

    def wrap(self, meta, body):
        layout = (SRC / "layout.html").read_text(encoding="utf-8")
        path = meta["path"]
        context = {
            "title": meta["title"], "description": meta["description"],
            "canonical": self.data["domain"] + path, "robots": "noindex, nofollow" if self.data["noindex"] else "index, follow",
            "body_class": meta.get("class", ""),
        }
        # The picture a link preview shows (Discord, social): the page's own, else the site's.
        og = meta.get("og_image") or "/assets/img/og.jpg"
        og_width, og_height = jpeg_size(ROOT / og.lstrip("/"))
        context.update({
            "og_image": self.data["domain"] + og, "og_width": og_width, "og_height": og_height,
            "og_alt": meta.get("og_alt") or "Redline, the mod launcher for Red Horizon",
        })
        nav = []
        for href, label in (("/mods/", "Mods"), ("/creators/", "Creators"), ("/#faq", "FAQ")):
            current = ' aria-current="page"' if path.startswith(href) and href != "/#faq" else ""
            nav.append(f'<a href="{href}"{current}>{label}</a>')
        context["nav"] = "".join(nav)
        page = layout.replace("{{content}}", body)
        page = page.replace("{{nav}}", context["nav"])
        return self.render(page, context)


def parse_page(path):
    text = path.read_text(encoding="utf-8")
    m = re.match(r"<!--\n(.*?)\n-->\n", text, re.S)
    if not m:
        raise ValueError(f"{path.name} has no front matter")
    meta = dict(line.split(":", 1) for line in m.group(1).splitlines())
    return {k.strip(): v.strip() for k, v in meta.items()}, text[m.end():]


def out_file(path):
    if path.endswith(".html"):
        return ROOT / path.lstrip("/")
    return ROOT / path.strip("/") / "index.html" if path != "/" else ROOT / "index.html"


def show_placeholders(text):
    return PLACEHOLDER.sub(lambda m: f'<span class="ph">{m.group(2).replace("_", " ").lower()}</span>', text)


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.encode("utf-8"))


def build(launch_preview=False):
    site = Site(launch_preview)
    written = []
    for page in sorted((SRC / "pages").glob("*.html")):
        meta, body = parse_page(page)
        html_text = site.wrap(meta, site.render(body))
        target = out_file(meta["path"])
        write(target, show_placeholders(html_text))
        written.append((target, html_text))
    try:
        import mods_pages
    except ImportError:
        mods_pages = None
    if mods_pages:
        for meta, body in mods_pages.render(site):
            html_text = site.wrap(meta, body)
            target = out_file(meta["path"])
            write(target, show_placeholders(html_text))
            written.append((target, html_text))
    for hidden_id in site.hidden_ids:
        stale = ROOT / "mods" / hidden_id
        if stale.is_dir():
            shutil.rmtree(stale)
    # While the site is not indexed, link-preview fetchers (a pasted link shows a card) are still allowed.
    previews = "".join(f"User-agent: {bot}\nAllow: /\n\n" for bot in ("Discordbot", "Twitterbot", "Slackbot-LinkExpanding"))
    robots = previews + "User-agent: *\nDisallow: /\n" if site.data["noindex"] else f"User-agent: *\nAllow: /\nSitemap: {site.data['domain']}/sitemap.xml\n"
    write(ROOT / "robots.txt", robots)
    if not site.data["noindex"]:
        urls = "".join(f"<url><loc>{site.data['domain']}/{t.relative_to(ROOT).parent.as_posix().strip('.')}{'/' if t.parent != ROOT else ''}</loc></url>"
                       for t, _ in written if t.name == "index.html")
        write(ROOT / "sitemap.xml", f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>\n')
    return site, written


def check(site, written):
    import check_site
    return check_site.run(ROOT, site, written, PLACEHOLDER)


if __name__ == "__main__":
    args = set(sys.argv[1:])
    site, written = build(launch_preview="--launch-preview" in args)
    print(f"built {len(written)} page(s)")
    if "--check" in args:
        sys.exit(0 if check(site, written) else 1)
