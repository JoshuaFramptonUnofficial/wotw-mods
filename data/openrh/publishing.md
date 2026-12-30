# Publishing on Redline

## The ZIP

```powershell
dotnet build -t:Zip
```

This makes `<id>-<version>.zip` in your project's folder. Inside, the files lie as in the game folder, so it works both for Redline and by hand:

```text
Mods/OpenRH/MyMod.dll
Mods/OpenRH/Assets/yourname.my-mod/...
```

Do not add OpenRH, the loader or files of the game.

## The listing

1. Open Redline's page for creators and make a new listing of the kind **Overlay**.
2. Add **OpenRH** as a dependency, so players get it together with your mod.
3. If your mod belongs to a `.wotwmod`, add that as a dependency too.
4. Say in the description what it changes, who needs it in multiplayer, and which game build you tried.
5. Upload the ZIP. An admin reads every code mod before it appears. Showing your source code makes that faster.

For an update, raise `ModVersion`, make the ZIP again and upload it as a new version.

## Before you upload

- `dotnet build` ends without `FAIL` on the current game.
- You played with it, and with the overlay open.
- The game starts and plays without your mod's settings file, as it will for a new player.
