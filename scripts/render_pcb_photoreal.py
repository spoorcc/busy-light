# SPDX-License-Identifier: Apache-2.0
"""Path-traced render of the stored board from its GLB export (Blender Cycles).

Run: blender -b -P scripts/render_pcb_photoreal.py -- <board.glb> <out.png> [samples]
[standins.json]
The GLB comes from `kicad-cli pcb export glb` (see mech/render_board_images.sh). The script only
reads it.
standins.json comes from scripts/export_standin_placements.py; the optional marking.png is the ESP32
top
marking from scripts/make_esp32_marking.py (the module's can is brushed silver with it when given).
Without it the LEDs, the ESP32 module and
the power IC are missing, because KiCad's GLB export leaves out their VRML stand-in models.

Materials: KiCad's glTF export gives flat colours with roughness 1 and metallic 1 on most parts. The
script sets real finishes on them: green gloss soldermask, FR-4 substrate, ENIG and copper pads, tin
or
gold leads, dark dielectric bodies. The roles are matched by the material names in the export (see
MATERIAL_ROLES); a material it does not know keeps the export colour with a metal/rough fix.
Lighting: three soft area lights (key, fill, rim) on a matte dark floor, no HDRI file.
Depth of field focuses on the board centre. The image is a tool export; nothing is edited by hand.
It is a visual, not a fit check: the 3D models of some parts are stand-ins.
"""

import json
import math
import re
import sys

import bpy
from mathutils import Vector

# material name in the export -> (base colour, metallic, roughness, clearcoat, alpha-opaque)
MATERIAL_ROLES = {
    # solder mask (front and back), green, glossy coat
    "mat_17": ((0.003, 0.034, 0.013), 0.0, 0.35, 0.2),
    "mat_18": ((0.003, 0.034, 0.013), 0.0, 0.35, 0.2),
    # FR-4 substrate, tan core showing at the edge and under open areas
    "mat_19": ((0.05, 0.13, 0.08), 0.0, 0.70, 0.0),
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
    return sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []


# docs/site/_static/custom.css: --ring-amber, --ring-teal, --ring-vermilion, ink
def srgb_to_linear(c):
    return tuple((v / 12.92) if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c)


def hex_linear(h):
    return srgb_to_linear(tuple(int(h[i : i + 2], 16) / 255.0 for i in (1, 3, 5)))


SITE_AMBER = hex_linear("#e6a01c")
SITE_TEAL = hex_linear("#308c89")
SITE_VERMILION = hex_linear("#e55e02")
SITE_INK = hex_linear("#1b1e23")

# fraction of the soldermask that stays opaque; the rest is see-through, so the copper traces show
MASK_OPAQUE = 0.8

VRML_UNIT_MM = 2.54  # hw/kicad/gen/render_models.py writes VRML in units of 0.1 in


def parse_vrml(path):
    """Shapes of a VRML 2.0 file as (diffuse colour, vertices, faces); only IndexedFaceSet with -1
    separators."""
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    shapes = []
    for block in text.split("Shape")[1:]:
        colour = re.search(r"diffuseColor\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)", block)
        points = re.search(r"point\s*\[(.*?)\]", block, re.S)
        index = re.search(r"coordIndex\s*\[(.*?)\]", block, re.S)
        if not (colour and points and index):
            continue
        nums = [float(v) for v in points.group(1).replace(",", " ").split()]
        verts = [tuple(nums[i : i + 3]) for i in range(0, len(nums), 3)]
        faces, face = [], []
        for tok in index.group(1).replace(",", " ").split():
            i = int(tok)
            if i == -1:
                if len(face) >= 3:
                    faces.append(face)
                face = []
            else:
                face.append(i)
        shapes.append(
            ((float(colour.group(1)), float(colour.group(2)), float(colour.group(3))), verts, faces)
        )
    return shapes


# docs/site/_art/logo.svg ring gradient, top to bottom: red, vermilion, amber, teal
LOGO_RAMP = [(0.0, "#C52525"), (0.35, "#E55E02"), (0.65, "#E6A01C"), (1.0, "#308C89")]
LED_EMISSION = 2.5  # glow of the logo colour; the LED body stays dark


def logo_colour(t):
    """Colour of the logo ring at position t (0 at the top of the board, 1 at the bottom)."""
    t = min(max(t, 0.0), 1.0)
    for (t0, h0), (t1, h1) in zip(LOGO_RAMP, LOGO_RAMP[1:], strict=False):
        if t <= t1:
            k = (t - t0) / (t1 - t0)
            a, b = hex_linear(h0), hex_linear(h1)
            return tuple(a[i] + (b[i] - a[i]) * k for i in range(3))
    return hex_linear(LOGO_RAMP[-1][1])


def led_colours(rows):
    """Logo colour for each WS2812B stand-in, by its height on the board (mm)."""
    leds = [r for r in rows if "LED" in r["model"].split("/")[-1]]
    if not leds:
        return {}
    ys = [r["y_mm"] for r in leds]
    lo, hi = min(ys), max(ys)
    return {r["ref"]: logo_colour((r["y_mm"] - lo) / (hi - lo) if hi > lo else 0.5) for r in leds}


MODULE_CAN_RGB = (0.56, 0.57, 0.58)  # the metal can of ESP32-C3-MINI-1 in its stand-in
MODULE_GLYPH_RGB = (0.17, 0.17, 0.18)  # its dark printed marking, replaced by the texture


def add_module_can(ref, shapes, marking_png, board_top_m, px, py, c, s_):
    """The ESP32 can in brushed silver with the top marking (scripts/make_esp32_marking.py) on it.

    The stand-in's dark glyph geometry is left out: the marking is a texture on the can. Planar UVs
    run
    over the can's footprint in the module frame, so the marking sits on the top face.
    """
    can = [(v, f) for c, v, f in shapes if c == MODULE_CAN_RGB]
    allv = [p for v, _ in can for p in v]
    umin = min(p[0] for p in allv)
    umax = max(p[0] for p in allv)
    vmin = min(p[1] for p in allv)
    vmax = max(p[1] for p in allv)
    img = bpy.data.images.load(marking_png)
    mat = bpy.data.materials.new(f"{ref}_can_marking")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs[
        "Metallic"
    ].default_value = 0.5  # half metal: the print and the silver both read in a dark studio
    bsdf.inputs["Roughness"].default_value = 0.4
    for k, (verts, faces) in enumerate([(v, f) for v, f in can]):
        scale = VRML_UNIT_MM / 1000.0
        mesh = bpy.data.meshes.new(f"{ref}_can{k}")
        world = []
        for u, v, w in verts:
            lx, ly, lz = u * scale, -v * scale, w * scale
            world.append((px + c * lx - s_ * ly, py + s_ * lx + c * ly, board_top_m + lz))
        mesh.from_pydata(world, [], faces)
        mesh.update()
        uv = mesh.uv_layers.new(name="UVMap")
        for poly in mesh.polygons:
            for li in poly.loop_indices:
                vi = mesh.loops[li].vertex_index
                u, v, _ = verts[vi]
                uv.data[li].uv = ((u - umin) / (umax - umin), 1.0 - (v - vmin) / (vmax - vmin))
        mesh.materials.append(mat)
        obj = bpy.data.objects.new(f"{ref}_can{k}", mesh)
        bpy.context.scene.collection.objects.link(obj)


def add_standins(json_path, board_top_m=0.0016, marking_png=None):
    """Place the VRML stand-in solids (LEDs, ESP32 module, power IC) at their footprints.

    KiCad's GLB export leaves VRML out. The board-to-Blender mapping is the one the GLB import
    gives:
    Blender x = (X - 40 mm) / 1000, y = -(Y - 40 mm) / 1000, rotation about Z = footprint angle
    (checked
    against imported R10, C36, J1, U5). The origin is SW1 at the board centre (ADR-0026). Footprint-
    local
    VRML points are KiCad frame (y down), so they get the same y flip before the rotation.
    """
    with open(json_path, encoding="utf-8") as fh:
        rows = json.load(fh)
    cache = {}
    colours = led_colours(rows)
    done_modules = set()
    for row in rows:
        if row["model"] not in cache:
            cache[row["model"]] = parse_vrml(row["model"])
        ang = math.radians(row["angle_deg"])
        c, s = math.cos(ang), math.sin(ang)
        px = (row["x_mm"] - 40.0) / 1000.0
        py = -(row["y_mm"] - 40.0) / 1000.0
        if marking_png and "ESP32" in row["model"].split("/")[-1]:
            shapes = [(c, v, f) for c, v, f in cache[row["model"]] if c != MODULE_GLYPH_RGB]
            if row["ref"] not in done_modules:
                done_modules.add(row["ref"])
                add_module_can(row["ref"], shapes, marking_png, board_top_m, px, py, c, s)
            # the module's other parts (PCB, pads, can) go through the normal path below, minus the
            # can
            cache_shapes = [(c, v, f) for c, v, f in shapes if c != MODULE_CAN_RGB]
        else:
            cache_shapes = cache[row["model"]]
        for k, (colour, verts, faces) in enumerate(cache_shapes):
            scale = VRML_UNIT_MM / 1000.0
            out = []
            for u, v, w in verts:
                lx, ly, lz = u * scale, -v * scale, w * scale
                out.append((px + c * lx - s * ly, py + s * lx + c * ly, board_top_m + lz))
            mesh = bpy.data.meshes.new(f"{row['ref']}_standin{k}")
            mesh.from_pydata(out, [], faces)
            mesh.update()
            mat = bpy.data.materials.new(f"{row['ref']}_standin_mat{k}")
            mat.use_nodes = True
            bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
            bsdf.inputs["Base Color"].default_value = (*colour, 1.0)
            bsdf.inputs["Roughness"].default_value = 0.35
            bsdf.inputs["Metallic"].default_value = 0.0
            if row["ref"] in colours:
                # a dark body, so the emission (the logo colour) is what shows
                tint = colours[row["ref"]]
                bsdf.inputs["Base Color"].default_value = (*(c * 0.08 for c in tint), 1.0)
                bsdf.inputs["Emission Color"].default_value = (*tint, 1.0)
                bsdf.inputs["Emission Strength"].default_value = LED_EMISSION
            mesh.materials.append(mat)
            obj = bpy.data.objects.new(f"{row['ref']}_standin{k}", mesh)
            bpy.context.scene.collection.objects.link(obj)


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
            bsdf = (
                next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
                if mat.use_nodes
                else None
            )
            if bsdf and bsdf.inputs["Metallic"].default_value >= 0.99:
                bsdf.inputs["Roughness"].default_value = 0.3
            mat.blend_method = "OPAQUE"


def new_material(name, colour, metallic, rough):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*colour, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = rough
    return mat


def style_usb_connector():
    """The USB-C receptacle (J1) in metal: a steel shell, gold contacts, a dark insulator."""
    replace = {
        "mat_11": new_material("usbc_shell_steel", (0.62, 0.63, 0.66), 1.0, 0.22),
        "mat_12": new_material("usbc_contacts_gold", (0.85, 0.66, 0.32), 1.0, 0.18),
        "mat_9": new_material("usbc_insulator", (0.03, 0.03, 0.035), 0.0, 0.45),
    }
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH":
            continue
        p = obj
        while p is not None and p.name != "J1":
            p = p.parent
        if p is None:
            continue
        for slot in obj.material_slots:
            if slot.material and slot.material.name in replace:
                slot.material = replace[slot.material.name]


def add_surface_texture(mat_name, scale, bump):
    """Fine procedural bump on a board surface, so flat colour reads as a real surface."""
    mat = bpy.data.materials.get(mat_name)
    if mat is None or not mat.use_nodes:
        return
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.6
    bump_node = nt.nodes.new("ShaderNodeBump")
    bump_node.inputs["Strength"].default_value = bump
    bump_node.inputs["Distance"].default_value = 0.0005
    nt.links.new(noise.outputs["Fac"], bump_node.inputs["Height"])
    nt.links.new(bump_node.outputs["Normal"], bsdf.inputs["Normal"])


def make_mask_see_through(opaque=MASK_OPAQUE):
    """Mix the soldermask with a transparent BSDF, so the copper under it shows (KiCad's copper
    view)."""
    for name in ("mat_17", "mat_18"):
        mat = bpy.data.materials.get(name)
        if mat is None or not mat.use_nodes:
            continue
        nt = mat.node_tree
        out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
        bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        src = (
            out.inputs["Surface"].links[0].from_socket
            if out.inputs["Surface"].links
            else bsdf.outputs["BSDF"]
        )
        clear = nt.nodes.new("ShaderNodeBsdfTransparent")
        mix = nt.nodes.new("ShaderNodeMixShader")
        mix.inputs["Fac"].default_value = 1.0 - opaque
        nt.links.new(src, mix.inputs[2])
        nt.links.new(clear.outputs["BSDF"], mix.inputs[1])
        nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
        mat.blend_method = "BLEND" if hasattr(mat, "blend_method") else mat.blend_method


def texture_everything():
    # solder mask, FR-4 core, silkscreen and the metal finishes get a fine orange-peel and grain
    for name, scale, bump in [
        ("mat_17", 900.0, 0.04),
        ("mat_18", 900.0, 0.04),
        ("mat_19", 350.0, 0.10),
        ("mat_15", 900.0, 0.02),
        ("mat_16", 900.0, 0.02),
        ("mat_13", 1200.0, 0.02),
        ("mat_12", 1200.0, 0.02),
    ]:
        add_surface_texture(name, scale, bump)


def add_floor(centre, size):
    """A matte, slightly glossy dark floor under the board, so the board casts a soft shadow."""
    bpy.ops.mesh.primitive_plane_add(
        size=size * 12, location=(centre.x, centre.y, centre.z - 0.0025)
    )
    floor = bpy.context.object
    mat = bpy.data.materials.new("floor")
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (0.008, 0.008, 0.009, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.7
    floor.data.materials.append(mat)


def area(name, location, energy, size, target, centre, colour=(1.0, 1.0, 1.0)):
    bpy.ops.object.light_add(type="AREA", location=location)
    light = bpy.context.object
    light.name = name
    light.data.energy = energy
    light.data.color = colour
    light.data.size = size
    direction = centre - light.location
    light.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return light


def main():
    args = argv_after_dashes()
    if len(args) < 2:
        raise SystemExit(
            "usage: blender -b -P render_pcb_photoreal.py -- <board.glb> <out.png> [samples]"
        )
    glb, out = args[0], args[1]
    samples = int(args[2]) if len(args) > 2 else 256
    standins = args[3] if len(args) > 3 and args[3] else None
    marking = args[4] if len(args) > 4 else None

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=glb)
    fix_materials()
    texture_everything()
    make_mask_see_through()
    style_usb_connector()
    if standins:
        add_standins(standins, marking_png=marking)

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
    scene.view_settings.exposure = -2.6

    # world: a dim studio backdrop; the lights do the modelling
    world = bpy.data.worlds.new("studio")
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (*SITE_INK, 1.0)
    bg.inputs["Strength"].default_value = 0.03
    scene.world = world

    add_floor(centre, size)

    # three soft area lights: a large key above and in front, a fill from the left, a rim from
    # behind
    area(
        "key",
        centre + Vector((-size * 1.2, -size * 0.2, size * 0.9)),
        1.2,
        size * 0.8,
        centre,
        centre,
        SITE_AMBER,
    )
    area(
        "fill",
        centre + Vector((size * 1.2, -size * 0.2, size * 0.9)),
        1.2,
        size * 0.8,
        centre,
        centre,
        SITE_TEAL,
    )
    area(
        "rim",
        centre + Vector((0.0, size * 1.0, size * 0.9)),
        0.0,
        size * 0.7,
        centre,
        centre,
        SITE_VERMILION,
    )

    # camera: the board lies in XY (Z is the thickness), so view it from above at 50 degrees
    # elevation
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
