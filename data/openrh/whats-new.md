# What's new

What changed for people who make mods, newest first.

**The promise:** until version 1.0, something you can use is only removed after at least one version in which it was marked as going away. Your editor then underlines it and says what to use instead.

## 0.4.1

- Nothing changes for your mods.
- For players: the first start now downloads Unity's own libraries (4.3 MB), which used to be in the package, so it needs the internet.
- Checked with game build 27792949.

## 0.4.0

The first SDK.

- A starter project, four examples and these guides, with a [cookbook](cookbook.md) of short recipes.
- `dotnet build` checks every patch against your installed game.
- Your editor shows a description for everything in `OpenRH.API`.
- **The toolbox:** ask and change the game without knowing its classes. Tripods, aliens, players, time, weather and ground; spawning, items, messages, sounds and timers. See [Asking and changing the game](toolbox.md).
- **Events** for the world, tripods, people and the game's own news: nightfall, the stages of an arrival, heat rays, getting hurt, joining and more. See [Events](events.md).
- For players: the page *Mods* has a switch for every code mod and shows how much time each takes. After a crash, the main menu asks about code mods that are new or changed. When the game does not reach the menu twice in a row, those are left out.
- For players: a small "please wait" window at the start, while OpenRH gets ready after an install or a game update and while the game unpacks or loads mods. It says when a wait only happens once.
