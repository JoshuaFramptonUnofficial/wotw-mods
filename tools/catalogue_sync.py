"""Keeps data/catalogue.json in step with the Redline catalogue the launcher reads.

    python -I tools/catalogue_sync.py                  fetch the live catalogue, check it, write
    python -I tools/catalogue_sync.py --file <path>    read a saved envelope instead of fetching

The site's mod facts (which mods exist, their titles, creators, kinds, versions, dates, game builds and release
notes) come from https://api.wotwmods.download/catalogue, signed with Redline's quarterly server key under its
offline master key. This script checks the signature the way the launcher does (the public launcher repository,
src-tauri/src/catalogue), so a tampered, expired or stale copy is never written:

1. the built-in self-test (RFC 8032 test vector 1) passes, so a broken checker cannot say "valid";
2. the envelope has the exact shape the server writes: {"payload":{...},"signature":{...}} and one LF;
3. the master key has authorised the signing key, and the clock is inside that key's window;
4. the signing key's signature covers the payload text, byte for byte;
5. the payload is a catalogue the launcher reads: format 1, numbered 1 or more, and not numbered lower than
   the catalogue already in data/catalogue.json.

It then writes data/catalogue.json deterministically: number, generatedAt, fetchedAt and the listings sorted by
id, each with only what the site shows. A listing that is a part of a pack is left out: it comes with its pack.

Exit code 0 when the site is in step (the file written, or already current and left alone); a failed check exits
1 and writes nothing. Standard library only.
"""
import argparse
import base64
import datetime
import gzip
import hashlib
import json
import os
import pathlib
import re
import sys
import time
import urllib.parse
import urllib.request
import zlib

CATALOGUE_URL = "https://api.wotwmods.download/catalogue"
# The launcher's master public key (Ed25519, base64 of the 32 raw bytes): the key that authorises each quarterly server key.
MASTER_PUBLIC_KEY_B64 = "It1h9Q0wd3WFCuGCCUsEHfe1vWGt49Pr+1bm40vRvhY="
SERVER_KEY_AUTH_DOMAIN = "redline-server-key-v1"
MAX_SERVER_KEY_VALIDITY_SECS = 100 * 24 * 60 * 60
MAX_CATALOGUE_BYTES = 16 * 1024 * 1024
SCHEMA_VERSION = 1
ENVELOPE_PREFIX = '{"payload":'
SIGNATURE_MARKER = ',"signature":'
# The only place a picture or a video thumbnail of a listing comes from.
PICTURE_PREFIX = "https://files.wotwmods.download/pics/"
SOURCE_URL_HOSTS = ("github.com", "www.github.com", "gitlab.com", "www.gitlab.com", "codeberg.org")
KINDS = ("mod", "pack", "tool", "overlay")
LABEL_ORDER = ("featured", "testing", "updated")
PULLED_REASONS = (None, "unsafe", "removed")
YOUTUBE_RE = re.compile(r"^[A-Za-z0-9_-]{11}$")
RFC3339_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})[Tt](\d{2}):(\d{2}):(\d{2})(?:\.\d+)?(?:[Zz]|([+-])(\d{2}):(\d{2}))$")
EPOCH_ORDINAL = datetime.date(1970, 1, 1).toordinal()

ROOT = pathlib.Path(__file__).resolve().parents[1]
STORED = ROOT / "data" / "catalogue.json"
USER_AGENT = "wotwmods-download-site-sync/1.0"

# ---- Ed25519 (RFC 8032, the reference formulas) ----
P = 2 ** 255 - 19
Q = 2 ** 252 + 27742317777372353535851937790883648493
D = (-121665 * pow(121666, P - 2, P)) % P
I_SQRT = pow(2, (P - 1) // 4, P)


def _inv(x):
    return pow(x, P - 2, P)


def _xrecover(y, sign):
    """The x coordinate of the curve point with ordinate y whose low bit is `sign`."""
    xx = (y * y - 1) * _inv(D * y * y + 1) % P
    x = pow(xx, (P + 3) // 8, P)
    if (x * x - xx) % P != 0:
        x = x * I_SQRT % P
    if (x * x - xx) % P != 0:
        raise ValueError("not a curve point")
    if (x & 1) != sign:
        x = P - x
    return x


BY = 4 * _inv(5) % P
B = (_xrecover(BY, 0), BY, 1, 0)
B = (B[0], B[1], B[2], B[0] * BY % P)
IDENTITY = (0, 1, 1, 0)


def _add(p1, p2):
    x1, y1, z1, t1 = p1
    x2, y2, z2, t2 = p2
    a = (y1 - x1) * (y2 - x2) % P
    b = (y1 + x1) * (y2 + x2) % P
    c = 2 * t1 * t2 * D % P
    d = 2 * z1 * z2 % P
    e, f, g, h = b - a, d - c, d + c, b + a
    return (e * f % P, g * h % P, f * g % P, e * h % P)


def _mul(s, point):
    result = IDENTITY
    while s > 0:
        if s & 1:
            result = _add(result, point)
        point = _add(point, point)
        s >>= 1
    return result


def _decompress(raw):
    if len(raw) != 32:
        raise ValueError("a point is 32 bytes")
    y = int.from_bytes(raw, "little")
    sign = y >> 255
    y %= 1 << 255
    x = _xrecover(y, sign)
    return (x, y, 1, x * y % P)


def _compress(point):
    zinv = _inv(point[2])
    return (point[0] * zinv % P, point[1] * zinv % P)


def ed25519_verify(public, message, signature):
    """True when `signature` (64 bytes) is a valid Ed25519 signature of `message` under `public` (32 bytes)."""
    if len(public) != 32 or len(signature) != 64:
        return False
    try:
        r_point = _decompress(signature[:32])
        a_point = _decompress(public)
    except ValueError:
        return False
    s = int.from_bytes(signature[32:], "little")
    if s >= Q:
        return False
    h = int.from_bytes(hashlib.sha512(signature[:32] + public + message).digest(), "little") % Q
    return _compress(_mul(s, B)) == _compress(_add(r_point, _mul(h, a_point)))


def self_test():
    # RFC 8032, section 7.1, test vector 1 (empty message).
    public = bytes.fromhex("d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a")
    signature = bytes.fromhex(
        "e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e06522490155"
        "5fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b")
    if not ed25519_verify(public, b"", signature):
        raise SystemExit("self-test failed: the checker rejected RFC 8032 test vector 1")
    if ed25519_verify(public, b"x", signature):
        raise SystemExit("self-test failed: the checker accepted a signature of another message")


# ---- the envelope, exactly as the server writes it ----

def find_payload_end(text):
    position = len(ENVELOPE_PREFIX)
    if position >= len(text) or text[position] != "{":
        raise ValueError("the payload must be a JSON object")
    depth = 0
    in_string = False
    escaped = False
    while position < len(text):
        char = text[position]
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
        elif char == '"':
            in_string = True
        elif char in "{[":
            depth += 1
        elif char in "}]":
            depth -= 1
            if depth == 0:
                return position + 1
        position += 1
    raise ValueError("could not find the end of the payload")


def _no_duplicates(pairs):
    seen = set()
    for key, _ in pairs:
        if key in seen:
            raise ValueError(f"duplicate key {key!r}")
        seen.add(key)
    return dict(pairs)


def _not_json(name):
    raise ValueError(f"{name} is not JSON")


def strict_json(text):
    """JSON the way the launcher reads it: no duplicate key, no NaN or Infinity."""
    return json.loads(text, object_pairs_hook=_no_duplicates, parse_constant=_not_json)


def b64(raw, length):
    if not isinstance(raw, str):
        raise ValueError("not a string")
    try:
        decoded = base64.b64decode(raw, validate=True)
    except (ValueError, TypeError) as error:
        raise ValueError("not base64") from error
    if len(decoded) != length or base64.b64encode(decoded).decode("ascii") != raw:
        raise ValueError("not standard base64 of the right length")
    return decoded


def split_envelope(data):
    """(payload_text, signature_object) of an envelope's bytes, or ValueError."""
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as error:
        raise ValueError("not UTF-8") from error
    if "\r" in text:
        raise ValueError("contains CR")
    if not text.endswith("\n") or text.endswith("\n\n"):
        raise ValueError("must end with exactly one LF")
    if not text.startswith(ENVELOPE_PREFIX):
        raise ValueError("must start with the envelope prefix")
    end = find_payload_end(text)
    payload_text = text[len(ENVELOPE_PREFIX):end]
    trailer = text[end:]
    if not trailer.startswith(SIGNATURE_MARKER) or not trailer.endswith("}\n"):
        raise ValueError("bad trailer")
    signature = strict_json(trailer[len(SIGNATURE_MARKER):-2])
    if not isinstance(signature, dict) or set(signature) - {"keyId", "value", "authorization"}:
        raise ValueError("bad signature object")
    if not isinstance(signature.get("keyId"), str) or not signature["keyId"].strip():
        raise ValueError("bad keyId")
    b64(signature.get("value"), 64)
    auth = signature.get("authorization")
    if auth is not None:
        if not isinstance(auth, dict) or set(auth) - {"keyId", "publicKey", "notBefore", "notAfter", "masterSignature"}:
            raise ValueError("bad authorization")
        if auth["keyId"] != signature["keyId"]:
            raise ValueError("authorization names another key")
        b64(auth["publicKey"], 32)
        b64(auth["masterSignature"], 64)
    return payload_text, signature


def signature_of(data):
    """The envelope's signature object (checked, not verified)."""
    return split_envelope(data)[1]


def rfc3339_seconds(text, where):
    """Seconds since the epoch of an RFC 3339 time such as 2026-12-18T00:27:40Z (the launcher's reading of it)."""
    match = RFC3339_RE.match(text.strip()) if isinstance(text, str) else None
    if not match:
        raise ValueError(f"{where} is not an RFC 3339 time: {text!r}")
    year, month, day, hour, minute, second = (int(match.group(i)) for i in range(1, 7))
    if hour > 23 or minute > 59 or second > 60:
        raise ValueError(f"{where} is not a real time: {text!r}")
    try:
        days = datetime.date(year, month, day).toordinal() - EPOCH_ORDINAL
    except ValueError as error:
        raise ValueError(f"{where} is not a real date: {text!r}") from error
    seconds = days * 86400 + hour * 3600 + minute * 60 + min(second, 59)
    if match.group(7):
        offset_hours, offset_minutes = int(match.group(8)), int(match.group(9))
        if offset_hours > 23 or offset_minutes > 59:
            raise ValueError(f"{where} has a bad time zone: {text!r}")
        seconds -= (offset_hours * 3600 + offset_minutes * 60) * (1 if match.group(7) == "+" else -1)
    return seconds


def verify_envelope(data, now=None, min_number=None, master_public_key_b64=MASTER_PUBLIC_KEY_B64):
    """(payload, info) or ValueError, after the launcher's checks: the master key's authorisation of the server key
    and its window, the payload signature, the catalogue format and its number against `min_number`."""
    payload_text, signature = split_envelope(data)
    auth = signature.get("authorization")
    if auth is None:
        raise ValueError("no server-key authorization: only the launcher's development keys sign without one")
    not_before = rfc3339_seconds(auth["notBefore"], "notBefore")
    not_after = rfc3339_seconds(auth["notAfter"], "notAfter")
    if not_before > not_after:
        raise ValueError("the server key's window is inverted")
    if not_after - not_before > MAX_SERVER_KEY_VALIDITY_SECS:
        raise ValueError("the server key's window is longer than 100 days")
    moment = time.time() if now is None else now
    if moment < not_before:
        raise ValueError(f"the server key {signature['keyId']} is not valid until {auth['notBefore']}")
    if moment > not_after:
        raise ValueError(f"the server key {signature['keyId']} expired at {auth['notAfter']}")
    master = b64(master_public_key_b64, 32)
    message = f"{SERVER_KEY_AUTH_DOMAIN}\n{auth['keyId']}\n{auth['publicKey']}\n{auth['notBefore']}\n{auth['notAfter']}".encode("utf-8")
    if not ed25519_verify(master, message, b64(auth["masterSignature"], 64)):
        raise ValueError("the master key did not authorise this server key")
    server = b64(auth["publicKey"], 32)
    if not ed25519_verify(server, payload_text.encode("utf-8"), b64(signature["value"], 64)):
        raise ValueError("the payload signature is not valid")
    payload = strict_json(payload_text)
    if not isinstance(payload, dict):
        raise ValueError("the payload must be a JSON object")
    if payload.get("schemaVersion") != SCHEMA_VERSION or isinstance(payload.get("schemaVersion"), bool):
        raise ValueError(f"not a catalogue of format {SCHEMA_VERSION}: got {payload.get('schemaVersion')!r}")
    number = payload.get("number")
    if isinstance(number, bool) or not isinstance(number, int) or number < 1:
        raise ValueError(f"the catalogue number must be 1 or more, got {number!r}")
    if min_number is not None and number < min_number:
        raise ValueError(f"the catalogue number {number} is lower than the stored {min_number}")
    return payload, {"keyId": signature["keyId"], "notBefore": auth["notBefore"], "notAfter": auth["notAfter"]}


# ---- the stored form ----

def _text(value, where, default=None):
    if value is None:
        return default
    if not isinstance(value, str):
        raise ValueError(f"{where}: expected text, got {type(value).__name__}")
    return value


def _whole(value, where):
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{where}: expected a whole number, got {value!r}")
    return value


def _links(raw, key, where):
    out = []
    for item in raw or []:
        if not isinstance(item, dict):
            raise ValueError(f"{where}: each entry of {key} must be an object")
        out.append({key: _text(item.get(key), f"{where}: {key}", ""), "required": item.get("required") is True})
    return out


def catalogue_picture(url):
    """True for a picture address the site may load: a WebP in the catalogue's pictures folder."""
    return (isinstance(url, str) and url.startswith(PICTURE_PREFIX) and url.endswith(".webp")
            and len(url) > len(PICTURE_PREFIX) + 5 and ".." not in url
            and not any(c.isspace() or ord(c) < 32 or ord(c) == 127 or c in "?#\\" for c in url))


def source_url_valid(url):
    """True for an allowlisted https:// source repository address (GitHub, GitLab, Codeberg)."""
    if not isinstance(url, str) or not url or len(url) > 500 or ".." in url:
        return False
    if any(c.isspace() or ord(c) < 32 or ord(c) == 127 or c in '\\"\'<>`' for c in url):
        return False
    parts = urllib.parse.urlsplit(url)
    if parts.scheme != "https" or parts.username is not None or parts.password is not None or parts.port is not None:
        return False
    if (parts.hostname or "").lower() not in SOURCE_URL_HOSTS:
        return False
    return len(parts.path) > 1 and ".." not in parts.path


def normalise_listing(raw):
    """One listing of the payload in the stored form. ValueError when a field the site shows is missing or of the wrong kind."""
    if not isinstance(raw, dict):
        raise ValueError(f"a listing is not a JSON object: {raw!r}")
    listing_id = _text(raw.get("id"), "a listing: id", "")
    if not listing_id or len(listing_id) > 96 or any(ord(c) < 33 or ord(c) > 126 for c in listing_id):
        raise ValueError(f"bad listing id {listing_id!r}")
    where = f"listing {listing_id}"
    kind = raw.get("kind")
    if kind not in KINDS:
        raise ValueError(f"{where}: kind must be one of {', '.join(KINDS)}, got {kind!r}")
    pictures = raw.get("screenshots")
    if pictures is None:
        pictures = []
    if not isinstance(pictures, list):
        raise ValueError(f"{where}: screenshots must be a list")
    video = raw.get("video")
    youtube_id = None
    if video is not None:
        if not isinstance(video, dict) or not isinstance(video.get("youtubeId"), str) or not YOUTUBE_RE.match(video["youtubeId"]):
            raise ValueError(f"{where}: video.youtubeId is not 11 characters of letters, digits, - and _")
        youtube_id = video["youtubeId"]
    pack_only = raw.get("packOnly")
    if pack_only is not None and not isinstance(pack_only, bool):
        raise ValueError(f"{where}: packOnly must be true or false")
    raw_labels = raw.get("labels")
    if raw_labels is not None:
        if not isinstance(raw_labels, list) or not all(isinstance(x, str) and x.strip() for x in raw_labels):
            raise ValueError(f"{where}: labels must be a list of non-empty strings")
    raw_testing = raw.get("testing")
    if raw_testing is not None and not isinstance(raw_testing, bool):
        raise ValueError(f"{where}: testing must be true or false")
    label_set = {x.strip().lower() for x in (raw_labels or [])}
    if raw_testing is True:
        label_set.add("testing")
    ordered_labels = [lbl for lbl in LABEL_ORDER if lbl in label_set]
    ordered_labels += sorted(lbl for lbl in label_set if lbl not in LABEL_ORDER)
    versions = []
    for version in raw.get("versions") or []:
        if not isinstance(version, dict):
            raise ValueError(f"{where}: each version must be an object")
        name = _text(version.get("version"), f"{where}: version", "")
        if not name:
            raise ValueError(f"{where}: a version has no number")
        vwhere = f"{where} {name}"
        day = _text(version.get("date"), f"{vwhere}: date", "")
        try:
            datetime.date.fromisoformat(day)
        except ValueError:
            raise ValueError(f"{vwhere}: date must be YYYY-MM-DD, got {day!r}") from None
        if version.get("pulled") not in PULLED_REASONS:
            raise ValueError(f"{vwhere}: pulled must be null, \"unsafe\" or \"removed\", got {version.get('pulled')!r}")
        versions.append({
            "version": name, "date": day,
            "gameBuild": _whole(version.get("gameBuild"), f"{vwhere}: gameBuild"),
            "notes": _text(version.get("notes"), f"{vwhere}: notes", ""),
            "pulled": version.get("pulled"),
            "notWorkingOn": [_whole(b, f"{vwhere}: notWorkingOn") for b in (version.get("notWorkingOn") or [])],
        })
    source_url = _text(raw.get("sourceUrl"), f"{where}: sourceUrl")
    if source_url is not None:
        if not source_url_valid(source_url):
            raise ValueError(f"{where}: sourceUrl must be an https:// URL on github.com, gitlab.com or codeberg.org")
    out = {
        "id": listing_id,
        "title": _text(raw.get("title"), f"{where}: title", ""),
        "creator": _text(raw.get("creator"), f"{where}: creator", ""),
        "kind": kind,
        "category": _text(raw.get("category"), f"{where}: category", ""),
        "description": _text(raw.get("description"), f"{where}: description", ""),
        "license": _text(raw.get("license"), f"{where}: license"),
        "donationLink": _text(raw.get("donationLink"), f"{where}: donationLink"),
        "pictures": [url for url in pictures if catalogue_picture(url)],
        "video": youtube_id,
        "dependencies": _links(raw.get("dependencies"), "listingId", f"{where}: dependencies"),
        "parts": _links(raw.get("parts"), "modId", f"{where}: parts"),
        "versions": versions,
        "packOnly": pack_only is True,
    }
    if source_url:
        out["sourceUrl"] = source_url
    co_owners = [name for name in (_text(n, f"{where}: coOwners") for n in raw.get("coOwners") or []) if name]
    if co_owners:
        out["coOwners"] = co_owners
    needs_redline = _text(raw.get("needsRedline"), f"{where}: needsRedline")
    if needs_redline is not None:
        if not re.fullmatch(r"[0-9]{1,4}(\.[0-9]{1,4}){2}", needs_redline):
            raise ValueError(f"{where}: needsRedline must be a version like 0.4.0")
        out["needsRedline"] = needs_redline
    if ordered_labels:
        out["labels"] = ordered_labels
    return out


def normalise(payload):
    """The stored form of a verified payload: number, generatedAt and the listings sorted by id, pack parts left out."""
    listings = payload.get("listings")
    if not isinstance(listings, list):
        raise ValueError("the catalogue has no listings")
    all_normalised = [normalise_listing(raw) for raw in listings]
    by_id = {listing["id"]: listing for listing in all_normalised}
    if len(by_id) != len(all_normalised):
        raise ValueError("two listings with the same id")
    # The hidden part of a mod (an overlay that is never shown) goes too, but what it needs stays with
    # the mod: that is how a page knows that the mod runs better with OpenRH.
    hidden = {listing["id"]: [need["listingId"] for need in listing["dependencies"] if need["required"]]
              for listing in all_normalised if listing["packOnly"] and listing["kind"] == "overlay"}
    kept = []
    for listing in all_normalised:
        if listing.pop("packOnly"):
            continue
        for link in [link for link in listing["dependencies"] if link["listingId"] in hidden]:
            listing["dependencies"].remove(link)
            known = {other["listingId"] for other in listing["dependencies"]}
            listing["dependencies"] += [{"listingId": need, "required": False}
                                        for need in hidden[link["listingId"]] if need not in known]
        if listing["parts"]:
            enriched_parts = []
            for part in listing["parts"]:
                target = by_id.get(part["modId"])
                item = {"modId": part["modId"], "required": part["required"]}
                if target:
                    if target.get("title"):
                        item["title"] = target["title"]
                    if target.get("creator"):
                        item["creator"] = target["creator"]
                enriched_parts.append(item)
            listing["parts"] = enriched_parts
        kept.append(listing)
    kept.sort(key=lambda listing: listing["id"])
    return {"number": payload["number"], "generatedAt": _text(payload.get("generatedAt"), "generatedAt", ""),
            "listings": kept}


def state_bytes(state):
    return (json.dumps(state, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def same_catalogue(stored, state):
    return all(stored.get(key) == state.get(key) for key in ("number", "generatedAt", "listings"))


def iso(seconds):
    return datetime.datetime.fromtimestamp(seconds, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def write_atomic(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_bytes(data)
    os.replace(temporary, path)


def read_stored(path, say):
    """The catalogue already in the file, None when there is none or it cannot be read."""
    if not path.is_file():
        return None
    try:
        stored = json.loads(path.read_bytes().decode("utf-8"))
    except (OSError, ValueError):
        say(f"{path} could not be read, so it is replaced")
        return None
    return stored if isinstance(stored, dict) else None


def update(root, data, now=None, say=print):
    """Checks an envelope's bytes and brings `<root>/data/catalogue.json` in step with them. 0 when the site is in step,
    1 when the catalogue was refused or could not be read (and nothing was written)."""
    path = pathlib.Path(root) / "data" / "catalogue.json"
    moment = time.time() if now is None else now
    try:
        stored = read_stored(path, say)
        payload, info = verify_envelope(data, now=moment, min_number=stored.get("number") if stored else None)
        state = normalise(payload)
    except ValueError as error:
        say(f"refused: {error}")
        return 1
    if stored and same_catalogue(stored, state):
        say(f"catalogue {state['number']}: unchanged, {len(state['listings'])} listings, {path.name} left as it is")
        return 0
    parts = sum(1 for listing in payload["listings"] if isinstance(listing, dict) and listing.get("packOnly") is True)
    state = {"number": state["number"], "generatedAt": state["generatedAt"], "fetchedAt": iso(moment),
             "listings": state["listings"]}
    try:
        write_atomic(path, state_bytes(state))
    except OSError as error:
        say(f"could not write {path}: {error}")
        return 1
    left = f", {parts} pack part{'s' if parts != 1 else ''} left out" if parts else ""
    say(f"catalogue {state['number']} (generated {state['generatedAt']}, key {info['keyId']}): wrote "
        f"{path.relative_to(pathlib.Path(root)).as_posix()} with {len(state['listings'])} listings{left}")
    return 0


def fetch(url=CATALOGUE_URL, timeout=30):
    """The live catalogue's bytes."""
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json",
                                                   "Accept-Encoding": "identity"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        if not response.geturl().startswith("https://"):
            raise ValueError("the catalogue did not come over https")
        data = response.read(MAX_CATALOGUE_BYTES + 1)
        encoding = (response.headers.get("Content-Encoding") or "").strip().lower()
    if len(data) > MAX_CATALOGUE_BYTES:
        raise ValueError("the catalogue is larger than 16 MiB")
    if encoding == "gzip":
        return gzip.decompress(data)
    if encoding == "deflate":
        return zlib.decompress(data)
    return data


def main(argv=None):
    parser = argparse.ArgumentParser(description="Keeps data/catalogue.json in step with the Redline catalogue.")
    parser.add_argument("--file", metavar="PATH", help="read the catalogue envelope from this file instead of fetching it")
    args = parser.parse_args(argv)
    self_test()
    try:
        data = pathlib.Path(args.file).read_bytes() if args.file else fetch()
    except (OSError, ValueError) as error:
        print(f"could not get the catalogue: {error}")
        return 1
    return update(ROOT, data)


if __name__ == "__main__":
    sys.exit(main())
