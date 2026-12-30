# Your first mod

From nothing to a mod with its own page in the game.

## What you need

- Windows, and the game with OpenRH installed. **Start the game once with OpenRH.** At that first start it writes down the game's classes, and your mod is built against them.
- The [.NET SDK](https://dotnet.microsoft.com/download), version 8 or newer. "SDK", not "Runtime".
- An editor. Visual Studio, Rider and Visual Studio Code with the C# extension all work.
- Some C#. You do not need Unity.

## Make it yours

1. Unpack the OpenRH SDK somewhere outside the game folder.
2. Copy the folder `MyMod` and give the copy the name of your mod. Rename `MyMod.csproj` in it the same way.
3. Open the `.csproj` file and change these four lines:

```xml
<ModId>yourname.my-mod</ModId>
<ModName>My Mod</ModName>
<ModVersion>1.0.0</ModVersion>
<ModAuthor>Your Name</ModAuthor>
```

The id is made of small letters, digits, dots and hyphens. Choose it once and never change it: players' settings are kept under it.

Keep your folder beside the SDK's `openrh` folder, or below the folder that has it. The project looks for it there.

## Build it

Open a terminal in the folder of your mod:

```powershell
dotnet build
```

This finds the game through Steam, builds the mod, and checks that every change it makes to the game fits your version of the game. If the game is not found, add `-p:GameDir="D:\Games\The War of the Worlds Red Horizon"`.

## Try it

Close the game, then:

```powershell
dotnet build -t:Install
```

Start the game and open the overlay (Insert, unless you chose another key). Your mod has a page with a button, and the page *Mods* lists it.

## What is in it

<!-- code: sdk/MyMod/MyMod.cs -->
```csharp
using OpenRH.API;

[OpenRhModule(ModInfo.Id, ModInfo.Name, ModInfo.Version, ModInfo.Author)]
public sealed class MyMod : OpenRhModule
{
    public override void OnInitialize(IRhContext context)
    {
        context.CreateLogger(ModInfo.Name).Info("Hello from my mod!");

        context.Overlay.AddPage(ModInfo.Id, ModInfo.Name)
            .Text("My mod is running.")
            .Button("Say hello", () => context.Overlay.Toast("Hello!"));
    }
}
```

- `OnInitialize` runs once when the game starts. `context` is everything OpenRH offers your mod.
- `ModInfo` is made from the four lines in the `.csproj`, so each stands in one place.
- `CreateLogger` writes to the log, which Redline shows on its OpenRH page.

`OpenRhModule` has more methods to override: `OnGameReady`, `OnUpdate`, `OnFixedUpdate`, `OnLateUpdate`, `OnGui`, `OnSceneLoaded`, `OnSceneUnloaded` and `OnShutdown`. The [API reference](api-reference.md) says when each one runs.

## When OpenRH is updated

Your project uses the OpenRH in your game folder. When Redline updates it, the next `dotnet build` can already use what is new, and [What's new](whats-new.md) says what that is. You only need a new SDK for newer examples and guides.

## Next

[Settings and overlay pages](settings-and-pages.md) gives your mod something to set, and [Changing the game](changing-the-game.md) lets it do something.
