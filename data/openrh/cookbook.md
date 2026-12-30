# Cookbook

Each recipe goes into `OnInitialize` of your mod unless it says otherwise, and `_game` is the context you get there. Everything the recipes use is explained in [Asking and changing the game](toolbox.md) and [Events](events.md).

## I want to do something when night falls

The game sends an event when a new part of the day begins. This recipe shows a message when that part is the night.

<!-- code: tools/GuideSamples/Cookbook.cs#nightfall -->
```csharp
_game.Events.Subscribe<DayPartChangedEvent>(e =>
{
    if (e.Now == RhDayPart.Night)
    {
        _game.Overlay.Toast("Night falls. Find a place to hide.");
    }
});
```

Only the player at this computer sees the message. To know if it is already night when the world is ready, ask `_game.World.IsNight` in a `WorldReadyEvent`.

## I want to drop supplies every ten minutes

This recipe puts three bandages near a random living player every 600 seconds. The timer starts when the world is ready and ends when the player leaves it.

<!-- code: tools/GuideSamples/Cookbook.cs#supplies -->
```csharp
_game.Events.Subscribe<WorldReadyEvent>(e =>
{
    if (!e.IsHost) return;

    _game.Timers.Every(600, () =>
    {
        var living = _game.Players.All.Where(player => player.IsAlive).ToList();
        if (living.Count == 0) return;

        var chosen = living[System.Random.Shared.Next(living.Count)];
        if (_game.World.FreeSpot(chosen.Position) is { } spot)
        {
            _game.Change.DropItem("Bandages", spot, 3);
        }
    }, untilWorldLeft: true);
});
```

Only the host can drop items, so the recipe does nothing for guests. If there is no free spot near the player, nothing is dropped until the next time.

## I want to warn the player when a tripod comes near

This recipe looks once a second for a living tripod within 200 metres. It warns once, and again only after no tripod was near.

<!-- code: tools/GuideSamples/Cookbook.cs#tripod-warning -->
```csharp
var wasNear = false;
_game.Timers.Every(1, () =>
{
    var me = _game.Players.Local;
    var isNear = me is not null && _game.Tripods.Nearest(me.Position, within: 200f) is not null;
    if (isNear && !wasNear)
    {
        _game.Overlay.Toast("A tripod is near.");
    }

    wasNear = isNear;
});
```

Each player needs the mod to see the warning. Once a second is enough here, so do not do this in every frame.

## I want to sound a siren where a tripod arrives

The siren starts when the storm gathers and stops when the tripod stands. `siren.ogg` is in the `Assets` folder of your mod.

<!-- code: tools/GuideSamples/Cookbook.cs#arrival-siren -->
```csharp
var file = _game.Assets.ResolveModuleAssetPath(ModInfo.Id, "siren.ogg");
IRhPlayingSound? siren = null;
_game.Events.Subscribe<TripodArrivalEvent>(e =>
{
    if (e.Stage is RhArrivalStage.Storm or RhArrivalStage.Risen)
    {
        siren?.Stop();
        siren = null;
    }

    if (e.Stage == RhArrivalStage.Storm)
    {
        siren = _game.Sound.PlayAt(file, e.Place, reach: 400f, loop: true).Value;
    }
});
```

There is only one siren at a time: with several arrivals it moves to the newest one, and it stops when any of them has risen.

## I want to count the tripods that died

The number is a setting, so it is still there after the game was closed. `_deadTripods` is a field of the type `RhSetting<int>`, which you make first, as shown in [Settings and pages](settings-and-pages.md).

<!-- code: tools/GuideSamples/Cookbook.cs#count-dead-tripods -->
```csharp
_game.Events.Subscribe<TripodDiedEvent>(_ => _deadTripods.Value++);

_game.Overlay.AddPage(ModInfo.Id, "Tripods")
    .Section("Tripods")
    .Text(() => $"Tripods that died: {_deadTripods.Value}");
```

It counts every tripod that died, no matter who or what destroyed it. Each computer with the mod keeps its own number.

## I want to call a vehicle with a key

This recipe goes into `OnUpdate`, not into `OnInitialize`. The setting `_key` and the method `WasPressed` are explained in [Settings and pages](settings-and-pages.md).

<!-- code: tools/GuideSamples/Cookbook.cs#call-vehicle -->
```csharp
if (!_game.Overlay.IsOpen && WasPressed(_key.Value) && _game.Players.View is { } view)
{
    if (_game.World.FreeSpot(view.Ahead(15f), size: 6f) is not { } spot)
    {
        _game.Overlay.Toast("There is no room for a car here.");
    }
    else if (_game.Change.SpawnVehicle("car", spot).Problem is { } problem)
    {
        _game.Overlay.Toast(problem);
    }
}
```

Only the host can call a vehicle; if it does not work, the player sees a message that says why. `FreeSpot` is slow, so ask for it only after the key was pressed.

## I want to let a storm come up before each arrival

Heavy rain starts when the arrival begins. When the tripod stands, the game decides about the weather again.

<!-- code: tools/GuideSamples/Cookbook.cs#arrival-storm -->
```csharp
_game.Events.Subscribe<TripodArrivalEvent>(e =>
{
    if (!_game.Session.IsHost) return;

    if (e.Stage == RhArrivalStage.Storm)
    {
        _game.Change.SetPrecipitation(RhPrecipitation.HeavyRain);
    }
    else if (e.Stage == RhArrivalStage.Risen)
    {
        _game.Change.SetWeatherAutomatic();
    }
});
```

Only the host can change the weather, and it changes for everybody. With several arrivals at once, the weather is automatic again as soon as the first tripod stands.

## I want to welcome everybody who joins

This recipe writes a line in the chat when somebody joins. The event comes when the name of the player is known.

<!-- code: tools/GuideSamples/Cookbook.cs#welcome -->
```csharp
_game.Events.Subscribe<PlayerJoinedEvent>(e =>
{
    if (_game.Session.IsHost)
    {
        _game.Say.ToEveryone($"Welcome, {e.Player.Name}!");
    }
});
```

Only the host can write to everybody, and players without OpenRH see the line too. A line can have at most 200 characters.

## I want to play a heartbeat while the player is badly hurt

The sound starts when the player is hurt and has less than 25 health left. It stops when the player is above 40 percent again, dies or leaves the world.

<!-- code: tools/GuideSamples/Cookbook.cs#heartbeat -->
```csharp
var file = _game.Assets.ResolveModuleAssetPath(ModInfo.Id, "heartbeat.ogg");
IRhPlayingSound? heartbeat = null;
void StopHeartbeat()
{
    heartbeat?.Stop();
    heartbeat = null;
}

_game.Events.Subscribe<PlayerHurtEvent>(e =>
{
    if (e.Health is > 0f and < 25f && heartbeat is null)
        heartbeat = _game.Sound.Play(file, 0.7f, loop: true).Value;
});
_game.Events.Subscribe<PlayerDiedEvent>(_ => StopHeartbeat());
_game.Events.Subscribe<WorldLeftEvent>(_ => StopHeartbeat());
_game.Timers.Every(1, () =>
{
    if (_game.Players.Local?.Health > 0.4f) StopHeartbeat();
});
```

The health in the event usually goes up to 100, but `Players.Local.Health` goes from 0 to 1. Only the player at this computer hears the sound.

## I want to offer a button that only works for the host

This recipe adds a page with a button that sets the time to noon. When the player cannot change the world, the button is off and the page says why.

<!-- code: tools/GuideSamples/Cookbook.cs#host-button -->
```csharp
_game.Overlay.AddPage(ModInfo.Id, "Time")
    .Section("Time")
    .Button("Make it noon", () =>
    {
        if (_game.Change.SetHour(12f).Problem is { } problem)
        {
            _game.Overlay.Toast(problem);
        }
    }, disabledReason: () => _game.Change.Problem);
```

`_game.Change.Problem` is null when the player can change the world, and then the button works. The new time counts for everybody, also for guests.

## I want to do something with the game's own object of a tripod

`Component` is the game's own object, for things that the toolbox does not offer. This recipe makes all lights of a tripod red; it needs `using Il2Cpp;` at the top of the file.

<!-- code: tools/GuideSamples/Cookbook.cs#red-lights -->
```csharp
_game.Events.Subscribe<TripodAppearedEvent>(e =>
{
    if (e.Tripod.Component is TripodAIController controller && controller != null)
    {
        foreach (var light in controller.GetComponentsInChildren<UnityEngine.Light>(true))
        {
            light.color = UnityEngine.Color.red;
        }
    }
});
```

This only changes how the tripod looks, and each player only sees it with the mod. Check the game's objects with `!= null`, because they may be gone a moment later, and the game may set the color again.

## I want to do slow work without a hitch

`Task.Run` does the work beside the game, so the game does not stop while a big file is read. `path` is the full path of your file, and `_log` is the logger of your mod.

<!-- code: tools/GuideSamples/Cookbook.cs#slow-work -->
```csharp
Task.Run(() =>
{
    try
    {
        var lines = File.ReadAllLines(path);
        _game.Timers.NextFrame(() => _game.Overlay.Toast($"The file has {lines.Length} lines."));
    }
    catch (Exception error)
    {
        _game.Timers.NextFrame(() => _log.Error($"The file could not be read: {error}"));
    }
});
```

Inside `Task.Run`, do not use the game or the toolbox, except `Timers.NextFrame`, which brings you back to the game. Keep the `try` and `catch`, because without them an error in the task is not shown anywhere.
