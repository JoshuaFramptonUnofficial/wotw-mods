"""When a mod's page asks "Runs better with OpenRH"."""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import build  # noqa: E402


def listing(key, kind="overlay", **deps):
    return {"id": key, "kind": kind, "dependencies": [{"listingId": k, "required": v} for k, v in deps.items()]}


class BetterWithOpenrh(unittest.TestCase):
    def ask(self, main, *others):
        return build.better_with_openrh(main, {item["id"]: item for item in (main, *others)})

    def test_recommended_directly_or_through_an_add_on(self):
        openrh = listing("openrh")
        self.assertTrue(self.ask(listing("tripod", "mod", openrh=False), openrh))
        self.assertTrue(self.ask(listing("tripod", "mod", extras=False), listing("extras", openrh=True), openrh))

    def test_quiet_otherwise(self):
        openrh = listing("openrh")
        self.assertFalse(self.ask(listing("tripod", "mod"), openrh))
        self.assertFalse(self.ask(listing("tripod", "mod", openrh=True), openrh))
        self.assertFalse(self.ask(listing("tripod", "mod", reshade=False), listing("reshade"), openrh))
        self.assertFalse(self.ask(listing("tripod", "mod", openrh=False)))
        self.assertFalse(self.ask(listing("tripod", "mod", extras=False), openrh))
        self.assertFalse(self.ask(listing("pack", "pack", openrh=False), openrh))


if __name__ == "__main__":
    unittest.main()
