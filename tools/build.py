"""Builds the website from src/ and data/ into the repo root, which is what GitHub Pages serves.

    python -I tools/build.py                   build the pages
    python -I tools/build.py --launch-preview  build with the launcher's release facts as marked placeholders
    python -I tools/build.py --check           build, then check the result (run before every publish)

Standard library only. Pages are src/pages/*.html with a small front matter, wrapped in src/layout.html.
In a page: {{site:key}} is a value from data/site.json, {{icon:name}} an inline icon, {{block:name}} a piece
built here. A value of null in site.json shows as "Coming soon"; {{PLAN13:NAME}} and {{LATER:NAME}} show as
amber placeholders, and --check fails while any remain.

The mods on the site are the listings of the signed Redline catalogue (data/catalogue.json, kept in step by
tools/catalogue_sync.py). data/mods/*.json hold editorial text only, matched to a listing by `redlineId`;
a listing with no editorial file gets a generated card and page (merge_mods below).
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
    "code": '<path d="m18 16 4-4-4-4"/><path d="m6 8-4 4 4 4"/><path d="m14.5 4-5 16"/>',
    "external-link": '<path d="M15 3h6v6"/><path d="M10 14 21 3"/><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/>',
}
FILLED = {
    "windows": '<path d="M3 5.6 10.4 4.6v7H3zM11.4 4.4 21 3v8.6h-9.6zM3 12.5h7.4v7L3 18.5zM11.4 12.5H21V21l-9.6-1.4z"/>',
    "github": '<path d="M12 .3a12 12 0 0 0-3.8 23.38c.6.12.83-.26.83-.57L9 21.07c-3.34.72-4.04-1.61-4.04-1.61-.55-1.39-1.34-1.76-1.34-1.76-1.08-.74.09-.73.09-.73 1.2.09 1.84 1.24 1.84 1.24 1.07 1.83 2.8 1.3 3.49 1 .1-.78.42-1.31.76-1.61-2.67-.3-5.47-1.33-5.47-5.93 0-1.31.47-2.38 1.24-3.22-.14-.3-.54-1.52.1-3.18 0 0 1-.32 3.3 1.23a11.5 11.5 0 0 1 6 0c2.28-1.55 3.29-1.23 3.29-1.23.64 1.66.24 2.88.12 3.18a4.65 4.65 0 0 1 1.23 3.22c0 4.61-2.8 5.63-5.48 5.92.42.36.81 1.1.81 2.22l-.01 3.29c0 .32.21.7.82.57A12 12 0 0 0 12 .3"/>',
}

# The menu, the same on every screen size: on a phone it is the row of tabs under the header.
NAV = (("/mods/", "Mods"), ("/openrh/", "OpenRH"), ("/make/", "Make mods"), ("/creators/", "Publish"))

# What to do when a download is held back: (browser or program it is about, heading, text). One list for the
# download page and the download pop-up. {file} is the file's name for people, {tell} where to report it.
BLOCKED_HELP = (
    ("browser", "Your browser holds it back",
     'It may say the file "isn\'t commonly downloaded". <strong>Edge:</strong> in the downloads list, open the … menu beside the file, '
     'choose Keep, then Show more and Keep anyway. <strong>Chrome:</strong> open the downloads list and choose Keep.'),
    ("smartscreen", '"Windows protected your PC"', "That's SmartScreen, the blue window. Choose More info, then Run anyway."),
    ("defender", "Defender removes it",
     "Leave your protection on. Open Windows Security, Virus &amp; threat protection, Protection history. If the entry is {file} you just got "
     "from this page, you can choose Actions, then Restore. Not sure? Leave it, and {tell} the name it shows{report}."),
)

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


def webp_picture(url, alt, width=1280, height=720, lazy=True, cls=""):
    """A picture the catalogue hosts (a WebP on files.wotwmods.download, 16:9): one address, no srcset."""
    loading = ' loading="lazy"' if lazy else ''
    c = f' class="{cls}"' if cls else ""
    return (f'<img{c} src="{esc(url)}" alt="{esc(alt)}" width="{width}" height="{height}" '
            f'decoding="async"{loading}>')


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


# ---- the catalogue: the launcher's facts about the mods, merged with the site's editorial text ----

# What an editorial release keeps when its version is also in the catalogue: its own words and its download links.
EDITORIAL_RELEASE_KEYS = ("downloadUrl", "downloads", "platform")


def load_catalogue(path):
    """The catalogue the sync wrote. A missing or unreadable one is a build failure, not an empty site."""
    if not path.is_file():
        raise ValueError(f"{path.name} is missing: run `python -I tools/catalogue_sync.py` first "
                         "(the site's mod facts come from the Redline catalogue)")
    catalogue = json.loads(path.read_text(encoding="utf-8"))
    if (not isinstance(catalogue, dict) or not isinstance(catalogue.get("number"), int)
            or not isinstance(catalogue.get("listings"), list)):
        raise ValueError(f"{path.name} is not a catalogue: run `python -I tools/catalogue_sync.py`")
    return catalogue


def slug_from_id(listing_id):
    """A page folder name from a catalogue id: lowercase, letters, digits and single dashes."""
    return re.sub(r"[^a-z0-9]+", "-", listing_id.lower()).strip("-") or "mod"


def readable_category(category):
    """"tripod_skin" reads as "Tripod skin"."""
    words = str(category).replace("_", " ").split()
    return " ".join(word[:1].upper() + word[1:] for word in words)


def notes_lines(notes):
    """A catalogue version's notes as the line list the changes blocks render."""
    return [line for line in (notes or "").split("\n") if line.strip()]


def merge_releases(catalogue_versions, editorial_releases):
    """The site's release list, newest first. A catalogue version is the fact (number, date, game build);
    the editorial file keeps its own notes for a version when it has them, plus its download links.
    Editorial releases whose version the catalogue does not know predate the launcher and come after."""
    editorial = {rel["version"]: rel for rel in editorial_releases or [] if rel.get("version")}
    merged = []
    for version in catalogue_versions or []:
        ed = editorial.pop(str(version.get("version", "")), None)
        rel = {
            "version": str(version.get("version", "")),
            "publishedAt": version.get("date"),
            "gameBuild": str(version["gameBuild"]) if version.get("gameBuild") is not None else "",
        }
        if ed and ed.get("changes"):
            rel["changes"] = ed["changes"]
        elif version.get("notes"):
            rel["changes"] = notes_lines(version["notes"])
        for key in EDITORIAL_RELEASE_KEYS:
            if ed and ed.get(key):
                rel[key] = ed[key]
        merged.append(rel)
    merged.extend(dict(rel) for rel in editorial.values())
    merged.sort(key=lambda rel: rel.get("publishedAt") or "", reverse=True)
    return merged


LABEL_ORDER = ("featured", "testing", "updated")


def listing_labels(listing):
    """Canonical active label list for a catalogue listing (featured -> testing -> updated)."""
    seen = {str(x).strip().lower() for x in (listing.get("labels") or []) if isinstance(x, str) and x.strip()}
    if listing.get("testing") is True:
        seen.add("testing")
    return [lbl for lbl in LABEL_ORDER if lbl in seen]


def resolve_pack_parts(listing, listings):
    """Resolved pack parts for a pack listing: [{"modId", "title", "creator", "required"}]."""
    if listing.get("kind") != "pack":
        return []
    out = []
    for part in listing.get("parts") or []:
        if not isinstance(part, dict) or not part.get("modId"):
            continue
        mod_id = part["modId"]
        target = listings.get(mod_id)
        title = part.get("title") or (target.get("title") if target else None) or mod_id
        creator = part.get("creator") or (target.get("creator") if target else None) or ""
        out.append({
            "modId": mod_id,
            "title": title,
            "creator": creator,
            "required": part.get("required") is True,
        })
    return out


OPENRH_ID = "openrh"


def better_with_openrh(listing, listings):
    """True when the creator recommends OpenRH with this listing, or something that needs OpenRH: the same
    rule as the launcher's (planRecommendedWith in its catalogue/dependencies.ts)."""
    def whole(start):
        """Everything `start` requires, itself included; None when a part is not in the catalogue."""
        seen, queue = set(), [start]
        while queue:
            key = queue.pop()
            if key in seen:
                continue
            if key not in listings:
                return None
            seen.add(key)
            queue += [d.get("listingId") for d in listings[key].get("dependencies") or [] if d.get("required") is True]
        return seen
    if listing.get("kind") != "mod":
        return False
    return any(OPENRH_ID in (whole(d.get("listingId")) or ())
               for d in listing.get("dependencies") or [] if d.get("required") is not True)


def creator_names(listing):
    """Everybody who made it: the owner first, then the co-owners in the order they were set."""
    owner = listing.get("creator", "")
    return [owner, *(name for name in listing.get("coOwners") or [] if name != owner)]


def creator_line(listing):
    """The names as one line: "A", "A & B", "A, B & C"."""
    *first, last = creator_names(listing)
    return f'{", ".join(first)} & {last}' if first else last


def required_titles(listing, listings):
    """The names of what the listing needs to work, as far as the catalogue knows them."""
    return [listings[d["listingId"]].get("title") or d["listingId"] for d in listing.get("dependencies") or []
            if d.get("required") is True and d.get("listingId") in listings]


def generated_mod(listing, listings=None):
    """The mod for a catalogue listing with no editorial file: the catalogue's own words and pictures,
    installed through Redline only."""
    listing_id = listing.get("id", "")
    name = listing.get("title") or listing_id
    kind_label = {"mod": "Mod", "pack": "Pack", "overlay": "Overlay", "tool": "Tool"}.get(listing.get("kind"))
    category = readable_category(listing["category"]) if listing.get("category") else ""
    out = {
        "id": slug_from_id(listing_id),
        "redlineId": listing_id,
        "name": name,
        "creator": creator_line(listing),
        "creators": creator_names(listing),
        "kind": listing.get("kind", "mod"),
        "generated": True,
        "openOnly": True,
        "categories": [category] if category and category != kind_label else [],
        "summary": listing.get("description", ""),
        "license": listing.get("license"),
        "labels": listing_labels(listing),
        "screenshots": [{"src": url, "alt": f"{name} screenshot {i + 1}", "remote": True}
                        for i, url in enumerate(listing.get("pictures") or [])],
        "releases": merge_releases(listing.get("versions"), []),
    }
    if listing.get("sourceUrl"):
        out["sourceUrl"] = listing["sourceUrl"]
    if listing.get("needsRedline"):
        out["needsRedline"] = listing["needsRedline"]
    if better_with_openrh(listing, listings or {}):
        out["betterWithOpenrh"] = True
    needs = required_titles(listing, listings or {})
    if needs:
        out["needs"] = needs
    parts = resolve_pack_parts(listing, listings or {})
    if parts:
        out["parts"] = parts
    return out


def merge_mods(catalogue, editorial_mods):
    """The site's mod list: the catalogue says which mods exist (title, creator, kind, versions); the
    editorial files, matched by `redlineId`, add the text. An editorial file whose redlineId is not in
    the catalogue is dropped (its id comes back so the build removes its stale page folder); a listing
    with no editorial file gets a generated card and page, ordered after the editorial mods."""
    listings = {listing.get("id"): listing for listing in catalogue.get("listings", []) if isinstance(listing, dict)}
    mods, dropped, matched = [], [], set()
    for editorial in editorial_mods:
        listing = listings.get(editorial.get("redlineId"))
        if listing is None:
            dropped.append(editorial.get("id", "?"))
            continue
        matched.add(listing.get("id"))
        mod = dict(editorial)
        mod.update({
            "redlineId": listing.get("id"),
            "name": listing.get("title") or editorial.get("name", ""),
            "creator": creator_line(listing),
            "creators": creator_names(listing),
            "kind": listing.get("kind") or editorial.get("kind", "mod"),
            "generated": False,
            "labels": listing_labels(listing),
            "releases": merge_releases(listing.get("versions"), editorial.get("releases")),
        })
        source_url = editorial.get("sourceUrl") or listing.get("sourceUrl")
        if source_url:
            mod["sourceUrl"] = source_url
        if listing.get("needsRedline"):
            mod["needsRedline"] = listing["needsRedline"]
        if better_with_openrh(listing, listings):
            mod["betterWithOpenrh"] = True
        needs = required_titles(listing, listings)
        if needs:
            mod["needs"] = needs
        parts = resolve_pack_parts(listing, listings)
        if parts:
            mod["parts"] = parts
        mods.append(mod)
    generated = [generated_mod(listing, listings) for key, listing in listings.items() if key not in matched]
    slugs = {mod["id"] for mod in mods}
    for mod in generated:
        if mod["id"] in slugs:
            raise ValueError(f'two mods want the page folder mods/{mod["id"]}/: '
                             f'the generated listing {mod["redlineId"]} and an editorial file')
    mods.extend(generated)
    mods.sort(key=lambda mod: ("featured" not in mod.get("labels", []), mod.get("generated", False), mod.get("order", 99), mod["name"].lower()))
    return mods, dropped


class Site:
    def __init__(self, launch_preview=False):
        self.data = json.loads((DATA / "site.json").read_text(encoding="utf-8"))
        if launch_preview:
            self.data["repoUrl"] = self.data["repoUrl"] or "{{PLAN13:REPO_URL}}"
            self.data["portalUrl"] = self.data["portalUrl"] or "{{PLAN13:PORTAL_URL}}"
            self.data["release"] = self.data["release"] or {
                "url": "{{PLAN13:INSTALLER_URL}}", "version": "{{PLAN13:VERSION}}", "size": "{{PLAN13:SIZE}}",
                "date": "{{PLAN13:DATE}}", "sha256": "{{PLAN13:SHA256}}"}
        self.catalogue = load_catalogue(DATA / "catalogue.json")
        editorial = [json.loads(p.read_text(encoding="utf-8")) for p in sorted((DATA / "mods").glob("*.json"))]
        self.mods, self.dropped_ids = merge_mods(self.catalogue, editorial)
        # `"hidden": true` in an editorial file keeps that mod off the site: no page, no list entry, no strip tile.
        self.hidden_ids = {m["id"] for m in self.mods if m.get("hidden")}
        self.mods = [m for m in self.mods if not m.get("hidden")]

    # ---- the pieces pages ask for with {{block:name}} ----

    def release_assets(self):
        """Every file of the current release. Without an `assets` list in site.json the release is the Windows installer alone."""
        rel = self.data["release"]
        if not rel:
            return []
        if rel.get("assets"):
            return rel["assets"]
        return [{"id": "windows", "os": "windows", "label": "Windows installer", "url": rel["url"],
                 "size": rel["size"], "sha256": rel["sha256"]}]

    def release_commands(self):
        """One-line terminal installs: {"os", "label", "command", "recommended"?}. At most one per system is recommended."""
        rel = self.data["release"]
        return (rel or {}).get("commands", [])

    def has_linux(self):
        return any(a["os"] == "linux" for a in self.release_assets())

    WINDOWS_WARNING = ("Windows may warn about this installer because it's new and not signed yet. "
                       "It's a false alarm, and the code is open source on GitHub.")

    def block_openrh_question(self):
        """On the creators page, once the guides are on the site."""
        if not (DATA / "openrh" / "README.md").is_file():
            return ""
        return ('<details><summary>Can I make a code mod?' + icon("chevron-down") + '</summary><div class="answer"><p>Yes, with OpenRH. '
                'The <a href="/openrh/">guides for modders</a> take you from an empty folder to a mod with its own page in the game.</p></div></details>')

    def info_mark(self, hidden=False):
        flag = " hidden" if hidden else ""
        return (f'<span class="dlx-info" role="img" tabindex="0" aria-label="{esc(self.WINDOWS_WARNING)}" '
                f'data-tip="{esc(self.WINDOWS_WARNING)}"{flag}>i</span>')

    def block_download_button(self, large=True):
        size = " btn-lg" if large else ""
        rel = self.data["release"]
        if not rel:
            return f'<span class="btn btn-soon{size}" aria-disabled="true">{icon("windows")}Download <span class="soon">Soon</span></span>'
        assets = self.release_assets()
        first = assets[0]
        if len(assets) == 1:
            return (f'<a class="btn btn-red{size}" href="{esc(first["url"])}" data-dl-dialog="dl-redline">{icon("windows")}'
                    f'Download for Windows</a>')
        # More than one download: one plain Download button that opens a menu. Script fills the menu's top row from the
        # visitor's system; without script the button is the Windows installer link and the menu never opens.
        os_names = {"windows": "Windows", "linux": "Linux"}
        others = []
        for a in assets:
            ico = icon("windows", 18) if a["os"] == "windows" else icon("terminal", 18)
            others.append(f'<li><a class="dlx-item" href="{esc(a["url"])}" data-dlx-item data-dl-dialog="dl-redline" data-os="{esc(a["os"])}" '
                          f'data-label="{esc(a["label"])}" data-size="{esc(a.get("size", ""))}" data-sha="{esc(a.get("sha256", ""))}">'
                          f'{ico}<span>{esc(a["label"])}</span><small>{esc(a.get("size", ""))}</small></a>'
                          f'{self.info_mark() if a["os"] == "windows" else ""}</li>')
        terms = []
        for c in self.release_commands():
            if c.get("recommended"):
                terms.append(
                    f'<div class="dlx-term" data-os="{esc(c["os"])}" hidden>'
                    f'<p class="dlx-term-head">{icon("terminal", 18)}<span>{esc(c["label"])}</span><em class="dlx-rec">Recommended</em></p>'
                    f'<div class="dlx-code"><code>{esc(c["command"])}</code>'
                    f'<button class="dlx-copy" type="button" data-copy="{esc(c["command"])}" aria-label="Copy the command">{icon("copy", 16)}</button></div></div>')
            else:
                others.append(f'<li><button class="dlx-item" type="button" data-copy="{esc(c["command"])}" data-os="{esc(c["os"])}">'
                              f'{icon("terminal", 18)}<span>{esc(c["label"])}</span><small>Copy command</small></button></li>')
        return (f'<div class="dlx-picker" data-dlx-picker>'
                f'<a class="btn btn-red{size} dlx-trigger" href="{esc(first["url"])}" data-dlx-trigger aria-haspopup="true" aria-expanded="false">'
                f'{icon("download")}<span>Download</span>{icon("chevron-down", 18)}</a>'
                f'<div class="dlx-menu" hidden data-dlx-menu>'
                f'<div class="dlx-primary-row"><a class="dlx-primary" href="{esc(first["url"])}" data-dlx-primary data-dl-dialog="dl-redline">'
                f'<span class="dlx-primary-text"><strong data-dlx-primary-label>Download for {os_names.get(first["os"], "your system")}</strong>'
                f'<small data-dlx-primary-note>{esc(first["label"])} · {esc(first.get("size", ""))}</small></span>{icon("download", 20)}</a>'
                f'{self.info_mark(hidden=first["os"] != "windows")}</div>'
                f'{"".join(terms)}'
                f'<p class="dlx-more-head">Other downloads</p><ul class="dlx-others">{"".join(others)}</ul></div></div>')

    def block_download_sub(self):
        return "Free for Windows and Linux." if self.has_linux() else "Free for Windows 10 and 11."

    def block_download_need(self):
        if self.has_linux():
            return "Windows 10 or 11 (64-bit), or 64-bit Linux with Steam and Proton, and The War of the Worlds: Red Horizon."
        return "Windows 10 or 11 (64-bit) and The War of the Worlds: Red Horizon."

    def block_download_check(self):
        text = "Optional. In a command prompt, run <code>certutil -hashfile &lt;file&gt; SHA256</code> and compare the result with the SHA-256 above."
        if self.has_linux():
            text += " On Linux, run <code>sha256sum &lt;file&gt;</code>."
        return text

    def blocked_help(self, file, kinds=("browser", "smartscreen", "defender"), report=""):
        """[(heading, text)] of BLOCKED_HELP for one file."""
        tell = f'<a href="{esc(self.data["repoUrl"])}/issues" rel="noopener">tell us</a>' if self.data["repoUrl"] else "tell us"
        return [(head, text.replace("{file}", file).replace("{tell}", tell).replace("{report}", report))
                for kind, head, text in BLOCKED_HELP if kind in kinds]

    def block_blocked_list(self):
        rows = self.blocked_help("the Redline file", report=", so we can report it to Microsoft")
        return '<ul class="blocked-list">' + "".join(f"<li><h3>{h}</h3><p>{p}</p></li>" for h, p in rows) + "</ul>"

    def download_dialog(self, key, title, url, steps, more="", help_rows=(), help_title="", zip_only=False):
        """The pop-up after a download link with data-dl-dialog="<key>" is pressed (assets/js/site.js opens it and puts
        the pressed file's address in the manual link). The browser downloads by itself, with or without script.
        steps and more are HTML. zip_only: the parts marked data-dl-zip show for a .zip, the other steps for the rest."""
        blocked = ""
        if help_rows:
            folds = "".join(f"<details><summary>{h}{icon('chevron-down', 18)}</summary><p>{p}</p></details>" for h, p in help_rows)
            blocked = f'<div class="dl-help"{" data-dl-zip hidden" if zip_only else ""}><h3>{help_title}</h3>{folds}</div>'
        return (f'<dialog class="ask dl-dialog" id="{key}" aria-labelledby="{key}-title">'
                f'<button class="icon-btn dl-close" type="button" data-dl-close aria-label="Close">{icon("x")}</button>'
                f'<h2 class="ask-title" id="{key}-title">{title}</h2>'
                f'<p>It should start by itself. Nothing happening? <a href="{esc(url)}" data-dl-manual>Download it manually</a></p>'
                f'{steps}{blocked}{more}</dialog>')

    def block_download_dialog(self):
        """After Download for Windows. Needs a release."""
        rel = self.data["release"]
        if not rel:
            return ""
        steps = ('<ol class="dl-steps"><li><span><strong>Open the file</strong> Run the setup file you just downloaded.</span></li>'
                 '<li><span><strong>Pick your game</strong> Show Redline your Red Horizon folder. That\'s it.</span></li></ol>')
        more = ('<p class="dl-more"><a href="/download/#blocked">The full guide</a>'
                + (f'<a href="{esc(self.data["repoUrl"])}/releases/latest" rel="noopener">Get it from GitHub</a>' if self.data["repoUrl"] else "") + "</p>")
        return self.download_dialog("dl-redline", "Downloading Redline", rel["url"], steps, more,
                                    self.blocked_help("the Redline file", report=", so we can report it to Microsoft"),
                                    "Blocked, or gone?")

    def openrh_sdk(self):
        """OpenRH's release facts (data/openrh/release.json), None without the guides or without an SDK."""
        path = DATA / "openrh" / "release.json"
        facts = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
        return facts if facts.get("sdkUrl") else None

    def block_sdk_button(self, cls="btn-plain"):
        sdk = self.openrh_sdk()
        if not sdk:
            return ""
        return (f'<a class="btn {cls}" href="{esc(sdk["sdkUrl"])}" data-dl-dialog="dl-sdk">{icon("download", 18)}Download the SDK</a>')

    def block_mod_sdk_link(self):
        """Where the game's Mod SDK is, when site.json has "modSdkUrl"."""
        url = self.data.get("modSdkUrl")
        return f'<a href="{esc(url)}" rel="noopener">Get the Mod SDK</a>.' if url else "It comes from them, not from Redline."

    def block_sdk_dialog(self):
        sdk = self.openrh_sdk()
        if not sdk:
            return ""
        steps = ('<ol class="dl-steps"><li><span><strong>Unpack it</strong> Anywhere outside the game folder.</span></li>'
                 '<li><span><strong>Start the game once with OpenRH</strong> Your mod is built against what it writes down then.</span></li>'
                 '<li><span><strong>Copy MyMod</strong> A mod that already works. <a href="/openrh/first-mod/">Your first mod</a> goes on from there.</span></li></ol>')
        return self.download_dialog("dl-sdk", f'Downloading the OpenRH SDK', sdk["sdkUrl"], steps, "",
                                    self.blocked_help("the SDK file", kinds=("browser", "defender")), "Blocked, or gone?")

    def openrh_users(self, needed_only=False):
        """[(name, page address)] of the mods on the site that need OpenRH, and unless needed_only those that run better with it."""
        uses = {l.get("id") for l in self.catalogue["listings"]
                if any(d.get("listingId") == OPENRH_ID and (d.get("required") is True or not needed_only)
                       for d in l.get("dependencies") or [])}
        return [(m["name"], f'/mods/{m["id"]}/') for m in self.mods if m.get("redlineId") in uses]

    def openrh_page(self):
        """The address of OpenRH's page for players, None while it is not in the catalogue."""
        return next((f'/mods/{m["id"]}/' for m in self.mods if m.get("redlineId") == OPENRH_ID), None)

    def openrh_picture(self):
        mod = next((m for m in self.mods if m.get("redlineId") == OPENRH_ID), None)
        shots = (mod or {}).get("screenshots") or []
        return shots[0]["src"] if shots and shots[0].get("remote") else None

    def block_openrh_split(self):
        """OpenRH on the front page, once its guides and its listing are on the site."""
        page, shot = self.openrh_page(), self.openrh_picture()
        if not page or not shot or not (DATA / "openrh" / "README.md").is_file():
            return ""
        users = " and ".join(f'<a href="{href}">{esc(name)}</a>' for name, href in self.openrh_users()[:2])
        used = f"<p>{users} use it today.</p>" if users else ""
        return ('<section class="section" id="openrh"><div class="wrap"><div class="split flip">'
                f'<div class="split-pic">{webp_picture(shot, "")}</div>'
                '<div class="split-body"><p class="eyebrow">OpenRH</p><h2>Mods that go further</h2>'
                "<p>Tanks to drive, a jet to fly, a settings page inside the game. OpenRH runs the mods the game's own mod tools can't make, "
                "and Redline adds it when a mod needs it.</p>" + used +
                f'<div class="hero-actions"><a class="btn btn-plain" href="/openrh/">See OpenRH {icon("arrow-right", 18)}</a></div></div></div></div></section>')

    def block_linux_steps(self):
        """The Linux install notes, shown only once a release carries Linux downloads."""
        if not self.has_linux():
            return ""
        return (
            '<section class="section" id="linux">'
            '<div class="wrap"><h2 class="section-title">On Linux</h2>'
            '<ol class="steps-big">'
            '<li><h3>Install it</h3><p>AppImage: make it executable and run it. Debian, Ubuntu and Mint: <code>sudo apt install ./Redline_*.deb</code>. '
            'Fedora: <code>sudo dnf install ./Redline-*.rpm</code>. Arch and CachyOS: pick the AUR line in the list. Flatpak: <code>flatpak install --user ./Redline_*.flatpak</code>.</p></li>'
            '<li><h3>Let Redline find your game</h3><p>Redline looks through your Steam libraries for the game and for the Proton folder it runs in, and shows you where both are. '
            'If the game has never been started, start it once first so it can make its folder.</p></li>'
            '<li><h3>One setting for overlays</h3><p>Some mods, like Bird&#39;s Eye View and anything using MelonLoader, need a Steam launch option. '
            'Redline shows you the line to paste when you install one (Steam, the game, Properties, Launch Options).</p></li>'
            '</ol></div></section>')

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
        parts = ["Free", "Windows &amp; Linux" if self.has_linux() else "Windows 10 &amp; 11"]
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
                f'<div><dt>Size</dt><dd data-dlx-size>{esc(rel["size"])}</dd></div><div><dt>Released</dt><dd>{esc(rel["date"])}</dd></div>'
                f'<div class="wide"><dt>SHA-256</dt><dd><code data-dlx-sha>{esc(rel["sha256"])}</code> '
                f'<button class="sha" type="button" data-copy="{esc(rel["sha256"])}" data-dlx-copy>{icon("copy", 14)} Copy</button></dd></div></dl>')

    def block_countdown(self):
        """The launch countdown of 05 Revive: Reborn 3.0.0 (src/countdown.html). Out after the release: take this block off the pages."""
        return ('<link rel="stylesheet" href="/assets/css/countdown.css"><script src="/assets/js/countdown.js" defer></script>'
                + (SRC / "countdown.html").read_text(encoding="utf-8"))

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
        """Keeping a game version (Redline 0.4.0). Without assets/img/shots/game-versions-1600.jpg it is text only."""
        has_picture = (ROOT / "assets" / "img" / "shots" / "game-versions-1600.jpg").exists()
        text = ('<div><span class="feature-icon">' + icon("play") + '</span>'
                '<h3>Game update? Keep playing.</h3>'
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

    def block_footer_portal(self):
        url = self.data["portalUrl"]
        return f'<a href="{esc(url)}" rel="noopener">Creator portal</a>' if url else ""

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
        for href, label in NAV:
            current = ' aria-current="page"' if path.startswith(href) else ""
            nav.append(f'<a href="{href}"{current}>{label}</a>')
        context["nav"] = "".join(nav)
        if path in ("/", "/mods/"):
            layout = layout.replace('<header class="site-header">', '{{block:countdown}}\n<header class="site-header">')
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
    import openrh_pages
    if (ROOT / "openrh").is_dir():
        shutil.rmtree(ROOT / "openrh")
    for meta, body in openrh_pages.render(site):
        html_text = site.wrap(meta, body)
        target = out_file(meta["path"])
        write(target, html_text)
        written.append((target, html_text))
    # A mod that has left the site (dropped as dead, or hidden) takes its stale page folder with it.
    keep = {m["id"] for m in site.mods}
    if (ROOT / "mods").is_dir():
        for child in sorted((ROOT / "mods").iterdir()):
            if child.is_dir() and child.name not in keep:
                shutil.rmtree(child)
    # While the site is not indexed, link-preview fetchers (a pasted link shows a card) are still allowed.
    previews = "".join(f"User-agent: {bot}\nAllow: /\n\n" for bot in ("Discordbot", "Twitterbot", "Slackbot-LinkExpanding"))
    robots = previews + "User-agent: *\nDisallow: /\n" if site.data["noindex"] else f"User-agent: *\nAllow: /\nSitemap: {site.data['domain']}/sitemap.xml\n"
    write(ROOT / "robots.txt", robots)
    # The Linux install script reads its download list from here: the version, then `<kind> <sha256> <url>` per file.
    latest = ROOT / "install" / "latest.txt"
    rows = [a for a in site.release_assets() if a["os"] == "linux" and a.get("url") and a.get("sha256")]
    if rows:
        lines = [f'version {site.data["release"]["version"]}'] + [f'{a["id"]} {a["sha256"]} {a["url"]}' for a in rows]
        write(latest, "\n".join(lines) + "\n")
    elif latest.exists():
        latest.unlink()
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
