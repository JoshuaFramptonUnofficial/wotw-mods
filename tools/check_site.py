"""The checks behind `python -I tools/build.py --check`. Run before every publish; fails on anything that must not go live."""
import os
import re
from urllib.parse import urlparse

# Links to these hosts are fine; anything a page *loads* from another site is not — except the catalogue's
# own picture host, where the sync's listings keep their WebP screenshots (a generated mod's pictures).
LINK_HOSTS = {"github.com", "www.github.com", "gitlab.com", "www.gitlab.com", "codeberg.org",
              "www.youtube.com", "youtube.com", "wotwmods.download", "creators.wotwmods.download",
              "files.wotwmods.download", "dotnet.microsoft.com", "discord.com"}
LOAD_HOSTS = {"img": {"files.wotwmods.download"}, "source": {"files.wotwmods.download"}}
TEXT_SUFFIXES = {".html", ".css", ".js", ".json", ".py", ".txt", ".md", ".xml", ".svg", ".yml"}
SKIP_DIRS = {".git", "release"}
PAGE_WEIGHT_WARN = 2_500_000
# Things that must never appear in a public page, whatever the private word list says.
ALWAYS_PRIVATE = [
    (re.compile(r"(?<!\d)\d{17,19}(?!\d)"), "a Discord-style ID"),
    (re.compile(r"discord(?:app)?\.com/api/webhooks", re.I), "a webhook address"),
    (re.compile(r"@gmail\.com", re.I), "a Gmail address"),
    (re.compile(r"secrets\.local", re.I), "the secrets file's name"),
]


def run(root, site, written, placeholder):
    problems, warnings = [], []

    for path, html_text in written:
        rel = path.relative_to(root).as_posix()
        for m in placeholder.finditer(html_text):
            problems.append(f"{rel}: placeholder {m.group(1)}:{m.group(2)} is still there")
        # the one channel address that is meant to be public (site.json "modSdkUrl") is not a private ID
        text = html_text.replace(site.data.get("modSdkUrl") or "\0", "")
        for pattern, what in ALWAYS_PRIVATE:
            if pattern.search(text):
                problems.append(f"{rel}: contains {what}")

        # what the page loads (src, stylesheets, preloads) must be our own, bar the catalogue's picture host
        for m in re.finditer(r'<(img|script|iframe|source|link)\b[^>]*?\s(?:src|href|srcset)="([^"]+)"', html_text):
            tag = m.group(1)
            for url in re.split(r",\s*", m.group(2)):
                url = url.split(" ")[0]
                if url.startswith(("http://", "https://", "//")):
                    host = urlparse(url).hostname or ""
                    outside = (host not in LOAD_HOSTS.get(tag, ())) or not url.startswith("https://")
                    if outside and "canonical" not in m.group(0) and "og:" not in m.group(0):
                        problems.append(f"{rel}: loads from another site: {url}")
                elif url.startswith("/") and not exists(root, url):
                    problems.append(f"{rel}: missing file {url}")

        # a download link names the pop-up it opens (assets/js/site.js), which must be on the same page
        for key in sorted(set(re.findall(r'data-dl-dialog="([^"]+)"', html_text))):
            if f'<dialog class="ask dl-dialog" id="{key}"' not in html_text:
                problems.append(f"{rel}: the download pop-up {key} is missing")

        # where the links go
        for m in re.finditer(r'<a\b[^>]*?\shref="([^"]+)"', html_text):
            url = m.group(1)
            if url.startswith("/"):
                if not exists(root, url):
                    problems.append(f"{rel}: broken link {url}")
            elif url.startswith(("https://", "http://")):
                host = urlparse(url).hostname or ""
                if url.startswith("http://"):
                    problems.append(f"{rel}: link is not https: {url}")
                elif host not in LINK_HOSTS:
                    warnings.append(f"{rel}: links to {host}")
            elif not url.startswith(("#", "mailto:", site.data["deepLink"])):
                warnings.append(f"{rel}: unusual link {url}")

        weight = sum(size_of(root, u) for u in set(re.findall(r'(?:src|href)="(/assets/[^"]+)"', html_text)))
        if weight > PAGE_WEIGHT_WARN:
            warnings.append(f"{rel}: about {weight // 1000} KB of files before lazy pictures")

    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for name in filenames:
            path = os.path.join(dirpath, name)
            if os.path.splitext(name)[1] in TEXT_SUFFIXES:
                with open(path, "rb") as f:
                    if b"\r" in f.read():
                        problems.append(f"{os.path.relpath(path, root)}: CRLF line endings")

    private = private_words()
    if private:
        for path, html_text in written:
            low = html_text.lower()
            for word in private:
                if word in low:
                    problems.append(f"{path.relative_to(root).as_posix()}: contains a private word")

    for w in warnings:
        print("warning:", w)
    for p in problems:
        print("PROBLEM:", p)
    print("check:", "passed" if not problems else f"{len(problems)} problem(s)")
    return not problems


def exists(root, url):
    path = url.split("#")[0].split("?")[0]
    if not path or path == "/":
        return (root / "index.html").is_file()
    target = root / path.lstrip("/")
    return target.is_file() or (target / "index.html").is_file()


def size_of(root, url):
    target = root / url.split("?")[0].lstrip("/")
    return target.stat().st_size if target.is_file() else 0


def private_words():
    """Words that must never appear (names, private terms), given for one run only so the list is never saved here:
    SITE_PRIVATE_WORDS="word one,word two" python -I tools/build.py --check"""
    raw = os.environ.get("SITE_PRIVATE_WORDS", "")
    if not raw:
        print("warning: SITE_PRIVATE_WORDS not set, so the private word check was skipped")
    return [w.strip().lower() for w in raw.split(",") if w.strip()]
