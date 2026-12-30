# After a game update

A mod holds on to the game's classes, and an update can rename, move or remove them.

1. Start the game once with OpenRH. It notices the update and writes the classes down again. This takes a few minutes.
2. Run `dotnet build` for your mod. Nothing in your code has changed, but every patch is checked against the new classes.
3. If it stops with `FAIL`, look the class up again. Often the method only has a new name or one more parameter.
4. **Play.** A patch can still fit and do nothing, because the game now calls another method.
5. Add the new Steam build to the patches you tried, raise `ModVersion`, and publish.

Until you have done this, your mod goes on working for players as far as it can. A patch that does not fit is switched off by itself, the rest keeps running, and the overlay's page *Mods* says what is off.

A patch that would do harm on an unknown build should be more careful: compare `context.Game.SteamBuildId` with the builds you know, and do nothing on others.
