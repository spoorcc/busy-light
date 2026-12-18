# SPDX-License-Identifier: Apache-2.0
"""Path-traced render of the stored board from its GLB export (Blender Cycles).

Run: blender -b -P scripts/render_pcb_photoreal.py -- <board.glb> <out.png> [samples]
The GLB comes from `kicad-cli pcb export glb` (see mech/render_board_images.sh). The script only reads it.

Materials: KiCad's glTF export gives flat colours with roughness 1 and metallic 1 on most parts. The
script sets real finishes on them: green gloss soldermask, FR-4 substrate, ENIG and copper pads, tin or
gold leads, dark dielectric bodies. The roles are matched by the material names in the export (see
MATERIAL_ROLES); a material it does not know keeps the export colour with a metal/rough fix.
Lighting: three soft area lights (key, fill, rim) on a matte dark floor, no HDRI file.
Depth of field focuses on the board centre. The image is a tool export; nothing is edited by hand.
It is a visual, not a fit check: the 3D models of some parts are stand-ins.
"""

import math
import sys

import bpy
from mathutils import Vector

# material name in the export -> (base colour, metallic, roughness, clearcoat, alpha-opaque)
MATERIAL_ROLES = {
    # solder mask (front and back), green, glossy coat
    "mat_17": ((0.003, 0.034, 0.013), 0.0, 0.35, 0.2),
    "mat_18": ((0.003, 0.034, 0.013), 0.0, 0.35, 0.2),
    # FR-4 substrate, tan core showing at the edge and under open areas
    "mat_19": ((0.45, 0.38, 0.24), 0.0, 0.70, 0.0),
    # silkscreen, white, slightly matte
    "mat_15": ((0.92, 0.92, 0.90), 0.0, 0.55, 0.0),
    "mat_16": ((0.92, 0.92, 0.90), 0.0, 0.55, 0.0),
    # ENIG gold and bare metal finishes on pads
    "mat_13": ((0.82, 0.66, 0.30), 1.0, 0.22, 0.0),
    "mat_14": ((0.62, 0.62, 0.60), 1.0, 0.28, 0.0),
    # copper (pads, traces seen through the openings)
    "mat_12": ((0.72, 0.45, 0.22), 1.0, 0.25, 0.0),
    # black dielectric bodies (ICs, connector housing, diodes)
    "mat_2": ((0.02, 0.02, 0.022), 0.0, 0.45, 0.0),
    "mat_4": ((0.02, 0.02, 0.022), 0.0, 0.45, 0.0),
    "mat_9": ((0.03, 0.03, 0.03), 0.0, 0.40, 0.0),
    "mat_11": ((0.05, 0.05, 0.05), 0.0, 0.45, 0.0),
    # tin-plated terminals and leads
    "mat_0": ((0.70, 0.68, 0.62), 1.0, 0.30, 0.0),
    "mat_5": ((0.70, 0.68, 0.62), 1.0, 0.30, 0.0),
    "mat_1": ((0.80, 0.78, 0.66), 1.0, 0.28, 0.0),
    "mat_7": ((0.80, 0.78, 0.66), 1.0, 0.28, 0.0),
    "mat_8": ((0.25, 0.25, 0.25), 1.0, 0.35, 0.0),
    # brown end caps (capacitors)
    "mat_3": ((0.45, 0.25, 0.14), 0.0, 0.40, 0.0),
    "mat_6": ((0.46, 0.42, 0.34), 1.0, 0.30, 0.0),
    "mat_10": ((0.46, 0.42, 0.34), 1.0, 0.30, 0.0),
}


def argv_after_dashes():
    return sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def set_material(mat, base, metallic, rough, clearcoat):
    """Replace the export's flat colour with a PBR finish, keeping the material slot."""
    mat.use_nodes = True
    mat.blend_method = "OPAQUE"
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*base, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Alpha"].default_value = 1.0
    bsdf.inputs["Specular IOR Level"].default_value = 0.5
    bsdf.inputs["Coat Weight"].default_value = clearcoat
    bsdf.inputs["Coat Roughness"].default_value = 0.15


def fix_materials():
    for mat in bpy.data.materials:
        if mat.name in MATERIAL_ROLES:
            set_material(mat, *MATERIAL_ROLES[mat.name])
        else:
            # unknown part: keep its colour, but a plain metal at roughness 1 reads as flat grey
            bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if mat.use_nodes else None
            if bsdf and bsdf.inputs["Metallic"].default_value >= 0.99:
                bsdf.inputs["Roughness"].default_value = 0.3
            mat.blend_method = "OPAQUE"


def add_floor(centre, size):
    """A matte, slightly glossy dark floor under the board, so the board casts a soft shadow."""
    bpy.ops.mesh.primitive_plane_add(size=size * 12, location=(centre.x, centre.y, centre.z - 0.0025))
    floor = bpy.context.object
    mat = bpy.data.materials.new("floor")
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (0.008, 0.008, 0.009, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.42
    floor.data.materials.append(mat)


def area(name, location, energy, size, target, centre):
    bpy.ops.object.light_add(type="AREA", location=location)
    light = bpy.context.object
    light.name = name
    light.data.energy = energy
    light.data.size = size
    direction = centre - light.location
    light.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return light


def main():
    args = argv_after_dashes()
    if len(args) < 2:
        raise SystemExit("usage: blender -b -P render_pcb_photoreal.py -- <board.glb> <out.png> [samples]")
    glb, out = args[0], args[1]
    samples = int(args[2]) if len(args) > 2 else 256

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=glb)
    fix_materials()

    # bounding box of all mesh objects (world space) for the framing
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
    scene.cycles.use_denoising = False  # the Ubuntu Blender build has no OpenImageDenoise
    scene.cycles.max_bounces = 12
    scene.cycles.transmission_bounces = 8
    scene.cycles.caustics_reflective = False
    scene.cycles.caustics_refractive = False
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1200
    scene.render.film_transparent = False
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Base Contrast"
    scene.view_settings.exposure = -0.5

    # world: a dim studio backdrop; the lights do the modelling
    world = bpy.data.worlds.new("studio")
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.02, 0.022, 0.026, 1.0)
    bg.inputs["Strength"].default_value = 0.15
    scene.world = world

    add_floor(centre, size)

    # three soft area lights: a large key above and in front, a fill from the left, a rim from behind
    area("key", centre + Vector((-size * 0.25, -size * 0.7, size * 1.5)), 1.2, size * 0.9, centre, centre)
    area("fill", centre + Vector((size * 1.1, -size * 0.3, size * 0.9)), 0.4, size * 0.9, centre, centre)
    area("rim", centre + Vector((0.0, size * 1.0, size * 0.9)), 1.2, size * 0.7, centre, centre)

    # camera: the board lies in XY (Z is the thickness), so view it from above at 50 degrees elevation
    bpy.ops.object.camera_add()
    cam = bpy.context.object
    dist = size * 2.2
    elev = math.radians(50)
    cam.location = centre + Vector((0.0, -dist * math.cos(elev), dist * math.sin(elev)))
    direction = centre - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = 65
    cam.data.dof.use_dof = True
    cam.data.dof.focus_distance = dist
    cam.data.dof.aperture_fstop = 16.0
    scene.camera = cam

    scene.render.filepath = out
    bpy.ops.render.render(write_still=True)
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
