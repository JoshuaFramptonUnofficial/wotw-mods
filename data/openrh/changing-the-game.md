# Changing the game

You change the game by hooking into one of its methods: your code runs before it or after it. This is called a patch. OpenRH applies patches with Harmony and checks each one first, so a patch that no longer fits is switched off and named, and does not crash the game. The mod in this guide is `examples/LightningBrightness` in the SDK.

## A patch

<!-- code: sdk/examples/LightningBrightness/LightningBrightness.cs#patch -->
```csharp
[RhSafePatch(
    "example.lightning.flash",                      // a name that never changes
    "LightningStrikeFlash", "SetIntensity",         // the game's class and method
    27720280)]                                      // the Steam builds it was tried on
internal static class FlashPatch
{
    // "value" is the name of the method's own parameter. With "ref" it can be changed.
    public static void Prefix(ref float value)
    {
        value *= LightningBrightness.Brightness?.Value ?? 1f;
    }
}
```

OpenRH finds every class marked with `RhSafePatch` in your mod and applies it. You do not register anything.

- **The id** never changes. Players can switch a single patch off by it.
- **The class** is written as in the game, with its namespace if it has one. **The method** may be private.
- **The builds** are the Steam builds you tried it on. On another one the patch still runs if it fits, and the log mentions it. The number is on the overlay's OpenRH page.

## What your methods can do

| Method | Runs | Can |
| --- | --- | --- |
| `Prefix` | Before | Change the parameters with `ref`. Return `false` (as a `bool` method) to skip the game's own code |
| `Postfix` | After | Read or change the result with `ref __result` |
| `Finalizer` | After, also when the method failed | Look at `__exception` |

Parameters are matched by name:

- the same name as in the game's method: that parameter
- `__instance`: the object the method belongs to, typed as the game's class
- `__result`: what the method returns

`Transpiler`, which rewrites a method's code, does not work on the game's own methods: they are not C# any more by the time the game runs.

## Finding the right method

The game's classes are DLLs in `MelonLoader\Il2CppAssemblies` in the game folder; most are in `Assembly-CSharp.dll`. Open them in [ILSpy](https://github.com/icsharpcode/ILSpy) or browse them in your editor. You see every class, field and method with its parameters, but not the code inside.

In your own code, most of the game's classes are in the namespace `Il2Cpp`: write `using Il2Cpp;`.

- **Check that the method is really called.** The game often has a second, faster version of a method and never calls the old one. A patch on the old one applies without complaint and does nothing. Try with a line in the log first.
- **Very short methods can share their code with others**, and a patch then changes all of them. Prefer a method that does something.
- `Update` is often empty, because one manager updates many objects at once. Look for a method with `Tick` in its name.
- Several methods with the same name: say which one by its parameters.

<!-- code: tools/GuideSamples/Samples.cs#overload -->
```csharp
[RhSafePatch("openrh.guide-samples.overload", "UnityEngine.AudioSource", "PlayOneShot",
    ParameterTypeNames = new[] { "AudioClip", "Single" })]
```

## Checking it without the game

`dotnet build` looks up every patch in the classes of your installed game. It stops with a line like this when one does not fit:

```text
FAIL  example.lightning.flash  DisabledError: Patch signature mismatch: Prefix parameter 'brightness' does not match any parameter of the target. Target Il2Cpp.LightningStrikeFlash.SetIntensity has parameters: value.
```

It cannot tell whether the method is ever called, or whether your change is a good one. For that, play.

## Code that runs often

OpenRH switches a callback of your module off after five errors in a row. Inside patches, do the same with `RhFaultGuard`:

<!-- code: tools/GuideSamples/Samples.cs#guard -->
```csharp
[RhSafePatch("openrh.guide-samples.guard", "LightningStrikeFlash", "Awake")]
internal static class GuardedPatch
{
    private static readonly RhFaultGuard Guard = new("lightning colour", onTrip: OpenRhRuntime.RequireCurrent().CreateLogger(ModInfo.Name).Warn);

    public static void Postfix(LightningStrikeFlash __instance) => Guard.Run(() =>
    {
        __instance.GetComponent<Light>().color = Color.red;
    });
}
```

## Showing the player what works

`context.Patches.GetResult` tells you what became of a patch, as a `SafePatchResult` with a `PatchState` and a reason. Use it to grey out a setting that has no effect:

<!-- code: sdk/examples/LightningBrightness/LightningBrightness.cs#patch-state -->
```csharp
const string patch = "example.lightning.flash";
context.Overlay.AddPage(ModInfo.Id, "Lightning")
    .Slider("Brightness", Brightness, 0f, 2f, 0.05f, "0%",
        disabledReason: () => context.Patches.GetResult(patch) is { State: PatchState.Applied or PatchState.AppliedUncheckedBuild }
            ? null
            : "This does not work with your version of the game.")
    .Text(() => $"Uberpods in this level: {_uberpods}");
```

`context.Patches` (`ISafePatchRegistry`) can also apply a patch from code, with a `SafePatchDescriptor`. You need that only when the method is not known beforehand.

## Mods for another mod

If your mod only makes sense together with a certain `.wotwmod`, name it. OpenRH then leaves your mod off while the other one is off, and says so on the page *Mods*. The id is in the other mod's `mod.json`.

<!-- code: tools/GuideSamples/Samples.cs#needs-mod -->
```csharp
[OpenRhModule(ModInfo.Id, ModInfo.Name, ModInfo.Version, ModInfo.Author,
    RequiredDataModIds = new[] { "id.of.the.wotwmod" })]
```

`context.Game` (`IRhGameInfo`) tells you the same while running, with `IsDataModActive`, and also the game's folder and its Steam build.
