# API reference

Everything in `OpenRH.API`, version 0.4.1. This page is made from the code, and your editor shows the same descriptions. To learn how the parts work together, read the guides first.

## OpenRH.API

### IRhContext

`interface IRhContext`

Everything OpenRH offers your mod. You get it in `OpenRhModule.OnInitialize`.

| Member | What it does |
| --- | --- |
| `Version ApiVersion { get; }` | The running version of OpenRH. |
| `IRhGameInfo Game { get; }` | The game folder, its build, and which mods are on. |
| `ISafePatchRegistry Patches { get; }` | What became of every patch. Patches marked with `RhSafePatchAttribute` are applied for you. |
| `IRhEventBus Events { get; }` | What happens in the game. |
| `IRhComponentRegistry Components { get; }` | Makes your own components known to the game. |
| `IRhAssetLoader Assets { get; }` | Your mod's files and Unity asset bundles. |
| `IRhSettingsStore Settings { get; }` | Saved settings. `RhSetting` is the easier way to use them. |
| `IRhOverlay Overlay { get; }` | Pages and messages in the in-game overlay. |
| `IRhLoadedMods Loaded { get; }` | What is loaded in this session, for display. Complete once OnGameReady runs. |
| `IRhSession Session { get; }` | What kind of game is running: main menu, alone, host or guest, paused. |
| `IRhPlayers Players { get; }` | The people who play, and where this player looks. |
| `IRhTripods Tripods { get; }` | The tripods in the world. |
| `IRhAliens Aliens { get; }` | The aliens outside of their tripods. |
| `IRhWorld World { get; }` | Time, weather and ground. |
| `IRhChange Change { get; }` | Changes the world: time, weather, vehicles, tripods, items. Only the host can. |
| `IRhSay Say { get; }` | Messages in the game's chat. |
| `IRhSound Sound { get; }` | Plays the sound files of your mod. |
| `IRhTimers Timers { get; }` | Runs something later, or again and again. |
| `IRhLogger CreateLogger(string scope)` | A log of your own. Its lines carry `scope` as their source. |

### OpenRhModule

`abstract class OpenRhModule`

The start of every mod: inherit from it and override what you need. A mod that uses the loader directly can reach OpenRH through `OpenRhRuntime.Current` instead.

| Member | What it does |
| --- | --- |
| `virtual void OnInitialize(IRhContext context)` | Comes once, at the start of the game, before this module's patches are applied. Read settings and add pages here. An error here switches the whole module off. |
| `virtual void OnGameReady(IRhContext context)` | Comes once, when all modules have started and their patches are applied. |
| `virtual void OnShutdown()` | Comes when the game closes normally. |
| `virtual void OnUpdate()` | Comes every frame. Keep it short. |
| `virtual void OnFixedUpdate()` | Comes at the fixed pace of the game's physics. |
| `virtual void OnLateUpdate()` | Comes every frame, after all `Update` calls. The place for cameras and for moving bones. |
| `virtual void OnGui()` | Comes several times a frame, for drawing with Unity's `GUI`. For settings use an overlay page instead. |
| `virtual void OnSceneLoaded(int buildIndex, string sceneName)` | Comes when a scene has finished loading. |
| `virtual void OnSceneUnloaded(int buildIndex, string sceneName)` | Comes when a scene was removed. |

### OpenRhModuleAttribute

`class OpenRhModuleAttribute : Attribute`

Metadata describing an OpenRH code module.

| Member | What it does |
| --- | --- |
| `new OpenRhModuleAttribute(string id, string name, string version, string author)` | Describes the module. Every module needs this. |
| `string Id { get; }` | A name that never changes, such as `yourname.your-mod`. Settings, assets and other mods refer to it. |
| `string Name { get; }` | The name players see. |
| `string Version { get; }` | The mod's version, such as `1.0.0`. |
| `string Author { get; }` | Who made it. |
| `string[] RequiredDataModIds { get; set; }` | Optional base .wotwmod IDs; when non-empty, OpenRH only activates the module if at least one listed data mod is active in the player's profile. |

### OpenRhRuntime

`static class OpenRhRuntime`

Global entry point initialized by OpenRH.Core before any game mods load.

| Member | What it does |
| --- | --- |
| `static IRhContext? Current { get; }` | The running OpenRH, or null before it has started. |
| `static bool IsInitialized { get; }` | True once OpenRH has started. |
| `static IRhContext RequireCurrent()` | The running OpenRH. Throws when it is not there. |
| `static void Initialize(IRhContext context)` | Called once at the start. For OpenRH itself; a mod does not need it. |
| `static void Reset()` | Used by tests. For OpenRH itself; a mod does not need it. |

### OpenRhVersion

`static class OpenRhVersion`

Semantic version constants and simple comparison helpers for OpenRH API compatibility checks.

| Member | What it does |
| --- | --- |
| `const string CurrentString` | The version of OpenRH this file belongs to, as text. |
| `static Version Current` | The same version, for comparing. |
| `static bool TryParse(string? raw, out Version version)` | Reads a version such as `0.3.1` or `v0.3.1-beta.1`. |
| `static bool IsSatisfied(string? minimumRequired, Version? actual = null)` | True when the version is at least the required one. Compares with the running OpenRH unless `actual` is given. |

### RequiresOpenRhAttribute

`class RequiresOpenRhAttribute : Attribute`

Declares the minimum OpenRH version required by a mod assembly.

| Member | What it does |
| --- | --- |
| `new RequiresOpenRhAttribute(string minimumVersion)` | States the oldest OpenRH the mod works with. On an older one the mod stays off and the log says why. |
| `string MinimumVersion { get; }` | The oldest OpenRH the mod works with. |

## OpenRH.API.Assets

### IRhAssetLoader

`interface IRhAssetLoader`

Finds the files your mod ships and loads Unity asset bundles.

| Member | What it does |
| --- | --- |
| `string ResolveModuleAssetPath(string moduleId, string relativePath)` | The full path of a file in `Mods/OpenRH/Assets/<moduleId>/`. Throws when the path would leave that folder. |
| `bool TryLoadAssetBundle(string filePath, out object? bundle, out string? error)` | Loads a Unity asset bundle. False, with the reason in `error`, when it does not work. |
| `bool TryLoadAssetFromBundle(object bundle, string assetName, Type assetType, out object? asset, out string? error)` | Takes one asset out of a loaded bundle, such as a prefab or a texture. |
| `bool TryUnloadAssetBundle(object bundle, bool unloadAllLoadedObjects = false)` | Closes a bundle. With `unloadAllLoadedObjects` everything taken out of it disappears from the game too. |

### WavPcmData

`record WavPcmData`

A decoded sound.

| Member | What it does |
| --- | --- |
| `new WavPcmData(int Channels, int SampleRate, float[] Samples)` | A decoded sound. |
| `int Channels { get; init; }` | 1 for mono, 2 for stereo. |
| `int SampleRate { get; init; }` | Samples a second, such as 48000. |
| `float[] Samples { get; init; }` | The values from -1 to 1. With two channels: left, right, left, right. |
| `int SampleFrames { get; }` | Samples for each channel. |

### WavPcmParser

`static class WavPcmParser`

Dependency-free RIFF WAV decoder (PCM 8, 16, 24 and 32 bit, and 32-bit float) so OpenRH modules can create Unity AudioClips at runtime without needing a matching Unity Editor.

| Member | What it does |
| --- | --- |
| `static WavPcmData ParseFile(string path)` | Reads a WAV file. |
| `static WavPcmData Parse(ReadOnlySpan<byte> data)` | Reads a WAV from memory. Throws `InvalidDataException` when it is not one, or has a format it does not know. |

## OpenRH.API.Components

### IRhComponentRegistry

`interface IRhComponentRegistry`

Makes components you wrote yourself (MonoBehaviour) known to the game.

| Member | What it does |
| --- | --- |
| `bool IsRegistered(Type componentType)` | True when the game already knows this component. |
| `bool RegisterInIl2Cpp(Type componentType, out string? error)` | Makes your own MonoBehaviour known to the game, once, before it is added to an object. False, with the reason, when it does not work. |
| `bool RegisterInIl2Cpp<T>(out string? error)` | Makes your own MonoBehaviour known to the game, once, before it is added to an object. False, with the reason, when it does not work. |

## OpenRH.API.Diagnostics

### IRhLoadedMods

`interface IRhLoadedMods`

Read-only view of what the loader found in this session.

| Member | What it does |
| --- | --- |
| `IReadOnlyList<ModuleSummary> Modules { get; }` | Every OpenRH module that was found, including the ones that are not running. |
| `IReadOnlyList<string> LegacyMelonMods { get; }` | Code mods that use the loader directly, as "Name vVersion (Author)". |
| `string RuntimeHost { get; }` | The loader underneath and its version. |
| `IReadOnlyList<ModuleOverlap> Overlaps { get; }` | Methods of the game that more than one module changes. That is allowed, and only a hint when something is odd. |
| `CrashSuspicion? Suspicion { get; }` | What OpenRH suspects after the game did not close normally, or null. |
| `IReadOnlyList<string> LeftOut { get; }` | The names of the modules that were left out of this start, because the game did not reach the menu twice in a row. |
| `ModuleTime? TimeOf(string moduleId)` | How much of each frame the module's callbacks, events and timers take, or null when it is not known. Its patches are not counted. |
| `bool RunsNextStart(string moduleId)` | True when the module will run at the next start of the game. |
| `void SetRunsNextStart(string moduleId, bool runs)` | Switches a module on or off for the next start of the game. For the player's own choice, on OpenRH's page. |
| `void AnswerSuspicion(bool leaveOff, bool askAgain)` | The player's answer to `IRhLoadedMods.Suspicion`. |

### IRhLogger

`interface IRhLogger`

Writes to the loader's log, which Redline shows on its OpenRH page.

| Member | What it does |
| --- | --- |
| `void Info(string message)` | Something worth knowing. |
| `void Warn(string message)` | Something went wrong and the mod copes. |
| `void Error(string message)` | Something does not work. |
| `void Debug(string message)` | Only written when the loader's debug mode is on. |

### ModuleOverlap

`record ModuleOverlap`

A method of the game that more than one module changes.

| Member | What it does |
| --- | --- |
| `new ModuleOverlap(string Method, IReadOnlyList<string> ModuleIds)` | A method of the game that more than one module changes. |
| `string Method { get; init; }` | The method. |
| `IReadOnlyList<string> ModuleIds { get; init; }` | The modules. |

### ModuleTime

`class ModuleTime`

How much time a module takes, over the last seconds.

| Member | What it does |
| --- | --- |
| `new ModuleTime(Double AverageMs, Double WorstMs)` | How much time a module takes, over the last seconds. |
| `Double AverageMs { get; init; }` | Milliseconds of a frame, on average. |
| `Double WorstMs { get; init; }` | Milliseconds in the worst frame. |

### RhFaultGuard

`class RhFaultGuard`

Runs code that comes every frame and gives up after several errors in a row, so a broken part of a mod does not fill the log or slow the game. OpenRH does this for the callbacks of your module; use it yourself inside patches. The idea comes from Ztmy Loader.

| Member | What it does |
| --- | --- |
| `new RhFaultGuard(string featureName, int maxConsecutiveErrors = 5, Action<string>? onTrip = null)` | Creates a guard. `onTrip` gets one line for the log when it gives up. |
| `bool IsTripped { get; }` | True once it has given up. |
| `int ConsecutiveErrors { get; }` | How many errors came in a row so far. |
| `bool Run(Action action)` | Runs the action and catches its errors. False when it failed or the guard has given up. |
| `void Reset()` | Starts again from zero. |

## OpenRH.API.Events

### AlienDiedEvent

`record AlienDiedEvent`

An alien died.

| Member | What it does |
| --- | --- |
| `new AlienDiedEvent(UInt32 Id, Vector3 Place, bool WasPlayer, object Component)` | An alien died. |
| `UInt32 Id { get; init; }` | The game's number for it. |
| `Vector3 Place { get; init; }` | Where. |
| `bool WasPlayer { get; init; }` | True when a person played it. |
| `object Component { get; init; }` | The game's `AlienAIController`, or its `EldePodHealth` when a person played it. |

### DayPartChangedEvent

`record DayPartChangedEvent`

Morning, afternoon, evening or night began.

| Member | What it does |
| --- | --- |
| `new DayPartChangedEvent(RhDayPart Before, RhDayPart Now)` | Morning, afternoon, evening or night began. |
| `RhDayPart Before { get; init; }` | What it was. |
| `RhDayPart Now { get; init; }` | What it is. |

### GameLoadedEvent

`record GameLoadedEvent`

A save was loaded and everything in it is back.

| Member | What it does |
| --- | --- |
| `new GameLoadedEvent(bool IsComplete)` | A save was loaded and everything in it is back. |
| `bool IsComplete { get; init; }` | False when the game says that a part of it could not be brought back. |

### GameReadyEvent

`record GameReadyEvent`

OpenRH has started all modules. Comes once per start of the game.

| Member | What it does |
| --- | --- |
| `new GameReadyEvent(long? SteamBuildId, string? UnityVersion)` | OpenRH has started all modules. Comes once per start of the game. |
| `long? SteamBuildId { get; init; }` | The installed Steam build, or null when it is unknown. |
| `string? UnityVersion { get; init; }` | The Unity version of the game. |

### GameSavedEvent

`record GameSavedEvent`

The game was saved.

| Member | What it does |
| --- | --- |
| `new GameSavedEvent(int Slot)` | The game was saved. |
| `int Slot { get; init; }` | The number of the save. |

### HeatRayEvent

`record HeatRayEvent`

A tripod began to fire one of its heat rays, or stopped.

| Member | What it does |
| --- | --- |
| `new HeatRayEvent(RhTripod Tripod, bool IsFiring, bool IsLeft)` | A tripod began to fire one of its heat rays, or stopped. |
| `RhTripod Tripod { get; init; }` | The tripod. |
| `bool IsFiring { get; init; }` | True when it began. |
| `bool IsLeft { get; init; }` | Which of its two rays. |

### HourChangedEvent

`record HourChangedEvent`

A new hour began.

| Member | What it does |
| --- | --- |
| `new HourChangedEvent(int Hour)` | A new hour began. |
| `int Hour { get; init; }` | From 0 to 23. |

### IRhEventBus

`interface IRhEventBus`

Tells mods what happens in the game, and lets mods tell each other. An error in one subscriber does not stop the others.

| Member | What it does |
| --- | --- |
| `IDisposable Subscribe<TEvent>(Action<TEvent> handler)` | Runs `handler` each time an event of this type comes. Dispose the result to stop. |
| `void Publish<TEvent>(TEvent payload)` | Sends an event to everyone who subscribed to its type. The type may be your mod's own. |
| `bool HasSubscribers<TEvent>()` | True when somebody subscribed to this type. Ask before you build an event that is a lot of work. |

### NewDayEvent

`record NewDayEvent`

The players survived another day.

| Member | What it does |
| --- | --- |
| `new NewDayEvent(int DaysSurvived)` | The players survived another day. |
| `int DaysSurvived { get; init; }` | How many days it is now. |

### PauseMenuEvent

`record PauseMenuEvent`

The pause menu was opened or closed.

| Member | What it does |
| --- | --- |
| `new PauseMenuEvent(bool IsOpen)` | The pause menu was opened or closed. |
| `bool IsOpen { get; init; }` | True when it was opened. |

### PlayerDiedEvent

`record PlayerDiedEvent`

The player at this computer died.

| Member | What it does |
| --- | --- |
| `new PlayerDiedEvent()` |  |

### PlayerHurtEvent

`record PlayerHurtEvent`

The player at this computer was hurt.

| Member | What it does |
| --- | --- |
| `new PlayerHurtEvent(float Amount, float Health)` | The player at this computer was hurt. |
| `float Amount { get; init; }` | How much health it cost. |
| `float Health { get; init; }` | What is left, in the game's own numbers: usually 100 at most. |

### PlayerJoinedEvent

`record PlayerJoinedEvent`

Somebody else is in the game now.

| Member | What it does |
| --- | --- |
| `new PlayerJoinedEvent(RhPlayer Player)` | Somebody else is in the game now. |
| `RhPlayer Player { get; init; }` | The player. Comes as soon as the name is known. |

### PlayerLeftEvent

`record PlayerLeftEvent`

Somebody else left the game.

| Member | What it does |
| --- | --- |
| `new PlayerLeftEvent(string Name, UInt32 Id)` | Somebody else left the game. |
| `string Name { get; init; }` | The player's name. |
| `UInt32 Id { get; init; }` | The game's number for the player. |

### PlayerSpawnedEvent

`record PlayerSpawnedEvent`

The player at this computer is in the world, for the first time or again after dying.

| Member | What it does |
| --- | --- |
| `new PlayerSpawnedEvent(bool IsRespawn)` | The player at this computer is in the world, for the first time or again after dying. |
| `bool IsRespawn { get; init; }` | True after dying. |

### PlayerVehicleEvent

`record PlayerVehicleEvent`

A player got into a vehicle, or out of it.

| Member | What it does |
| --- | --- |
| `new PlayerVehicleEvent(RhPlayer Player, bool IsInside, object? Vehicle)` | A player got into a vehicle, or out of it. |
| `RhPlayer Player { get; init; }` | The player. |
| `bool IsInside { get; init; }` | True when the player got in. |
| `object? Vehicle { get; init; }` | The game's `BCG_EnterExitVehicle`, or null when it is gone or not known here. |

### ProbeBuiltEvent

`record ProbeBuiltEvent`

The snake-like body of a probe was built.

| Member | What it does |
| --- | --- |
| `new ProbeBuiltEvent(object? ProbeLogic, object? RigBinder)` | The snake-like body of a probe was built. |
| `object? ProbeLogic { get; init; }` | The game's `ProbeSnakeAgent` of that probe. |
| `object? RigBinder { get; init; }` | Always null: the game has no such object. Use `ProbeLogic`. |

### RhArrivalStage

`enum RhArrivalStage`

How far the arrival of a tripod is.

| Member | What it does |
| --- | --- |
| `Storm` | The storm gathers. |
| `Lightning` | Lightning strikes the place. |
| `GroundBreaks` | The ground breaks. |
| `Rising` | The tripod comes out. |
| `Risen` | It stands. |

### RhNewsKind

`enum RhNewsKind`

What a report is about.

| Member | What it does |
| --- | --- |
| `Other` | Something this version of OpenRH does not know. |
| `Capture` | People were caught. |
| `Collapse` | A building fell. |
| `TripodDown` | A tripod was brought down. |
| `CrashSite` | An aircraft crashed. |
| `ConvoyLost` | A convoy was lost. |
| `MilitaryLoss` | The military lost something. |
| `Sighting` | A tripod was seen. |
| `Arrival` | A tripod arrived. |
| `MassCasualty` | Many people died. |
| `PlayerLost` | A player was lost. |

### SceneLoadedEvent

`record SceneLoadedEvent`

A scene has finished loading.

| Member | What it does |
| --- | --- |
| `new SceneLoadedEvent(int BuildIndex, string SceneName)` | A scene has finished loading. |
| `int BuildIndex { get; init; }` | The scene's number in the game. |
| `string SceneName { get; init; }` | Its name, such as `MainMenu`. |

### SceneUnloadedEvent

`record SceneUnloadedEvent`

A scene was removed.

| Member | What it does |
| --- | --- |
| `new SceneUnloadedEvent(int BuildIndex, string SceneName)` | A scene was removed. |
| `int BuildIndex { get; init; }` | The scene's number in the game. |
| `string SceneName { get; init; }` | Its name. |

### TripodAppearedEvent

`record TripodAppearedEvent`

A tripod is in the world: it rose, was spawned, or came with a loaded save.

| Member | What it does |
| --- | --- |
| `new TripodAppearedEvent(RhTripod Tripod, bool IsRising)` | A tripod is in the world: it rose, was spawned, or came with a loaded save. |
| `RhTripod Tripod { get; init; }` | The tripod. A wreck, when `RhTripod.IsAlive` is false. |
| `bool IsRising { get; init; }` | True when it is still in the ground. |

### TripodArrivalEvent

`record TripodArrivalEvent`

The arrival of a tripod reached its next stage.

| Member | What it does |
| --- | --- |
| `new TripodArrivalEvent(RhArrivalStage Stage, Vector3 Place, bool IsStorm, object Sequence)` | The arrival of a tripod reached its next stage. |
| `RhArrivalStage Stage { get; init; }` | The stage that begins. |
| `Vector3 Place { get; init; }` | Where the tripod comes out. |
| `bool IsStorm { get; init; }` | False when it comes with a meteor or a tornado instead of a lightning storm. |
| `object Sequence { get; init; }` | The game's `RisingSequenceSync`. |

### TripodDiedEvent

`record TripodDiedEvent`

A tripod died.

| Member | What it does |
| --- | --- |
| `new TripodDiedEvent(RhTripod Tripod)` | A tripod died. |
| `RhTripod Tripod { get; init; }` | The tripod. |

### TripodPilotEvent

`record TripodPilotEvent`

A player took the controls of a tripod, or left them.

| Member | What it does |
| --- | --- |
| `new TripodPilotEvent(RhTripod Tripod, string? Pilot)` | A player took the controls of a tripod, or left them. |
| `RhTripod Tripod { get; init; }` | The tripod. |
| `string? Pilot { get; init; }` | The player's name, or null when the tripod is on its own again. |

### TripodRiseFinishedEvent

`record TripodRiseFinishedEvent`

A tripod has finished coming out of the ground and its AI takes over.

| Member | What it does |
| --- | --- |
| `new TripodRiseFinishedEvent(object? TripodController, object? RiseManager)` | A tripod has finished coming out of the ground and its AI takes over. |
| `object? TripodController { get; init; }` | The game's `TripodAIController` of that tripod. |
| `object? RiseManager { get; init; }` | The game's `TripodRiseManager` of that tripod. |

### UberpodConvertedEvent

`record UberpodConvertedEvent`

A tripod turns into an Uberpod.

| Member | What it does |
| --- | --- |
| `new UberpodConvertedEvent(object? TripodController, object? Switcher)` | A tripod turns into an Uberpod. |
| `object? TripodController { get; init; }` | The game's `TripodAIController` of that tripod. |
| `object? Switcher { get; init; }` | The game's `UberPodSwitcher` of that tripod. |

### WeatherChangedEvent

`record WeatherChangedEvent`

The clouds, the rain or the snow changed.

| Member | What it does |
| --- | --- |
| `new WeatherChangedEvent(RhWeather Before, RhWeather Now)` | The clouds, the rain or the snow changed. |
| `RhWeather Before { get; init; }` | The weather it was. |
| `RhWeather Now { get; init; }` | The weather it is. |

### WorldLeftEvent

`record WorldLeftEvent`

The player left the world. Forget everything that was in it.

| Member | What it does |
| --- | --- |
| `new WorldLeftEvent()` |  |

### WorldNewsEvent

`record WorldNewsEvent`

The game's own report of something that happened somewhere, as it is shown on the map. The game looks every second or so, puts things that are close together into one report, and sends it again when it grows.

| Member | What it does |
| --- | --- |
| `new WorldNewsEvent(UInt32 Id, RhNewsKind Kind, Vector3 Place, string PlaceName, int Count, bool IsUpdate)` | The game's own report of something that happened somewhere, as it is shown on the map. The game looks every second or so, puts things that are close together into one report, and sends it again when it grows. |
| `UInt32 Id { get; init; }` | The number of the report. |
| `RhNewsKind Kind { get; init; }` | What it is about. |
| `Vector3 Place { get; init; }` | Where. |
| `string PlaceName { get; init; }` | The name of the place, or empty. |
| `int Count { get; init; }` | How many. |
| `bool IsUpdate { get; init; }` | True when the report was sent before and has grown. |

### WorldReadyEvent

`record WorldReadyEvent`

The world is loaded and the player is in it. The place to begin.

| Member | What it does |
| --- | --- |
| `new WorldReadyEvent(bool IsHost)` | The world is loaded and the player is in it. The place to begin. |
| `bool IsHost { get; init; }` | True when this computer decides what happens: alone, or as the host. |

## OpenRH.API.Game

### IRhGameInfo

`interface IRhGameInfo`

Read-only view of the running game installation, Steam build, and active .wotwmod profile.

| Member | What it does |
| --- | --- |
| `string GameDirectory { get; }` | The folder of the game, with `War of the Worlds.exe`. |
| `string DataDirectory { get; }` | The game's data folder, `War of the Worlds_Data`. |
| `string UserDataDirectory { get; }` | The folder `UserData` in the game folder, where mods keep their settings. |
| `long? SteamBuildId { get; }` | The installed Steam build, or null when it could not be read. |
| `string? UnityVersion { get; }` | The Unity version of the game. |
| `IReadOnlyCollection<string> ActiveDataModIds { get; }` | The ids of the `.wotwmod` mods that were switched on when the game started. |
| `bool IsDataModActive(string modId)` | True when this `.wotwmod` was switched on when the game started. Upper and lower case do not matter. |
| `bool IsAnyDataModActive(params string[] modIds)` | True when at least one of these `.wotwmod` mods was switched on when the game started. |

## OpenRH.API.Overlay

### IRhOverlay

`interface IRhOverlay`

The in-game overlay as mods see it. Mods describe pages; they never draw. Without the overlay module installed the calls still work and simply show nothing.

| Member | What it does |
| --- | --- |
| `bool IsOpen { get; }` | True while the overlay is on screen. Mods must ignore their own hotkeys and mouse input then. |
| `RhOverlayPage AddPage(string moduleId, string title, int order = 100)` | Adds a page, or returns the existing one with the same module id and title. Pages are listed by `order`, then by title. |
| `void Toast(string message)` | Shows a short message on screen, also while the overlay is closed. |

### RhKeyCombo

`record RhKeyCombo`

A key, alone or together with Ctrl, Shift and Alt (left or right). Written as `"Insert"` or `"Ctrl+Shift+Insert"`; `RhKeyCombo.Key` is a Unity Input System key name.

| Member | What it does |
| --- | --- |
| `new RhKeyCombo(string Key, bool Ctrl = false, bool Shift = false, bool Alt = false)` | A key, alone or together with Ctrl, Shift and Alt (left or right). Written as `"Insert"` or `"Ctrl+Shift+Insert"`; `RhKeyCombo.Key` is a Unity Input System key name. |
| `string Key { get; init; }` | The key, such as `Insert`. |
| `bool Ctrl { get; init; }` | Ctrl is held too. |
| `bool Shift { get; init; }` | Shift is held too. |
| `bool Alt { get; init; }` | Alt is held too. |
| `bool HasModifier { get; }` | True when Ctrl, Shift or Alt belongs to it. |
| `static bool TryParse(string? text, out RhKeyCombo combo)` | Only checks the form. Whether a key of that name exists is up to the game's keyboard. |
| `static string Prefix(bool ctrl, bool shift, bool alt)` | The held keys as text that goes before the key, such as "Ctrl+Shift+". |

### RhListRow

`record RhListRow`

One row of a list.

| Member | What it does |
| --- | --- |
| `new RhListRow(string Text, params RhRowAction[] Actions)` | One row of a list. |
| `string Text { get; init; }` | The text of the row. |
| `RhRowAction[] Actions { get; init; }` | Its buttons. |
| `string? Detail { get; init; }` | Smaller text under the row's text. |

### RhOverlayPage

`class RhOverlayPage`

One page of the overlay, built from simple controls. Every method returns the page, so calls chain. Getters run every frame the page is visible: keep them cheap. Setters and clicks run on the main thread.

| Member | What it does |
| --- | --- |
| `string ModuleId { get; }` | The module the page belongs to. |
| `string Title { get; }` | The title of the page. |
| `int Order { get; }` | Smaller numbers are listed first. |
| `IReadOnlyList<RhControl> Controls { get; }` | The controls, from top to bottom. |
| `RhOverlayPage WhenShown(Action refresh)` | Runs the action each time the player opens this page. Use it to look things up again, or to `RhOverlayPage.Clear` and rebuild a page whose controls are not known beforehand. |
| `RhOverlayPage Clear()` | Removes all controls. Not from inside a getter: those run while the page is drawn. |
| `void NotifyShown()` | Called by the renderer. |
| `RhOverlayPage Section(string title)` | Starts a titled group; the controls after it belong to it. |
| `RhOverlayPage Text(Func<string> text)` | A line of text that may change, such as a status. |
| `RhOverlayPage Text(string text)` | A line of text that stays the same. |
| `RhOverlayPage Toggle(string label, Func<bool> get, Action<bool> set, string? help = null, Func<string?>? disabledReason = null)` | A switch for a value of your own. |
| `RhOverlayPage Toggle(string label, RhSetting<bool> setting, string? help = null, Func<string?>? disabledReason = null)` | A switch for a saved setting, with a Reset button. |
| `RhOverlayPage Slider(string label, Func<float> get, Action<float> set, float min, float max, float step = 0f, string format = "0.##", string? help = null, Func<string?>? disabledReason = null)` | A number. The format is a .NET number format plus unit, for example `"0 km/h"` or `"0%"`. |
| `RhOverlayPage Slider(string label, RhSetting<float> setting, float min, float max, float step = 0f, string format = "0.##", string? help = null, Func<string?>? disabledReason = null)` | A number for a saved setting, with a Reset button. The format is as in the other `Slider`. |
| `RhOverlayPage Choice(string label, Func<IReadOnlyList<string>> options, Func<int> getIndex, Action<int> setIndex, string? help = null, Func<string?>? disabledReason = null)` | Picks one of a list that may change while the game runs. |
| `RhOverlayPage Button(string label, Action onClick, string? help = null, Func<string?>? disabledReason = null)` | A button. A disabledReason returns why it cannot be used right now, or null when it can. |
| `RhOverlayPage KeyBind(string label, RhSetting<string> setting, string? help = null)` | A key the player can change. The value is a Unity Input System key name such as `"Insert"`. |
| `RhOverlayPage KeyCombination(string label, RhSetting<string> setting, string? help = null)` | Like `RhOverlayPage.KeyBind`, but the player may add Ctrl, Shift and Alt. The value may then be `"Ctrl+Insert"`; read it with `RhKeyCombo.TryParse`. |
| `RhOverlayPage List(Func<IReadOnlyList<RhListRow>> rows, string emptyText)` | Rows that come and go, each with its own buttons, for example the vehicles that are spawned now. |
| `RhOverlayPage Picture(Func<object?> texture, float maxHeight = 240f)` | A picture across the page. The function returns a UnityEngine.Texture, or null to leave the picture out. The caller keeps ownership of the texture. |

### RhRowAction

`record RhRowAction`

A button in a row.

| Member | What it does |
| --- | --- |
| `new RhRowAction(string Label, Action OnClick)` | A button in a row. |
| `string Label { get; init; }` | The text on the button. |
| `Action OnClick { get; init; }` | Called when it is pressed. |

## OpenRH.API.Patching

### ISafePatchRegistry

`interface ISafePatchRegistry`

Applies patches after checking that they fit, and remembers what became of each.

| Member | What it does |
| --- | --- |
| `IReadOnlyList<SafePatchResult> Results { get; }` | Every patch of this session. |
| `SafePatchResult Apply(SafePatchDescriptor descriptor)` | Applies one patch from code. Marking a class with `RhSafePatchAttribute` is simpler. |
| `IReadOnlyList<SafePatchResult> RegisterAll(string moduleId, Assembly assembly)` | Applies every marked patch class of an assembly. OpenRH does this for your module. |
| `SafePatchResult? GetResult(string patchId)` | What became of one patch, or null when it is unknown. |

### PatchState

`enum PatchState`

What became of a patch.

| Member | What it does |
| --- | --- |
| `Applied` | It runs, on a game build it was tested on or without a list of builds. |
| `AppliedUncheckedBuild` | It runs, but this game build is not in its list. |
| `DisabledByConfig` | The player switched it off. |
| `DisabledUncheckedBuild` | This game build is not in its list, and the player does not allow that. |
| `DisabledMissingType` | The game has no such class (any more). |
| `DisabledMissingMethod` | The class has no such method (any more). |
| `DisabledAmbiguousMethod` | Several methods have that name. State `ParameterTypeNames`. |
| `DisabledError` | It does not fit the method, or applying it failed. The reason says which. |

### RhSafePatchAttribute

`class RhSafePatchAttribute : Attribute`

Marks a static patch holder class or method for discovery by `ISafePatchRegistry.RegisterAll`.

| Member | What it does |
| --- | --- |
| `new RhSafePatchAttribute(string id, string targetTypeName, string targetMethodName, params long[] testedBuilds)` | Marks a static class whose methods `Prefix`, `Postfix`, `Finalizer` or `Transpiler` change a method of the game. |
| `string Id { get; }` | A name that never changes. Players use it to switch the patch off. |
| `string TargetTypeName { get; }` | The game's class, with its namespace when it has one. |
| `string TargetMethodName { get; }` | The method. A constructor is `.ctor`. |
| `long[] TestedBuilds { get; }` | The Steam builds you tried it on. |
| `string[]? ParameterTypeNames { get; set; }` | The types of the parameters, to pick one of several methods with the same name. |
| `string? Description { get; set; }` | What the patch does, for people who read the code. |

### SafePatchDescriptor

`record SafePatchDescriptor`

Everything about one patch, for `ISafePatchRegistry.Apply`.

| Member | What it does |
| --- | --- |
| `new SafePatchDescriptor(string Id, string ModuleId, string TargetTypeName, string TargetMethodName, IReadOnlyList<long> TestedBuilds, MethodInfo? Prefix = null, MethodInfo? Postfix = null, MethodInfo? Transpiler = null, MethodInfo? Finalizer = null, IReadOnlyList<string>? ParameterTypeNames = null, string? Description = null)` | Everything about one patch, for `ISafePatchRegistry.Apply`. |
| `string Id { get; init; }` | A name that never changes. |
| `string ModuleId { get; init; }` | The module it belongs to. |
| `string TargetTypeName { get; init; }` | The game's class. |
| `string TargetMethodName { get; init; }` | The method. |
| `IReadOnlyList<long> TestedBuilds { get; init; }` | The Steam builds it was tried on. |
| `MethodInfo? Prefix { get; init; }` | Runs before the method. |
| `MethodInfo? Postfix { get; init; }` | Runs after it. |
| `MethodInfo? Transpiler { get; init; }` | Rewrites the method's code. Does not work on the game's own methods, which are not C# any more. |
| `MethodInfo? Finalizer { get; init; }` | Runs after it, also when it failed. |
| `IReadOnlyList<string>? ParameterTypeNames { get; init; }` | Picks one of several methods with the same name. |
| `string? Description { get; init; }` | What it does. |

### SafePatchResult

`record SafePatchResult`

What became of one patch.

| Member | What it does |
| --- | --- |
| `new SafePatchResult(string Id, string ModuleId, PatchState State, string TargetTypeName, string TargetMethodName, IReadOnlyList<long> TestedBuilds, string? ResolvedTarget = null, string? Reason = null)` | What became of one patch. |
| `string Id { get; init; }` | The patch. |
| `string ModuleId { get; init; }` | Its module. |
| `PatchState State { get; init; }` | Whether it runs, or why not. |
| `string TargetTypeName { get; init; }` | The game's class as the patch names it. |
| `string TargetMethodName { get; init; }` | The method as the patch names it. |
| `IReadOnlyList<long> TestedBuilds { get; init; }` | The Steam builds it was tried on. |
| `string? ResolvedTarget { get; init; }` | The method that was found. |
| `string? Reason { get; init; }` | Why it is off, in words. |

## OpenRH.API.Settings

### IRhSettingsStore

`interface IRhSettingsStore`

Saves the settings of each module in `UserData/OpenRH/`.

| Member | What it does |
| --- | --- |
| `T GetOrCreate<T>(string moduleId, string key, T defaultValue, string? description = null)` | Reads a setting, or creates it with the default value. `T` is a bool, a number, a text or an enum. The description is written into the file as a comment. |
| `void Set<T>(string moduleId, string key, T value)` | Changes a setting in memory. Save it with `IRhSettingsStore.SaveSoon`. |
| `void Save(string moduleId)` | Writes the module's settings file now. |
| `void SaveSoon(string moduleId)` | Saves a moment after the last call, and at the latest when the game closes. |

### RhSetting<T>

`class RhSetting<T>`

One saved setting of a module. Setting `RhSetting.Value` applies at once; the file is written shortly after, so dragging a slider does not write to disk every frame.

| Member | What it does |
| --- | --- |
| `new RhSetting<T>(IRhSettingsStore store, string moduleId, string key, T defaultValue, string? description = null)` | Reads the setting, or creates it with the default value. |
| `T DefaultValue { get; }` | The value it starts with, and goes back to on Reset. |
| `string? Description { get; }` | What it does, for the settings file and the overlay. |
| `T Value { get; set; }` | The value now. Setting it saves it and raises `RhSetting.Changed`. |
| `event Action<T> Changed` | Raised after the value changed, with the new value. |
| `void Reset()` | Goes back to the default value. |

## OpenRH.API.Toolbox

### IRhAliens

`interface IRhAliens : IRhToolGroup`

The aliens outside of their tripods.

| Member | What it does |
| --- | --- |
| `IReadOnlyList<RhAlien> All { get; }` | All of them, with the dead ones. |
| `IReadOnlyList<RhAlien> Alive { get; }` | The ones that are alive. |
| `RhAlien? Nearest(Vector3 place, float within = Infinityf)` | The nearest living one, or null when there is none `within` that many metres. |

### IRhChange

`interface IRhChange : IRhToolGroup`

Changes the world for everybody. Only the host can: for guests every call answers with a problem. It uses the calls that the game made for its own Lua scripts, with their limits.

| Member | What it does |
| --- | --- |
| `IReadOnlyList<string> VehicleKinds { get; }` | What `IRhChange.SpawnVehicle` knows: the game's own vehicles, `car` for any civilian car, and the car mods that are on. |
| `IReadOnlyList<string> CreatureKinds { get; }` | The creature mods that are on. |
| `IReadOnlyList<string> ItemNames { get; }` | The names that `IRhChange.DropItem` knows. |
| `RhResult SetHour(float hour)` | Sets the time of day, from 0 to 24. The day stays the same. |
| `RhResult SetSky(RhSky sky)` | Sets the clouds. They stay until `IRhChange.SetWeatherAutomatic`. |
| `RhResult SetPrecipitation(RhPrecipitation precipitation)` | Lets it rain or snow. It stays until `IRhChange.SetWeatherAutomatic`. |
| `RhResult SetWeatherAutomatic()` | The game decides about the weather again. |
| `RhResult<object> SpawnVehicle(string kind, Vector3 place, float heading = 0f, bool withCrew = false)` | Puts a vehicle on the ground at that place. `car:1`, `car:2` and so on pick a civilian car. With a crew, a tank or truck looks for tripods, and an aircraft starts at least 70 metres up. Gives back the `GameObject`. |
| `RhResult<object> SpawnCreature(string kind, Vector3 place, float heading = 0f)` | Puts a creature of a mod at that place. Gives back the `GameObject`. |
| `RhResult SpawnTripod(Vector3 place, float heading = 0f)` | Lets a tripod stand at that place. The game keeps its limit of tripods and wants two seconds between two of them. |
| `RhResult SpawnSoldier(Vector3 place, float heading = 0f)` | Puts one soldier at that place. |
| `RhResult DropItem(string name, Vector3 place, int count = 1)` | Lays items on the ground, such as `Bandages`. |
| `RhResult RunAdminTool(string action, string text = "", params Double[] numbers)` | Everything else that `game.admin` can do in a Lua script, such as `heal_players` or `air_support`. The names, and what the numbers mean, are in the guide Lua scripts of the game's Mod SDK. |

### IRhPlayers

`interface IRhPlayers : IRhToolGroup`

The people who play.

| Member | What it does |
| --- | --- |
| `RhPlayer? Local { get; }` | The player at this computer, or null outside of a world. |
| `IReadOnlyList<RhPlayer> All { get; }` | Everybody, with the player at this computer. |
| `RhView? View { get; }` | Where the player at this computer looks, or null when there is no picture. |

### IRhPlayingSound

`interface IRhPlayingSound`

A sound that is being played.

| Member | What it does |
| --- | --- |
| `bool IsPlaying { get; }` | True until it has ended, also while the file is still being read. |
| `float Volume { get; set; }` | From 0 to 1. |
| `void Stop()` | Ends it. |

### IRhSay

`interface IRhSay : IRhToolGroup`

Messages in the game's chat.

| Member | What it does |
| --- | --- |
| `RhResult ToMe(string text)` | A line that only the player at this computer sees. |
| `RhResult ToEveryone(string text)` | A line for everybody, also for players without OpenRH. Only the host can. At most 200 characters. |

### IRhSession

`interface IRhSession : IRhToolGroup`

What kind of game is running.

| Member | What it does |
| --- | --- |
| `bool IsInMainMenu { get; }` | True in the main menu. |
| `bool IsWorldReady { get; }` | True when the world is loaded, the loading screens are gone and the player is in it. |
| `bool IsHost { get; }` | True when this computer decides what happens: alone, or as the host. |
| `bool IsGuest { get; }` | True when the player joined somebody else's game. |
| `bool IsAlone { get; }` | True in a single player game. |
| `bool IsPaused { get; }` | True while time stands still. |
| `bool IsPauseMenuOpen { get; }` | True while the pause menu is open. With other players, time goes on behind it. |

### IRhSound

`interface IRhSound : IRhToolGroup`

Plays the sound files of your mod: WAV, OGG or MP3. The player's master volume counts. A file is read in the background the first time, so that sound comes a moment later. Sounds at a place or on something end when the player leaves the world; `IRhSound.Play` goes on until you stop it.

| Member | What it does |
| --- | --- |
| `RhResult Prepare(string file)` | Reads a file now, so that it plays at once later. |
| `RhResult<IRhPlayingSound> Play(string file, float volume = 1f, bool loop = false)` | Plays a file everywhere, like music. The volume is from 0 to 1. `loop` repeats it until you stop it. |
| `RhResult<IRhPlayingSound> PlayAt(string file, Vector3 place, float reach = 60f, float volume = 1f, bool loop = false)` | Plays a file at a place. From `reach` metres away it cannot be heard any more. |
| `RhResult<IRhPlayingSound> PlayOn(string file, object target, float reach = 60f, float volume = 1f, bool loop = false)` | Plays a file on something that moves: one of the toolbox's things, or a `GameObject` or `Component` of the game. |

### IRhTimers

`interface IRhTimers`

Runs something later. Time that the game stands still does not count, and a long hitch counts as a short one. Dispose what you get to call it off.

| Member | What it does |
| --- | --- |
| `IDisposable In(Double seconds, Action action, bool untilWorldLeft = false)` | Runs the action once, in that many seconds. With `untilWorldLeft` it is called off when the player leaves the world. |
| `IDisposable Every(Double seconds, Action action, bool untilWorldLeft = false)` | Runs the action again and again, the first time in that many seconds. An action that keeps failing is called off. |
| `IDisposable NextFrame(Action action)` | Runs the action once, in the next frame, also while the game is paused. May be called from another thread, to get back to the game's own. |

### IRhToolGroup

`interface IRhToolGroup`

A group of the toolbox. When something cannot be known, a question answers with false, null or an empty list, and a change answers with a `RhResult` that says why. Nothing in here throws. Use it on Unity's main thread, where all of OpenRH's calls and events come.

| Member | What it does |
| --- | --- |
| `string? Problem { get; }` | Why the group is of no use right now, in words for the player, or null when it is. Fits the `disabledReason` of a button. |

### IRhTripods

`interface IRhTripods : IRhToolGroup`

The tripods in the world.

| Member | What it does |
| --- | --- |
| `IReadOnlyList<RhTripod> All { get; }` | All of them, with the wrecks. |
| `IReadOnlyList<RhTripod> Alive { get; }` | The ones that are alive. |
| `RhTripod? Nearest(Vector3 place, float within = Infinityf)` | The nearest living one, or null when there is none `within` that many metres. |

### IRhWorld

`interface IRhWorld : IRhToolGroup`

Time, weather and ground.

| Member | What it does |
| --- | --- |
| `float? Hour { get; }` | The time of day in hours, from 0 to 24: 21.5 is half past nine in the evening. |
| `RhDayPart? DayPart { get; }` | Which part of the day it is. |
| `bool IsNight { get; }` | True in the dark hours. |
| `int? DaysSurvived { get; }` | How many days the players have survived. |
| `RhWeather? Weather { get; }` | The weather. |
| `Vector3? Waypoint { get; }` | Where the player at this computer put the mark on the map, or null. |
| `float? LandHeight(Vector3 place)` | How high the land is there, without roads, floors and roofs. Null when that part of the map is not loaded. |
| `Vector3? Ground(Vector3 place, float depth = 100f)` | The first solid thing under the place: land, a road, a floor or a roof. Looks from 2 metres above it to `depth` metres below. |
| `Vector3? FreeSpot(Vector3 near, float size = 3f, float within = 30f)` | A free and level spot on solid ground near the place, for something that needs `size` metres. Asks the game many questions, so not every frame. |

### RhAlien

`record RhAlien : RhThing`

An alien that is outside of its tripod and not played by a person.

| Member | What it does |
| --- | --- |
| `new RhAlien(UInt32 Id, Vector3 Position, object Component, bool IsAlive, float Health)` | An alien that is outside of its tripod and not played by a person. |
| `bool IsAlive { get; init; }` | False for a dead one. |
| `float Health { get; init; }` | From 0 to 1. |

### RhDayPart

`enum RhDayPart`

A part of the day.

| Member | What it does |
| --- | --- |
| `Morning` | From about six in the morning. |
| `Afternoon` | From noon. |
| `Evening` | The hours before night. |
| `Night` | From about eight in the evening to six in the morning. |

### RhPlayer

`record RhPlayer : RhThing`

A player.

| Member | What it does |
| --- | --- |
| `new RhPlayer(UInt32 Id, Vector3 Position, object Component, string Name, bool IsLocal, bool IsAlive, float? Health, bool IsInVehicle, bool IsPilotingTripod)` | A player. |
| `string Name { get; init; }` | The name others see. Empty for a moment after joining. |
| `bool IsLocal { get; init; }` | True for the player at this computer. |
| `bool IsAlive { get; init; }` | False when dead or lying on the ground, waiting for help. |
| `float? Health { get; init; }` | From 0 to 1, or null when it is not known yet. |
| `bool IsInVehicle { get; init; }` | True in a car, tank or aircraft. |
| `bool IsPilotingTripod { get; init; }` | True while the player controls a tripod. |

### RhPrecipitation

`enum RhPrecipitation`

What falls from the sky. Rain and snow also make the sky overcast.

| Member | What it does |
| --- | --- |
| `None` | Nothing. |
| `LightRain` | A little rain. |
| `Rain` | Rain. |
| `HeavyRain` | A lot of rain. |
| `Snow0` | The game's first of five kinds of snow. |
| `Snow1` | The second kind. |
| `Snow2` | The third kind. |
| `Snow3` | The fourth kind. |
| `Snow4` | The fifth kind. |
| `Blizzard` | A blizzard. The game makes it; a mod cannot set it. |

### RhResult

`class RhResult`

The answer of a call that may not work: `if (!context.Change.SetHour(21).Ok) ...`. Such calls never throw; `RhResult.Problem` says what was in the way.

| Member | What it does |
| --- | --- |
| `new RhResult(string? Problem)` | The answer of a call that may not work: `if (!context.Change.SetHour(21).Ok) ...`. Such calls never throw; `RhResult.Problem` says what was in the way. |
| `string? Problem { get; init; }` | Why it did not work, in words for the player, or null when it did. |
| `bool Ok { get; }` | True when it worked. |
| `static RhResult Done { get; }` | It worked. |
| `static RhResult Failed(string problem)` | It did not work. |

### RhResult<T>

`class RhResult<T>`

Like `RhResult`, for a call that also gives something back.

| Member | What it does |
| --- | --- |
| `new RhResult<T>(T Value, string? Problem)` | Like `RhResult`, for a call that also gives something back. |
| `T Value { get; init; }` | What it gives back, or null when it did not work. |
| `string? Problem { get; init; }` | Why it did not work, in words for the player, or null when it did. |
| `bool Ok { get; }` | True when it worked. `RhResult.Value` is then not null. |
| `static RhResult<T> Done(T value)` | It worked. |
| `static RhResult<T> Failed(string problem)` | It did not work. |

### RhSky

`enum RhSky`

How many clouds there are.

| Member | What it does |
| --- | --- |
| `Sparse` | Few clouds. |
| `Cloudy` | Clouds. |
| `Stormy` | Storm clouds. |
| `Overcast` | All grey. |

### RhThing

`record RhThing`

Something in the world, as it was when you asked. It does not change afterwards: ask again for its new place.

| Member | What it does |
| --- | --- |
| `UInt32 Id { get; init; }` | The game's number for it. The same on every computer, and as long as it exists. |
| `Vector3 Position { get; init; }` | Where it is, in metres. In the starter project, `ToUnity()` turns it into Unity's kind of place. |
| `object Component { get; init; }` | The game's own object, for what the toolbox does not offer. It may be gone a moment later. |
| `float DistanceTo(Vector3 place)` | Metres to another place. |

### RhTripod

`record RhTripod : RhThing`

A tripod, or its wreck.

| Member | What it does |
| --- | --- |
| `new RhTripod(UInt32 Id, Vector3 Position, object Component, bool IsAlive, bool IsUberpod, bool Is2005, string? Pilot, RhTripodTask Task)` | A tripod, or its wreck. |
| `bool IsAlive { get; init; }` | False for a wreck. |
| `bool IsUberpod { get; init; }` | True for an Uberpod. |
| `bool Is2005 { get; init; }` | True for a tripod of the 2005 film. |
| `string? Pilot { get; init; }` | The name of the player who controls it, or null. |
| `RhTripodTask Task { get; init; }` | What it is doing. Only the host knows. |

### RhTripodTask

`enum RhTripodTask`

What a tripod is busy with.

| Member | What it does |
| --- | --- |
| `Unknown` | Not known, as always for guests: the game only tells the host. |
| `Dead` | It is a wreck. |
| `PlayerControlled` | A player controls it. |
| `Sick` | It is ill. |
| `Capturing` | It catches somebody. |
| `Harvesting` | It empties its cages. |
| `DroppingAliens` | It lets aliens out. |
| `Probing` | Its probe searches a place. |
| `GoingToProbe` | It walks to a place to search it. |
| `SquadMove` | It walks with its group. |
| `SquadCommand` | It follows an order of its group. |
| `AttackingMilitary` | It fights the military. |
| `Chasing` | It hunts somebody. |
| `Wandering` | It walks around. |
| `Idle` | It stands. |

### RhView

`record RhView`

Where the player at this computer looks from, and in which direction.

| Member | What it does |
| --- | --- |
| `new RhView(Vector3 Position, Vector3 Direction)` | Where the player at this computer looks from, and in which direction. |
| `Vector3 Position { get; init; }` | The place of the eye. |
| `Vector3 Direction { get; init; }` | The direction, one metre long. |
| `Vector3 Ahead(float metres)` | The place that many metres ahead. |

### RhWeather

`record RhWeather`

The weather.

| Member | What it does |
| --- | --- |
| `new RhWeather(RhSky Sky, RhPrecipitation Precipitation)` | The weather. |
| `RhSky Sky { get; init; }` | How many clouds there are. |
| `RhPrecipitation Precipitation { get; init; }` | What falls. |
| `bool IsRaining { get; }` | True in rain of any strength. |
| `bool IsSnowing { get; }` | True in snow of any strength. |

## For OpenRH itself

These are public because OpenRH's own parts and its tools share them. A mod does not need them.

| Type | What it is |
| --- | --- |
| `SafeAssetPath` | Path safety helpers ensuring mod asset lookups cannot escape the module's folder. |
| `CrashSuspicion` | Modules that are new or changed since the game last closed normally. One of them may be the reason that it did not. |
| `ModuleSummary` | One module as it is shown to players. |
| `OpenRhSessionReport` | Structured diagnostic summary written to OpenRH/last-session.json so Redline can attach clean loader/patch state to player bug reports. |
| `RhNoLoadedMods` | Used by contexts that do not track loaded mods, such as test doubles. |
| `SafePatchSummary` | One patch as it stands in `last-session.json`. |
| `RhEventBus` | Thread-safe, exception-isolated event bus so a failing subscriber never blocks other mods. |
| `SteamManifestParser` | Parses Steam appmanifest ACF files to read the installed game build ID. |
| `WotWProfileParser` | Parses the game's WotWMods/profile.json to determine which .wotwmod data mods are enabled. |
| `IRhOverlayRenderer` | Implemented by the module that draws the overlay. |
| `RhButton` | A button. |
| `RhChoice` | One of a list. |
| `RhControl` | One control of an overlay page. Made by the methods of `RhOverlayPage`. |
| `RhKeyBind` | A key the player can change. |
| `RhList` | Rows that come and go. |
| `RhOverlayRegistry` | Holds the pages of all mods and hands them to whichever renderer is attached. All calls are expected on Unity's main thread. |
| `RhPicture` | A picture across the page. |
| `RhSection` | A title with the controls after it. |
| `RhSlider` | A number on a track. |
| `RhText` | A line of text. |
| `RhToggle` | A switch. |
| `GameTypeResolver` | Resolves a patch target type name against loaded assemblies. Shared by OpenRH.Core and the offline preflight so both agree on what a name means. |
| `ISafePatchEngine` | Low-level patch backend implemented by OpenRH.Core (HarmonyX) or a mock in unit tests. |
| `PatchSignatureValidator` | Checks Prefix/Postfix/Finalizer parameters against a target using the injection rules of HarmonyX 2.10.2 (the version MelonLoader ships), so mistakes are named before Harmony fails. Anything not clearly wrong is accepted. |
| `SafePatchCoordinator` | Pure, testable coordinator that verifies target types, method signatures, game-build checks, and kill-switches before handing off to `ISafePatchEngine`. |
| `IRhPatchConfig` | Global OpenRH patch policy and per-patch kill-switch settings. |
| `IRhToolboxHost` | A context whose toolbox can be filled. For OpenRH itself. |
| `RhNoTimers` | Timers for contexts without any, such as test doubles: they never run. |
| `RhToolbox` | Holds the groups of the toolbox. The part of OpenRH that knows the game's classes puts them in, each on its own; until then, and when one cannot start, the group answers that it is not available. |
