"""Draws a .blend's "Skyline" collection as flat vector shapes for the backdrop.

Run:  blender -b blender/skyline.blend --factory-startup --python-exit-code 1 \
          -P blender/export_skyline.py

A theme's backdrop is one SVG: it cannot hold a render or load a mesh. So this
looks through the scene's camera, whose frame is the app window, and writes
every wall it can see as a filled shape, shaded by which way the wall faces
and how far away it is.

What it takes from the file:
  - the scene camera and render size: the frame is the window, in pixels;
  - every mesh object in the "Skyline" collection, modifiers applied;
  - a face's material: "window.yellow", "window.cyan", "window.blink.a" (.b,
    .c: these fade off and on, slowly), "window.pulse.a" (.b, .c, .d: these
    pulse), "sign.magenta" and "sign.cyan" (one lit block of a neon sign, on
    its "sign.board"), "beacon" (a round red light), anything else is a wall.

Objects left of the camera are drawn from the window's bottom left corner and
those right of it from the bottom right, so each cluster stays under its panel
whatever size the window is. Each cluster is split by distance into three rows,
far, mid and near, so the backdrop can put haze between them.

It writes hooks/skyline-art.js, and prints how long that is: the whole
backdrop has to stay under about 55,000 characters.
"""

import os

import bpy
from bpy_extras.object_utils import world_to_camera_view

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "hooks", "skyline-art.js")
ROW_ENDS = (("near", 12.0), ("mid", 18.0), ("far", 1e9))  # distance from the camera
# Wall colors, nearest and farthest: a far wall is paler, as if through haze,
# but every wall stays darker than the lit sky behind it.
FRONT = ((6, 9, 18), (20, 28, 60))
# The wall that faces the avenue catches its light.
SIDE = ((13, 22, 42), (38, 56, 104))
HAZE_FROM, HAZE_TO = 9.0, 23.0
LIGHTS = {
    "window.yellow": ("#f7e600", ""),
    "window.cyan": ("#7df3ff", ""),
    "window.blink.a": ("#f7e600", ' class="win a"'),
    "window.blink.b": ("#f7e600", ' class="win b"'),
    "window.blink.c": ("#7df3ff", ' class="win c"'),
    "window.pulse.a": ("#f7e600", ' class="pulse a {d}"'),
    "window.pulse.b": ("#f7e600", ' class="pulse b {d}"'),
    "window.pulse.c": ("#7df3ff", ' class="pulse c {d}"'),
    "window.pulse.d": ("#e389ff", ' class="pulse d {d}"'),
}
SIGNS = {"sign.magenta": "#e389ff", "sign.cyan": "#7df3ff"}
BOARD = "#070a14"
# A building's pulsing windows start their pulse at one of these offsets (the
# backdrop's style has a rule for each), so no two towers keep the same time.
DELAYS = ("d0", "d1", "d2", "d3", "d4", "d5")

scene = bpy.context.scene
camera = scene.camera
collection = bpy.data.collections.get("Skyline")
if collection is None or camera is None:
    raise SystemExit('This file needs a "Skyline" collection and a scene camera.')

width = scene.render.resolution_x * scene.render.resolution_percentage / 100
height = scene.render.resolution_y * scene.render.resolution_percentage / 100
eye = camera.matrix_world.translation
depsgraph = bpy.context.evaluated_depsgraph_get()


def mix(pair, t):
    return "#" + "".join(f"{round(a + (b - a) * t):02x}" for a, b in zip(*pair))


def number(n, first=False):
    return str(n) if n < 0 or first else " " + str(n)


def outline(points):
    d = "M" + number(points[0][0], True) + number(points[0][1])
    for (ax, ay), (bx, by) in zip(points, points[1:]):
        d += "l" + number(bx - ax, True) + number(by - ay)
    return d + "z"


def area(points):
    return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(points, points[1:] + points[:1]))) / 2


buildings = []  # (is right, row, distance out from the middle, markup)
bounds = {}
beacons = signs = 0
for ob in collection.all_objects:
    if ob.type != "MESH":
        continue
    evaluated = ob.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()
    world = ob.matrix_world
    turn = world.to_3x3().inverted().transposed()
    names = [slot.material.name.split(".0")[0] if slot.material else "" for slot in ob.material_slots]
    corners = [world @ v.co for v in mesh.vertices]
    views = [world_to_camera_view(scene, camera, c) for c in corners]
    middle = sum((c.x for c in corners)) / len(corners)
    right = middle > eye.x
    distance = min(v.z for v in views)
    row = next(name for name, end in ROW_ENDS if distance < end)
    haze = min(1.0, max(0.0, (distance - HAZE_FROM) / (HAZE_TO - HAZE_FROM)))
    shapes = {}  # wall markup opening -> path data, in the order first met
    lit_shapes = {}  # the same for lit windows
    board = ""
    blocks = {}  # sign color -> one outline per lit block, in mesh order
    lights = ""
    delay = DELAYS[len(buildings) % len(DELAYS)]
    for face in mesh.polygons:
        if any(views[i].z <= 0.05 for i in face.vertices):
            continue
        normal = (turn @ face.normal).normalized()
        if normal.dot(world @ face.center - eye) >= 0:
            continue
        points = []
        for i in face.vertices:
            x = round(views[i].x * width - (width if right else 0))
            y = round(-views[i].y * height)
            if not points or points[-1] != (x, y):
                points.append((x, y))
        if len(points) < 3 or area(points) < 2:
            continue
        key = (right, row)
        low = bounds.setdefault(key, [10**6, -(10**6), 10**6])
        low[0] = min(low[0], *(p[0] for p in points))
        low[1] = max(low[1], *(p[0] for p in points))
        low[2] = min(low[2], *(p[1] for p in points))
        name = names[face.material_index] if face.material_index < len(names) else ""
        if name == "beacon":
            cx = round(sum(p[0] for p in points) / len(points))
            cy = round(sum(p[1] for p in points) / len(points))
            kind = ("", " b", " c")[beacons % 3]
            beacons += 1
            # A soft halo and the light itself, pulsing as one.
            lights += (
                f'<g class="beacon{kind}" fill="#ff2d55"><circle cx="{cx}" cy="{cy}" r="9" fill-opacity=".22"/>'
                f'<circle cx="{cx}" cy="{cy}" r="3.5"/></g>'
            )
            continue
        if name == "sign.board":
            board += outline(points)
            continue
        if name in SIGNS:
            blocks.setdefault(SIGNS[name], []).append(outline(points))
            continue
        if name in LIGHTS:
            color, extra = LIGHTS[name]
            opening = f'<path{extra.format(d=delay)} fill="{color}"'
            lit_shapes[opening] = lit_shapes.get(opening, "") + outline(points)
            continue
        wall = SIDE if abs(normal.x) > abs(normal.y) else FRONT
        opening = f'<path fill="{mix(wall, haze)}"'
        shapes[opening] = shapes.get(opening, "") + outline(points)
    evaluated.to_mesh_clear()
    # Walls first, then what is lit on them, then a sign over both.
    walls = "".join(f'{o} d="{d}"/>' for o, d in shapes.items())
    lit = "".join(f'{o} d="{d}"/>' for o, d in lit_shapes.items())
    neon = f'<path fill="{BOARD}" d="{board}"/>' if board and blocks else ""
    for color, outlines in blocks.items():
        # One path a block, so the backdrop can light them one after another.
        # The stroke is the glow around each block.
        kind = ("a", "b", "c")[signs % 3]
        signs += 1
        neon += (
            f'<g class="sign {kind}" fill="{color}" stroke="{color}" stroke-opacity=".3" stroke-width="5"'
            f' stroke-linejoin="round">' + "".join(f'<path d="{d}"/>' for d in outlines) + "</g>"
        )
    if walls or lit or neon or lights:
        buildings.append((right, row, abs(middle - eye.x), walls + lit + neon + lights))

if not buildings:
    raise SystemExit("The Skyline collection has nothing the camera can see.")

# Within a row the outermost building goes down first: its avenue-side wall
# runs back behind the front of the next one in.
art = {side: {row: "" for row, _ in ROW_ENDS} for side in ("left", "right")}
for right, row, out, markup in sorted(buildings, key=lambda b: -b[2]):
    art["right" if right else "left"][row] += markup

source = bpy.path.basename(bpy.data.filepath) or "an unsaved file"
with open(OUT, "w", encoding="utf-8") as f:
    f.write(f"// Written by blender/export_skyline.py from {source}. Do not edit by hand.\n")
    f.write("// SVG shapes for each cluster of towers, by row. The left cluster is drawn\n")
    f.write("// around the window's bottom left corner and the right one around its bottom\n")
    f.write("// right: x runs right, y runs down, so everything in view has a negative y.\n")
    f.write("export const SKYLINE = {\n")
    for side in ("left", "right"):
        f.write(f"  {side}: {{\n")
        for row in ("far", "mid", "near"):
            f.write(f"    {row}: '{art[side][row]}',\n")
        f.write("  },\n")
    f.write("}\n")
with open(OUT.replace(".js", ".d.ts"), "w", encoding="utf-8") as f:
    f.write("type Rows = { far: string; mid: string; near: string }\n")
    f.write("export declare const SKYLINE: { left: Rows; right: Rows }\n")

total = sum(len(markup) for rows in art.values() for markup in rows.values())
for (right, row), (x0, x1, top) in sorted(bounds.items()):
    print(f"@@ {'right' if right else 'left'} {row}: x {x0} to {x1}, top {top}")
print(f"@@ wrote {len(buildings)} buildings, {total} characters, to {os.path.normpath(OUT)}")
