# Night Circuit

A theme for the Claude desktop app: a city at night, seen from inside.
Blue-black panels, a hazard-yellow accent and cyan-edged boxes. A skyline with
lit windows stands at both sides of the window: its light glows through the
frosted sidebar and right panel, its towers show sharp in the strips beside
the conversation, and the conversation itself is left clear. The city's lights
move, slowly: windows pulse, neon signs light up block by block, red roof
lights blink, and the glow behind the panels swells and fades. Your own messages are
navy slabs, tool calls are rounded strips, and there is a quiet city ambience
with soft cues once you press the speaker in the title bar. Dark mode only.
The palette and artwork are original.

It is a Claude Code plugin: one hooks module that sets the app's colors, the
conversation's style and the sound, and draws the backdrop.

## Install

At the prompt of a Claude Code session, type:

```
/plugin install night-circuit --marketplace wahnahbe/night-circuit
```

Answer `y` to add the marketplace, then pick a scope (user, for every
project). Start a new session in the desktop app to see the theme. Turn it on
or off from the plugin list like any other plugin.


### Running it from a folder (for editing)

To work on the theme, load it straight from a clone instead. The theme is
loaded from wherever this folder lives, so put it somewhere permanent first.

**Windows** (PowerShell):

    git clone https://github.com/wahnahbe/night-circuit.git "$env:USERPROFILE\.claude\mods\night-circuit"
    powershell -ExecutionPolicy Bypass -File "$env:USERPROFILE\.claude\mods\night-circuit\install.ps1"

**Linux / macOS**:

    git clone https://github.com/wahnahbe/night-circuit.git ~/.claude/mods/night-circuit
    ~/.claude/mods/night-circuit/install.sh

Then quit Claude completely and open it again.

The install script only edits `~/.claude/settings.json` (on Windows,
`%USERPROFILE%\.claude\settings.json`): it adds this folder to
`env.CLAUDE_CODE_PLUGIN_DIRS` and sets `CLAUDE_CODE_PLUGIN_DIR_WATCH` to `1` so
the app reloads the theme when its files change. It keeps a one-time backup
next to the file, named `settings.json.bak-before-night-circuit`.

If your Claude sessions on Windows run inside WSL, install it inside WSL with
the Linux steps instead, because that is where those sessions read their
settings.

## Update

Installed as a plugin: `/plugin update night-circuit`, then `/reload-plugins`.

From a folder: `git -C ~/.claude/mods/night-circuit pull`
(Windows: `git -C "$env:USERPROFILE\.claude\mods\night-circuit" pull`). The
app picks the change up by itself; restart it if it does not.

## Remove

Installed as a plugin: `/plugin uninstall night-circuit`.

From a folder: delete the `CLAUDE_CODE_PLUGIN_DIRS` and
`CLAUDE_CODE_PLUGIN_DIR_WATCH` lines from the `env` block of `settings.json`
(or restore the backup), restart Claude, then delete this folder.

## If no backdrop shows at all

With this theme's glass on, the app turns every panel and the conversation
area into solid color when the system asks for **more contrast**, and then
none of the backdrop is visible. Check:

- **Linux (GNOME):** the app treats a GTK theme whose name contains
  "HighContrast" as that request, even with the High Contrast switch off. See
  what is set with `gsettings get org.gnome.desktop.interface gtk-theme`; with
  for example `Yaru-dark` or `Adwaita-dark` the backdrop shows.
- **Windows:** Settings > Accessibility > Contrast themes set to None.
- **macOS:** System Settings > Accessibility > Display > Increase contrast
  and Reduce transparency off.
- **In the app:** its own contrast setting, if you turned one on.

## If the backdrop shows but does not move

The app decides whether a backdrop may animate. Check, in this order:

1. **Hardware acceleration is on.** With it off the app draws every backdrop
   still. In the app: Help > Troubleshooting > "Disable Hardware Acceleration"
   must be unticked, then restart.
2. **The system is not asking for reduced motion.** Windows: Settings >
   Accessibility > Visual effects > Animation effects on. GNOME: Settings >
   Accessibility > Seeing > Reduce Animation off.
3. **You changed the drawing.** See the rules below; breaking one makes the app
   refuse to animate the whole backdrop without any error.

## Layout

The two clusters of towers hang from the window's bottom corners and are sized
for the sidebar (288 px) and the right panel (320 px) both being open
(`SIDEBAR_PX` and `RIGHT_PANEL_PX` in `hooks/register.tsx`).

The app's glass decides what you see of them. A side panel is a strong tint
over the backdrop blurred by 56 px or more, whatever blur the theme asks for,
so under a panel the city is only a glow. The strip between a panel and the
conversation column is left sharp when it is wider than 96 px, so each cluster
runs on about 110 px past its panel and the towers show there. Close a panel
and the towers under it are sharp too. The wider the window, the more city.

## The skyline

The towers are a real 3D model, made in Blender. A theme's backdrop is one SVG
and cannot hold a render or load a mesh, so `blender/export_skyline.py` looks
through the model's camera and writes every wall it can see as a flat shape,
shaded by which way the wall faces and how far away it is.

In `blender/skyline.blend` (Blender 5.x) the camera named **Window** is the app
window, 1848 x 1000 pixels: look through it to see the backdrop. To change the
city, edit or replace what is in the **Skyline** collection, save, then run
from this folder:

    blender -b blender/skyline.blend --factory-startup -P blender/export_skyline.py

- A face's material says what it is: `window.yellow` and `window.cyan` are lit
  windows, `window.blink.a`, `.b` and `.c` go dark and come back over half a
  minute, `window.pulse.a` to `.d` pulse every few seconds, `sign.magenta` and
  `sign.cyan` are the lit blocks of a neon sign on its `sign.board`, `beacon`
  is a red roof light, and anything else is a wall. How fast each kind moves
  is set in the `<style>` at the top of the scene in `hooks/register.tsx`.
- Keep the left cluster inside the left 400 pixels of the frame and the right
  one inside the right 430: the panel plus the strip beside it. The script
  prints each row's extent.
- Keep it light: the whole backdrop should stay under about 55,000 characters,
  and the script prints what the model comes to (the city is about 13,000).
- `blender/build_skyline.py` rebuilds the original city from nothing.

Keep the theme's glass on. Glass is what lets the backdrop's light through the
side panels; without it they are opaque and the backdrop only shows behind the
conversation.

## Changing it

Everything is in `hooks/register.tsx`: the palette at the top (`makeColors`),
the backdrop, built as one SVG string around the skyline, then the
conversation's style (`STYLE`) and the sound (`SOUND`). An app build that does
not take a style or a sound still gets the colors and the backdrop.

Rules the desktop app enforces on a custom backdrop, as of November 2026. The
comment at the top of the scene code has the detail.

- No `@media` rules except `prefers-reduced-motion` and `prefers-color-scheme`.
  Window-size rules (`min-width`, `aspect-ratio`) make the app refuse to
  animate the drawing at all.
- No `viewBox` tricks needed: one unit is one pixel, and the drawing is given
  the window's size. Hang things from the right or bottom edge with a nested
  `<svg x="100%" y="100%" overflow="visible">`.
- Plain SVG shapes, gradients, patterns, clip paths, text and `<style>` only.
  No viewport units, backslashes, external or `data:` urls, `shape-rendering`
  or `vector-effect`.
- Nothing may flicker: the app permanently stops a backdrop in which a spot
  changes brightness four times within a second over a noticeable area, or
  one that takes more than about 5 ms a frame to draw.

`hooks/make-colors.js` and `hooks/make-colors.d.ts` are the color helper that
ships with Claude Code's mod tooling, copied in unchanged.

`hooks/backdrop.test.tsx` checks that the scene renders; run it with
`claude plugin test .`.
