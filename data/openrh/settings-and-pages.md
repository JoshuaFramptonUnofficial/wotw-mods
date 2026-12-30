# Settings and overlay pages

You describe a page; OpenRH draws it, and it looks like the rest of the overlay. The whole mod from this guide is `examples/SettingsPage` in the SDK.

## Saved settings

<!-- code: sdk/examples/SettingsPage/SettingsPage.cs#settings -->
```csharp
_enabled = new RhSetting<bool>(context.Settings, ModInfo.Id, "Enabled", true, "Show the time when the key is pressed.");
_hours = new RhSetting<float>(context.Settings, ModInfo.Id, "HoursToAdd", 0f, "Hours to add to Greenwich time.");
_key = new RhSetting<string>(context.Settings, ModInfo.Id, "Key", "PageDown", "The key that shows the time.");
```

Each `RhSetting` has a key, a default value and a description. It is read from `UserData/OpenRH/<your mod's id>.cfg`, or created there. Set `Value` and it is saved a moment later. `Changed` tells you when the player changed it, and `Reset` goes back to the default.

`T` can be a bool, a number, a text or an enum. For anything unusual, `context.Settings` (`IRhSettingsStore`) has `GetOrCreate`, `Set`, `SaveSoon` and `Save`.

## A page

`context.Overlay` (`IRhOverlay`) makes a page with `AddPage`. Every method of the page (`RhOverlayPage`) gives the page back, so you can write them in a row:

<!-- code: sdk/examples/SettingsPage/SettingsPage.cs#page -->
```csharp
context.Overlay.AddPage(ModInfo.Id, "Clock")
    .Section("Clock")
    .Text(() => $"It is {Time()}.")
    .Toggle("Show the time", _enabled)
    .Slider("Hours to add", _hours, -12f, 12f, 1f, "0 h", disabledReason: () => _enabled.Value ? null : "Switch the clock on first.")
    .KeyCombination("Key", _key)
    .Section("Try it")
    .Button("Show the time now", Show);
```

| Control | For |
| --- | --- |
| `Section` | A title for what follows |
| `Text` | A line of text, fixed or changing |
| `Toggle` | On or off |
| `Slider` | A number. The format is a .NET number format with a unit: `0 km/h`, `0%` |
| `Choice` | One of a list |
| `Button` | Doing something once |
| `KeyBind`, `KeyCombination` | A key, or a key with Ctrl, Shift and Alt |
| `List` | Rows that come and go, with buttons |
| `Picture` | A texture |

- With an `RhSetting`, a control gets a Reset button when the value is not the default. `Toggle` and `Slider` also take two functions instead, to read and to write a value of your own.
- `disabledReason` returns why a control cannot be used right now, or null when it can. The player sees the reason.
- Texts, values and `disabledReason` are asked every frame while the page is visible, so keep them quick. Clicks and changes come outside of drawing.
- `WhenShown` runs each time the player opens the page. Use it to look things up again, or to `Clear` the page and build it anew.

A list with buttons:

<!-- code: tools/GuideSamples/Samples.cs#list -->
```csharp
context.Overlay.AddPage(ModInfo.Id, "Lights")
    .List(() => _lights.Select(light => new RhListRow(
            light.name,
            new RhRowAction(light.enabled ? "Off" : "On", () => light.enabled = !light.enabled))
        { Detail = $"Brightness {light.intensity:0}" }).ToList(),
        emptyText: "No lights yet.");
```

## A key of your own

<!-- code: sdk/examples/SettingsPage/SettingsPage.cs#key -->
```csharp
public override void OnUpdate()
{
    // While the overlay is open, keys belong to it.
    if (_enabled.Value && !_context.Overlay.IsOpen && WasPressed(_key.Value))
    {
        Show();
    }
}

private static bool WasPressed(string text)
{
    var keyboard = Keyboard.current;
    if (keyboard is null || !RhKeyCombo.TryParse(text, out var combo) || !Enum.TryParse<Key>(combo.Key, out var key))
    {
        return false;
    }

    return keyboard[key].wasPressedThisFrame
        && keyboard.ctrlKey.isPressed == combo.Ctrl
        && keyboard.shiftKey.isPressed == combo.Shift
        && keyboard.altKey.isPressed == combo.Alt;
}
```

- Do nothing while `Overlay.IsOpen` is true.
- `KeyBind` saves one key. `KeyCombination` may save `Ctrl+Insert`, which `RhKeyCombo.TryParse` takes apart.
- The game uses most keys itself: every letter, F1 to F11, Tab, Space and Enter. Free are for example Page Up, Page Down and End. Let the player change yours.

## Short messages

`context.Overlay.Toast("...")` shows a line on the screen, also while the overlay is closed. Without the overlay all of this still works and shows nothing.
