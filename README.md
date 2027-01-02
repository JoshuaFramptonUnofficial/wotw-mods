# wotwmods.download

The website for **Redline**, the mod launcher for The War of the Worlds: Red Horizon, from the creator of Project 05 Revive (**@framptonbtw**): https://wotwmods.download

## How the site is built
The pages are plain HTML built by a small Python script (standard library only):

- `src/layout.html` is the frame every page shares (header, footer); `src/pages/*.html` are the pages.
- The menu is `NAV` in `tools/build.py`: Mods, Make mods, Publish (OpenRH sits inside Make mods). On a phone it is the row of tabs under the header. `/make/` is where a new modder starts; `/openrh/` opens with one box for players and one for modders, then the guides.
- A download link carries `data-dl-dialog="<id>"`: the browser fetches the file and the pop-up with that id says what comes next (`Site.download_dialog` in `tools/build.py`, opened by `assets/js/site.js`). The help for a blocked file is written once, `BLOCKED_HELP`, for the pop-ups and the download page. On a phone the same links offer to send the page to the PC.
- `data/site.json` holds the links and the launcher's release facts. A value of `null` shows as "Soon". `modSdkUrl` (optional) is where the game's Mod SDK can be downloaded; `/make/` links to it when it is set.
- `data/catalogue.json` is the signed Redline catalogue the launcher itself reads (which mods exist, their titles, creators, kinds, versions with dates and game builds), kept in step by the sync below.
- `data/mods/*.json` hold one editorial file per mod that gets the site's own words. It is matched to a catalogue listing by `redlineId` (the id Redline knows the mod by, the `wotwmods://mod/<id>` link); a file whose `redlineId` is not in the catalogue is dropped, and a listing with no editorial file gets a generated card and page from the catalogue's own words and pictures, after the editorial mods. The fields: `id` (the page folder), `redlineId`, `order` (sort), `featured`, `openOnly: true` ("Open in Redline" only — only mods with a download link of their own, like Project 05 Revive, leave it out), `categories` (chips), `tagline`, `summary`, `screenshots` (`src` without the `-800`/`-1600.jpg` ending, `alt`, optional `credit`), `youtubeVideoId`, `releases` (`version`, optional `changes` lines — kept over the catalogue's notes when present — `downloadUrl` or `downloads` for Project 05 Revive's files, and `platform`; releases the catalogue does not know predate the launcher and are kept as previous versions), `installation`, `compatibility`, `knownIssues`, `saveNotes`, `credits`, `license`, and `hidden: true` to keep a mod off the site entirely.
- `data/site.json` `strip` lists the tiles of the sliding picture rows on the front page, in order (`mod` and which `shot`).
- `assets/img/shots/` holds the pictures of the launcher and the creator portal (`home`, `install`, `updates`, `reports`, `versions`, `portal`, and `game-versions` once that feature exists), each as `<name>-1600.jpg` and `<name>-800.jpg`. A missing one shows an amber placeholder and `--check` fails; the front page's glow comes from `home-800.jpg`. `assets/img/mods/<mod>/shot-N-1600.jpg` (and `-800`) are the mods' own pictures, 16:9.
- `tools/build.py` writes the finished pages into this folder, which is what GitHub Pages serves.

## The OpenRH guides
`/openrh/` is made from `data/openrh/`, which `tools/openrh_sync.py` takes out of the SDK package of OpenRH's newest release (`openrhRepo` in `data/site.json`; `null` until OpenRH is published). The guides are written in OpenRH's own repository, so change them there. To look at them before a release: `python -I tools/openrh_sync.py --file OpenRH-SDK-<version>.zip`, then build. Without `data/openrh/` the site has no such pages. The last step of the sync job turns red when Redline offers a newer OpenRH than the newest SDK is for.

## The catalogue sync
`tools/catalogue_sync.py` fetches https://api.wotwmods.download/catalogue, checks the signature and the catalogue number exactly as the launcher does, and rewrites `data/catalogue.json` (or reads a saved envelope with `--file <path>`). A failed check writes nothing and exits 1; an unchanged catalogue leaves the file alone and exits 0. `.github/workflows/catalogue-sync.yml` runs it every 30 minutes, rebuilds the site, and commits (`Catalogue <number>`) and pushes only when something changed. `data/mods/` and the built pages are then updated by hand or in the same commit.

```
python -I tools/catalogue_sync.py                   # fetch the live catalogue and update data/catalogue.json
python -I tools/build.py                            # build
python -I tools/build.py --check                    # build and check before publishing
python -I -m http.server 8740 --bind 127.0.0.1      # look at it locally
python -I -m unittest discover -s tools/tests       # the sync's and the merge's tests
```

The Inter font is under the SIL Open Font License (`assets/fonts/OFL.txt`).

Original game materials belong to their respective copyright owners. No ownership of those materials is claimed. Redline is a community project and is not made by or linked to FlipSwitch Games or Paramount.

Copyright and takedown requests: dmca@wotwmods.download
