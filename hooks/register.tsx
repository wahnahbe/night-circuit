import type { Register, ThemeSetArgs } from 'claude-code'

import { makeColors } from './make-colors.js'
import { SKYLINE } from './skyline-art.js'

// Night Circuit: a city at night, seen from inside. Blue-black panels, a
// hazard-yellow accent, and cyan / red / green / amber as signal colors. A
// skyline stands behind the two side panels, softened by their glass, and the
// conversation between them is left clear. Dark only: there is no daytime half.
const YELLOW = '#f7e600'
const CYAN = '#16d6f0'
const RED = '#ff2d55'
const GREEN = '#22e08f'
const AMBER = '#ff9d1c'
const MAGENTA = '#e389ff'
const EDGE = '#7df3ff'

const SCENE_NAME = 'night-circuit'

const { theme, problems } = makeColors({
  label: 'Night Circuit',
  only: 'dark',
  contrast: 'more',
  // Code is colored from these: keywords yellow, strings green, literals cyan,
  // names red, variables amber.
  roles: { accent: YELLOW, danger: RED, success: GREEN, warning: AMBER, pro: CYAN },
  dark: {
    gray: {
      anchors: {
        'surface-0': '#090a10',
        // Boxes: cards, panels and menus are a deep navy, a step apart from
        // the blue-black page, so each reads as a lit panel.
        'surface-1': '#0c1120',
        'surface-2': '#101829',
        'surface-3': '#141d31',
        'text-primary': '#e9f6f4',
        'text-secondary': '#b4cbcd',
        'text-muted': '#8aa3a8',
      },
      // Every border, focus ring and track is this color at low opacity, so
      // the edge of each box is a cyan line instead of a gray one.
      stops: { 0: EDGE },
    },
    git: {
      added: GREEN,
      removed: RED,
      modified: CYAN,
      merged: MAGENTA,
      closed: '#ff6b86',
      conflicting: AMBER,
      draft: '#8aa3a8',
    },
  },
})

// HOW THE DESKTOP APP DRAWS A BACKDROP (read from its live code, Nov 2026).
//
// Only a short allowlist of built-in scenes may animate inside the frame.
// Every other scene is drawn STILL there (the app removes every animation and
// SMIL element), and its motion is played by the app's own player: the same
// markup shown as an image, given the window's width and height. The player
// takes a drawing only if:
//   - it is well-formed XML made of plain SVG shapes, gradients, patterns,
//     clip paths, text and <style>;
//   - its CSS has no @media rule other than prefers-reduced-motion or
//     prefers-color-scheme. Window-size rules (min-width, aspect-ratio) get
//     the whole drawing refused, and it then never moves;
//   - it has no viewport units, backslashes, external urls, or the
//     shape-rendering / vector-effect properties.
// While it plays, the app samples it every frame and stops it for good if it
// flashes (a pixel changing brightness four times within a second, over a
// quarter of a 341 x 256 pixel area) or costs more than 5.5 ms a frame.
//
// So this drawing has no viewBox and no size rules. One unit is one pixel, and
// everything hangs from the window's edges through nested <svg> elements
// placed with percentages: x="100%" is the right edge, y="100%" the bottom.
//
// THE SKYLINE. Two clusters of towers, modeled in Blender
// (blender/skyline.blend) and written out as flat shapes by
// blender/export_skyline.py. The left cluster hangs from the window's bottom
// left corner, the right one from its bottom right corner.
//
// WHAT THE GLASS DOES TO IT (read from the app's stylesheet, 2026-12-08). With
// glass on, a side panel is the tint at 74% over the backdrop blurred by 56 px
// or more, whatever blur and opacity the theme asks for. So under a panel a
// tower is only light and dark, and what gets through is big, bright color:
// the sky's light and the three glows below. The conversation area is the
// tint at the theme's own opacity and blur, and that cover fades out across
// the strip beside the column when the strip is wider than 96 px. So each
// cluster runs on past its panel across that strip, where it is sharp, and
// stops at the column: nothing is drawn behind the words. Close a panel and
// the towers under it are sharp too.
//
// When the system asks for more contrast, the app makes all of this glass
// solid and none of the backdrop shows. On Linux the app takes a GTK theme
// whose name has "HighContrast" in it as that request.
const SIDEBAR_PX = 288
const RIGHT_PANEL_PX = 320
// How far past a panel a cluster runs. blender/build_skyline.py has the same
// number as STRIP_PX; the towers there end about 20 px further in.
const STRIP_PX = 112
// The sky starts fading this far inside a panel's edge, so the strip beside
// the panel is a glow against the panel and not a hard bar of light.
const FADE_LEAD_PX = 36
// The page behind everything. It is the same color as the glass tint, so the
// conversation's cover and the bare strips beside it come out one color.
const GROUND = '#0a0f1c'

// One cluster, back to front, in a space whose 0,0 is the bottom corner it
// hangs from: the city's light on the sky, the far row, two glows hanging in
// the air in front of it, the middle row, a third glow and haze, the near row. `side` is the corner: 1 for the left
// cluster, which grows to the right, -1 for the right one. The sky fades out
// across the strip, toward the conversation.
const cluster = (rows: { far: string; mid: string; near: string }, panel: number, side: 1 | -1): string => {
  const width = panel + STRIP_PX
  const left = side > 0 ? 0 : -width
  const x = (fromEdge: number): number => side * fromEdge
  const middle = x(panel / 2)

  return `<rect class="breathe" x="${left}" y="-1060" width="${width}" height="1100" fill="url(#sky)"/>
<rect x="${side > 0 ? panel - FADE_LEAD_PX : -width}" y="-1060" width="${STRIP_PX + FADE_LEAD_PX + 1}" height="1100" fill="url(#fade${side > 0 ? 'R' : 'L'})"/>
${rows.far}
<circle class="glow b" cx="${x(panel * 0.42)}" cy="-560" r="220" fill="url(#glowM)"/>
<circle class="glow" cx="${x(panel * 0.56)}" cy="-250" r="240" fill="url(#glowC)"/>
${rows.mid}
<circle class="glow c" cx="${x(panel * 0.24)}" cy="-170" r="130" fill="url(#glowY)"/>
<ellipse cx="${middle}" cy="0" rx="${Math.round(panel * 0.6)}" ry="240" fill="url(#haze)"/>
${rows.near}`
}

// What moves, none of it faster than a slow breath:
//   - about a quarter of the lit windows pulse, over 4 to 8 seconds, and each
//     tower starts its pulse at a different moment (.d0 to .d5);
//   - a few more windows go dark and come back over half a minute or more;
//   - each neon sign lights up block by block from the top, holds, and goes
//     dark the same way;
//   - the red light on a mast or spire pulses;
//   - the light on the sky breathes, and the three glows in each cluster swell,
//     fade and drift up and down. Under a panel only this last kind shows.
// The app stops a backdrop that flashes: a spot going light and dark four
// times within a second. Nothing here turns more than twice in three seconds.
// At rest (reduced motion, or wherever the app draws the backdrop still)
// every window and sign is lit.
const SCENE = `<svg xmlns="http://www.w3.org/2000/svg">
<style>
.win{animation:win 31s ease-in-out infinite}
.win.b{animation-duration:43s;animation-delay:-17s}
.win.c{animation-duration:57s;animation-delay:-29s}
@keyframes win{0%,42%{opacity:1}50%,92%{opacity:.08}100%{opacity:1}}
.pulse{animation:pulse 4.6s ease-in-out infinite}
.pulse.b{animation-duration:6.2s}
.pulse.c{animation-duration:7.8s}
.pulse.d{animation-duration:3.8s}
.d1{animation-delay:-1.3s}.d2{animation-delay:-2.9s}.d3{animation-delay:-.7s}.d4{animation-delay:-3.6s}.d5{animation-delay:-2.1s}
@keyframes pulse{0%,100%{opacity:1}50%{opacity:.18}}
.sign path{animation:sign 7s ease-in-out infinite}
.sign.b path{animation-duration:9.5s}
.sign.c path{animation-duration:6s}
.sign path:nth-child(2){animation-delay:.4s}
.sign path:nth-child(3){animation-delay:.8s}
.sign path:nth-child(4){animation-delay:1.2s}
.sign path:nth-child(5){animation-delay:1.6s}
@keyframes sign{0%{opacity:.12}10%,78%{opacity:1}90%,100%{opacity:.12}}
.beacon{animation:beacon 3.2s ease-in-out infinite}
.beacon.b{animation-duration:2.7s;animation-delay:-1.1s}
.beacon.c{animation-duration:3.9s;animation-delay:-2s}
@keyframes beacon{0%,100%{opacity:.2}50%{opacity:1}}
.breathe{animation:breathe 11s ease-in-out infinite}
@keyframes breathe{0%,100%{opacity:.8}50%{opacity:1}}
.glow{animation:glow 7s ease-in-out infinite}
.glow.b{animation-duration:9.5s;animation-delay:-4s}
.glow.c{animation-duration:5.5s;animation-delay:-2s}
@keyframes glow{0%,100%{opacity:.3;transform:translateY(34px)}50%{opacity:1;transform:translateY(-34px)}}
@media (prefers-reduced-motion:reduce){.win,.pulse,.sign path,.beacon,.breathe,.glow{animation:none}}
</style>
<defs>
<linearGradient id="sky" x1="0" y1="1" x2="0" y2="0"><stop offset="0" stop-color="${CYAN}" stop-opacity=".6"/><stop offset=".36" stop-color="${CYAN}" stop-opacity=".95"/><stop offset=".56" stop-color="${MAGENTA}" stop-opacity=".85"/><stop offset=".8" stop-color="${MAGENTA}" stop-opacity=".3"/><stop offset="1" stop-color="${MAGENTA}" stop-opacity="0"/></linearGradient>
<linearGradient id="fadeR"><stop offset="0" stop-color="${GROUND}" stop-opacity="0"/><stop offset=".45" stop-color="${GROUND}" stop-opacity=".6"/><stop offset="1" stop-color="${GROUND}"/></linearGradient>
<linearGradient id="fadeL"><stop offset="0" stop-color="${GROUND}"/><stop offset=".55" stop-color="${GROUND}" stop-opacity=".6"/><stop offset="1" stop-color="${GROUND}" stop-opacity="0"/></linearGradient>
<radialGradient id="glowC"><stop offset="0" stop-color="${CYAN}" stop-opacity=".7"/><stop offset=".5" stop-color="${CYAN}" stop-opacity=".32"/><stop offset="1" stop-color="${CYAN}" stop-opacity="0"/></radialGradient>
<radialGradient id="glowM"><stop offset="0" stop-color="${MAGENTA}" stop-opacity=".7"/><stop offset=".5" stop-color="${MAGENTA}" stop-opacity=".3"/><stop offset="1" stop-color="${MAGENTA}" stop-opacity="0"/></radialGradient>
<radialGradient id="glowY"><stop offset="0" stop-color="${YELLOW}" stop-opacity=".6"/><stop offset=".5" stop-color="${YELLOW}" stop-opacity=".22"/><stop offset="1" stop-color="${YELLOW}" stop-opacity="0"/></radialGradient>
<radialGradient id="haze"><stop offset="0" stop-color="${CYAN}" stop-opacity=".22"/><stop offset=".6" stop-color="${MAGENTA}" stop-opacity=".1"/><stop offset="1" stop-color="${MAGENTA}" stop-opacity="0"/></radialGradient>
</defs>
<rect width="100%" height="100%" fill="${GROUND}"/>
<svg y="100%" overflow="visible">${cluster(SKYLINE.left, SIDEBAR_PX, 1)}</svg>
<svg x="100%" y="100%" overflow="visible">${cluster(SKYLINE.right, RIGHT_PANEL_PX, -1)}</svg>
</svg>`

const BACKDROP: ThemeSetArgs = {
  colors: theme,
  // A light navy frost over the conversation. The side panels take only the
  // tint from here: the app sets their blur and strength itself. Keep the
  // glass on: without it the side panels are opaque.
  backdrop: { scene: SCENE_NAME, glass: { blur: 4, tint: '#0a0f1c', opacity: 0.5 } },
}

// THE CONVERSATION. Claude's replies stay plain text on the dark page. The
// person's message is a soft navy slab with a short yellow mark on its top
// edge, and a tool call is a rounded strip in the code font.
const SLAB = '#141d31'
const STYLE: NonNullable<ThemeSetArgs['style']> = {
  UserMessage: {
    color: '#e9f6f4',
    // The drawing below is the slab's whole shape. This color is what the app
    // puts under the words, since they would not read over the yellow mark.
    backgroundColor: SLAB,
    paddingX: 16,
    paddingY: 12,
    fill: {
      vector: {
        viewBox: [72, 48],
        // The left corners are 40 wide so the mark sits whole inside one.
        slice: [16, 16, 16, 40],
        paths: [
          { d: 'M10 0H62A10 10 0 0 1 72 10V38A10 10 0 0 1 62 48H10A10 10 0 0 1 0 38V10A10 10 0 0 1 10 0Z', color: SLAB },
          { d: 'M16 0H34V2H16Z', color: YELLOW },
        ],
      },
    },
  },
  ToolUse: {
    color: '#b4cbcd',
    fontFamily: ['mono'],
    backgroundColor: '#101829',
    radius: 14,
    borderColor: 'rgba(125,243,255,0.16)',
    borderWidth: 1,
    paddingX: 12,
    paddingY: 3,
  },
}

// THE SOUND, which the app plays only once the person presses the speaker in
// the title bar. A city heard through a window: a low rumble, a hum that
// swells and fades, and a far-off chime every half minute or so. The cues are
// short and soft, because the one for a tool call can come many times a turn.
const SOUND: NonNullable<ThemeSetArgs['sound']> = {
  ambience: {
    reverb: 0.6,
    layers: [
      { wave: 'brown', drone: true, gain: 0.12, filter: { type: 'lowpass', hz: 220 } },
      { wave: 'sine', notes: ['A1', 'E2'], drone: true, gain: 0.07, tremolo: { hz: 0.07, depth: 0.5 } },
      { wave: 'bell', notes: ['E5', 'A5', 'B5', 'D6'], scatter: 0.035, gain: 0.04, attack: 0.02, release: 3 },
    ],
  },
  cues: {
    send: { layers: [{ wave: 'sine', notes: ['E4', 'B4'], step: 0.07, gain: 0.22, release: 0.25 }] },
    tool: { layers: [{ wave: 'triangle', notes: ['B5'], gain: 0.07, attack: 0.002, release: 0.06 }] },
    done: { reverb: 0.4, layers: [{ wave: 'bell', notes: ['E5', 'A5'], step: 0.12, gain: 0.2, release: 1.2 }] },
    ask: { layers: [{ wave: 'sine', notes: ['A4', 'D5'], step: 0.1, gain: 0.22, release: 0.4 }] },
    error: { layers: [{ wave: 'triangle', notes: ['E3', 'D3'], step: 0.12, gain: 0.22, release: 0.4 }] },
  },
}

// The whole look first. A build that does not take `sound` or `style` refuses
// the whole set, so each later try leaves one more of them out.
const LOOKS: readonly ThemeSetArgs[] = [
  { ...BACKDROP, style: STYLE, sound: SOUND },
  { ...BACKDROP, style: STYLE },
  BACKDROP,
  // Claude Code 2.1.321 and 2.1.322 threw on a backdrop unless the scene's
  // name was also sent as `id`, a key the types no longer have.
  { backdrop: { ...BACKDROP.backdrop, id: SCENE_NAME } } as unknown as ThemeSetArgs,
]

export const register: Register = on => {
  on('session.start', async ($, e, next) => {
    // The one kind of problem that stops Desktop painting the colors at all.
    const unpainted = problems.find(line => line.startsWith("Desktop won't paint"))

    if (unpainted !== undefined) {
      $.ui.toast(unpainted)
    }
    for (const [i, look] of LOOKS.entries()) {
      try {
        await $.theme.set(look)
        // Nothing goes in the status line. When no window is attached yet the
        // theme simply waits and draws once one is, and a note about that
        // would stay under the prompt long after it stopped being true.
        $.ui.status(undefined)
        break
      } catch (error) {
        $.ui.log(`Night Circuit: look ${i + 1} of ${LOOKS.length} was refused: ${String(error)}`)
      }
    }

    return next(e)
  })

  on('ui.render', { component: 'Backdrop' }, ($, e, next) => {
    if (e.surface !== 'desktop' && e.surface !== 'mobile') {
      return next(e)
    }
    if (e.props.scene !== SCENE_NAME) {
      return next(e)
    }
    const { Svg } = $.ui.resolve(e)

    return <Svg source={SCENE} alt="A city at night: a cluster of dark towers with a few lit windows at the lower left and another at the lower right, with a soft cyan and violet glow behind each" isInteractive />
  })
}
