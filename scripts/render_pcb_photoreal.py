# SPDX-License-Identifier: Apache-2.0
"""Photorealistic path-traced render of the stored board from its GLB export (Blender Cycles).

Run: blender -b -P scripts/render_pcb_photoreal.py -- <board.glb> <out.png> [samples]
The GLB comes from `kicad-cli pcb export glb` (see mech/render_board_images.sh). The script only reads it.
Lighting: one soft area light above and a sky-like world colour. No HDRI file is used.
The image is a tool export; nothing is edited by hand. Shows the board as KiCad exports it: its
colours and copper, not a fit check.
"""

import math
import sys

import bpy
from mathutils import Vector


def argv_after_dashes():
    return sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def main():
    args = argv_after_dashes()
    if len(args) < 2:
        raise SystemExit("usage: blender -b -P render_pcb_photoreal.py -- <board.glb> <out.png> [samples]")
    glb, out = args[0], args[1]
    samples = int(args[2]) if len(args) > 2 else 96

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=glb)

    # bounding box of all mesh objects (world space) for the camera framing
    pts = []
    for obj in bpy.context.scene.objects:
        if obj.type == "MESH":
            pts += [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    centre = (lo + hi) / 2
    size = max(hi.x - lo.x, hi.y - lo.y)

    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    # no denoiser: the Ubuntu Blender build has no OpenImageDenoise; the sample count carries the quality
    scene.cycles.use_denoising = False
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 1000
    scene.render.film_transparent = False
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"

    # world: a dim neutral sky so the reflections and shadows read as studio light
    world = bpy.data.worlds.new("studio")
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.55, 0.58, 0.62, 1.0)
    bg.inputs["Strength"].default_value = 0.05
    scene.world = world

    # one large soft key light above the board
    bpy.ops.object.light_add(type="AREA", location=centre + Vector((0.0, -size * 0.6, size * 1.6)))
    key = bpy.context.object
    key.data.energy = 3.0
    key.data.size = size * 0.9

    # camera: the board lies in XY (Z is the thickness), so view it from above at 50 degrees elevation
    bpy.ops.object.camera_add()
    cam = bpy.context.object
    dist = size * 2.4
    elev = math.radians(50)
    cam.location = centre + Vector((0.0, -dist * math.cos(elev), dist * math.sin(elev)))
    direction = centre - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = 50
    scene.camera = cam

    scene.render.filepath = out
    bpy.ops.render.render(write_still=True)
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
