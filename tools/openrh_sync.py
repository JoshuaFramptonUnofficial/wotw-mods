#!/usr/bin/env python3
"""Bring the OpenRH guides on the site in step with OpenRH's newest release.

    python -I tools/openrh_sync.py                 # the newest release on GitHub ("openrhRepo" in data/site.json)
    python -I tools/openrh_sync.py --keeps-up      # fail when players get a newer OpenRH than the guides are for
    python -I tools/openrh_sync.py --file SDK.zip  # an SDK package on this PC, to look at the pages before a release

The guides come out of OpenRH-SDK-<version>.zip, so the site, the package and the released code always
belong together. The repository may have releases of other programs too. While "openrhRepo" is null, nothing is fetched. A failed check writes nothing and exits 1.
"""
import argparse
import hashlib
import io
import json
import re
import sys
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TARGET = ROOT / "data" / "openrh"
NAME = re.compile(r"OpenRH-SDK-(\d+\.\d+\.\d+)\.zip")
GUIDE = re.compile(r"docs/([a-z0-9-]+|README)\.md")
MAX_PACKAGE = 20_000_000
MAX_GUIDE = 1_000_000


def fetch(url, limit):
    request = urllib.request.Request(url, headers={"User-Agent": "wotwmods-site", "Accept": "application/vnd.github+json, */*"})
    with urllib.request.urlopen(request, timeout=30) as response:
        data = response.read(limit + 1)
    if len(data) > limit:
        raise ValueError(f"{url} is larger than {limit} bytes")
    return data


def number(version):
    return tuple(map(int, version.split(".")))


def pick(releases):
    """The SDK package with the highest version among the public releases."""
    found = [(number(NAME.fullmatch(a["name"])[1]), a) for r in releases if not r["draft"] and not r["prerelease"]
             for a in r["assets"] if NAME.fullmatch(a["name"])]
    if not found:
        raise ValueError("no release has an SDK package")
    return max(found, key=lambda f: f[0])[1]


def newest(repo):
    asset = pick(json.loads(fetch(f"https://api.github.com/repos/{repo}/releases?per_page=100", 20_000_000)))
    url = asset["browser_download_url"]
    if not url.startswith(f"https://github.com/{repo}/releases/download/"):
        raise ValueError(f"unexpected download address {url}")
    data = fetch(url, MAX_PACKAGE)
    if asset.get("digest") != "sha256:" + hashlib.sha256(data).hexdigest():
        raise ValueError("the SDK package does not match the checksum GitHub states")
    return asset["name"], url, data


def read_package(name, url, data):
    """The files for data/openrh/: the guides, and the facts about the package."""
    version = NAME.fullmatch(name)
    if not version:
        raise ValueError(f"{name} is not called OpenRH-SDK-<version>.zip")
    files = {}
    with zipfile.ZipFile(io.BytesIO(data)) as package:
        for entry in package.infolist():
            guide = GUIDE.fullmatch(entry.filename)
            if guide and entry.file_size <= MAX_GUIDE:
                files[f"{guide[1]}.md"] = package.read(entry).decode("utf-8").replace("\r\n", "\n")
    if "README.md" not in files:
        raise ValueError(f"{name} has no guides")
    facts = {"version": version[1], "sdkUrl": url, "size": len(data), "sha256": hashlib.sha256(data).hexdigest()}
    files["release.json"] = json.dumps(facts, indent=2) + "\n"
    return files


def behind(catalogue, facts):
    """What is wrong when Redline offers players a newer OpenRH than the site has guides for, or None."""
    listing = next((x for x in catalogue.get("listings", []) if x["id"] == "openrh"), None)
    versions = [v["version"] for v in (listing or {}).get("versions", []) if not v.get("pulled") and re.fullmatch(r"\d+\.\d+\.\d+", v["version"])]
    if not versions:
        return None
    offered, known = max(versions, key=number), facts.get("version")
    if known and number(known) >= number(offered):
        return None
    return f"Redline offers OpenRH {offered}, but the newest SDK is {known or 'missing'}. Publish the SDK of {offered}."


def save(files, target=TARGET):
    """Writes what changed and takes away guides that are gone. True when anything changed."""
    old = {p.name: p.read_text(encoding="utf-8") for p in target.glob("*")} if target.is_dir() else {}
    if old == files:
        return False
    target.mkdir(parents=True, exist_ok=True)
    for name in old.keys() - files.keys():
        (target / name).unlink()
    for name, text in files.items():
        (target / name).write_bytes(text.encode("utf-8"))
    return True


def main():
    parser = argparse.ArgumentParser(description="Update the OpenRH guides.")
    parser.add_argument("--file", type=Path, help="an SDK package on this PC")
    parser.add_argument("--keeps-up", action="store_true", help="only compare with the catalogue")
    args = parser.parse_args()
    if args.keeps_up:
        facts = TARGET / "release.json"
        problem = behind(json.loads((ROOT / "data" / "catalogue.json").read_text(encoding="utf-8")),
                         json.loads(facts.read_text(encoding="utf-8")) if facts.is_file() else {})
        print(problem or "The OpenRH guides keep up with OpenRH.")
        return 1 if problem else 0
    try:
        if args.file:
            package = args.file.name, None, args.file.read_bytes()
        else:
            repo = json.loads((ROOT / "data" / "site.json").read_text(encoding="utf-8")).get("openrhRepo")
            if not repo:
                print("OpenRH is not published yet: nothing to do.")
                return 0
            package = newest(repo)
        # Read the guides as pages first: a guide the site cannot show must not replace one it can.
        files = read_package(*package)
        import openrh_pages
        openrh_pages.convert_all(files)
    except Exception as error:
        print(f"The OpenRH guides were left as they are: {error}")
        return 1
    print("The OpenRH guides changed." if save(files) else "The OpenRH guides are up to date.")
    return 0


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    sys.exit(main())
