# Connections for port settings menus

The keyboard and mouse bindings editor, mounted keyboard roles, native menus and their translations belong to the menu code. The optional mouse sensitivity panel and audio output row use `port/kz2/kz2_menu_connections.h`.

Register the appropriate handler with `kz2menu::connect` once after initializing the feature and before the guest loads its pages. Register only for supported configurations where the feature is enabled. Both panels require the existing `KZ2_MENU_PAGES` bridge. The sensitivity panel is within the opt-in `KZ2_KEYBOARD_EDITOR=1` menu. Each panel stays hidden until its own handler is registered.

Handlers receive the command without the `mouse ` or `audio ` prefix. Write a NUL-terminated reply within capacity and return `true`. Return `false` for unexpected commands. Invoke neither the menu bridge nor guest Lua from inside the handler, which is called synchronously.

| Provider | Commands and replies |
| --- | --- |
| `kz2menu::Settings::Mouse` | `get sens`, `get zoom`, `set sens <value>` and `set zoom <value>` return the active slider value as a decimal with two digits after the point. The menu exposes 0.10–4.50 in steps of 0.05, with a displayed reset value of 2.00. `get invert` and `cycle invert` return `0` or `1`. `reset` returns `ok` after restoring the defaults. `save` returns `ok`, `pending` or `error`. `flush` finishes any pending write and returns `ok` or `error`. |
| `kz2menu::Settings::Audio` | `get` returns the configured output. `cycle` advances through `AUTO`, `2.0`, `2.1`, `5.1`, saves the choice and returns the saved value. Return the last saved value if saving fails. The menu translates `AUTO` for display and the provider applies the choice on the next launch. |

The mouse provider owns sensitivity, calibration, persistence and the look path on foot. The audio provider owns output discovery, selection, persistence and playback. Develop each provider on a separate branch based on the menus branch. Each provider can be integrated after Menus independently of the other.
