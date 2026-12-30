# Events

An event tells your mod that something happened, so you do not have to look every frame or patch the game yourself.

<!-- code: sdk/examples/LightningBrightness/LightningBrightness.cs#event -->
```csharp
context.Events.Subscribe<UberpodConvertedEvent>(_ =>
{
    _uberpods++;
    _log.Info($"Uberpod number {_uberpods}.");
});

// A new level starts the count again.
context.Events.Subscribe<SceneLoadedEvent>(_ => _uberpods = 0);
```

To ask about the game at any time, or to change it, see [Asking and changing the game](toolbox.md).

## OpenRH and scenes

| Event | When | Brings | Who gets it |
| --- | --- | --- | --- |
| `GameReadyEvent` | OpenRH has started all mods | The Steam build and the Unity version | Everybody |
| `SceneLoadedEvent` | A scene has loaded | Its number and name | Everybody |
| `SceneUnloadedEvent` | A scene was removed | Its number and name | Everybody |

The first scene is `MainMenu`.

## The world

| Event | When | Brings | Who gets it |
| --- | --- | --- | --- |
| `WorldReadyEvent` | The world is loaded and the player is in it | `IsHost` | Everybody |
| `WorldLeftEvent` | The player left the world | Nothing | Everybody |
| `HourChangedEvent` | A new hour began | `Hour`, from 0 to 23 | Everybody |
| `DayPartChangedEvent` | Morning, afternoon, evening or night began | `Before` and `Now` | Everybody |
| `NewDayEvent` | The players survived another day | `DaysSurvived` | Everybody |
| `WeatherChangedEvent` | The clouds, the rain or the snow changed | `Before` and `Now` | Everybody |
| `PauseMenuEvent` | The pause menu was opened or closed | `IsOpen` | The player who opens it |
| `GameSavedEvent` | The game was saved | `Slot`, the number of the save | Only the host |
| `GameLoadedEvent` | A save was loaded and everything in it is back | `IsComplete`, false when a part could not be brought back | Only the host |

## Tripods

| Event | When | Brings | Who gets it |
| --- | --- | --- | --- |
| `TripodArrivalEvent` | The arrival of a tripod reached its next stage | `Stage` (`RhArrivalStage`), `Place`, `IsStorm`, `Sequence` | Everybody |
| `TripodAppearedEvent` | A tripod is in the world: it rose, was spawned or came with a save | `Tripod`, `IsRising` | Everybody |
| `TripodRiseFinishedEvent` | A tripod is out of the ground | `RiseManager` | Not known yet for guests |
| `TripodDiedEvent` | A tripod died | `Tripod` | Everybody |
| `HeatRayEvent` | A tripod began to fire a heat ray, or stopped | `Tripod`, `IsFiring`, `IsLeft` | Everybody |
| `TripodPilotEvent` | A player took the controls of a tripod, or left them | `Tripod`, `Pilot` (null when nobody controls it) | Everybody |
| `UberpodConvertedEvent` | A tripod turns into an Uberpod | `Switcher` | Everybody |
| `ProbeBuiltEvent` | A probe's body was built | `ProbeLogic` | Not known yet for guests |

`ProbeBuiltEvent.RigBinder` is always null. Use `ProbeLogic`.

## People and aliens

| Event | When | Brings | Who gets it |
| --- | --- | --- | --- |
| `PlayerSpawnedEvent` | The player is in the world, for the first time or after dying | `IsRespawn` | The player it happens to |
| `PlayerHurtEvent` | The player was hurt | `Amount`, and `Health` that is left, usually 100 at most | The player it happens to |
| `PlayerDiedEvent` | The player died | Nothing | The player it happens to |
| `PlayerJoinedEvent` | Somebody else is in the game now | `Player` | Everybody |
| `PlayerLeftEvent` | Somebody else left the game | `Name`, `Id` | Everybody |
| `PlayerVehicleEvent` | A player got into a vehicle, or out of it | `Player`, `IsInside`, `Vehicle` (can be null) | Everybody |
| `AlienDiedEvent` | An alien died | `Id`, `Place`, `WasPlayer`, `Component` | Everybody |

## News

| Event | When | Brings | Who gets it |
| --- | --- | --- | --- |
| `WorldNewsEvent` | The game reports something on the map, or a report has grown | `Id`, `Kind` (`RhNewsKind`), `Place`, `PlaceName`, `Count`, `IsUpdate` | Everybody |

The game puts things that are close together into one report. When the report grows, it comes again with `IsUpdate` true.

## The game's own objects

Some events bring objects of the game, such as `Switcher`. Turn them into their class to use them:

<!-- code: tools/GuideSamples/Samples.cs#event-object -->
```csharp
context.Events.Subscribe<UberpodConvertedEvent>(e =>
{
    if (e.Switcher is UberPodSwitcher switcher)
    {
        _log.Info($"{switcher.gameObject.name} is an Uberpod now.");
    }
});
```

They may be gone a moment later. Compare them with null before you use one that you kept.

## Good to know

- **Events can come a little late.** OpenRH looks several times a second. An event can come up to a quarter of a second late. A new hour or new weather can come up to a second late.
- **The order in a new world.** `WorldReadyEvent` comes first. Then come `GameLoadedEvent` and `PlayerSpawnedEvent`.
- **Tripods that are there at the start.** `TripodAppearedEvent` also comes for them, so you do not need to look for them yourself. A wreck from a save comes with `Tripod.IsAlive` false. It gives no `TripodDiedEvent`.
- **Players who are there before you.** When you join a game, they do not send `PlayerJoinedEvent`. Use `context.Players.All` to find them.
- **Errors in your code.** If your code for an event fails five times in a row, OpenRH switches it off until the restart. The log has a line about it. Fix the error and start the game again.
- **When your mod is unloaded.** `Subscribe` gives you an `IDisposable`. Keep it, and call `Dispose` on it when your mod is unloaded.

## Your own events

Mods can tell each other things through `context.Events` (`IRhEventBus`). An event is any class of yours. Whoever listens needs a reference to the DLL that has it.

<!-- code: tools/GuideSamples/Samples.cs#own-event -->
```csharp
// In the mod that has something to tell:
context.Events.Publish(new StormStarted(0.8f));

// In the mod that wants to know:
IDisposable listening = context.Events.Subscribe<StormStarted>(storm => _log.Info($"A storm of {storm.Strength:P0}."));
listening.Dispose(); // stops listening
```

Is it a lot of work to build your event? Ask `HasSubscribers` first. If nobody listens, you can skip the work.

An error in one listener does not stop the others. Events come at once, on the thread that sent them. For everything OpenRH sends, that is Unity's main thread.

Missing an event many mods would need? [Ask for it](ask-for-a-feature.md).
