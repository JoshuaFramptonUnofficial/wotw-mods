# Multiplayer and safety

## Playing together

- **Your code runs only on the computers that have your mod.** The game compares the `.wotwmod` mods of host and guests, but not code mods.
- What only you see and hear is safe to change: lights, sounds, pictures, the display. Others notice nothing.
- What the host decides (tripods, damage, vehicles, saves) must be changed on the host. The same patch on a guest does nothing, or shows that guest something that is not true. Ask `Il2CppMirror.NetworkServer.active` whether this computer is the host.
- Only change a synchronised value through the property that starts with `Network`. Writing the field directly is not sent to the others.
- Say in your description who needs the mod: only the host, everyone, or whoever wants it.

## What a mod must not do

- Give a player an advantage over others who do not know about it.
- Send anything over the internet without saying so and asking first.
- Read or change files outside the game folder and its own settings.
- Unlock what a player has not paid for, or get around the game's protection.
- Contain files of the game, or work of others without their permission.

A code mod can do anything on a player's computer. That is why an admin reads every one before Redline lists it.

## Being a good neighbour

- Change as little as possible. Prefer a `Postfix` to a `Prefix` that skips the game's code: other mods may hook into the same method.
- Let the player switch your change off, with a setting.
- Keep `OnUpdate` quick. Looking for objects in the whole level every frame is the usual reason why a mod makes the game stutter.

## Licences

Your mod may have any licence, also a closed one, as long as it only uses `OpenRH.API` and contains no code of OpenRH itself. The starter project and the examples are free for any use. OpenRH itself is under the GPL, version 3.
