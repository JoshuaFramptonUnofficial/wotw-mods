"""Tests for the catalogue sync and the site's merge of catalogue facts with editorial text.

    python -I -m unittest discover -s tools/tests

The signature material: the RFC 8032 test vector is hard-coded, and the envelope is the live catalogue of
19 Dec 2026 — public data, the same bytes https://api.wotwmods.download/catalogue serves (a WebP host's
public keys only; no secret is in this repository). Standard library only.
"""
import base64
import json
import pathlib
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import build
import catalogue_sync as sync
import mods_pages

ENVELOPE = (pathlib.Path(__file__).parent / "fixtures" / "catalogue-envelope.json").read_bytes()


def envelope_window():
    """A moment inside the fixture's server-key window, read from the envelope itself."""
    auth = sync.signature_of(ENVELOPE)["authorization"]
    return sync.rfc3339_seconds(auth["notBefore"], "notBefore") + 60


NOW = envelope_window()


def flip_byte(raw):
    """A different standard-base64 string of the same length, one bit of it turned."""
    broken = bytearray(base64.b64decode(raw, validate=True))
    broken[0] ^= 1
    return base64.b64encode(bytes(broken)).decode("ascii")


class SignatureTests(unittest.TestCase):
    def test_rfc8032_vector_1(self):
        # the verifier's self-test: the reference vector passes, another message is refused
        sync.self_test()

    def test_live_envelope_verifies(self):
        payload, info = sync.verify_envelope(ENVELOPE, now=NOW)
        self.assertEqual(payload["number"], 16)
        self.assertEqual(info["keyId"], "server-2026q4")
        kept = sync.normalise(payload)
        ids = [listing["id"] for listing in kept["listings"]]
        self.assertEqual(ids, sorted(ids))
        self.assertEqual(len(ids), 5)
        # a pack part comes with its pack: the payload has nine listings, five are not parts
        self.assertNotIn("ztmy-s.war-machine-1953", ids)
        self.assertNotIn("ztmy-s.correa-uberpod-horns", ids)

    def test_five_tampered_copies_are_refused(self):
        signature = sync.signature_of(ENVELOPE)
        master = signature["authorization"]["masterSignature"]
        payload_signature = signature["value"]
        master_flipped = flip_byte(master)
        payload_flipped = flip_byte(payload_signature)
        cases = (
            ("the catalogue number", ENVELOPE.replace(b'"number":16', b'"number":99')),
            ("a listing title", ENVELOPE.replace(b"Project 05 Revive", b"Project 05 Revived")),
            ("truncated", ENVELOPE[:-5]),
            ("a flipped master signature", ENVELOPE.replace(master.encode("ascii"), master_flipped.encode("ascii"))),
            ("a flipped payload signature", ENVELOPE.replace(payload_signature.encode("ascii"), payload_flipped.encode("ascii"))),
        )
        for label, broken in cases:
            with self.subTest(label):
                self.assertRaises(ValueError, sync.verify_envelope, broken, NOW)

    def test_lower_number_is_refused(self):
        self.assertRaises(ValueError, sync.verify_envelope, ENVELOPE, NOW, 17)


class StoredCatalogueTests(unittest.TestCase):
    def say(self, *_):
        pass

    def test_writes_deterministically_and_stays_when_unchanged(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            self.assertEqual(sync.update(root, ENVELOPE, now=NOW, say=self.say), 0)
            path = root / "data" / "catalogue.json"
            first = path.read_bytes()
            self.assertEqual(sync.update(root, ENVELOPE, now=NOW + 3600, say=self.say), 0)
            self.assertEqual(path.read_bytes(), first)  # a later fetch of the same catalogue writes nothing
            state = json.loads(first.decode("utf-8"))
            self.assertEqual(set(state), {"number", "generatedAt", "fetchedAt", "listings"})
            ids = [listing["id"] for listing in state["listings"]]
            self.assertEqual(ids, sorted(ids))
            self.assertEqual(set(state["listings"][0]),
                             {"id", "title", "creator", "kind", "category", "description", "license",
                              "donationLink", "pictures", "video", "dependencies", "parts", "versions"})
            self.assertEqual(set(state["listings"][0]["versions"][0]),
                             {"version", "date", "gameBuild", "notes", "pulled", "notWorkingOn"})

    def test_refuses_a_number_lower_than_stored_and_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            store = root / "data" / "catalogue.json"
            store.parent.mkdir()
            stored = json.dumps({"number": 17, "generatedAt": "", "fetchedAt": "", "listings": []})
            store.write_text(stored, encoding="utf-8")
            self.assertEqual(sync.update(root, ENVELOPE, now=NOW, say=self.say), 1)
            self.assertEqual(store.read_text(encoding="utf-8"), stored)

    def test_replaces_an_unreadable_store(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            store = root / "data" / "catalogue.json"
            store.parent.mkdir()
            store.write_bytes(b"{not json")
            self.assertEqual(sync.update(root, ENVELOPE, now=NOW, say=self.say), 0)
            self.assertEqual(json.loads(store.read_text(encoding="utf-8"))["number"], 16)

    def test_refuses_a_broken_envelope_and_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            store = root / "data" / "catalogue.json"
            self.assertEqual(sync.update(root, ENVELOPE[:-3], now=NOW, say=self.say), 1)
            self.assertFalse(store.exists())


def catalogue():
    """A small catalogue: two live listings, one of them with no editorial file."""
    return {"number": 7, "generatedAt": "2026-12-19T00:00:00Z", "listings": [
        {
            "id": "acme.alpha", "title": "Alpha", "creator": "Ace", "kind": "mod", "category": "tripod_skin",
            "description": "First paragraph of the catalogue words.\n\nSecond paragraph.",
            "license": "MIT", "donationLink": None,
            "pictures": ["https://files.wotwmods.download/pics/acme.alpha/1.webp"],
            "video": None, "dependencies": [], "parts": [],
            "versions": [
                {"version": "1.0.0", "date": "2026-12-01", "gameBuild": 1, "notes": "Catalogue note for 1.0.0.",
                 "pulled": None, "notWorkingOn": []},
                {"version": "1.1.0", "date": "2026-12-10", "gameBuild": 2, "notes": "Catalogue note for 1.1.0.",
                 "pulled": None, "notWorkingOn": []},
            ],
        },
        {
            "id": "acme.beta", "title": "Beta", "creator": "Bex", "kind": "tool", "category": "overlay",
            "description": "Beta's own catalogue words.", "license": None, "donationLink": None,
            "pictures": ["https://files.wotwmods.download/pics/acme.beta/1.webp"], "video": None,
            "dependencies": [], "parts": [],
            "versions": [{"version": "0.2.0", "date": "2026-12-05", "gameBuild": 1, "notes": "Early.",
                          "pulled": None, "notWorkingOn": []}],
        },
    ]}


def editorial():
    """An editorial file for Alpha (with a pre-launcher release) and one for a listing that is gone."""
    return [
        {
            "id": "alpha", "redlineId": "acme.alpha", "name": "Alpha (the site's own name)",
            "order": 2, "featured": True, "openOnly": True, "categories": ["Tripods"], "tagline": "Handwritten.",
            "summary": "The editorial summary.", "youtubeVideoId": None,
            "screenshots": [{"src": "/assets/img/mods/alpha/shot-1", "alt": "Alpha in play"}],
            "releases": [
                {"version": "1.1.0", "publishedAt": "2026-12-09", "platform": "Windows x64",
                 "downloadUrl": "https://github.com/acme/alpha/releases/download/v1.1.0/alpha.zip",
                 "changes": ["# Editorial", "The editorial notes win over the catalogue's."]},
                {"version": "0.9.0", "publishedAt": "2026-11-01", "gameBuild": "0",
                 "downloadUrl": "https://github.com/acme/alpha/releases/download/v0.9.0/alpha.zip",
                 "changes": ["Before the launcher."]},
            ],
            "credits": ["Made by Ace."], "license": "MIT, the full text.",
            "installation": ["One step."], "compatibility": ["Fine."], "knownIssues": ["One."],
            "saveNotes": ["Back up."],
        },
        {"id": "gone", "redlineId": "acme.gone", "name": "Gone", "kind": "mod",
         "screenshots": [{"src": "/assets/img/mods/gone/shot-1", "alt": "Gone"}],
         "releases": [{"version": "1.0.0", "publishedAt": "2026-01-01", "changes": ["Bye."]}]},
    ]


class MergeTests(unittest.TestCase):
    def setUp(self):
        self.mods, self.dropped = build.merge_mods(catalogue(), editorial())

    def by_id(self, mod_id):
        return next(mod for mod in self.mods if mod["id"] == mod_id)

    def test_facts_come_from_the_catalogue(self):
        alpha = self.by_id("alpha")
        self.assertEqual(alpha["name"], "Alpha")  # the catalogue title wins over the site's own
        self.assertEqual(alpha["creator"], "Ace")
        self.assertEqual(alpha["kind"], "mod")
        self.assertEqual(alpha["redlineId"], "acme.alpha")
        releases = alpha["releases"]
        self.assertEqual([rel["version"] for rel in releases], ["1.1.0", "1.0.0", "0.9.0"])  # newest first
        self.assertEqual(releases[0]["publishedAt"], "2026-12-10")  # the catalogue's date, not the editorial one
        self.assertEqual(releases[0]["gameBuild"], "2")
        self.assertEqual(releases[1]["changes"], ["Catalogue note for 1.0.0."])  # the catalogue's notes fill in

    def test_editorial_text_is_kept(self):
        alpha = self.by_id("alpha")
        for field in ("order", "featured", "categories", "tagline", "summary", "screenshots", "credits",
                      "license", "installation", "compatibility", "knownIssues", "saveNotes"):
            self.assertIsNotNone(alpha.get(field), field)
        self.assertEqual(alpha["releases"][0]["changes"], ["# Editorial", "The editorial notes win over the catalogue's."])
        self.assertEqual(alpha["releases"][0]["downloadUrl"],
                         "https://github.com/acme/alpha/releases/download/v1.1.0/alpha.zip")

    def test_history_from_before_the_launcher_is_kept(self):
        alpha = self.by_id("alpha")
        older = alpha["releases"][-1]
        self.assertEqual(older["version"], "0.9.0")
        self.assertEqual(older["publishedAt"], "2026-11-01")
        self.assertTrue(older["downloadUrl"].endswith("v0.9.0/alpha.zip"))

    def test_a_dead_editorial_entry_is_dropped(self):
        self.assertEqual([mod["id"] for mod in self.mods], ["alpha", "acme-beta"])
        self.assertEqual(self.dropped, ["gone"])

    def test_a_new_listing_is_generated_after_the_editorial_mods(self):
        beta = self.by_id("acme-beta")
        self.assertTrue(beta["generated"])
        self.assertEqual(beta["redlineId"], "acme.beta")
        self.assertEqual(beta["name"], "Beta")
        self.assertEqual(beta["summary"], "Beta's own catalogue words.")
        self.assertEqual(beta["categories"], ["Overlay"])  # a readable category for the chips
        self.assertEqual(beta["kind"], "tool")  # the kind chip says Tool; a category equal to it would be dropped
        self.assertTrue(beta["openOnly"])  # installs through Redline: no Download button of its own
        shot = beta["screenshots"][0]
        self.assertTrue(shot["remote"])
        self.assertEqual(shot["src"], "https://files.wotwmods.download/pics/acme.beta/1.webp")
        self.assertEqual(shot["alt"], "Beta screenshot 1")
        self.assertEqual(self.mods[-1]["id"], "acme-beta")  # ordered after the editorial mods

    def test_two_mods_cannot_want_one_page_folder(self):
        clash = editorial()
        clash[0]["id"] = "acme-beta"  # the slug the generated Beta would take
        self.assertRaises(ValueError, build.merge_mods, catalogue(), clash)


class PackPartAttributionTests(unittest.TestCase):
    def test_normalise_enriches_pack_parts_with_title_and_creator(self):
        payload = {
            "number": 20,
            "generatedAt": "2026-12-23T00:00:00Z",
            "listings": [
                {
                    "id": "05-faithful",
                    "title": "05 Faithful",
                    "creator": "Creator A",
                    "kind": "pack",
                    "category": "creature",
                    "description": "Pack.",
                    "parts": [
                        {"modId": "05-base", "required": True},
                        {"modId": "05-cyan-hud", "required": False},
                    ],
                    "versions": [{"version": "1.0.0", "date": "2026-12-23", "gameBuild": 1, "notes": ""}],
                },
                {
                    "id": "05-base",
                    "title": "05 Base Model",
                    "creator": "Creator A",
                    "kind": "mod",
                    "category": "creature",
                    "description": "Base.",
                    "packOnly": True,
                    "versions": [{"version": "1.0.0", "date": "2026-12-23", "gameBuild": 1, "notes": ""}],
                },
                {
                    "id": "05-cyan-hud",
                    "title": "Cyan HUD",
                    "creator": "ztmy",
                    "kind": "mod",
                    "category": "hud",
                    "description": "HUD.",
                    "versions": [{"version": "1.0.0", "date": "2026-12-23", "gameBuild": 1, "notes": ""}],
                },
            ],
        }
        state = sync.normalise(payload)
        pack = next(item for item in state["listings"] if item["id"] == "05-faithful")
        self.assertEqual(pack["parts"], [
            {"modId": "05-base", "required": True, "title": "05 Base Model", "creator": "Creator A"},
            {"modId": "05-cyan-hud", "required": False, "title": "Cyan HUD", "creator": "ztmy"},
        ])

    def test_pack_page_shows_cross_creator_attribution_and_skips_same_creator(self):
        mod = {
            "id": "05-faithful",
            "redlineId": "05-faithful",
            "name": "05 Faithful",
            "creator": "Creator A",
            "kind": "pack",
            "generated": True,
            "openOnly": True,
            "summary": "Pack summary.",
            "screenshots": [],
            "releases": [{"version": "1.0.0", "publishedAt": "2026-12-23", "changes": ["Initial."]}],
            "parts": [
                {"modId": "05-base", "title": "05 Base Model", "creator": "  creator a ", "required": True},
                {"modId": "05-cyan-hud", "title": "Cyan HUD", "creator": "ztmy & <friends>", "required": False},
            ],
        }
        site = type("FakeSite", (), {"data": {"deepLink": "redline://mod/"}})()
        _, body = mods_pages.mod_page(site, mod)
        self.assertIn("In this pack", body)
        self.assertIn("05 Base Model", body)
        self.assertIn("Cyan HUD", body)
        self.assertIn("by ztmy &amp; &lt;friends&gt;", body)
        self.assertNotIn("by creator a", body.lower())


class CreatorTests(unittest.TestCase):
    def test_line_and_page_name_everybody(self):
        self.assertEqual(build.creator_line({"creator": "A"}), "A")
        self.assertEqual(build.creator_line({"creator": "A", "coOwners": ["B"]}), "A & B")
        self.assertEqual(build.creator_line({"creator": "A", "coOwners": ["B", "C"]}), "A, B & C")
        self.assertEqual(mods_pages.creators_html({"creators": ["Ace", "<Bex>"]}),
                         "Creators: <strong>Ace</strong> &amp; <strong>&lt;Bex&gt;</strong>")
        self.assertEqual(mods_pages.creators_html({"creator": "Ace"}), "Creator: <strong>Ace</strong>")


class SourceUrlTests(unittest.TestCase):
    def test_normalise_passes_through_valid_source_url_and_rejects_disallowed_hosts(self):
        payload = {
            "number": 21,
            "generatedAt": "2026-12-24T00:00:00Z",
            "listings": [
                {
                    "id": "acme.oss",
                    "title": "OSS Mod",
                    "creator": "Ace",
                    "kind": "mod",
                    "category": "creature",
                    "description": "Open source.",
                    "sourceUrl": "https://github.com/acme/oss-mod",
                    "versions": [{"version": "1.0.0", "date": "2026-12-24", "gameBuild": 1, "notes": ""}],
                },
            ],
        }
        state = sync.normalise(payload)
        self.assertEqual(state["listings"][0]["sourceUrl"], "https://github.com/acme/oss-mod")

        for bad in [
            "http://github.com/acme/oss-mod",
            "https://evil.example/acme/oss-mod",
            "https://github.com/",
        ]:
            broken = json.loads(json.dumps(payload))
            broken["listings"][0]["sourceUrl"] = bad
            with self.subTest(bad):
                self.assertRaises(ValueError, sync.normalise, broken)

    def test_needs_redline_is_kept_checked_and_shown(self):
        cat = catalogue()
        cat["listings"][1]["needsRedline"] = "0.4.0"
        mods, _ = build.merge_mods(cat, editorial())
        by_id = {m["id"]: m for m in mods}
        self.assertEqual(by_id["acme-beta"]["needsRedline"], "0.4.0")
        self.assertNotIn("needsRedline", by_id["alpha"])
        site = type("FakeSite", (), {"data": {"deepLink": "redline://mod/"}})()
        _, body = mods_pages.mod_page(site, by_id["acme-beta"])
        self.assertIn("Installs through Redline 0.4.0 or newer", body)

        listing = {"id": "acme.loader", "title": "Loader", "creator": "Ace", "kind": "overlay", "category": "tool",
                   "description": "Loads.", "needsRedline": "0.4.0",
                   "versions": [{"version": "1.0.0", "date": "2026-12-24", "gameBuild": 1, "notes": ""}]}
        payload = {"schemaVersion": 1, "number": 21, "generatedAt": "2026-12-24T00:00:00Z", "listings": [listing]}
        self.assertEqual(sync.normalise(payload)["listings"][0]["needsRedline"], "0.4.0")
        listing["needsRedline"] = "newest"
        self.assertRaises(ValueError, sync.normalise, payload)

    def test_merge_and_mod_page_render_source_code_link_with_editorial_override(self):
        cat = catalogue()
        cat["listings"][0]["sourceUrl"] = "https://github.com/acme/alpha"
        cat["listings"][1]["sourceUrl"] = "https://codeberg.org/acme/beta"
        ed = editorial()
        mods, _ = build.merge_mods(cat, ed)
        by_id = {m["id"]: m for m in mods}
        self.assertEqual(by_id["alpha"]["sourceUrl"], "https://github.com/acme/alpha")
        self.assertEqual(by_id["acme-beta"]["sourceUrl"], "https://codeberg.org/acme/beta")

        # Editorial sourceUrl overrides the catalogue value when explicitly provided.
        ed[0]["sourceUrl"] = "https://gitlab.com/acme/alpha-mirror"
        mods_override, _ = build.merge_mods(cat, ed)
        by_id_override = {m["id"]: m for m in mods_override}
        self.assertEqual(by_id_override["alpha"]["sourceUrl"], "https://gitlab.com/acme/alpha-mirror")

        site = type("FakeSite", (), {"data": {"deepLink": "redline://mod/"}})()
        _, body = mods_pages.mod_page(site, by_id_override["alpha"])
        self.assertIn('href="https://gitlab.com/acme/alpha-mirror"', body)
        self.assertIn('rel="noopener noreferrer"', body)
        self.assertIn("Source code", body)

        # Without sourceUrl, no Source code link is rendered.
        no_source = dict(by_id["acme-beta"])
        no_source.pop("sourceUrl", None)
        _, body_none = mods_pages.mod_page(site, no_source)
        self.assertNotIn("Source code", body_none)

        # Unsafe sourceUrl fails build checks.
        bad_mod = dict(by_id["acme-beta"], sourceUrl="https://evil.example/repo")
        self.assertRaises(ValueError, mods_pages.check_generated, bad_mod)


class MetricsPingTests(unittest.TestCase):
    def test_mod_page_emits_clean_listing_id_hook_without_inline_script(self):
        cat = catalogue()
        ed = editorial()
        mods, _ = build.merge_mods(cat, ed)
        by_id = {m["id"]: m for m in mods}
        site = type("FakeSite", (), {"data": {"deepLink": "redline://mod/"}})()

        # Editorial mod uses its catalogue redlineId, not its shorter URL slug.
        _, alpha_body = mods_pages.mod_page(site, by_id["alpha"])
        self.assertIn('data-listing-id="acme.alpha"', alpha_body)
        self.assertIn('<script src="/assets/js/mods.js" defer></script>', alpha_body)
        self.assertNotIn("<script>", alpha_body)

        # Generated mod uses its catalogue redlineId too.
        _, beta_body = mods_pages.mod_page(site, by_id["acme-beta"])
        self.assertIn('data-listing-id="acme.beta"', beta_body)

        # The external script handles the privacy-friendly view ping with DNT + sessionStorage only.
        js_text = (ROOT / "assets" / "js" / "mods.js").read_text(encoding="utf-8")
        self.assertIn("https://api.wotwmods.download/metrics/ping", js_text)
        self.assertIn('"mod_view"', js_text)
        self.assertIn('"web"', js_text)
        self.assertIn("doNotTrack", js_text)
        self.assertIn("sessionStorage", js_text)
        self.assertNotIn("localStorage", js_text)
        self.assertNotIn("document.cookie", js_text)


if __name__ == "__main__":
    unittest.main()
