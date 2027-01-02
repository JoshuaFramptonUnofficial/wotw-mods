"""The OpenRH guides for modders under /openrh/, made from data/openrh/ (see openrh_sync.py). Without that folder
there are no such pages. The Markdown is OpenRH's own and uses a small part of the language; anything else is an error."""
import html
import json
import re
from pathlib import Path

import build as b

DATA = Path(__file__).resolve().parent.parent / "data" / "openrh"
BASE = "/openrh/"


def esc(text):
    return html.escape(text, quote=True).replace("{{", "&#123;&#123;")


def address(name):
    return BASE if name == "README.md" else f"{BASE}{name.removesuffix('.md')}/"


def inline(text, names):
    """`code`, **bold**, *italics* and [links](page.md). Everything else is plain text."""
    out = []
    for part in re.split(r"(`[^`]+`)", text):
        if len(part) > 2 and part[0] == part[-1] == "`":
            out.append(f"<code>{esc(part[1:-1])}</code>")
            continue

        def link(m):
            target = html.unescape(m[2])
            if target in names:
                return f'<a href="{address(target)}">{m[1]}</a>'
            if not target.startswith("https://"):
                raise ValueError(f"a link leads nowhere: {target}")
            return f'<a href="{m[2]}" rel="noopener">{m[1]}</a>'

        part = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", esc(part))
        part = re.sub(r"\*(\w[^*]*)\*", r"<em>\1</em>", part)
        out.append(re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", link, part))
    return "".join(out)


def cells(line):
    return [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]


def convert(text, names):
    """(title, first paragraph as text, HTML without the title)"""
    lines = re.sub(r"^<!-- code: .* -->\n", "", text, flags=re.M).split("\n")
    title, lead, out, i = None, "", [], 0
    while i < len(lines):
        line = lines[i]
        i += 1
        if not line.strip():
            continue
        if line.startswith("```"):
            block = []
            while lines[i] != "```":
                block.append(lines[i])
                i += 1
            i += 1
            out.append(f'<pre tabindex="0"><code>{esc(chr(10).join(block))}</code></pre>')
        elif heading := re.match(r"(#{1,3}) (.+)", line):
            level, words = len(heading[1]), heading[2]
            if level == 1 and title is None:
                title = words
                continue
            anchor = re.sub(r"[^a-z0-9]+", "-", words.lower()).strip("-")
            out.append(f'<h{level} id="{anchor}">{inline(words, names)}</h{level}>')
        elif line.startswith("|"):
            rows = [line]
            while i < len(lines) and lines[i].startswith("|"):
                rows.append(lines[i])
                i += 1
            head = "".join(f'<th scope="col">{inline(c, names)}</th>' for c in cells(rows[0]))
            body = "".join("<tr>" + "".join(f"<td>{inline(c, names)}</td>" for c in cells(r)) + "</tr>" for r in rows[2:])
            out.append(f'<div class="legal-table-wrap" tabindex="0"><table class="legal-table"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>')
        elif start := re.match(r"(- |\d+\. )", line):
            tag, pattern = ("ul", r"- ") if start[1] == "- " else ("ol", r"\d+\. ")
            items = [line]
            while i < len(lines) and re.match(pattern, lines[i]):
                items.append(lines[i])
                i += 1
            out.append(f"<{tag}>" + "".join(f"<li>{inline(re.sub('^' + pattern, '', x), names)}</li>" for x in items) + f"</{tag}>")
        elif line.startswith("> "):
            out.append(f'<p class="legal-notice">{inline(line[2:], names)}</p>')
        elif re.match(r"\s|<|\* |#{4}", line):
            raise ValueError(f"the site cannot show this line: {line[:60]}")
        else:
            lead = lead or re.sub(r"[`*]|\[([^\]]+)\]\([^)]+\)", r"\1", line)
            out.append(f"<p>{inline(line, names)}</p>")
    if title is None:
        raise ValueError("a guide has no title")
    return title, lead, "\n".join(out)


def convert_all(files):
    names = {n for n in files if n.endswith(".md")}
    pages = {}
    for name in names:
        try:
            pages[name] = convert(files[name], names)
        except (ValueError, IndexError) as error:
            raise ValueError(f"{name}: {error}") from error
    return pages


def order(index):
    return re.findall(r"^\d+\. \[[^\]]+\]\(([^)]+)\)", index, re.M)


def overview_head(site, facts):
    """The top of /openrh/: what it is, then one box for players and one for modders."""
    page = site.openrh_page()
    users = " and ".join(f'<a href="{href}">{esc(name)}</a>' for name, href in site.openrh_users(needed_only=True)[:2])
    play = ""
    if page:
        play = (f'<div class="door"><h2>Play with it</h2><p>You don\'t have to set anything up. Redline adds OpenRH when a mod needs it{", like " + users if users else ""}.</p>'
                f'<div class="hero-actions"><a class="btn btn-red" href="{page}">Get OpenRH</a><a class="btn btn-plain" href="/mods/">Browse mods</a></div></div>')
    sdk = site.block_sdk_button()
    note = f' The SDK is version {esc(facts["version"])}, {facts["size"] // 1000} KB.' if sdk else ""
    return f"""<section class="page-head">
  <div class="wrap">
    <a class="text-link back" href="/make/">{b.icon("arrow-left", 18)}Make mods</a>
    <h1 class="display compact"><span class="d-line">OpenRH,</span><span class="d-italic">for code mods.</span></h1>
    <p class="sub">Runs the mods that need more than the game's own mod tools allow, with a settings page you open in the game.</p>
  </div>
</section>
<section class="doors-section">
  <div class="wrap doors two">{play}<div class="door"><h2>Make mods with it</h2><p>Start from a mod that already works. You need some C#, and no Unity.{note}</p>
    <div class="hero-actions"><a class="btn btn-red" href="/openrh/first-mod/">Your first mod</a>{sdk}</div></div></div>
</section>
{site.block_sdk_dialog()}"""


def render(site):
    if not (DATA / "README.md").is_file():
        return
    files = {p.name: p.read_text(encoding="utf-8") for p in DATA.glob("*.md")}
    facts = json.loads((DATA / "release.json").read_text(encoding="utf-8"))
    pages = convert_all(files)
    listed = ["README.md", *order(files["README.md"])]
    for place, name in enumerate(listed):
        title, lead, body = pages[name]
        links = "".join(
            f'<li><a href="{address(n)}"{" aria-current=" + chr(34) + "page" + chr(34) if n == name else ""}>{"Overview" if n == "README.md" else esc(pages[n][0])}</a></li>'
            for n in listed)
        head = f"""<section class="page-head guide-head">
  <div class="wrap">
    <a class="text-link back" href="/openrh/">{b.icon("arrow-left", 18)}OpenRH</a>
    <h1 class="mod-name">{esc(title)}</h1>
  </div>
</section>"""
        if name == "README.md":
            head = overview_head(site, facts)
            body = f'<h2 id="start">{esc(title)}</h2>\n{body}'
            title = "OpenRH, the code mod loader for Red Horizon"
        after = listed[place + 1] if place and place + 1 < len(listed) else None
        following = f'<p class="guide-next">Next: <a href="{address(after)}">{esc(pages[after][0])}</a></p>' if after else ""
        meta = {"path": address(name), "title": title if name == "README.md" else f"{title} | OpenRH", "description": lead[:300], "class": "page-guide"}
        meta = {k: v if k == "path" else esc(v) for k, v in meta.items()}
        yield meta, f"""{head}
<section class="section legal-section" id="guides">
  <div class="wrap guide-grid">
    <details class="guide-menu"><summary>All guides{b.icon("chevron-down", 18)}</summary><ul>{links}</ul></details>
    <nav class="guide-nav" aria-label="Guides"><ul>{links}</ul><p>For OpenRH {esc(facts["version"])}</p></nav>
    <article class="legal-body guide-body">
{body}
{following}
    </article>
  </div>
</section>"""
