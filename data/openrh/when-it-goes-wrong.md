# When it goes wrong

## Where to look

1. **The overlay's page *Mods*** lists every OpenRH mod, why one is not running, and how much time each takes.
2. **The log** is `MelonLoader/Latest.log` in the game folder. Redline shows it on its OpenRH page. What you write with `IRhLogger` (`Info`, `Warn`, `Error`) is there under your mod's name.
3. **`OpenRH/last-session.json`** has the Steam build, all mods and the state of every patch. `context.Loaded` (`IRhLoadedMods`) gives your code the same list of mods.

## What you may see

| What | Why |
| --- | --- |
| The mod is not on the page *Mods* | The DLL is not in `Mods/OpenRH/`, or no class in it has `OpenRhModule` above it |
| `Dormant` | The `.wotwmod` it belongs to is switched off |
| `IncompatibleVersion` | It was built with a newer OpenRH. Update OpenRH, or see below |
| `Error` | `OnInitialize` failed. The log has the details. Events and timers the mod had already started stay silent |
| `Disabled` | The player switched it off, or OpenRH left it out (see below) |
| `DisabledMissingType`, `DisabledMissingMethod` | The game has no such class or method (any more). See [After a game update](after-a-game-update.md) |
| `DisabledAmbiguousMethod` | Several methods have that name. Add `ParameterTypeNames` |
| `Patch signature mismatch` | A parameter of your patch does not exist in the game's method, or has another type |
| `Applied`, but nothing happens | The game does not call that method. See [Finding the right method](changing-the-game.md) |
| The game closes without a message | Usually an object of the game was used after the game removed it. Compare it with null first |

## An older OpenRH

A mod asks for at least the version of OpenRH it was built with, normally the one you have installed; `RequiresOpenRhAttribute` holds the number and OpenRH compares it with `OpenRhVersion`. If you use nothing new, you can state an older one in the `.csproj`, and then please try it there:

```xml
<MinimumOpenRh>0.3.0</MinimumOpenRh>
```

## Which mod is it?

The page *Mods* helps players and makers to find out:

- **A switch for every mod**, for the next start of the game. In the file it is the list `DisabledModules` in `UserData/OpenRH.cfg`.
- **The time each mod takes**, per frame, on average and at worst, over the last 5 seconds. It counts your callbacks, events and timers. It does not count your patches, which run inside the game's own code.
- **Mods that change the same method of the game.** That is allowed. It is a hint for when something is odd.

When the game did not close normally, OpenRH asks in the main menu about code mods that are new or changed since it last did, and offers to leave them off. That is a suspicion: a power cut looks the same. When the game does not reach the menu twice in a row, OpenRH leaves the new and changed code mods out of the next start and says so. It never switches `.wotwmod` files.

Your code can read the same through `context.Loaded`: `TimeOf` gives a `ModuleTime` with `AverageMs` and `WorstMs`, `Overlaps` a list of `ModuleOverlap`.

While you work on a mod, the question can be a nuisance, because every build of yours is new. Answer *Never ask*, or set `AskAfterCrash = false` in `UserData/OpenRH.cfg`.

## Switching off a single patch

Add its id to the list `DisabledPatches` in `UserData/OpenRH.cfg`, and start the game again. This helps to find out which patch does something, and players can do it too.

```text
DisabledPatches = ["yourname.my-mod.some-patch"]
```

## The game without any mods

Close the game first. This only renames one file and can be undone with `on`:

```powershell
powershell -ExecutionPolicy Bypass -File OpenRH/openrh-toggle.ps1 off
```

## A list of the game's methods

Start the game with `--openrh.dump-types`. Classes that match the words in `UserData/OpenRH.cfg` are written to `OpenRH/dumps/` with their methods.
