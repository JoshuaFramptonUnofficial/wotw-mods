# Sounds, pictures and files

Sound sets and loading pictures need no code. `examples/SoundPack` in the SDK is a complete mod of that kind: put its `Mods` folder in a ZIP and it is ready.

Everything a mod ships goes into one folder, named after its id:

```text
Mods/OpenRH/Assets/<your mod's id>/
```

In a project of the SDK, put the files in the project's folder `Assets`. `-t:Install` and `-t:Zip` bring them to the right place.

## Sound sets

Make a folder `Sounds/<name of the set>/` with your files. Players choose the set on the overlay's page *Sounds*. A mod can have several sets. WAV and OGG are best: MP3 only works where Windows can read it, and it adds a short silence at the start, which you hear in loops.

- **A file with the exact name of a sound of the game replaces it.** `Click.wav` replaces `Click`. The names are in `Documentation/Reference/GameSounds.txt` of the game's Mod SDK, and the page *Sounds* can save a list of what is loaded.
- For other file names, add a `sounds.json` as in the game's own sound packs. `gainDb` makes a sound louder or softer, but never so loud that it distorts.

```json
{ "replace": [ { "clip": "Hover", "with": "my_hover", "gainDb": -3 } ] }
```

Good to know:

- A sound is replaced everywhere in the game. If a mod of yours has a sound with a name the game uses too, rename yours.
- The game ties some timing and loudness to the names of sounds. Its `SoundPacks.md` says which.
- Changes work within seconds, also during a game. The game's own sound packs come first, then the player's own files, then sound sets.
- Sounds stay in memory: about 23 MB for a minute of 48 kHz stereo. One file can be 10 minutes and 200 MB, and all of them together 1 GB.

## Loading pictures

Put PNG or JPG files in `LoadingScreens/`. Players find them on the overlay's page *Loading screens*. 1920 by 1080 is a good size.

## Your own sounds and pictures in code

`ResolveModuleAssetPath` (from `context.Assets`, `IRhAssetLoader`) finds a file of your mod. `WavPcmParser` reads a WAV into a `WavPcmData`, which Unity can play:

<!-- code: tools/GuideSamples/Samples.cs#sound -->
```csharp
var file = context.Assets.ResolveModuleAssetPath(ModInfo.Id, "bell.wav");
var wav = WavPcmParser.ParseFile(file);
var clip = AudioClip.Create("bell", wav.SampleFrames, wav.Channels, wav.SampleRate, false);
clip.SetData((Il2CppStructArray<float>)wav.Samples, 0);
clip.hideFlags = HideFlags.HideAndDontSave; // or the game removes it with the next level
```

A picture on a page of your own:

<!-- code: tools/GuideSamples/Samples.cs#picture -->
```csharp
var picture = new Texture2D(2, 2) { hideFlags = HideFlags.HideAndDontSave };
ImageConversion.LoadImage(picture, (Il2CppStructArray<byte>)File.ReadAllBytes(context.Assets.ResolveModuleAssetPath(ModInfo.Id, "map.png")));
context.Overlay.AddPage(ModInfo.Id, "Map").Picture(() => picture);
```

The `hideFlags` matter. The game removes everything it thinks nobody uses each time a level loads.

## Objects made in Unity

> No released mod has used asset bundles or components of its own yet. They should work. If you try and they do not, please tell us.

You can load objects from a Unity asset bundle. It must be made with the game's Unity version, which is on the overlay's page *OpenRH*.

<!-- code: tools/GuideSamples/Samples.cs#bundle -->
```csharp
var path = context.Assets.ResolveModuleAssetPath(ModInfo.Id, "lamp.bundle");
if (!context.Assets.TryLoadAssetBundle(path, out var bundle, out var error)
    || !context.Assets.TryLoadAssetFromBundle(bundle!, "Lamp", typeof(GameObject), out var lamp, out error))
{
    _log.Error($"The lamp cannot be loaded: {error}");
}
```

A component of your own needs a special constructor, and must be made known to the game once through `context.Components` (`IRhComponentRegistry`), before you add it to an object:

<!-- code: tools/GuideSamples/Samples.cs#component-class -->
```csharp
public sealed class Spinner : MonoBehaviour
{
    public Spinner(IntPtr pointer) : base(pointer) { } // the game needs this one

    private void Update() => transform.Rotate(0f, 90f * Time.deltaTime, 0f);
}
```

<!-- code: tools/GuideSamples/Samples.cs#component -->
```csharp
if (!context.Components.RegisterInIl2Cpp<Spinner>(out var problem))
{
    _log.Error($"Spinner cannot be used: {problem}");
}
```
