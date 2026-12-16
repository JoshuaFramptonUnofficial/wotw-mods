# wotwmods.download

The website for **Redline**, the mod launcher for The War of the Worlds: Red Horizon, from the creator of Project 05 Revive (**@framptonbtw**): https://wotwmods.download

## How the site is built
The pages are plain HTML built by a small Python script (standard library only):

- `src/layout.html` is the frame every page shares (header, footer); `src/pages/*.html` are the pages.
- `data/site.json` holds the links and the launcher's release facts. A value of `null` shows as "Soon".
- `data/mods/*.json` holds one file per mod listed on the Mods pages. `order` sorts the list; `redlineId` is the id Redline knows the mod by (the `wotwmods://mod/<id>` link); `openOnly: true` means the page offers "Open in Redline" and no download (only mods with a download link of their own, like Project 05 Revive, leave it out); `credits` and `license` fill the "Credits and license" fold.
- `data/site.json` `strip` lists the tiles of the sliding picture rows on the front page, in order (`mod` and which `shot`).
- `assets/img/shots/` holds the pictures of the launcher and the creator portal (`home`, `install`, `updates`, `reports`, `versions`, `portal`, and `game-versions` once that feature exists), each as `<name>-1600.jpg` and `<name>-800.jpg`. A missing one shows an amber placeholder and `--check` fails; the front page's glow comes from `home-800.jpg`. `assets/img/mods/<mod>/shot-N-1600.jpg` (and `-800`) are the mods' own pictures, 16:9.
- `tools/build.py` writes the finished pages into this folder, which is what GitHub Pages serves.

```
python -I tools/build.py            # build
python -I tools/build.py --check    # build and check before publishing
python -I -m http.server 8740 --bind 127.0.0.1   # look at it locally
```

The Inter font is under the SIL Open Font License (`assets/fonts/OFL.txt`).

Original game materials belong to their respective copyright owners. No ownership of those materials is claimed. Redline is a community project and is not made by or linked to FlipSwitch Games or Paramount.

Copyright and takedown requests: dmca@wotwmods.download
