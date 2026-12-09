"""Builds blender/skyline.blend: the night city that stands at both sides of
the app window, under the side panels and in the strips beside the
conversation.

Run:  blender -b --factory-startup --python-exit-code 1 -P blender/build_skyline.py

The camera "Window" is the app window: its frame is 1848 x 1000 pixels, the
sidebar covers the left 288 and the right panel the right 320. Look through it
in Blender to see what the backdrop will show. The camera stands at street
level and looks straight ahead, so walls stay upright, and its frame is
shifted up so the street sits at the bottom edge.

Everything the backdrop draws lives in the "Skyline" collection: two clusters
of towers with an open avenue between them, where the conversation goes. Each
cluster has three rows, near, middle and far. A face's material says what it
is: "body" for walls, "window.*" for lit windows, "sign.*" for a neon sign,
"beacon" for a roof light.
Edit the .blend by hand afterwards if you like; export_skyline.py reads
whatever is in that collection.
"""

import math
import os
import random

import bmesh
import bpy
from mathutils import Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
WINDOW = (1848, 1000)
EYE = 0.3  # camera height above the street

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
skyline = bpy.data.collections.new("Skyline")
scene.collection.children.link(skyline)

scene.render.resolution_x, scene.render.resolution_y = WINDOW
scene.render.resolution_percentage = 100
lens = bpy.data.cameras.new("Window")
lens.lens = 36.0
lens.sensor_width = 36.0
lens.sensor_fit = "HORIZONTAL"
lens.shift_y = 0.25
lens.clip_start = 0.1
lens.clip_end = 200.0
camera = bpy.data.objects.new("Window", lens)
camera.location = (0.0, 0.0, EYE)
camera.rotation_euler = (math.pi / 2, 0.0, 0.0)
scene.collection.objects.link(camera)
scene.camera = camera


def material(name, rgb):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*rgb, 1.0)
    return mat


# The order here is the material slot order of every building.
MATERIALS = [
    material("body", (0.05, 0.08, 0.16)),
    material("window.yellow", (0.97, 0.90, 0.0)),
    material("window.cyan", (0.49, 0.95, 1.0)),
    material("window.blink.a", (0.97, 0.90, 0.0)),
    material("window.blink.b", (0.97, 0.90, 0.0)),
    material("window.blink.c", (0.49, 0.95, 1.0)),
    material("beacon", (1.0, 0.18, 0.33)),
    material("window.pulse.a", (0.97, 0.90, 0.0)),
    material("window.pulse.b", (0.97, 0.90, 0.0)),
    material("window.pulse.c", (0.49, 0.95, 1.0)),
    material("window.pulse.d", (0.89, 0.54, 1.0)),
    material("sign.magenta", (0.89, 0.54, 1.0)),
    material("sign.cyan", (0.49, 0.95, 1.0)),
    material("sign.board", (0.02, 0.03, 0.07)),
]
(BODY, WIN_YELLOW, WIN_CYAN, BLINK_A, BLINK_B, BLINK_C, BEACON,
 PULSE_A, PULSE_B, PULSE_C, PULSE_D, SIGN_MAGENTA, SIGN_CYAN, SIGN_BOARD) = range(14)


def block(bm, x, y, w, d, z0, h):
    """A box: x is its middle, y its front wall, z0 its foot."""
    bmesh.ops.create_cube(
        bm,
        size=1.0,
        matrix=Matrix.Translation((x, y + d / 2, z0 + h / 2)) @ Matrix.Diagonal((w, d, h, 1.0)),
    )


def spire(bm, x, y, w, d, z0, h):
    tip = bm.verts.new((x, y + d / 2, z0 + h))
    base = [
        bm.verts.new((x + sx * w / 2, y + d / 2 + sy * d / 2, z0))
        for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))
    ]
    for i in range(4):
        bm.faces.new((base[i], base[(i + 1) % 4], tip))


def quad(bm, corners, slot):
    face = bm.faces.new([bm.verts.new(c) for c in corners])
    face.material_index = slot
    return face


def pick_window(rng):
    roll = rng.random()
    if roll < 0.04:
        return BLINK_A
    if roll < 0.08:
        return BLINK_B
    if roll < 0.11:
        return BLINK_C
    # About a quarter of the lit windows pulse, each kind at its own pace.
    if roll < 0.18:
        return PULSE_A
    if roll < 0.24:
        return PULSE_B
    if roll < 0.30:
        return PULSE_C
    if roll < 0.34:
        return PULSE_D
    return WIN_CYAN if roll < 0.50 else WIN_YELLOW


def facing(x0, x1, z0, z1, y):
    """The corners of an upright rectangle that faces the camera."""
    return [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)]


def roof_light(bm, x, y, z, r):
    quad(bm, facing(x - r, x + r, z - r, z + r, y), BEACON)


def neon_sign(bm, x, y, w, h, ww, side, slot, blocks, top):
    """A sign down the front wall by the avenue-side corner: a dark board
    with a column of lit blocks, written out top to bottom."""
    bw = ww * 1.5
    gap = bw * 0.45
    while blocks > 1 and blocks * bw + (blocks - 1) * gap > h * 0.55:
        blocks -= 1
    if blocks < 2 or w < bw * 3.4:
        return
    cx = x + side * (w / 2 - bw * 1.3)
    tall = blocks * bw + (blocks - 1) * gap
    top = max(h * top, tall + 0.3)
    quad(bm, facing(cx - bw * 0.85, cx + bw * 0.85, top - tall - bw * 0.35, top + bw * 0.35, y - 0.012), SIGN_BOARD)
    for i in range(blocks):
        z = top - i * (bw + gap)
        quad(bm, facing(cx - bw / 2, cx + bw / 2, z - bw, z, y - 0.016), slot)


def windows(bm, rng, x, y, w, d, h, size, lit, side):
    """Lit windows on the front wall and on the wall that faces the avenue."""
    ww, wh = size
    skin = 0.004
    floors = int((h - 0.5) / (wh * 2.2))
    # Front wall.
    columns = int((w - ww) / (ww * 2.4))
    for row in range(floors):
        z = 0.4 + row * wh * 2.2
        for col in range(columns):
            if rng.random() > lit:
                continue
            left = x - w / 2 + ww * 0.9 + col * ww * 2.4
            quad(
                bm,
                [
                    (left, y - skin, z),
                    (left + ww, y - skin, z),
                    (left + ww, y - skin, z + wh),
                    (left, y - skin, z + wh),
                ],
                pick_window(rng),
            )
    # The wall on the avenue side: +X for the left cluster, -X for the right.
    wall = x + side * (w / 2 + skin)
    columns = int((d - ww) / (ww * 2.4))
    for row in range(floors):
        z = 0.4 + row * wh * 2.2
        for col in range(columns):
            if rng.random() > lit:
                continue
            near = y + ww * 0.9 + col * ww * 2.4
            corners = [(wall, near, z), (wall, near + ww, z), (wall, near + ww, z + wh), (wall, near, z + wh)]
            quad(bm, corners if side > 0 else corners[::-1], pick_window(rng))


def building(name, rng, x, y, w, d, h, top, size, lit, side, neon=None):
    bm = bmesh.new()
    block(bm, x, y, w, d, 0.0, h)
    roof = h
    if top in ("setback", "double"):
        extra = h * rng.uniform(0.12, 0.22)
        block(bm, x, y + d * 0.2, w * 0.62, d * 0.6, roof, extra)
        roof += extra
        if top == "double":
            block(bm, x, y + d * 0.35, w * 0.32, d * 0.3, roof, extra * 0.7)
            roof += extra * 0.7
    elif top == "spire":
        spire(bm, x, y, w, d, roof, h * 0.16)
        roof += h * 0.16
        roof_light(bm, x, y + d / 2 - 0.01, roof, w * 0.07)
    elif top == "mast":
        thin = w * 0.06
        off = w * rng.uniform(-0.25, 0.25)
        block(bm, x + off, y + d / 2, thin, thin, roof, h * 0.2)
        roof_light(bm, x + off, y + d / 2 - thin, roof + h * 0.2, w * 0.07)
    elif top == "hero":
        # The one tall tower of a cluster: two setbacks, a mast, a red light.
        block(bm, x, y + d * 0.15, w * 0.7, d * 0.7, roof, h * 0.14)
        roof += h * 0.14
        block(bm, x, y + d * 0.3, w * 0.4, d * 0.4, roof, h * 0.1)
        roof += h * 0.1
        thin = w * 0.05
        block(bm, x, y + d / 2, thin, thin, roof, h * 0.16)
        roof += h * 0.16
        roof_light(bm, x, y + d / 2 - thin, roof, w * 0.07)
    windows(bm, rng, x, y, w, d, h, size, lit, side)
    if neon:
        neon_sign(bm, x, y, w, h, size[0], side, *neon)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for mat in MATERIALS:
        mesh.materials.append(mat)
    ob = bpy.data.objects.new(name, mesh)
    skyline.objects.link(ob)
    return ob


# WHERE THE TOWERS STAND. The app's glass blurs whatever is under a side panel
# by 56 px or more, so a tower there only shows as light and dark. Between each
# panel and the conversation column there is a strip the glass leaves sharp
# (108 px wide in an 1848 px window with both panels open, wider when a panel
# is closed). Each cluster therefore runs from the window's edge, under its
# panel, and on across that strip, getting lower as it nears the conversation.
FRAME_PX = 1848
PANEL_PX = {"left": 288, "right": 320}
STRIP_PX = 92

# One row of a cluster (the right cluster mirrors the left):
#   name, front wall's distance, how far past the window's edge the row starts,
#   heights, widths, window size, share of windows lit, tops to pick from
ROWS = [
    ("far", 21.0, 0.4, (3.4, 5.8), (0.5, 0.95), (0.075, 0.12), 0.12,
     ["none", "setback", "setback", "double", "spire", "mast"]),
    ("mid", 14.0, 0.3, (2.0, 3.4), (0.36, 0.68), (0.05, 0.08), 0.10,
     ["none", "none", "setback", "double", "mast"]),
    ("near", 9.5, 0.25, (0.9, 1.7), (0.28, 0.5), (0.034, 0.055), 0.06,
     ["none", "none", "none", "setback", "mast"]),
]

count = 0
for side, label, seed in ((1, "left", 11), (-1, "right", 29)):
    rng = random.Random(seed)
    # The signs draw from their own numbers, so adding or changing one never
    # moves a tower or a window.
    signs = random.Random(seed + 1000)
    for name, distance, overhang, heights, widths, size, lit, tops in ROWS:
        # At this distance the camera's frame is `distance` wide.
        per_px = distance / FRAME_PX
        outer = distance / 2 + overhang
        edge = distance / 2 - PANEL_PX[label] * per_px
        inner = edge - STRIP_PX * per_px
        reach = outer
        hero = rng.randrange(1, 3) if name == "far" else -1
        index = 0
        while reach - inner > widths[0]:
            w = min(rng.uniform(*widths), reach - inner)
            h = rng.uniform(*heights)
            top = rng.choice(tops)
            if index == hero:
                h, top, w = heights[1] * 0.92, "hero", max(w, widths[1] * 0.9)
                w = min(w, reach - inner)
            # Past the panel's edge the row steps down toward the conversation.
            past = (edge - (reach - w / 2)) / (edge - inner)
            if past > 0:
                h *= 0.82 - 0.42 * min(past, 1.0)
                top = "none" if top in ("spire", "mast") and past > 0.5 else top
            d = w * rng.uniform(0.7, 1.05)
            y = distance + rng.uniform(0.0, 0.7)
            x = -side * (reach - w / 2)
            # Most towers in the strip carry a sign, since that is where one is
            # sharp; a third of those under a panel do, for when it is closed.
            neon = None
            roll, color, blocks, at = signs.random(), signs.random(), signs.randint(3, 5), signs.uniform(0.66, 0.9)
            if top != "hero" and roll < (0.8 if past > 0 else 0.35):
                neon = (SIGN_MAGENTA if color < 0.55 else SIGN_CYAN, blocks, at)
            building(f"{label}.{name}.{index:02d}", rng, x, y, w, d, h, top, size, lit, side, neon)
            reach -= w + (rng.uniform(0.0, 0.16) * w if rng.random() < 0.7 else rng.uniform(0.3, 0.6) * w)
            index += 1
            count += 1

# Blender's default layout has a file browser that remembers the home folder
# of whoever ran this. The file is shared, so that is written over (a shorter
# path would leave the end of the old one in the file) and then pointed at the
# file's own folder.
for screen in bpy.data.screens:
    for area in screen.areas:
        for space in area.spaces:
            if space.type == "FILE_BROWSER" and space.params:
                space.params.directory = b"/" + b"-" * 255
                space.params.directory = b"//"

out = os.path.join(HERE, "skyline.blend")
bpy.ops.wm.save_as_mainfile(filepath=out)
faces = sum(len(o.data.polygons) for o in skyline.objects)
lit = sum(1 for o in skyline.objects for p in o.data.polygons if p.material_index != BODY)
print(f"@@ saved {out}: {count} buildings, {faces} faces, {lit} of them lit windows or lights")
