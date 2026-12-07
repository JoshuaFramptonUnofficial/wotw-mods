(() => {
  // true shows the Project 05 Revive listing (2.2.1 current, 2.2.0 and 2.0.0 under previous versions); false shows the old 2005 Tripod page.
  const RELEASE_LIVE = true;

  const previous = {
    id: "2005-tripod",
    name: "2005 Tripod",
    author: "@framptonbtw",
    summary: "Original 2005 tripod model, vfx and sounds. Mod by @framptonbtw. Model credit: EldeBH and Flipswitch Games from a previous game build.",
    categories: ["Tripods", "Visuals", "Audio"],
    releases: [{
      version: "1.1.1",
      gameBuild: "26369083",
      platform: "Windows x64",
      publishedAt: "2026-11-04",
      downloadUrl: "https://github.com/JoshuaFramptonUnofficial/wotw-mods/releases/download/2005-tripod-v1.1.1/2005-Tripod-v1.1.1.zip",
      changes: [
        "Fixed floating and misaligned Uberpod beams. The five spotlights align with their lamps in AI and pilot control, and standard Tripod beams stay hidden in Uber mode."
      ]
    }, {
      version: "1.1.0",
      gameBuild: "26369083",
      platform: "Windows x64",
      publishedAt: "2026-11-04",
      downloadUrl: "https://github.com/JoshuaFramptonUnofficial/wotw-mods/releases/download/2005-tripod-v1.1.0/2005-Tripod-v1.1.0.zip",
      changes: [
        "Restored the original 2005 standard head and expanded Uberpod head. Fixed duplicate Uber head rendering.",
        "Aligned the standard Tripod’s three lamps and the Uberpod’s five lamps with their beams. Corrected headlight and spotlight brightness and restored the head side lighting.",
        "Restored the original 2005 death-ray sounds and beam material texture. Death-ray bursts now follow the duration of the 2005 recordings.",
        "Gave the Uberpod a distinct continuous engine loop based on the 2005 recording and restored the original horn distance falloff.",
        "Removed the inherited rear exhaust trail from both variants.",
        "Restored the original left cage tilt and corrected its resting alignment."
      ]
    }, {
      version: "1.0.1",
      gameBuild: "26369083",
      platform: "Windows x64",
      publishedAt: "2026-11-03",
      downloadUrl: "https://github.com/JoshuaFramptonUnofficial/wotw-mods/releases/download/2005-tripod-v1.0.1/2005-Tripod-v1.0.1.zip",
      changes: [
        "Original 2005 tripod model, vfx and sounds.",
        "Regular and Uber presentation with native gameplay.",
        "Stock probe retained."
      ]
    }],
    patches: [],
    youtubeVideoId: "Lv1O5m8T-Kk",
    screenshots: [
      { src: "./assets/wotw_screenshot1.webp", alt: "A tripod silhouetted against the bright sky, viewed from below." },
      { src: "./assets/wotw_screenshot2.webp", alt: "Close-up view of a tripod against a blue sky." },
      { src: "./assets/wotw_screenshot3.webp", alt: "Two tripods looming over a landscape at dusk." }
    ],
    installation: [
      "Close the game and back up your saves and mod settings. Move any older copy of this mod outside Mods.",
      "Extract the ZIP into the main game directory. The included Mods folder goes beside War of the Worlds.exe.",
      "Start the game and enable {name} in the main-menu Mods screen."
    ],
    compatibility: [
      "Requires Windows x64 and game build 26369083. Multiplayer players need the same game build, exact mod files and matching selections.",
      "Model credit: EldeBH and Flipswitch Games from a previous game build.",
      "This mod is not officially endorsed by the game or Paramount."
    ],
    knownIssues: [
      "Occasional client-side errors may occur when joining multiplayer. No visible gameplay problems were reported during testing.",
      "The original 2005 probe model is not included; the game uses its stock probe."
    ],
    saveNotes: [
      "A save requiring an older mod version may need that version reinstalled. Back up your saves and keep your previous mod package before updating.",
      "To remove the mod, disable it while disconnected, quit, then move its folder outside Mods. Saves requiring the mod will not load without it. Fresh worlds use the game's default Tripods."
    ]
  };

  // 2.0.0 and 2.2.0 stay as previous versions, 2.2.1 is the current one.
  const v200 = {
    version: "2.0.0",
    gameBuild: "26748874",
    platform: "Windows x64",
    publishedAt: "2026-11-20",
    downloadUrl: "https://github.com/JoshuaFramptonUnofficial/wotw-mods/releases/download/project-05-revive-v2.0.0/Project-05-Revive-v2.0.0.wotwmod",
    changes: [
      "Lightning-storm arrival and ground-rise sequence.",
      "Original drain needle, cages and tentacles.",
      "Original 2005 aliens with hatch emergence and crawling.",
      "2005 probe visuals.",
      "Original blue heat rays.",
      "2005 horn options (H)."
    ]
  };

  const v220 = {
    version: "2.2.0",
    gameBuild: "27174492",
    platform: "Windows x64",
    publishedAt: "2026-12-06",
    downloadUrl: "https://github.com/JoshuaFramptonUnofficial/wotw-mods/releases/download/project-05-revive-v2.2.0/Project-05-Revive-v2.2.0.wotwmod",
    // Two editions: the first one is the default in the download dropdown.
    downloads: [
      { label: "Project 05 Revive (main)", url: "https://github.com/JoshuaFramptonUnofficial/wotw-mods/releases/download/project-05-revive-v2.2.0/Project-05-Revive-v2.2.0.wotwmod" },
      { label: "Project 05 Revive - OG Movie Sounds", url: "https://github.com/JoshuaFramptonUnofficial/wotw-mods/releases/download/project-05-revive-v2.2.0/Project-05-Revive-OG-Movie-Sounds-v2.2.0.wotwmod" }
    ],
    editionsTitle: "Which one do I pick?",
    editions: [
      "Project 05 Revive (main): the mod's own sounds. Pick this one if you're not sure.",
      "Project 05 Revive - OG Movie Sounds: the same mod, but the tripods use the sounds from the 2005 movie: the horns, the rise horn and the blood spray.",
      "Both have the same fixes. Install only one of them, and everyone in a multiplayer game needs the same edition."
    ],
    // A line starting with "# " is shown as a small heading.
    changes: [
      "# New",
      "The storm before a tripod rises is much bigger, and it builds up before the first lightning hits.",
      "The ground cracks open into a deep hole and you can see the tripod coming up inside it, with dust and smoke round the edge. The hole closes up again a couple of minutes after the rise.",
      "The rising music is back.",
      "2005 tripods can now rise out of both lakes.",
      "Tripods don't always rise from the same spot anymore, and extra rises come with their own storm.",
      "The probe can now grab people inside houses with its tentacles.",
      "The probe's radar scan no longer runs on 2005 tripods.",
      "The alien's lunge now does damage.",
      "You can look around with Alt, and it snaps back when you let go.",
      "Thunder carries a lot further.",
      "Brighter spotlights at night in first person.",
      "No camera bob when playing as the alien.",
      "# Fixed",
      "The giant head that appeared on tripods after they rose, and the red cap on top of it. The frame drop after a rise is mostly gone too.",
      "The game freezing or slowing to a crawl when an Uberpod dies.",
      "The lag when you take control of a probe.",
      "Tentacle number keys now pick the right tentacle.",
      "The claw that lifts cars uses the correct tentacle type.",
      "The wrong footprints are gone.",
      "Uberpod: red lights gone, the lights don't look like solid cones in third person anymore, 2005 horns.",
      "Probe: looks smoother, right start-up sound, its hum follows it around, head sits at the right angle.",
      "Heat ray tubes, hip rods, cage figures and cage filling."
    ]
  };

  const next = {
    name: "Project 05 Revive",
    summary: "A mod for bringing back the original 2005 tripods from previous versions, completely overhauled to include all the features requested and more! Mod by @framptonbtw. Model credit: EldeBH and Flipswitch Games from a previous game build.",
    release: {
      version: "2.2.1",
      gameBuild: "27174492",
      platform: "Windows x64",
      publishedAt: "2026-12-07",
      downloadUrl: "https://github.com/JoshuaFramptonUnofficial/wotw-mods/releases/download/project-05-revive-v2.2.1/Project-05-Revive-v2.2.1.wotwmod",
      // Two editions: the first one is the default in the download dropdown.
      downloads: [
        { label: "Project 05 Revive (main)", url: "https://github.com/JoshuaFramptonUnofficial/wotw-mods/releases/download/project-05-revive-v2.2.1/Project-05-Revive-v2.2.1.wotwmod" },
        { label: "Project 05 Revive - OG Movie Sounds", url: "https://github.com/JoshuaFramptonUnofficial/wotw-mods/releases/download/project-05-revive-v2.2.1/Project-05-Revive-OG-Movie-Sounds-v2.2.1.wotwmod" }
      ],
      editionsTitle: "Which one do I pick?",
      editions: [
        "Project 05 Revive (main): the mod's own sounds. Pick this one if you're not sure.",
        "Project 05 Revive - OG Movie Sounds: the same mod, but the tripods use the sounds from the 2005 movie: the horns, the rise horn and the blood spray.",
        "Both have the same fixes. Install only one of them, and everyone in a multiplayer game needs the same edition."
      ],
      // A line starting with "# " is shown as a small heading.
      changes: [
        "# New in 2.2.1",
        "Tripods that rose could move or be piloted again. They walk after the rise, and the rise horn now sounds just before they start moving.",
        "The tripod's idle animation after the rise is a bit slower.",
        "# New since 2.0.0",
        "The storm before a tripod rises is much bigger, and it builds up before the first lightning hits.",
        "The ground cracks open into a deep hole and you can see the tripod coming up inside it, with dust and smoke round the edge. The hole closes up again a couple of minutes after the rise.",
        "The rising music is back.",
        "2005 tripods can now rise out of both lakes.",
        "Tripods don't always rise from the same spot anymore, and extra rises come with their own storm.",
        "The probe can now grab people inside houses with its tentacles.",
        "The probe's radar scan no longer runs on 2005 tripods.",
        "The alien's lunge now does damage.",
        "You can look around with Alt, and it snaps back when you let go.",
        "Thunder carries a lot further.",
        "Brighter spotlights at night in first person.",
        "No camera bob when playing as the alien.",
        "# Fixed",
        "The giant head that appeared on tripods after they rose, and the red cap on top of it. The frame drop after a rise is mostly gone too.",
        "The game freezing or slowing to a crawl when an Uberpod dies.",
        "The lag when you take control of a probe.",
        "Tentacle number keys now pick the right tentacle.",
        "The claw that lifts cars uses the correct tentacle type.",
        "The wrong footprints are gone.",
        "Uberpod: red lights gone, the lights don't look like solid cones in third person anymore, 2005 horns.",
        "Probe: looks smoother, right start-up sound, its hum follows it around, head sits at the right angle.",
        "Heat ray tubes, hip rods, cage figures and cage filling."
      ]
    },
    // Filled from assets/media.js (built from assets/revive). The previous video and screenshots are used while it's empty.
    youtubeVideoId: (window.WOTW_MEDIA || {}).youtubeVideoId || null,
    screenshots: ((window.WOTW_MEDIA || {}).screenshots || []).map(item => ({ ...item, credit: "@tripodzzzz" })),
    installation: [
      "Close the game and back up your saves. Move any older copy of this mod (either edition) out of the Mods folder.",
      "Put the downloaded .wotwmod file in the Mods folder: C:\\Users\\<you>\\AppData\\LocalLow\\FlipSwitch Games\\War of the Worlds\\Mods. Do not unzip it.",
      "Start the game and enable {name} in the main-menu Mods screen."
    ],
    compatibility: [
      "Requires Windows x64 and game build 26748874 or newer, tested on build 27174492. A future game update could break the mod, and support isn't guaranteed.",
      "Multiplayer doesn't work right now with any modded tripod, not just this one. Players who join can't see the tripods, only the host can. This is a bug in the game's own code from the latest update, not in the mod, and it has been reported to the developer.",
      "Model credit: EldeBH and Flipswitch Games from a previous game build.",
      "Screenshots by @tripodzzzz.",
      "This mod is not officially endorsed by the game or Paramount."
    ],
    knownIssues: [
      "Saves from older versions of this mod may not load, and saves moved between the two editions are untested.",
      "The probe camera can slip back into the head when reversing.",
      "The rising music ignores the Music volume slider.",
      "Aliens can come out of the hatch lifeless and climb on thin air.",
      "The 2005 tripod's rise is missing the earth and debris the game's own tripods throw off.",
      "Cars, lamp posts and buildings can still be left standing around the hole.",
      "The Shriek and Lunge icons overlap the Health bar when playing as the alien.",
      "The sky never goes fully overcast during the storm.",
      "Some PCs still freeze or lag near tripods, with or without this mod."
    ],
    saveNotes: previous.saveNotes
  };

  const mod = RELEASE_LIVE ? {
    ...previous,
    name: next.name,
    summary: next.summary,
    releases: [next.release, v220, v200, ...previous.releases],
    youtubeVideoId: next.youtubeVideoId || previous.youtubeVideoId,
    screenshots: next.screenshots.length ? next.screenshots : previous.screenshots,
    installation: next.installation,
    compatibility: next.compatibility,
    knownIssues: next.knownIssues,
    saveNotes: next.saveNotes
  } : previous;

  window.WOTW_MODS = {
    siteName: "Frampton’s WotW Mods",
    creator: "@framptonbtw",
    mods: [mod]
  };
})();
