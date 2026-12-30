# Asking and changing the game

The toolbox lets an OpenRH mod ask about the game and change it. You do not need to know the game's classes. You find it on the `context` that your mod gets.

| Group | What it can do | Who can use it |
| --- | --- | --- |
| `context.Session` (`IRhSession`) | What kind of game runs: `IsInMainMenu`, `IsWorldReady`, `IsHost`, `IsGuest`, `IsAlone`, `IsPaused`, `IsPauseMenuOpen` | Everybody |
| `context.Players` (`IRhPlayers`) | The people who play: `Local`, `All`, `View` | Everybody |
| `context.Tripods` (`IRhTripods`) | The tripods: `All`, `Alive`, `Nearest` | Everybody, but a guest does not know a tripod's `Task` |
| `context.Aliens` (`IRhAliens`) | The aliens outside of their tripods: `All`, `Alive`, `Nearest` | Everybody |
| `context.World` (`IRhWorld`) | Time, weather and ground: `Hour`, `DayPart`, `IsNight`, `DaysSurvived`, `Weather`, and places | Everybody |
| `context.Change` (`IRhChange`) | Set the time and the weather, put things into the world | Only the host |
| `context.Say` (`IRhSay`) | Write in the chat: `ToMe`, `ToEveryone` | `ToMe`: everybody. `ToEveryone`: only the host |
| `context.Sound` (`IRhSound`) | Play sound files: `Prepare`, `Play`, `PlayAt`, `PlayOn` | Everybody |
| `context.Timers` (`IRhTimers`) | Run something later: `In`, `Every`, `NextFrame` | Everybody |

A player who plays alone is also the host. To hear when something happens, use [events](events.md).

## Asking

<!-- code: tools/GuideSamples/ToolboxSamples.cs#toolbox-ask -->
```csharp
RhPlayer? me = _context.Players.Local;
if (me is null)
{
    return; // The player is not in a world.
}

RhTripod? tripod = _context.Tripods.Nearest(me.Position, within: 500f);
_context.Say.ToMe(tripod is null
    ? "No living tripod within 500 metres."
    : $"The nearest tripod is {tripod.DistanceTo(me.Position):0} metres away.");
```

An answer shows the game as it was when you asked. It does not change later. This is true for `RhPlayer`, `RhTripod`, `RhAlien`, `RhView` and `RhWeather`. Do not keep them. Ask again.

Players, tripods and aliens are all an `RhThing`: they have an `Id`, a `Position`, a `Component` and `DistanceTo`.

- `RhPlayer` also tells you `IsInVehicle` and `IsPilotingTripod`.
- `RhTripod` also tells you `IsUberpod`, `Is2005` (a tripod of the 2005 film), `Pilot` (the name of the player who controls it) and `Task` (an `RhTripodTask`). For guests, `Task` is always `Unknown`, because only the host's game knows it.
- `RhWeather` has the clouds (`RhSky`), what falls (`RhPrecipitation`), `IsRaining` and `IsSnowing`.
- `DayPart` is an `RhDayPart`: morning, afternoon, evening or night.

When something is not known, the answer is null, false or an empty list. Check for null before you use an answer.

## Places

A place is a `System.Numerics.Vector3`, in metres. `Y` is up. Unity has its own `Vector3`. `ToUnity()` and `ToNumerics()` turn one into the other. Do not write `using System.Numerics;` and `using UnityEngine;` in the same file. Use `var`.

<!-- code: tools/GuideSamples/ToolboxSamples.cs#toolbox-places -->
```csharp
RhView? view = _context.Players.View;
var spot = view is null ? null : _context.World.FreeSpot(view.Ahead(20f), size: 5f);
if (spot is null)
{
    return; // No picture, or no free spot there.
}

var unityPlace = spot.Value.ToUnity() + Vector3.up; // for Unity
var place = unityPlace.ToNumerics();                // for the toolbox
_context.Say.ToMe($"One metre above the free spot: {place}");
```

- `FreeSpot`: use it before you put something into the world. It finds a free and level spot. It is slow, so do not call it every frame.
- `Ground`: the first solid thing under a place. This can be land, a road, a floor or a roof.
- `LandHeight`: only the height of the land, without roads and buildings.
- `Waypoint`: the mark that the player at this computer put on the map.

Each of them can be null, for example when that part of the map is not loaded or there is no mark.

## Changing

<!-- code: tools/GuideSamples/ToolboxSamples.cs#toolbox-change -->
```csharp
RhResult result = _context.Change.SetHour(21f);
if (!result.Ok)
{
    _context.Say.ToMe($"The time did not change: {result.Problem}");
}
```

A change gives back an `RhResult`. `Ok` is true when it worked. If not, `Problem` says why, in words for the player. A change never throws an error, so look at `Ok`.

`SetSky` and `SetPrecipitation` stay until you call `SetWeatherAutomatic`. Rain and snow also make the sky overcast. A mod cannot set `Blizzard`.

<!-- code: tools/GuideSamples/ToolboxSamples.cs#toolbox-spawn -->
```csharp
RhPlayer? me = _context.Players.Local;
var spot = me is null ? null : _context.World.FreeSpot(me.Position, size: 6f);
if (spot is null)
{
    return; // No world, or no free spot.
}

RhResult<object> car = _context.Change.SpawnVehicle("car", spot.Value);
_context.Say.ToMe(car.Value is GameObject body
    ? $"{body.name} is here."
    : $"No car: {car.Problem}");
```

- `SpawnVehicle` takes a name from `VehicleKinds`. `car` is any civilian car, `car:1` or `car:2` is a certain one. It gives back a `GameObject`.
- `SpawnCreature` takes a name from `CreatureKinds`, the creature mods that are on. It also gives back a `GameObject`.
- `SpawnTripod` and `SpawnSoldier` need only a place. `DropItem` takes a name from `ItemNames`.
- `RunAdminTool` does everything else that `game.admin` can do in the game's Lua scripts, such as `heal_players`. The names are in the guide "Lua scripts" of the game's Mod SDK.

The game keeps its limit of tripods. Wait two seconds before you spawn the same kind again.

Going by the game's code, these changes do not end the achievements of the world. The developer menu does. Any `.wotwmod` that is switched on does too.

## Messages

`Say.ToMe` writes a line that only the player at this computer sees. `Say.ToEveryone` writes to all players, also to those without OpenRH. It takes at most 200 characters. Both give back an `RhResult`.

## Sounds

Put a WAV, OGG or MP3 file into the `Assets` folder of your mod. `ResolveModuleAssetPath` gives you its full path.

<!-- code: tools/GuideSamples/ToolboxSamples.cs#toolbox-sound -->
```csharp
var file = _context.Assets.ResolveModuleAssetPath(ModInfo.Id, "siren.ogg");
RhTripod? tripod = _context.Tripods.Alive.FirstOrDefault();
if (tripod is null)
{
    return;
}

RhResult<IRhPlayingSound> sound = _context.Sound.PlayOn(file, tripod, reach: 200f, loop: true);
if (sound.Ok)
{
    IRhPlayingSound playing = sound.Value;
    _context.Timers.In(10, () => playing.Stop());
}
```

`Play` is heard everywhere, `PlayAt` at a place, and `PlayOn` moves with a thing. From `reach` metres away the sound cannot be heard. The first time, a file starts a moment late. Call `Prepare` earlier to avoid this. When the player leaves the world, `PlayAt` and `PlayOn` end by themselves; `Play` goes on. `IRhPlayingSound` has `Volume` (0 to 1), `IsPlaying` and `Stop`.

## Timers

<!-- code: tools/GuideSamples/ToolboxSamples.cs#toolbox-timers -->
```csharp
IDisposable reminder = _context.Timers.Every(60, () => _context.Say.ToMe("One more minute."), untilWorldLeft: true);
_context.Timers.In(600, () => reminder.Dispose(), untilWorldLeft: true);
```

`In` runs once, `Every` again and again. Time does not count while the game is paused. With `untilWorldLeft: true` the timer ends when the player leaves the world. Call `Dispose` to end it yourself. `NextFrame` runs in the next frame, also in a pause. Use the toolbox only on Unity's main thread. From another thread, `NextFrame` brings you back:

<!-- code: tools/GuideSamples/ToolboxSamples.cs#toolbox-next-frame -->
```csharp
Task.Run(() =>
{
    long sum = Enumerable.Range(1, 1_000_000).Sum(n => (long)n); // slow work, without the game
    _context.Timers.NextFrame(() => _context.Say.ToMe($"The sum is {sum}."));
});
```

## When a group is not there

Every group is an `IRhToolGroup` and has a `Problem`. It is null when you can use the group. If not, it says why. You can use the text as the `disabledReason` of a button.

<!-- code: tools/GuideSamples/ToolboxSamples.cs#toolbox-problem -->
```csharp
IRhToolGroup group = _context.Change;
string? disabledReason = group.Problem;
if (disabledReason is not null)
{
    _context.Say.ToMe(disabledReason);
}
```

A game update can break one question while the others still work. The log says which one is broken.

## Your own objects of the game

`Component` is the game's own object, for what the toolbox does not offer. It may be gone a moment later, so do not keep it.

<!-- code: tools/GuideSamples/ToolboxSamples.cs#toolbox-component -->
```csharp
foreach (RhTripod tripod in _context.Tripods.Alive)
{
    if (tripod.Component is TripodAIController controller && controller != null)
    {
        _context.Say.ToMe(controller.gameObject.name);
    }
}
```
