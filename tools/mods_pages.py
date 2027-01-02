"""Builds the Mods list (/mods/) and one page per mod (/mods/<id>/). build.py calls render(site).

The build stops (ValueError) when a mod id, a download address, a video id or a picture path is unsafe:
download addresses must be https: on a host listed in site.json "downloadHosts" (exact match).
Every text from the data is escaped; the mod's own words are shown as they are.
"""
import datetime
import pathlib
import re
import urllib.parse

import build as b

ID_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{0,63}$")
YOUTUBE_RE = re.compile(r"^[A-Za-z0-9_-]{11}$")
PICTURE_RE = re.compile(r"^/assets/img/[a-z0-9][a-z0-9/._-]*$")
# The only off-site pictures a page may load: the catalogue's own WebP screenshots (a generated mod's).
REMOTE_PICTURE_RE = re.compile(r"^https://files\.wotwmods\.download/pics/\S+\.webp$")
SOURCE_HOSTS = {"github.com", "www.github.com", "gitlab.com", "www.gitlab.com", "codeberg.org"}
KINDS = {"mod": "Mod", "pack": "Pack", "overlay": "Overlay", "tool": "Tool"}
LABELS = {
    "featured": ("Featured", "Featured by the Redline team"),
    "testing": ("Testing", "The creator marked this mod as in testing"),
    "updated": ("Updated", "Recently updated"),
}
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
SEARCH_FROM = 13  # the search box shows only when there are more than 12 mods
SCRIPT = '<script src="/assets/js/mods.js" defer></script>'
DOT = '<span aria-hidden="true">·</span>'


def t(value):
    """Escaped text that the page templating in build.py can never read as a {{...}} tag."""
    return b.esc(value).replace("{", "&#123;").replace("}", "&#125;")


# ---- checks: any failure stops the build ----

def check_url(url, hosts, where):
    if not isinstance(url, str) or any(c in url for c in ' \t\r\n"\'<>\\`'):
        raise ValueError(f"{where}: bad download address {url!r}")
    parts = urllib.parse.urlsplit(url)
    if parts.scheme != "https" or parts.netloc not in hosts:
        raise ValueError(f"{where}: download address must be https: on one of {sorted(hosts)}, got {url!r}")


def check_source_url(url, where):
    if not isinstance(url, str) or not url or len(url) > 500 or ".." in url or any(c.isspace() or ord(c) < 32 or ord(c) == 127 or c in '\\"\'<>`' for c in url):
        raise ValueError(f"{where}: bad source code address {url!r}")
    parts = urllib.parse.urlsplit(url)
    if (parts.scheme != "https" or parts.username is not None or parts.password is not None
            or parts.port is not None or (parts.hostname or "").lower() not in SOURCE_HOSTS
            or len(parts.path) <= 1 or ".." in parts.path):
        raise ValueError(f"{where}: source code address must be https: on one of {sorted(SOURCE_HOSTS)}, got {url!r}")


def check_mod(mod, hosts):
    if mod.get("generated"):
        return check_generated(mod)
    mod_id = mod.get("id")
    if not isinstance(mod_id, str) or not ID_RE.match(mod_id):
        raise ValueError(f"bad mod id {mod_id!r}")
    redline_id = mod.get("redlineId")
    if redline_id is not None and (not isinstance(redline_id, str) or not ID_RE.match(redline_id)):
        raise ValueError(f"mod {mod_id}: bad redlineId {redline_id!r}")
    where = f"mod {mod_id}"
    if mod.get("kind") not in KINDS:
        raise ValueError(f"{where}: kind must be one of {sorted(KINDS)}, got {mod.get('kind')!r}")
    if not mod.get("releases"):
        raise ValueError(f"{where}: no releases")
    for rel in mod["releases"]:
        rwhere = f"{where} {rel.get('version')}"
        date(rel.get("publishedAt"), rwhere)
        if rel.get("downloadUrl"):
            check_url(rel["downloadUrl"], hosts, rwhere)
        for item in rel.get("downloads") or []:
            check_url(item.get("url"), hosts, rwhere)
    video = mod.get("youtubeVideoId")
    if video is not None and (not isinstance(video, str) or not YOUTUBE_RE.match(video)):
        raise ValueError(f"{where}: bad youtubeVideoId {video!r}")
    if mod.get("sourceUrl"):
        check_source_url(mod["sourceUrl"], where)
    if not mod.get("screenshots"):
        raise ValueError(f"{where}: needs at least one screenshot")
    for shot in mod["screenshots"]:
        src = shot.get("src")
        if not isinstance(src, str) or not PICTURE_RE.match(src) or ".." in src:
            raise ValueError(f"{where}: bad screenshot path {src!r}")


def check_generated(mod):
    """A generated mod's facts come from the verified catalogue; the shapes the pages rely on get checked anyway."""
    where = f"mod {mod.get('id', '?')} (generated from the catalogue)"
    if not mod.get("releases"):
        raise ValueError(f"{where}: no releases")
    for rel in mod["releases"]:
        date(rel.get("publishedAt"), f"{where} {rel.get('version')}")
    for shot in mod.get("screenshots") or []:
        src = shot.get("src")
        if not isinstance(src, str) or not REMOTE_PICTURE_RE.match(src) or ".." in src:
            raise ValueError(f"{where}: bad catalogue picture {src!r}")
    if mod.get("sourceUrl"):
        check_source_url(mod["sourceUrl"], where)


def date(value, where):
    try:
        d = datetime.date.fromisoformat(value)
    except (TypeError, ValueError):
        raise ValueError(f"{where}: publishedAt must be YYYY-MM-DD, got {value!r}") from None
    return f"{d.day} {MONTHS[d.month - 1]} {d.year}"


def shot_img(shot, sizes, lazy=True):
    """An <img> for a screenshot: a local picture gets the 800/1600 srcset, a catalogue picture its one WebP address."""
    if shot.get("remote"):
        return b.webp_picture(shot["src"], shot["alt"], lazy=lazy)
    return b.picture(shot["src"], shot["alt"], sizes=sizes, lazy=lazy)


def shot_href(shot):
    """Where opening a screenshot goes: the 1600 JPEG for a local picture, the WebP itself for a catalogue one."""
    return shot["src"] if shot.get("remote") else shot["src"] + "-1600.jpg"


def blurb(text, limit=160):
    """A short meta description from a mod's own words: the first paragraph, cut on a word boundary."""
    first = text.strip().split("\n\n")[0].strip()
    if len(first) <= limit:
        return first
    cut = first[:limit + 1]
    space = cut.rfind(" ")
    return (cut[:space] if space > 40 else first[:limit]).rstrip(" ,.;:-") + "..."


def summary_html(mod):
    """The mod's own words under the title. A generated mod's summary is the catalogue description's
    first paragraph; the rest folds away below, so a long catalogue text cannot flood the page."""
    text = mod.get("summary") or ""
    if not text:
        return ""
    if mod.get("generated"):
        return f'<p class="mod-summary">{t(text.split("\n\n")[0].strip())}</p>'
    return f'<p class="mod-summary">{t(text)}</p>'


def description_fold(mod):
    """A generated mod's remaining catalogue paragraphs, folded so the page stays quiet."""
    if not mod.get("generated"):
        return ""
    paragraphs = [part.strip() for part in (mod.get("summary") or "").split("\n\n") if part.strip()][1:]
    if not paragraphs:
        return ""
    return fold("More about this mod", "".join(f"<p>{t(part)}</p>" for part in paragraphs))


# ---- pieces ----

def files_of(rel):
    """[(label or None, url)] for a release."""
    items = rel.get("downloads") or []
    if len(items) > 1:
        return [(i["label"], i["url"]) for i in items]
    if rel.get("downloadUrl"):
        return [(None, rel["downloadUrl"])]
    return [(i.get("label"), i["url"]) for i in items]


def chips(mod):
    out = []
    for lbl in mod.get("labels") or []:
        info = LABELS.get(lbl)
        if info:
            name, tip = info
            out.append(f'<li class="chip chip-label chip-label-{lbl}" title="{t(tip)}">{t(name)}</li>')
    out.append(f'<li class="chip chip-kind">{KINDS[mod["kind"]]}</li>')
    out += [f'<li class="chip">{t(c)}</li>' for c in mod.get("categories", [])]
    return f'<ul class="chips" aria-label="Labels, kind and categories">{"".join(out)}</ul>'


def open_button(site, mod, cls):
    return (f'<a class="btn {cls}" href="{t(site.data["deepLink"] + mod.get("redlineId", mod["id"]))}" data-open-in-redline="offer-{mod["id"]}">'
            f'{b.icon("external-link", 18)}Open in Redline</a>')


def offer(mod):
    return (f'<p class="offer" id="offer-{mod["id"]}" role="status" hidden>Nothing opened? You need Redline first. '
            f'<a href="/download/">Get Redline</a></p>')


def download_control(mod, rel, size=""):
    """The plain Download button: a link, or a menu when the release has several editions. Only kind "mod"."""
    if mod["kind"] != "mod" or mod.get("openOnly"):
        return ""
    sz = f" {size}" if size else ""
    files = files_of(rel)
    name, version = t(mod["name"]), t(rel["version"])
    if not files:
        return f'<span class="btn btn-plain btn-soon{sz}" aria-disabled="true">{b.icon("download", 18)}Download <span class="soon">Soon</span></span>'
    if len(files) == 1:
        return (f'<a class="btn btn-plain{sz}" href="{t(files[0][1])}" data-dl-dialog="dl-{mod["id"]}" aria-label="Download {name} {version}">'
                f'{b.icon("download", 18)}Download</a>')
    items = []
    for label, url in files:
        ending = t(pathlib.PurePosixPath(urllib.parse.urlsplit(url).path).suffix)
        items.append(f'<a href="{t(url)}" data-dl-dialog="dl-{mod["id"]}"><strong>{t(label)}</strong><small>{version}{DOT}{ending}</small></a>')
    return (f'<details class="dl-menu"><summary class="btn btn-plain{sz}" aria-label="Download {name} {version}, pick an edition">'
            f'{b.icon("download", 18)}Download<span class="chev">{b.icon("chevron-down", 16)}</span></summary>'
            f'<div class="dl-list">{"".join(items)}</div></details>')


def openrh_dialog(site, mod):
    """Asked before the plain download (assets/js/mods.js fills in the file). Without JavaScript the file just downloads."""
    name = t(mod["name"])
    link = t(site.data["deepLink"] + mod.get("redlineId", mod["id"]))
    return (f'<dialog class="ask" id="openrh-{mod["id"]}" aria-labelledby="openrh-{mod["id"]}-title">'
            f'<h2 class="ask-title" id="openrh-{mod["id"]}-title">Runs better with OpenRH</h2>'
            f'<p>{name} works on its own, but some of its features need OpenRH. Redline installs both for you.</p>'
            f'<div class="ask-buttons"><a class="btn btn-red" href="/download/">Get Redline</a>'
            f'<a class="btn btn-plain" href="{link}">I have Redline</a></div>'
            f'<p class="ask-other"><a href="/download/" data-ask-file data-dl-dialog="dl-{mod["id"]}">Download without OpenRH</a>'
            f'<button type="button" data-ask-close>Cancel</button></p></dialog>')


MODS_FOLDER = "C:\\Users\\<you>\\AppData\\LocalLow\\FlipSwitch Games\\War of the Worlds\\Mods"


def download_dialog(site, mod):
    """The pop-up after a plain download: the file again by hand, then how to install it. A .zip (older versions)
    gets its own steps and the help for a held-back file; a .wotwmod is not something antivirus programs stop."""
    if mod["kind"] != "mod" or mod.get("openOnly"):
        return ""
    url = next((url for rel in mod["releases"] for _, url in files_of(rel)), None)
    if not url:
        return ""
    steps = mod.get("installation") or [
        "Close the game.", f"Put the downloaded .wotwmod file in the Mods folder: {MODS_FOLDER}. Do not unzip it.",
        "Start the game and enable {name} in the main-menu Mods screen."]
    rows = "".join(f'<li><span>{t(s.replace("{name}", mod["name"]))}</span></li>' for s in steps)
    unzip = "".join(f"<li><span>{t(s)}</span></li>" for s in (
        "Close the game and back up your saves.",
        f"Unzip the file, then put the folder that comes out in the Mods folder: {MODS_FOLDER}.",
        "Start the game and enable the mod in the main-menu Mods screen."))
    return site.download_dialog(
        f'dl-{mod["id"]}', f'Downloading {t(mod["name"])}', url,
        f'<ol class="dl-steps" data-dl-plain>{rows}</ol><ol class="dl-steps" data-dl-zip hidden>{unzip}</ol>',
        '<p class="dl-more"><span>Redline does all of this for you.</span><a href="/download/">Get Redline</a></p>',
        site.blocked_help("the mod you just got", kinds=("browser", "defender")), "Blocked, or gone?", zip_only=True)


def source_button(mod, size=""):
    url = mod.get("sourceUrl")
    if not url:
        return ""
    sz = f" {size}" if size else ""
    return (f'<a class="btn btn-plain{sz}" href="{t(url)}" target="_blank" rel="noopener noreferrer">'
            f'{b.icon("code", 18)}Source code</a>')


def needs_redline(mod):
    return f'Redline {t(mod["needsRedline"])} or newer' if mod.get("needsRedline") else "Redline"


def actions(site, mod, rel, open_cls, size="", on_page=False):
    """On a mod's own page the note beside the buttons says what it needs; a card says it under them."""
    parts = [open_button(site, mod, open_cls + (f" {size}" if size else ""))]
    if mod["kind"] == "mod" and not mod.get("openOnly"):
        control = download_control(mod, rel, size)
        if mod.get("betterWithOpenrh") and files_of(rel):
            control = f'<span class="ask-first" data-ask="openrh-{mod["id"]}">{control}</span>{openrh_dialog(site, mod)}'
        parts.append(control)
    elif not on_page:
        parts.append(f'<span class="via-redline">Installs through {needs_redline(mod)}</span>')
    if on_page and mod.get("sourceUrl"):
        parts.append(source_button(mod, size))
    return f'<div class="mod-actions">{"".join(parts)}</div>{offer(mod)}'


def changes_html(lines, level):
    out, items = [], []

    def flush():
        if items:
            out.append('<ul class="change-list">' + "".join(items) + "</ul>")
            items.clear()
    for line in lines or []:
        if line.startswith("# "):
            flush()
            out.append(f'<h{level} class="change-mark">{t(line[2:])}</h{level}>')
        else:
            items.append(f"<li>{t(line)}</li>")
    flush()
    return f'<div class="changes">{"".join(out)}</div>'


def fold(title, inner):
    return f'<details><summary>{title}{b.icon("chevron-down")}</summary><div class="answer">{inner}</div></details>'


def pack_parts_html(mod):
    """The parts included in a pack, with Required/Optional labels and cross-creator attribution when a part's
    creator differs from the pack's own creator."""
    if mod.get("kind") != "pack":
        return ""
    parts = mod.get("parts") or []
    if not parts:
        return ""
    pack_creator = ((mod.get("creators") or [mod.get("creator")])[0] or "").strip().lower()
    rows = []
    for part in parts:
        title = t(part.get("title") or part.get("modId", ""))
        part_creator = (part.get("creator") or "").strip()
        by = ""
        if part_creator and part_creator.lower() != pack_creator:
            by = f'<span class="pack-part-creator">by {t(part_creator)}</span>'
        role = "Required" if part.get("required") else "Optional"
        rows.append(
            f'<li class="pack-part">'
            f'<span class="pack-part-main"><span class="pack-part-title">{title}</span>{by}</span>'
            f'<span class="pack-part-role">{role}</span></li>')
    return (
        f'<section class="mod-block" id="parts"><h2 class="block-title">In this pack</h2>'
        f'<ul class="pack-parts">{"".join(rows)}</ul></section>')


# ---- the Mods list ----

def card(site, mod):
    rel = mod["releases"][0]
    href = f'/mods/{mod["id"]}/'
    label_words = [LABELS[lbl][0] for lbl in (mod.get("labels") or []) if lbl in LABELS]
    search = " ".join([mod["name"], mod.get("creator", ""), mod.get("tagline", ""), KINDS[mod["kind"]], *label_words, *mod.get("categories", [])]).lower()
    shots = mod.get("screenshots") or []
    art = (shot_img(shots[0], sizes="(max-width: 760px) 100vw, 400px") if shots
           else f'<span class="tile-letter" aria-hidden="true">{t(mod["name"][:1])}</span>')
    return (
        f'<article class="mod-card" data-search="{t(search)}">'
        f'<a class="tile" href="{href}">{art}'
        f'<div class="tile-top"><h2 class="tile-name">{t(mod["name"])}</h2>'
        f'<span class="tile-creator">{t(mod.get("creator", ""))}</span></div></a>'
        f'<div class="mod-card-body">{chips(mod)}'
        f'<dl class="card-facts"><div><dt>Version</dt><dd>{t(rel["version"])}</dd></div>'
        f'<div><dt>Updated</dt><dd>{date(rel["publishedAt"], mod["id"])}</dd></div></dl>'
        f'{actions(site, mod, rel, "btn-plain", "btn-sm")}</div></article>')


def list_page(site, mods):
    search = ""
    if len(mods) >= SEARCH_FROM:
        search = ('<div class="mod-search-row" data-mod-search-row hidden>'
                  '<input class="mod-search" type="search" placeholder="Search mods" aria-label="Search mods" data-mod-search></div>'
                  '<p class="mod-none" id="mod-none" hidden>No mods match that.</p>')
    body = (
        '<section class="page-head"><div class="wrap">'
        '<p class="eyebrow">Mods</p>'
        '<h1 class="display compact"><span class="d-line">Every mod,</span><span class="d-italic">one click.</span></h1>'
        '<p class="sub">Get them in Redline with one click, and they keep themselves up to date.</p>'
        '</div></section>'
        +
        '<section class="mods-section"><div class="wrap">'
        '<aside class="redline-banner"><p><span class="wordmark banner-mark">REDLINE</span>'
        '<span>Easier in Redline: one click, and it updates itself.</span></p>'
        f'<a class="btn btn-red" href="/download/">Get Redline {b.icon("arrow-right", 18)}</a></aside>'
        f'{search}<div class="mod-grid">{"".join(card(site, m) for m in mods)}</div>'
        '<aside class="make-banner"><div><h2>Is yours missing?</h2><p>Make a mod from a working template, or publish one you already have.</p></div>'
        f'<div class="hero-actions"><a class="btn btn-plain" href="/make/">Make a mod</a><a class="btn btn-plain" href="/creators/">Publish yours</a></div></aside>'
        f'</div></section>{"".join(download_dialog(site, m) for m in mods)}{SCRIPT}')
    meta = {"path": "/mods/", "title": "Mods for Red Horizon | Redline", "class": "page-mods",
            "description": "Mods for The War of the Worlds: Red Horizon. Get them in Redline with one click, and they keep themselves up to date."}
    return meta, body


# ---- one mod ----

def gallery(mod):
    slides = []
    shots = mod.get("screenshots") or []
    video = mod.get("youtubeVideoId")
    if not shots and not video:
        return ""
    if video:
        poster = shots[-1]
        poster_img = (b.webp_picture(poster["src"], "", lazy=False) if poster.get("remote")
                      else b.picture(poster["src"], "", sizes="(max-width: 960px) 86vw, 880px", lazy=False))
        slides.append(
            f'<figure class="slide"><a class="slide-pic slide-video" href="https://www.youtube.com/watch?v={video}" rel="noopener" '
            f'data-youtube="{video}" data-title="{t(mod["name"])} video" aria-label="Play video: {t(mod["name"])}">'
            f'{poster_img}'
            f'<span class="play"><span class="play-badge">{b.icon("play", 28)}</span>'
            f'<span class="play-note">Plays from YouTube</span></span></a></figure>')
    for i, shot in enumerate(shots):
        credit = f'<figcaption>Screenshot by {t(shot["credit"])}</figcaption>' if shot.get("credit") else ""
        slides.append(
            f'<figure class="slide"><a class="slide-pic" href="{shot_href(shot)}" data-lightbox '
            f'data-credit="{t(shot.get("credit", ""))}" aria-label="Open the screenshot: {t(shot["alt"])}">'
            f'{shot_img(shot, sizes="(max-width: 960px) 86vw, 880px", lazy=bool(video) or i > 0)}</a>'
            f'{credit}</figure>')
    nav = (f'<div class="gallery-nav" hidden>'
           f'<button class="icon-btn" type="button" data-gallery-prev aria-label="Previous picture">{b.icon("chevron-left")}</button>'
           f'<button class="icon-btn" type="button" data-gallery-next aria-label="Next picture">{b.icon("chevron-right")}</button></div>')
    return (f'<section class="gallery" data-gallery aria-label="Video and screenshots">'
            f'<div class="gallery-track">{"".join(slides)}</div>{nav}</section>{lightbox()}')


def lightbox():
    """The screenshot popup (assets/js/mods.js). Without JavaScript a screenshot link opens the picture itself."""
    return ('<dialog class="lightbox" data-lightbox-dialog aria-label="Screenshot">'
            f'<button class="icon-btn lb-close" type="button" data-lb-close aria-label="Close">{b.icon("x")}</button>'
            f'<button class="icon-btn lb-prev" type="button" data-lb-prev aria-label="Previous screenshot">{b.icon("chevron-left")}</button>'
            f'<button class="icon-btn lb-next" type="button" data-lb-next aria-label="Next screenshot">{b.icon("chevron-right")}</button>'
            '<figure class="lb-stage"><img alt="" data-lb-img><figcaption data-lb-caption></figcaption></figure></dialog>')


def creators_html(mod):
    """"Frampton! & ZTMY", each name in bold."""
    names = [name for name in mod.get("creators") or [mod.get("creator", "")] if name]
    if not names:
        return ""
    *first, last = [f"<strong>{t(name)}</strong>" for name in names]
    return f'{", ".join(first)} &amp; {last}' if first else last


def needs_line(mod):
    """" It needs OpenRH, and Redline adds that too." for what the listing requires."""
    names = [t(name) for name in mod.get("needs") or []]
    return f' It needs {" and ".join(names)}, and Redline adds that too.' if names else ""


def mod_page(site, mod):
    rel = mod["releases"][0]
    name = t(mod["name"])
    listing_id = mod.get("redlineId", mod["id"])
    meta_line = [creators_html(mod), f'Version {t(rel["version"])}', date(rel["publishedAt"], mod["id"])]
    if rel.get("platform"):
        meta_line.append(t(rel["platform"]))
    head = (
        f'<section class="mod-head" data-listing-id="{t(listing_id)}"><div class="wrap">'
        f'<a class="text-link back" href="/mods/">{b.icon("arrow-left", 18)}All mods</a>'
        f'<h1 class="mod-name mod-title">{name}</h1>'
        f'<p class="mod-meta">{DOT.join(f"<span>{p}</span>" for p in meta_line if p)}</p>'
        f'{chips(mod)}'
        + summary_html(mod)
        + '</div></section>')

    get = (f'<div class="mod-get">'
           f'<div class="get-box" id="download">{actions(site, mod, rel, "btn-red", "btn-lg", on_page=True)}'
           f'<p class="get-note">{"With " + needs_redline(mod) if mod.get("needsRedline") else "In Redline"} it installs in one click and keeps itself up to date.'
           f'{" It runs better with OpenRH, and Redline can add that too." if mod.get("betterWithOpenrh") else needs_line(mod)}</p></div></div>')
    if mod.get("redlineId") == b.OPENRH_ID and (b.DATA / "openrh" / "README.md").is_file():
        get += ('<aside class="make-banner"><div><h2>Want to make mods with it?</h2><p>The SDK has a mod that already works, examples and guides.</p></div>'
                f'<div class="hero-actions"><a class="btn btn-plain" href="/openrh/">See the guides {b.icon("arrow-right", 18)}</a></div></aside>')

    blocks = [f'<section class="mod-block"><h2 class="block-title">What\'s new</h2>{changes_html(rel.get("changes"), 3)}</section>']
    parts_block = pack_parts_html(mod)
    if parts_block:
        blocks.append(parts_block)
    if mod.get("installation"):
        steps = "".join(f'<li>{t(s.replace("{name}", mod["name"]))}</li>' for s in mod["installation"])
        blocks.append(
            f'<section class="mod-block" id="install"><h2 class="block-title">Install manually</h2>'
            f'<ol class="install-steps">{steps}</ol>'
            f'<p class="install-note">Redline does all of this for you. <a href="/download/">Get Redline</a></p></section>')
    folds = []
    about = description_fold(mod)
    if about:
        folds.append(about)
    if mod.get("compatibility"):
        folds.append(fold("Compatibility", "".join(f"<p>{t(p)}</p>" for p in mod["compatibility"])))
    if mod.get("knownIssues"):
        folds.append(fold("Known issues", "<ul>" + "".join(f"<li>{t(p)}</li>" for p in mod["knownIssues"]) + "</ul>"))
    if mod.get("saveNotes"):
        folds.append(fold("Saves and removal", "".join(f"<p>{t(p)}</p>" for p in mod["saveNotes"])))
    if mod.get("credits") or mod.get("license"):
        inner = "".join(f"<p>{t(p)}</p>" for p in mod.get("credits", []))
        if mod.get("license"):
            inner += f'<p>License: {t(mod["license"])}</p>'
        folds.append(fold("Credits and license", inner))
    if folds:
        blocks.append(f'<section class="mod-block"><div class="faq mod-folds">{"".join(folds)}</div></section>')
    older = mod["releases"][1:]
    if older:
        rows = []
        for r in older:
            facts = [date(r["publishedAt"], mod["id"])]
            if r.get("gameBuild"):
                facts.append(f'Game build {t(r["gameBuild"])}')
            changes = ""
            if r.get("changes"):
                changes = (f'<details class="release-changes"><summary>What changed{b.icon("chevron-down", 16)}</summary>'
                           f'{changes_html(r["changes"], 4)}</details>')
            rows.append(
                f'<article class="release"><div class="release-head"><div><h3>Version {t(r["version"])}</h3>'
                f'<p>{DOT.join(f"<span>{f}</span>" for f in facts)}</p></div>{download_control(mod, r, "btn-sm")}</div>'
                f'{changes}</article>')
        blocks.append(f'<section class="mod-block"><h2 class="block-title">Previous versions</h2>'
                      f'<div class="releases">{"".join(rows)}</div></section>')

    body = (f'{head}<div class="wrap mod-main">{gallery(mod)}{get}'
            f'<div class="mod-body">{"".join(blocks)}</div></div>{download_dialog(site, mod)}{SCRIPT}')
    description = mod.get("tagline") or (blurb(mod.get("summary", "")) if mod.get("generated") else mod.get("summary", ""))
    meta = {"path": f'/mods/{mod["id"]}/', "title": f'{mod["name"]} | Redline', "description": description, "class": "page-mod"}
    if not mod.get("generated"):
        # A generated mod's pictures live on the catalogue's file host, so the link preview uses the site's own.
        meta["og_image"] = mod["screenshots"][0]["src"] + "-1600.jpg"
        meta["og_alt"] = mod["screenshots"][0]["alt"]
    return meta, body


def render(site):
    hosts = set(site.data["downloadHosts"])
    seen = set()
    for mod in site.mods:
        check_mod(mod, hosts)
        if mod["id"] in seen:
            raise ValueError(f"two mods with the id {mod['id']!r}")
        seen.add(mod["id"])
    pages = [list_page(site, site.mods)]
    pages += [mod_page(site, mod) for mod in site.mods]
    return pages
