"""
Build complete 1:1 scale ENIGMA-08 sounding rocket, 1:1 real electronics stack,
hangar studio environment, and export 1:1 mm STLs in Blender 2.93.18.

Coordinate convention:
  Rocket centerline: Y = 0.0, Z = 0.240 m (240 mm above hangar floor Z = 0.0)
  Longitudinal X: -0.500 m (aft nozzle exit) -> +0.500 m (nosecone tip)
"""

import os
import math
import random
import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = r"c:\Users\Zishaan\Documents\Enigma-08"
TEX_DIR = os.path.join(ROOT, "textures")
CAD_DIR = os.path.join(ROOT, "cad")
STL_DIR = os.path.join(CAD_DIR, "stl")
os.makedirs(STL_DIR, exist_ok=True)

CENTER_Z = 0.240


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def get_or_create_collection(name, parent=None):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    if parent is None:
        bpy.context.scene.collection.children.link(col)
    else:
        parent.children.link(col)
    return col


def link_obj(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


def make_empty(name, col, loc=(0.0, 0.0, CENTER_Z), parent=None):
    emp = bpy.data.objects.new(name, None)
    emp.empty_display_type = "PLAIN_AXES"
    emp.empty_display_size = 0.03
    emp.location = loc
    link_obj(emp, col)
    if parent is not None:
        emp.parent = parent
    return emp


def set_smooth(obj, auto_angle_deg=35.0):
    mesh = obj.data
    for p in mesh.polygons:
        p.use_smooth = True
    mesh.use_auto_smooth = True
    mesh.auto_smooth_angle = math.radians(auto_angle_deg)


def create_mesh_obj(name, bm, col, mat=None, parent=None, loc=(0, 0, 0), smooth=True):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    link_obj(obj, col)
    if mat is not None:
        obj.data.materials.append(mat)
    if parent is not None:
        obj.parent = parent
    if smooth:
        set_smooth(obj)
    return obj


def assign_cyl_uv_x(mesh, x0, x1):
    """Assign cylindrical UVs along X so -Y is centered at v=0.5 (upright)."""
    uv_layer = mesh.uv_layers.new(name="UVMap")
    dx = max(1e-6, x1 - x0)
    for poly in mesh.polygons:
        vs = []
        us = []
        for li in poly.loop_indices:
            vco = mesh.vertices[mesh.loops[li].vertex_index].co
            u = max(0.0, min(1.0, (vco.x - x0) / dx))
            v = (math.atan2(vco.z, -vco.y) / (2.0 * math.pi) + 0.5) % 1.0
            us.append(u)
            vs.append(v)
        if max(vs) - min(vs) > 0.5:
            vs = [v + 1.0 if v < 0.5 else v for v in vs]
        for idx, li in enumerate(poly.loop_indices):
            uv_layer.data[li].uv = (us[idx], vs[idx])


def assign_planar_top_uv(mesh, x0, x1, y0, y1):
    """Assign planar UV on top (+Z) face of a PCB."""
    uv_layer = mesh.uv_layers.new(name="UVMap")
    dx = max(1e-6, x1 - x0)
    dy = max(1e-6, y1 - y0)
    for poly in mesh.polygons:
        for li in poly.loop_indices:
            vco = mesh.vertices[mesh.loops[li].vertex_index].co
            u = max(0.0, min(1.0, (vco.x - x0) / dx))
            v = max(0.0, min(1.0, (vco.y - y0) / dy))
            uv_layer.data[li].uv = (u, v)


def bmesh_revolve_x(profile_xr, segs=64, theta_start=0.0, theta_end=2.0 * math.pi, close_caps=False):
    """Revolve a list of (x, r) points around X axis."""
    bm = bmesh.new()
    full_circle = abs((theta_end - theta_start) - 2.0 * math.pi) < 1e-5
    n_ang = segs if full_circle else segs + 1
    rings = []
    for x, r in profile_xr:
        ring = []
        if r <= 1e-6:
            v = bm.verts.new((x, 0.0, 0.0))
            rings.append([v])
        else:
            for i in range(n_ang):
                t = theta_start + (theta_end - theta_start) * (i / segs)
                y = r * math.cos(t)
                z = r * math.sin(t)
                ring.append(bm.verts.new((x, y, z)))
            rings.append(ring)

    for k in range(len(rings) - 1):
        r0, r1 = rings[k], rings[k + 1]
        if len(r0) == 1 and len(r1) > 1:
            c = r0[0]
            for i in range(len(r1) - (0 if full_circle else 1)):
                j = (i + 1) % len(r1)
                bm.faces.new((c, r1[i], r1[j]))
        elif len(r1) == 1 and len(r0) > 1:
            c = r1[0]
            for i in range(len(r0) - (0 if full_circle else 1)):
                j = (i + 1) % len(r0)
                bm.faces.new((r0[i], c, r0[j]))
        elif len(r0) > 1 and len(r1) > 1:
            n_faces = len(r0) if full_circle else len(r0) - 1
            for i in range(n_faces):
                j = (i + 1) % len(r0)
                bm.faces.new((r0[i], r1[i], r1[j], r0[j]))

    if close_caps and not full_circle:
        # Cap start & end theta planes for partial shells
        # Simple quad strip between matching inner/outer if closed profile
        pass

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def bmesh_tube_x(x0, x1, r_in, r_out, segs=64, theta_start=0.0, theta_end=2.0 * math.pi):
    """Create a watertight hollow tube along X."""
    bm = bmesh.new()
    full = abs((theta_end - theta_start) - 2.0 * math.pi) < 1e-5
    n_ang = segs if full else segs + 1

    def make_ring(x, r):
        pts = []
        for i in range(n_ang):
            t = theta_start + (theta_end - theta_start) * (i / segs)
            pts.append(bm.verts.new((x, r * math.cos(t), r * math.sin(t))))
        return pts

    o0 = make_ring(x0, r_out)
    o1 = make_ring(x1, r_out)
    i0 = make_ring(x0, r_in)
    i1 = make_ring(x1, r_in)

    n_f = segs if full else segs
    for k in range(n_f):
        kn = (k + 1) % n_ang
        bm.faces.new((o0[k], o1[k], o1[kn], o0[kn]))
        bm.faces.new((i0[kn], i1[kn], i1[k], i0[k]))
        bm.faces.new((i0[k], o0[k], o0[kn], i0[kn]))
        bm.faces.new((o1[k], i1[k], i1[kn], o1[kn]))

    if not full:
        bm.faces.new((i0[0], i1[0], o1[0], o0[0]))
        bm.faces.new((o0[-1], o1[-1], i1[-1], i0[-1]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def bmesh_cyl_x(x0, x1, r, segs=48):
    bm = bmesh.new()
    r0 = [bm.verts.new((x0, r * math.cos(2 * math.pi * i / segs), r * math.sin(2 * math.pi * i / segs))) for i in range(segs)]
    r1 = [bm.verts.new((x1, r * math.cos(2 * math.pi * i / segs), r * math.sin(2 * math.pi * i / segs))) for i in range(segs)]
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new((r0[i], r1[i], r1[j], r0[j]))
    bm.faces.new(list(reversed(r0)))
    bm.faces.new(r1)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def bmesh_cyl_z(cx, cy, z0, z1, r, segs=32):
    bm = bmesh.new()
    r0 = [bm.verts.new((cx + r * math.cos(2 * math.pi * i / segs), cy + r * math.sin(2 * math.pi * i / segs), z0)) for i in range(segs)]
    r1 = [bm.verts.new((cx + r * math.cos(2 * math.pi * i / segs), cy + r * math.sin(2 * math.pi * i / segs), z1)) for i in range(segs)]
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
    bm.faces.new(list(reversed(r0)))
    bm.faces.new(r1)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def bmesh_box(cx, cy, cz, sx, sy, sz):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
    bmesh.ops.translate(bm, vec=(cx, cy, cz), verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def bmesh_beveled_box(cx, cy, cz, sx, sy, sz, bevel=0.00025):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
    b = min(bevel, min(sx, sy, sz) * 0.28)
    if b > 1e-6:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=b, offset_type="OFFSET", segments=2, affect="EDGES", clamp_overlap=True)
    bmesh.ops.translate(bm, vec=(cx, cy, cz), verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def bmesh_cone_z(cx, cy, z0, z1, r0, r1, segs=12):
    bm = bmesh.new()
    ring0 = [bm.verts.new((cx + r0 * math.cos(2 * math.pi * i / segs), cy + r0 * math.sin(2 * math.pi * i / segs), z0)) for i in range(segs)]
    ring1 = [bm.verts.new((cx + r1 * math.cos(2 * math.pi * i / segs), cy + r1 * math.sin(2 * math.pi * i / segs), z1)) for i in range(segs)]
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new((ring0[i], ring0[j], ring1[j], ring1[i]))
    bm.faces.new(list(reversed(ring0)))
    bm.faces.new(ring1)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def build_materials():
    mats = {}

    def load_img(fname, colorspace="sRGB"):
        path = os.path.join(TEX_DIR, fname)
        img = bpy.data.images.load(path, check_existing=True)
        img.colorspace_settings.name = colorspace
        return img

    def new_pbr(name, base=(0.5, 0.5, 0.5, 1.0), metallic=0.0, rough=0.4, spec=0.5, clearcoat=0.0, emit=None, emit_str=0.0):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        bsdf = nt.nodes.get("Principled BSDF")
        bsdf.inputs["Base Color"].default_value = base
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Specular"].default_value = spec
        bsdf.inputs["Clearcoat"].default_value = clearcoat
        if emit is not None:
            bsdf.inputs["Emission"].default_value = emit
            bsdf.inputs["Emission Strength"].default_value = emit_str
        return m

    def add_micro_grit(mat, bump_str=0.04, scale=85.0, rough_delta=0.06):
        nt = mat.node_tree
        bsdf = nt.nodes.get("Principled BSDF")
        tc = nt.nodes.new("ShaderNodeTexCoord")
        ns = nt.nodes.new("ShaderNodeTexNoise")
        ns.inputs["Scale"].default_value = scale
        ns.inputs["Detail"].default_value = 8.0
        ns.inputs["Roughness"].default_value = 0.65
        nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
        bmp = nt.nodes.new("ShaderNodeBump")
        bmp.inputs["Strength"].default_value = bump_str
        bmp.inputs["Distance"].default_value = 0.001
        nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"])
        nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
        if not bsdf.inputs["Roughness"].is_linked:
            base_r = bsdf.inputs["Roughness"].default_value
            rmp = nt.nodes.new("ShaderNodeMapRange")
            rmp.inputs["From Min"].default_value = 0.3
            rmp.inputs["From Max"].default_value = 0.7
            rmp.inputs["To Min"].default_value = max(0.05, base_r - rough_delta)
            rmp.inputs["To Max"].default_value = min(0.95, base_r + rough_delta)
            nt.links.new(ns.outputs["Fac"], rmp.inputs["Value"])
            nt.links.new(rmp.outputs["Result"], bsdf.inputs["Roughness"])

    # Upper Airframe Livery
    m_livery = new_pbr("Mat_Upper_Livery", rough=0.38, spec=0.42, clearcoat=0.10)
    nt = m_livery.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = load_img("airframe_upper_livery.png", "sRGB")
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    add_micro_grit(m_livery, bump_str=0.025, scale=120.0, rough_delta=0.08)
    mats["upper_livery"] = m_livery

    # Aerospace Matte White Nosecone
    mats["white_nc"] = new_pbr("Mat_White_Nosecone", base=(0.82, 0.84, 0.86, 1.0), rough=0.34, spec=0.45, clearcoat=0.12)
    add_micro_grit(mats["white_nc"], bump_str=0.025, scale=110.0, rough_delta=0.07)

    # Clear Anodized 6061-T6 Aluminum
    mats["alu_clear"] = new_pbr("Mat_Alu_Clear", base=(0.72, 0.74, 0.77, 1.0), metallic=0.95, rough=0.26)
    add_micro_grit(mats["alu_clear"], bump_str=0.03, scale=160.0, rough_delta=0.06)

    # Switch Band with Livery
    m_sb = new_pbr("Mat_Switch_Band", metallic=0.92, rough=0.28)
    nt = m_sb.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = load_img("switch_band_livery.png", "sRGB")
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    mats["switch_band"] = m_sb

    # Gunmetal Anodized Aluminum
    mats["alu_gunmetal"] = new_pbr("Mat_Alu_Gunmetal", base=(0.12, 0.14, 0.17, 1.0), metallic=0.92, rough=0.32)
    add_micro_grit(mats["alu_gunmetal"], bump_str=0.035, scale=150.0, rough_delta=0.07)

    # Stainless Steel
    mats["steel"] = new_pbr("Mat_Stainless", base=(0.68, 0.70, 0.72, 1.0), metallic=0.98, rough=0.22)

    # Brass Standoffs
    mats["brass"] = new_pbr("Mat_Brass", base=(0.82, 0.62, 0.22, 1.0), metallic=0.96, rough=0.25)

    # Gold ENIG
    mats["gold"] = new_pbr("Mat_Gold", base=(0.90, 0.72, 0.22, 1.0), metallic=0.98, rough=0.18)

    # 3K Carbon Fiber Twill
    m_cf = new_pbr("Mat_Carbon_Twill", metallic=0.15, rough=0.25, clearcoat=0.55)
    nt = m_cf.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (12.0, 12.0, 12.0)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    t_alb = nt.nodes.new("ShaderNodeTexImage")
    t_alb.image = load_img("carbon_twill_albedo.png", "sRGB")
    t_alb.projection = "BOX"
    t_alb.projection_blend = 0.2
    nt.links.new(mp.outputs["Vector"], t_alb.inputs["Vector"])
    nt.links.new(t_alb.outputs["Color"], bsdf.inputs["Base Color"])

    t_rgh = nt.nodes.new("ShaderNodeTexImage")
    t_rgh.image = load_img("carbon_twill_roughness.png", "Non-Color")
    t_rgh.projection = "BOX"
    t_rgh.projection_blend = 0.2
    nt.links.new(mp.outputs["Vector"], t_rgh.inputs["Vector"])
    nt.links.new(t_rgh.outputs["Color"], bsdf.inputs["Roughness"])

    t_bmp = nt.nodes.new("ShaderNodeTexImage")
    t_bmp.image = load_img("carbon_twill_bump.png", "Non-Color")
    t_bmp.projection = "BOX"
    t_bmp.projection_blend = 0.2
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.12
    bmp.inputs["Distance"].default_value = 0.001
    nt.links.new(mp.outputs["Vector"], t_bmp.inputs["Vector"])
    nt.links.new(t_bmp.outputs["Color"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    mats["carbon"] = m_cf

    # FC PCB Top UHD (with raised copper traces bump + rosin flux roughness)
    m_pcb = new_pbr("Mat_FC_PCB", metallic=0.14, rough=0.40, clearcoat=0.25)
    nt = m_pcb.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    ta = nt.nodes.new("ShaderNodeTexImage")
    ta.image = load_img("fc_pcb_top_uhd.png", "sRGB")
    tr = nt.nodes.new("ShaderNodeTexImage")
    tr.image = load_img("fc_pcb_roughness.png", "Non-Color")
    tb = nt.nodes.new("ShaderNodeTexImage")
    tb.image = load_img("fc_pcb_bump.png", "Non-Color")
    bmp_p = nt.nodes.new("ShaderNodeBump")
    bmp_p.inputs["Strength"].default_value = 0.08
    bmp_p.inputs["Distance"].default_value = 0.0005
    nt.links.new(ta.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tr.outputs["Color"], bsdf.inputs["Roughness"])
    nt.links.new(tb.outputs["Color"], bmp_p.inputs["Height"])
    nt.links.new(bmp_p.outputs["Normal"], bsdf.inputs["Normal"])
    mats["fc_pcb"] = m_pcb

    def make_tex_pbr(name, img_file, metallic=0.0, rough=0.35, clearcoat=0.0):
        m = new_pbr(name, metallic=metallic, rough=rough, clearcoat=clearcoat)
        nt_ = m.node_tree
        b_ = nt_.nodes["Principled BSDF"]
        tx_ = nt_.nodes.new("ShaderNodeTexImage")
        tx_.image = load_img(img_file, "sRGB")
        nt_.links.new(tx_.outputs["Color"], b_.inputs["Base Color"])
        return m

    # Electronics & Miscellaneous
    mats["g10_sled"] = new_pbr("Mat_G10_Sled", base=(0.10, 0.20, 0.14, 1.0), rough=0.44)
    mats["teensy_pcb"] = make_tex_pbr("Mat_Teensy_PCB", "teensy41_top.png", metallic=0.08, rough=0.32, clearcoat=0.20)
    mats["ic_pkg"] = new_pbr("Mat_IC_Black", base=(0.025, 0.025, 0.030, 1.0), rough=0.40)
    mats["ceramic_patch"] = make_tex_pbr("Mat_Ceramic_Patch", "gps_patch_top.png", metallic=0.0, rough=0.30)
    mats["rf_shield"] = new_pbr("Mat_RF_Shield", base=(0.74, 0.75, 0.77, 1.0), metallic=0.95, rough=0.22)
    mats["lora_shield"] = make_tex_pbr("Mat_LoRa_Shield", "lora_shield_label.png", metallic=0.92, rough=0.24)
    mats["phoenix_green"] = new_pbr("Mat_Phoenix_Green", base=(0.05, 0.42, 0.14, 1.0), rough=0.34)
    mats["lipo_wrap"] = make_tex_pbr("Mat_LiPo_Wrap", "lipo_label.png", metallic=0.05, rough=0.30, clearcoat=0.25)
    mats["solder"] = new_pbr("Mat_Solder", base=(0.82, 0.83, 0.85, 1.0), metallic=0.98, rough=0.14)
    mats["esd_mat"] = make_tex_pbr("Mat_ESD_Mat", "esd_mat.png", metallic=0.0, rough=0.72)
    mats["led_lens"] = new_pbr("Mat_LED_Lens", base=(0.95, 0.98, 1.0, 1.0), rough=0.08)
    mats["led_lens"].node_tree.nodes["Principled BSDF"].inputs["Transmission"].default_value = 0.85
    mats["xt30_yellow"] = new_pbr("Mat_XT30_Yellow", base=(0.90, 0.70, 0.04, 1.0), rough=0.34)
    mats["wire_red"] = new_pbr("Mat_Wire_Red", base=(0.72, 0.06, 0.05, 1.0), rough=0.40)
    mats["wire_black"] = new_pbr("Mat_Wire_Black", base=(0.025, 0.025, 0.028, 1.0), rough=0.46)
    mats["wire_orange"] = new_pbr("Mat_Wire_Orange", base=(0.86, 0.30, 0.04, 1.0), rough=0.40)
    mats["wire_yellow"] = new_pbr("Mat_Wire_Yellow", base=(0.88, 0.72, 0.05, 1.0), rough=0.40)
    mats["wire_blue"] = new_pbr("Mat_Wire_Blue", base=(0.06, 0.25, 0.78, 1.0), rough=0.40)
    mats["wire_green"] = new_pbr("Mat_Wire_Green", base=(0.06, 0.55, 0.16, 1.0), rough=0.40)
    mats["wire_white"] = new_pbr("Mat_Wire_White", base=(0.82, 0.82, 0.80, 1.0), rough=0.44)
    mats["kapton_tape"] = new_pbr("Mat_Kapton_Tape", base=(0.88, 0.44, 0.02, 1.0), rough=0.14, spec=0.70, clearcoat=0.65)
    mats["kapton_tape"].node_tree.nodes["Principled BSDF"].inputs["Transmission"].default_value = 0.72
    mats["kapton_tape"].node_tree.nodes["Principled BSDF"].inputs["IOR"].default_value = 1.65
    mats["cap_electrolytic"] = new_pbr("Mat_Cap_Electrolytic", base=(0.02, 0.06, 0.18, 1.0), rough=0.26, clearcoat=0.25)
    mats["cap_tantalum"] = new_pbr("Mat_Cap_Tantalum", base=(0.88, 0.62, 0.05, 1.0), rough=0.34)
    mats["smd_ceramic"] = new_pbr("Mat_SMD_Ceramic", base=(0.48, 0.34, 0.20, 1.0), rough=0.30)
    mats["ferrite"] = new_pbr("Mat_Ferrite", base=(0.08, 0.08, 0.09, 1.0), rough=0.62)
    mats["heatshrink"] = new_pbr("Mat_Heatshrink", base=(0.02, 0.02, 0.022, 1.0), rough=0.60)
    mats["rtv_silicone"] = new_pbr("Mat_RTV_Silicone", base=(0.82, 0.81, 0.78, 1.0), rough=0.42, spec=0.35)
    mats["rtv_silicone"].node_tree.nodes["Principled BSDF"].inputs["Transmission"].default_value = 0.35
    mats["rubber"] = new_pbr("Mat_Rubber", base=(0.02, 0.02, 0.025, 1.0), rough=0.75, spec=0.2)
    mats["graphite"] = new_pbr("Mat_Graphite", base=(0.05, 0.05, 0.055, 1.0), metallic=0.15, rough=0.62)
    mats["motor_red"] = new_pbr("Mat_Motor_Red", base=(0.55, 0.05, 0.05, 1.0), metallic=0.88, rough=0.25)
    mats["kevlar"] = new_pbr("Mat_Kevlar", base=(0.82, 0.68, 0.18, 1.0), rough=0.72)
    mats["chute_orange"] = new_pbr("Mat_Chute_Orange", base=(0.88, 0.28, 0.06, 1.0), rough=0.58)
    mats["servo_blue"] = new_pbr("Mat_Servo_Blue", base=(0.06, 0.24, 0.58, 1.0), rough=0.35)

    # Emissive status LEDs
    mats["led_green"] = new_pbr("Mat_LED_Green", base=(0.1, 1.0, 0.3, 1.0), rough=0.1, emit=(0.1, 1.0, 0.3, 1.0), emit_str=16.0)
    mats["led_blue"] = new_pbr("Mat_LED_Blue", base=(0.1, 0.55, 1.0, 1.0), rough=0.1, emit=(0.1, 0.55, 1.0, 1.0), emit_str=14.0)
    mats["led_amber"] = new_pbr("Mat_LED_Amber", base=(1.0, 0.45, 0.05, 1.0), rough=0.1, emit=(1.0, 0.45, 0.05, 1.0), emit_str=14.0)

    # Hangar Floor & Cyclorama
    m_floor = new_pbr("Mat_Hangar_Floor", base=(0.008, 0.009, 0.011, 1.0), rough=0.56, spec=0.35)
    nt = m_floor.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 24.0
    ns.inputs["Detail"].default_value = 8.0
    rmp = nt.nodes.new("ShaderNodeMapRange")
    rmp.inputs["From Min"].default_value = 0.25
    rmp.inputs["From Max"].default_value = 0.75
    rmp.inputs["To Min"].default_value = 0.42
    rmp.inputs["To Max"].default_value = 0.72
    nt.links.new(ns.outputs["Fac"], rmp.inputs["Value"])
    nt.links.new(rmp.outputs["Result"], bsdf.inputs["Roughness"])
    bmp_f = nt.nodes.new("ShaderNodeBump")
    bmp_f.inputs["Strength"].default_value = 0.08
    bmp_f.inputs["Distance"].default_value = 0.002
    nt.links.new(ns.outputs["Fac"], bmp_f.inputs["Height"])
    nt.links.new(bmp_f.outputs["Normal"], bsdf.inputs["Normal"])
    mats["floor"] = m_floor

    mats["backdrop"] = new_pbr("Mat_Backdrop", base=(0.018, 0.020, 0.024, 1.0), rough=0.88, spec=0.1)

    return mats


def export_stl_1to1(obj, filename):
    """Export single mesh object to STL in 1:1 millimeters (global_scale=1000)."""
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    out_path = os.path.join(STL_DIR, filename)
    bpy.ops.export_mesh.stl(
        filepath=out_path,
        use_selection=True,
        global_scale=1000.0,
        use_scene_unit=False,
        ascii=False,
    )
    obj.select_set(False)


def von_karman_r(x_from_tip, L=0.210, R=0.0375):
    """LD-Haack (Von Karman, C=0) radius at distance x_from_tip from tip."""
    x = max(0.0, min(L, x_from_tip))
    theta = math.acos(max(-1.0, min(1.0, 1.0 - 2.0 * x / L)))
    return (R / math.sqrt(math.pi)) * math.sqrt(max(0.0, theta - 0.5 * math.sin(2.0 * theta)))


def build_wire_curve(name, pts, radius, col, mat, parent):
    curve_data = bpy.data.curves.new(name + "_Curve", type="CURVE")
    curve_data.dimensions = "3D"
    curve_data.resolution_u = 10
    curve_data.bevel_depth = radius
    curve_data.bevel_resolution = 3
    sp = curve_data.splines.new("NURBS")
    sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        sp.points[i].co = (p[0], p[1], p[2], 1.0)
    sp.use_endpoint_u = True
    sp.order_u = min(3, len(pts))
    obj = bpy.data.objects.new(name, curve_data)
    obj.data.materials.append(mat)
    link_obj(obj, col)
    obj.parent = parent
    return obj


def build_twisted_pair(name, base_pts, twist_turns, wire_sep, radius, col, mat_a, mat_b, parent):
    """Subdivide a path and helically twist two wires around each other."""
    n_seg = max(16, int(twist_turns * 8))
    p_vecs = [Vector(p) for p in base_pts]
    # Piecewise linear resampling along base_pts
    cum = [0.0]
    for i in range(1, len(p_vecs)):
        cum.append(cum[-1] + (p_vecs[i] - p_vecs[i - 1]).length)
    total_len = max(1e-6, cum[-1])

    def sample_at(s):
        d = s * total_len
        for i in range(1, len(cum)):
            if d <= cum[i] or i == len(cum) - 1:
                seg_l = max(1e-6, cum[i] - cum[i - 1])
                f = max(0.0, min(1.0, (d - cum[i - 1]) / seg_l))
                pos = p_vecs[i - 1].lerp(p_vecs[i], f)
                tan = (p_vecs[i] - p_vecs[i - 1]).normalized()
                return pos, tan
        return p_vecs[-1], Vector((1, 0, 0))

    pts_a, pts_b = [], []
    up = Vector((0, 0, 1))
    for k in range(n_seg + 1):
        s = k / float(n_seg)
        pos, tan = sample_at(s)
        n1 = tan.cross(up)
        if n1.length < 1e-4:
            n1 = tan.cross(Vector((0, 1, 0)))
        n1.normalize()
        n2 = tan.cross(n1).normalized()
        ang = 2.0 * math.pi * twist_turns * s
        off = (n1 * math.cos(ang) + n2 * math.sin(ang)) * wire_sep
        pts_a.append(tuple(pos + off))
        pts_b.append(tuple(pos - off))

    build_wire_curve(name + "_A", pts_a, radius, col, mat_a, parent)
    build_wire_curve(name + "_B", pts_b, radius, col, mat_b, parent)


def build_rocket():
    clear_scene()
    mats = build_materials()

    col_air = get_or_create_collection("01_Airframe")
    col_av = get_or_create_collection("02_Avionics_1to1")
    col_prop = get_or_create_collection("03_Propulsion")
    col_rec = get_or_create_collection("04_Recovery_Payload")
    col_stu = get_or_create_collection("05_Hangar_Studio")

    # Parent Empties for animation
    grp_nc = make_empty("GRP_Nosecone", col_air)
    grp_upper = make_empty("GRP_Upper_Airframe", col_air)
    grp_sb = make_empty("GRP_Switch_Band", col_air)
    grp_av = make_empty("GRP_Avionics_Fixed", col_av)
    grp_coupler_up = make_empty("GRP_Coupler_Upper", col_air)
    grp_booster = make_empty("GRP_Booster", col_air)
    grp_payload = make_empty("GRP_Payload", col_rec, loc=(0.0, 0.0, 0.0), parent=grp_nc)

    # =========================================================================
    # 1. NOSECONE (X = +0.290 -> +0.500 m, shoulder +0.245 -> +0.290 m)
    # =========================================================================
    nc_prof = []
    # Shoulder (+0.245 -> +0.290, r=0.0359)
    nc_prof.append((0.245, 0.0340))
    nc_prof.append((0.245, 0.0359))
    nc_prof.append((0.290, 0.0359))
    # Von Karman shell from X=+0.290 (x_tip=0.210) to X=+0.472 (x_tip=0.028)
    steps = 36
    for i in range(steps + 1):
        x_pos = 0.290 + (0.472 - 0.290) * (i / steps)
        x_tip = 0.500 - x_pos
        nc_prof.append((x_pos, von_karman_r(x_tip)))
    nc_prof.append((0.472, 0.004))
    bm_nc = bmesh_revolve_x(nc_prof, segs=64)
    obj_nc = create_mesh_obj("Nosecone_VonKarman", bm_nc, col_air, mats["white_nc"], parent=grp_nc)

    # CNC Aluminum Tip (X = +0.472 -> +0.500 m)
    tip_prof = [(0.472, 0.004)]
    for i in range(16):
        x_pos = 0.472 + (0.498 - 0.472) * (i / 15)
        x_tip = 0.500 - x_pos
        tip_prof.append((x_pos, max(0.0020, von_karman_r(x_tip))))
    tip_prof.append((0.4995, 0.0014))
    tip_prof.append((0.5000, 0.0))
    bm_tip = bmesh_revolve_x(tip_prof, segs=64)
    obj_tip = create_mesh_obj("Nosecone_Tip_Alu", bm_tip, col_air, mats["alu_clear"], parent=grp_nc)

    # 3x M2.5 Nylon Shear Pins at X = +0.280 m
    for k in range(3):
        ang = math.radians(60 + k * 120)
        bm_sp = bmesh_cyl_z(0, 0, -0.001, 0.0015, 0.0022, 16)
        bmesh.ops.rotate(bm_sp, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2 - ang, 3, "X"), verts=bm_sp.verts)
        bmesh.ops.translate(bm_sp, vec=(0.280, 0.0375 * math.cos(ang), 0.0375 * math.sin(ang)), verts=bm_sp.verts)
        create_mesh_obj(f"ShearPin_{k+1}", bm_sp, col_air, mats["ic_pkg"], parent=grp_upper)

    # =========================================================================
    # 2. UPPER AIRFRAME (X = -0.020 -> +0.290 m, OD 75 mm, ID 72 mm)
    # =========================================================================
    bm_up = bmesh_tube_x(-0.020, 0.290, 0.0360, 0.0375, segs=64)
    obj_up = create_mesh_obj("Upper_Airframe_75mm", bm_up, col_air, mats["upper_livery"], parent=grp_upper)
    assign_cyl_uv_x(obj_up.data, -0.020, 0.290)

    # =========================================================================
    # 3. SWITCH BAND (X = -0.060 -> -0.020 m, OD 75 mm, ID 71.9 mm)
    # =========================================================================
    bm_sb = bmesh_tube_x(-0.060, -0.020, 0.03595, 0.0375, segs=64)
    obj_sb = create_mesh_obj("Switch_Band_75mm", bm_sb, col_air, mats["switch_band"], parent=grp_sb)
    assign_cyl_uv_x(obj_sb.data, -0.060, -0.020)

    # 4x Static Port grommets + 6x M3 Stainless Countersunk Fasteners on Switch Band
    for k in range(4):
        ang = math.radians(45 + k * 90)
        bm_p = bmesh_cyl_z(0, 0, -0.001, 0.0008, 0.0015, 16)
        bmesh.ops.rotate(bm_p, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2 - ang, 3, "X"), verts=bm_p.verts)
        bmesh.ops.translate(bm_p, vec=(-0.040, 0.0376 * math.cos(ang), 0.0376 * math.sin(ang)), verts=bm_p.verts)
        create_mesh_obj(f"StaticPort_{k+1}", bm_p, col_air, mats["alu_gunmetal"], parent=grp_sb)
    for sx_f in (-0.055, -0.025):
        for k in range(3):
            ang = math.radians(30 + k * 120)
            bm_f = bmesh_cyl_z(0, 0, -0.0006, 0.0007, 0.0014, 12)
            bmesh.ops.rotate(bm_f, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2 - ang, 3, "X"), verts=bm_f.verts)
            bmesh.ops.translate(bm_f, vec=(sx_f, 0.0375 * math.cos(ang), 0.0375 * math.sin(ang)), verts=bm_f.verts)
            create_mesh_obj(f"SwitchBand_Fastener_{k+1}", bm_f, col_air, mats["steel"], parent=grp_sb)

    # =========================================================================
    # 4. AVIONICS COUPLER (X = -0.130 -> +0.050 m, split lower fixed & upper cutaway)
    # =========================================================================
    # Lower half (theta: pi -> 2*pi, i.e., Z <= 0)
    bm_cl = bmesh_tube_x(-0.130, 0.050, 0.0344, 0.0359, segs=36, theta_start=math.pi, theta_end=2.0 * math.pi)
    create_mesh_obj("Coupler_Lower_Fixed", bm_cl, col_air, mats["carbon"], parent=grp_av)
    # Upper cutaway half (theta: 0 -> pi, i.e., Z >= 0)
    bm_cu = bmesh_tube_x(-0.130, 0.050, 0.0344, 0.0359, segs=36, theta_start=0.0, theta_end=math.pi)
    create_mesh_obj("Coupler_Cutaway_Upper", bm_cu, col_air, mats["carbon"], parent=grp_coupler_up)

    # =========================================================================
    # 5. BOOSTER AIRFRAME, FINS, CENTERING RINGS, RAIL BUTTONS (X = -0.478 -> -0.060 m)
    # =========================================================================
    bm_bst = bmesh_tube_x(-0.478, -0.060, 0.0360, 0.0375, segs=64)
    create_mesh_obj("Booster_Tube_Carbon", bm_bst, col_air, mats["carbon"], parent=grp_booster)

    # 38mm Motor Mount Tube (MMT: X = -0.478 -> -0.258 m, ID 38.2 mm, OD 40.4 mm)
    bm_mmt = bmesh_tube_x(-0.478, -0.258, 0.0191, 0.0202, segs=48)
    create_mesh_obj("MMT_38mm", bm_mmt, col_air, mats["carbon"], parent=grp_booster)

    # 3x Centering Rings (X = -0.470, -0.336, -0.260 m)
    obj_cr_export = None
    for idx, x_cr in enumerate([-0.470, -0.336, -0.260]):
        bm_cr = bmesh_tube_x(x_cr - 0.0015, x_cr + 0.0015, 0.0202, 0.0359, segs=48)
        cr = create_mesh_obj(f"CenteringRing_{idx+1}", bm_cr, col_air, mats["alu_gunmetal"], parent=grp_booster)
        if idx == 0:
            obj_cr_export = cr

    # 3x Clipped-Delta Carbon Fins (root -0.450 -> -0.320, tip -0.450 -> -0.408, semi-span 72mm, t=2.5mm)
    obj_fin_export = None
    for k in range(3):
        ang = math.radians(90 + k * 120)
        bm_fin = bmesh.new()
        ht = 0.00125  # half thickness (2.5 mm total)
        r_root = 0.0370
        r_tip = 0.0375 + 0.0720
        # 4 outer corners at +/-ht/2 beveled diamond
        pts_base = [
            (-0.450, r_root),
            (-0.320, r_root),
            (-0.408, r_tip),
            (-0.450, r_tip),
        ]
        # Top & bottom faces with diamond leading/trailing bevel
        v_top = [bm_fin.verts.new((px, ht, pr)) for px, pr in pts_base]
        v_bot = [bm_fin.verts.new((px, -ht, pr)) for px, pr in pts_base]
        bm_fin.faces.new(v_top)
        bm_fin.faces.new(list(reversed(v_bot)))
        for i in range(4):
            j = (i + 1) % 4
            bm_fin.faces.new((v_bot[i], v_bot[j], v_top[j], v_top[i]))
        bmesh.ops.recalc_face_normals(bm_fin, faces=bm_fin.faces)

        if k == 0:
            # Export canonical fin before rotating for STL
            bm_exp = bm_fin.copy()
            obj_fin_export = create_mesh_obj("Fin_Canonical_Export", bm_exp, col_air, mats["carbon"], parent=None, smooth=False)

        bmesh.ops.rotate(bm_fin, cent=(0, 0, 0), matrix=Matrix.Rotation(ang - math.pi / 2, 3, "X"), verts=bm_fin.verts)
        create_mesh_obj(f"Fin_Delta_{k+1}", bm_fin, col_air, mats["carbon"], parent=grp_booster, smooth=False)

        # Carbon/epoxy fin-root fillet bead along both sides of fin root
        bm_fil = bmesh_box(-0.385, 0.0, 0.0378, 0.130, 0.0068, 0.0032)
        bmesh.ops.rotate(bm_fil, cent=(0, 0, 0), matrix=Matrix.Rotation(ang - math.pi / 2, 3, "X"), verts=bm_fil.verts)
        create_mesh_obj(f"Fin_Fillet_{k+1}", bm_fil, col_air, mats["ic_pkg"], parent=grp_booster)

    # 2x 1010 Rail Buttons on +Z (X = -0.445, -0.165 m)
    for idx, x_rb in enumerate([-0.445, -0.165]):
        bm_rb = bmesh_cyl_z(x_rb, 0.0, 0.0372, 0.0467, 0.0048, 24)
        create_mesh_obj(f"RailButton_{idx+1}", bm_rb, col_air, mats["ic_pkg"], parent=grp_booster)

    # =========================================================================
    # 6. 1:1 AVIONICS BAY & REAL ELECTRONICS (02_Avionics_1to1)
    # =========================================================================
    # Forward (+0.050) & Aft (-0.130) Stepped Bulkheads
    def make_bulkhead(name, x_outer, step_dir):
        bm_bh = bmesh.new()
        # Main disc OD 71.8 mm, 5 mm thick
        x0 = x_outer - 0.0025 if step_dir < 0 else x_outer - 0.0025
        bm_d = bmesh_cyl_x(x_outer - 0.0025, x_outer + 0.0025, 0.0359, 48)
        bm_s = bmesh_cyl_x(x_outer + step_dir * 0.0025, x_outer + step_dir * 0.0085, 0.0342, 48)
        for src in (bm_d, bm_s):
            me = bpy.data.meshes.new("_tmp")
            src.to_mesh(me)
            src.free()
            bm_bh.from_mesh(me)
            bpy.data.meshes.remove(me)
        bmesh.ops.recalc_face_normals(bm_bh, faces=bm_bh.faces)
        return create_mesh_obj(name, bm_bh, col_av, mats["alu_clear"], parent=grp_av)

    obj_bh_aft = make_bulkhead("Avionics_Bulkhead_Aft", -0.1275, +1.0)
    obj_bh_fwd = make_bulkhead("Avionics_Bulkhead_Fwd", +0.0475, -1.0)

    # M6 Eyebolts & Charge Wells on both bulkheads
    for side, x_b, sdir in [("Aft", -0.130, -1.0), ("Fwd", +0.050, +1.0)]:
        bm_eb = bmesh_cyl_x(x_b, x_b + sdir * 0.012, 0.003, 16)
        create_mesh_obj(f"Eyebolt_Stem_{side}", bm_eb, col_av, mats["steel"], parent=grp_av)
        bm_cw = bmesh_cyl_x(x_b, x_b + sdir * 0.014, 0.0055, 20)
        bmesh.ops.translate(bm_cw, vec=(0.0, 0.014, 0.0), verts=bm_cw.verts)
        create_mesh_obj(f"ChargeWell_{side}", bm_cw, col_av, mats["alu_gunmetal"], parent=grp_av)

    # 2x M4 Stainless All-Thread Tie Rods (Y = +/-26 mm) + Hex Nuts
    for side, y_rod in [("L", -0.026), ("R", +0.026)]:
        bm_rod = bmesh_cyl_x(-0.136, 0.056, 0.0020, 16)
        bmesh.ops.translate(bm_rod, vec=(0.0, y_rod, -0.002), verts=bm_rod.verts)
        create_mesh_obj(f"TieRod_M4_{side}", bm_rod, col_av, mats["steel"], parent=grp_av)
        for nx in (-0.133, 0.053):
            bm_nut = bmesh_cyl_x(nx - 0.0016, nx + 0.0016, 0.0038, 6)
            bmesh.ops.translate(bm_nut, vec=(0.0, y_rod, -0.002), verts=bm_nut.verts)
            create_mesh_obj(f"TieNut_{side}", bm_nut, col_av, mats["steel"], parent=grp_av, smooth=False)

    # G10 Sled: 160 x 62 x 2.0 mm (centered at X = -0.040, Z = -0.004 m)
    bm_sled = bmesh_beveled_box(-0.040, 0.0, -0.004, 0.160, 0.062, 0.0020, 0.0003)
    obj_sled = create_mesh_obj("Avionics_Sled_1to1", bm_sled, col_av, mats["g10_sled"], parent=grp_av)

    # 4x Brass M3 Standoffs (4.0 mm tall)
    for sx in (-0.110, 0.030):
        for sy in (-0.024, 0.024):
            bm_so = bmesh_cyl_z(sx, sy, -0.003, 0.001, 0.0025, 6)
            create_mesh_obj("Standoff", bm_so, col_av, mats["brass"], parent=grp_av, smooth=False)

    # Custom 4-Layer ENIG Flight Computer PCB: 150.0 x 56.0 x 1.6 mm (X = -0.115 -> +0.035, Z = +0.0018)
    bm_pcb = bmesh_beveled_box(-0.040, 0.0, 0.0018, 0.150, 0.056, 0.0016, 0.0002)
    obj_pcb = create_mesh_obj("FC_Carrier_PCB", bm_pcb, col_av, mats["fc_pcb"], parent=grp_av)
    assign_planar_top_uv(obj_pcb.data, -0.115, 0.035, -0.028, 0.028)

    # --- PJRC Teensy 4.1 (60.96 x 17.78 x 4.2 mm) + Solder Fillets, Gold Pins, microSD, Button ---
    bm_t41 = bmesh_beveled_box(-0.068, 0.0, 0.0075, 0.06096, 0.01778, 0.0016, 0.0002)
    obj_t41 = create_mesh_obj("Teensy_4_1_PCB", bm_t41, col_av, mats["teensy_pcb"], parent=grp_av)
    assign_planar_top_uv(obj_t41.data, -0.0985, -0.0375, -0.0089, 0.0089)
    bm_mcu = bmesh_beveled_box(-0.066, 0.0, 0.0089, 0.010, 0.010, 0.0012, 0.0002)
    create_mesh_obj("Teensy_MCU_IMXRT1062", bm_mcu, col_av, mats["ic_pkg"], parent=grp_av)
    bm_sd = bmesh_beveled_box(-0.044, 0.0, 0.0092, 0.014, 0.012, 0.0018, 0.00025)
    create_mesh_obj("Teensy_microSD_Cage", bm_sd, col_av, mats["rf_shield"], parent=grp_av)
    bm_sdcard = bmesh_beveled_box(-0.037, 0.0, 0.0091, 0.004, 0.0105, 0.0009, 0.0001)
    create_mesh_obj("Teensy_microSD_Card", bm_sdcard, col_av, mats["ic_pkg"], parent=grp_av)
    bm_usb = bmesh_beveled_box(-0.096, 0.0, 0.0092, 0.006, 0.0075, 0.0022, 0.00025)
    create_mesh_obj("Teensy_USB", bm_usb, col_av, mats["rf_shield"], parent=grp_av)
    bm_rst = bmesh_beveled_box(-0.082, 0.004, 0.0090, 0.0035, 0.0025, 0.0014, 0.00015)
    create_mesh_obj("Teensy_ResetBtn", bm_rst, col_av, mats["alu_clear"], parent=grp_av)
    bm_xtal = bmesh_beveled_box(-0.076, -0.005, 0.0088, 0.0032, 0.0025, 0.0009, 0.00015)
    create_mesh_obj("Teensy_Crystal", bm_xtal, col_av, mats["rf_shield"], parent=grp_av)
    for hy in (-0.0076, 0.0076):
        bm_hdr = bmesh_beveled_box(-0.068, hy, 0.0046, 0.059, 0.0024, 0.0038, 0.00015)
        create_mesh_obj("Teensy_Header", bm_hdr, col_av, mats["ic_pkg"], parent=grp_av)

    bm_pins = bmesh.new()
    bm_solder = bmesh.new()
    for i in range(24):
        px = -0.0972 + i * 0.00254
        for hy in (-0.0076, 0.0076):
            p_b = bmesh_box(px, hy, 0.0062, 0.00064, 0.00064, 0.0068)
            me = bpy.data.meshes.new("_tp")
            p_b.to_mesh(me)
            p_b.free()
            bm_pins.from_mesh(me)
            bpy.data.meshes.remove(me)
            # Shiny conical solder fillets on top of Teensy pads & bottom carrier PCB pads
            for z0, z1 in [(0.0083, 0.0090), (0.0026, 0.0033)]:
                sf = bmesh_cone_z(px, hy, z0, z1, 0.00085, 0.00038, 10)
                me_s = bpy.data.meshes.new("_sf")
                sf.to_mesh(me_s)
                sf.free()
                bm_solder.from_mesh(me_s)
                bpy.data.meshes.remove(me_s)
    create_mesh_obj("Teensy_Gold_Pins_48x", bm_pins, col_av, mats["gold"], parent=grp_av, smooth=False)
    create_mesh_obj("Teensy_Solder_Fillets_96x", bm_solder, col_av, mats["solder"], parent=grp_av)

    # --- Bosch BMI088 IMU & TE MS5611 Barometer ---
    bm_imu = bmesh_beveled_box(-0.030, 0.006, 0.0031, 0.0030, 0.0045, 0.00095, 0.0001)
    create_mesh_obj("Bosch_BMI088_IMU", bm_imu, col_av, mats["ic_pkg"], parent=grp_av)
    bm_baro = bmesh_beveled_box(-0.030, -0.006, 0.0031, 0.0050, 0.0030, 0.0010, 0.00015)
    create_mesh_obj("TE_MS5611_Baro", bm_baro, col_av, mats["rf_shield"], parent=grp_av)

    # --- Matek M10Q-5883 (u-blox MAX-M10S) GPS (25 x 25 x 8 mm) ---
    bm_gps_pcb = bmesh_beveled_box(-0.006, 0.002, 0.0040, 0.025, 0.025, 0.0020, 0.0002)
    create_mesh_obj("Matek_M10Q_Base", bm_gps_pcb, col_av, mats["ic_pkg"], parent=grp_av)
    bm_gps_patch = bmesh_beveled_box(-0.006, 0.002, 0.0075, 0.022, 0.022, 0.0050, 0.0005)
    obj_gps = create_mesh_obj("Matek_M10Q_CeramicPatch", bm_gps_patch, col_av, mats["ceramic_patch"], parent=grp_av)
    assign_planar_top_uv(obj_gps.data, -0.017, 0.005, -0.009, 0.013)
    bm_gps_dot = bmesh_cyl_z(-0.006, 0.002, 0.0100, 0.0103, 0.0015, 16)
    create_mesh_obj("Matek_M10Q_FeedDot", bm_gps_dot, col_av, mats["solder"], parent=grp_av)

    # --- Ebyte E22-900M30S SX1262 LoRa (38.5 x 24.0 x 4.0 mm) ---
    bm_lora = bmesh_beveled_box(+0.018, 0.006, 0.0046, 0.024, 0.030, 0.0040, 0.00035)
    obj_lora = create_mesh_obj("Ebyte_SX1262_LoRa", bm_lora, col_av, mats["lora_shield"], parent=grp_av)
    assign_planar_top_uv(obj_lora.data, 0.006, 0.030, -0.009, 0.021)
    bm_ufl = bmesh_cyl_z(0.027, 0.017, 0.0065, 0.0085, 0.0018, 12)
    create_mesh_obj("LoRa_UFL_Connector", bm_ufl, col_av, mats["gold"], parent=grp_av)
    build_wire_curve(
        "LoRa_Coax_Whip",
        [(0.027, 0.017, 0.0082), (0.036, 0.024, 0.011), (0.044, 0.016, 0.014), (0.048, 0.008, 0.018)],
        0.0008,
        col_av,
        mats["wire_black"],
        grp_av,
    )

    # --- Dual Phoenix Contact 3.5 mm Green Screw Terminals (with recessed bores, brass screws & heatshrink) ---
    for idx, (tx, ty) in enumerate([(0.020, -0.016), (0.006, -0.016)]):
        bm_pt = bmesh_beveled_box(tx, ty, 0.0071, 0.010, 0.0075, 0.0090, 0.0003)
        create_mesh_obj(f"Phoenix_Pyro_Term_{idx+1}", bm_pt, col_av, mats["phoenix_green"], parent=grp_av)
        for sx_off in (-0.0022, 0.0022):
            bm_bore = bmesh_cyl_z(tx + sx_off, ty, 0.0113, 0.0117, 0.0018, 12)
            create_mesh_obj(f"Pyro_Bore_{idx+1}", bm_bore, col_av, mats["ic_pkg"], parent=grp_av)
            bm_scr = bmesh_cyl_z(tx + sx_off, ty, 0.0116, 0.0121, 0.0014, 12)
            create_mesh_obj(f"Pyro_Screw_{idx+1}", bm_scr, col_av, mats["brass"], parent=grp_av)
        bm_hs = bmesh_cyl_z(tx, ty - 0.0045, 0.0060, 0.0095, 0.0014, 10)
        bmesh.ops.rotate(bm_hs, cent=(tx, ty - 0.0045, 0.0077), matrix=Matrix.Rotation(math.pi / 2, 3, "X"), verts=bm_hs.verts)
        create_mesh_obj(f"Pyro_Heatshrink_{idx+1}", bm_hs, col_av, mats["heatshrink"], parent=grp_av)
        bm_fet = bmesh_beveled_box(tx, ty + 0.008, 0.0037, 0.0065, 0.0061, 0.0023, 0.0002)
        create_mesh_obj(f"IRLR7843_MOSFET_{idx+1}", bm_fet, col_av, mats["ic_pkg"], parent=grp_av)

    # --- Pololu 5V Buck Regulator & Screw Arming Switch ---
    bm_buck = bmesh_beveled_box(-0.098, -0.016, 0.0040, 0.0178, 0.0127, 0.0028, 0.0002)
    create_mesh_obj("Pololu_5V_Buck", bm_buck, col_av, mats["teensy_pcb"], parent=grp_av)
    bm_sw = bmesh_beveled_box(-0.040, -0.022, 0.0066, 0.016, 0.008, 0.008, 0.00025)
    create_mesh_obj("Arming_Screw_Switch", bm_sw, col_av, mats["ic_pkg"], parent=grp_av)
    create_mesh_obj("Arming_Screw_Head", bmesh_cyl_z(-0.040, -0.022, 0.0105, 0.0112, 0.0022, 14), col_av, mats["brass"], parent=grp_av)

    # --- Dense SMD Passives WITH Silver Tinned Metal End-Caps, Electrolytics, Tantalums, Inductors ---
    rng = random.Random(8)
    bm_cer = bmesh.new()
    bm_res = bmesh.new()
    bm_caps_metal = bmesh.new()

    def add_smd_with_caps(dst_bm, cx, cy, cz, sx, sy, sz, rot_z=0.0):
        # Center ceramic/resistor body
        src = bmesh_box(0, 0, 0, sx * 0.68, sy, sz)
        if abs(rot_z) > 1e-4:
            bmesh.ops.rotate(src, cent=(0, 0, 0), matrix=Matrix.Rotation(rot_z, 3, "Z"), verts=src.verts)
        bmesh.ops.translate(src, vec=(cx, cy, cz), verts=src.verts)
        me = bpy.data.meshes.new("_smd")
        src.to_mesh(me)
        src.free()
        dst_bm.from_mesh(me)
        bpy.data.meshes.remove(me)
        # Flanking silver tinned metal end-caps
        for side in (-1.0, 1.0):
            cap = bmesh_box(side * sx * 0.42, 0, 0, sx * 0.22, sy * 1.02, sz * 1.04)
            if abs(rot_z) > 1e-4:
                bmesh.ops.rotate(cap, cent=(0, 0, 0), matrix=Matrix.Rotation(rot_z, 3, "Z"), verts=cap.verts)
            bmesh.ops.translate(cap, vec=(cx, cy, cz), verts=cap.verts)
            me_c = bpy.data.meshes.new("_smc")
            cap.to_mesh(me_c)
            cap.free()
            bm_caps_metal.from_mesh(me_c)
            bpy.data.meshes.remove(me_c)

    smd_zones = [
        (-0.108, -0.036, 0.014, 0.024),
        (-0.035, -0.022, -0.022, 0.022),
        (-0.105, -0.042, -0.024, -0.012),
        (-0.015, 0.030, -0.024, -0.012),
    ]
    for _ in range(44):
        z = rng.choice(smd_zones)
        px = rng.uniform(z[0], z[1])
        py = rng.uniform(z[2], z[3])
        ang = rng.choice([0.0, math.pi / 2.0]) + rng.uniform(-0.05, 0.05)
        add_smd_with_caps(bm_cer, px, py, 0.0030, 0.0020, 0.0012, 0.0009, ang)
    for _ in range(36):
        z = rng.choice(smd_zones)
        px = rng.uniform(z[0], z[1])
        py = rng.uniform(z[2], z[3])
        ang = rng.choice([0.0, math.pi / 2.0]) + rng.uniform(-0.05, 0.05)
        add_smd_with_caps(bm_res, px, py, 0.0029, 0.0018, 0.0010, 0.0006, ang)
    for _ in range(18):
        px = rng.uniform(-0.090, -0.052)
        py = rng.uniform(-0.005, 0.005)
        add_smd_with_caps(bm_cer, px, py, 0.0086, 0.0014, 0.0008, 0.0005, rng.choice([0.0, 1.57]))

    create_mesh_obj("SMD_Ceramic_Caps_Batch", bm_cer, col_av, mats["smd_ceramic"], parent=grp_av, smooth=False)
    create_mesh_obj("SMD_Resistors_Batch", bm_res, col_av, mats["ic_pkg"], parent=grp_av, smooth=False)
    create_mesh_obj("SMD_Metal_EndCaps_Batch", bm_caps_metal, col_av, mats["solder"], parent=grp_av, smooth=False)

    # 6x Yellow Tantalum Caps (beveled)
    for idx, (tx, ty) in enumerate([(-0.086, -0.019), (-0.080, -0.019), (-0.025, 0.018), (-0.019, 0.018), (0.013, -0.008), (-0.104, 0.008)]):
        bm_tan = bmesh_beveled_box(tx, ty, 0.0036, 0.0035, 0.0028, 0.0020, 0.00025)
        create_mesh_obj(f"Tantalum_Cap_{idx+1}", bm_tan, col_av, mats["cap_tantalum"], parent=grp_av)

    # 4x Upright Aluminum Electrolytic Capacitors (navy sleeve + beveled crimp + brushed aluminum top)
    for idx, (ex, ey, er, eh) in enumerate([
        (-0.106, -0.005, 0.0025, 0.0070),
        (-0.100, 0.003, 0.0025, 0.0070),
        (-0.018, -0.022, 0.0020, 0.0060),
        (0.028, -0.008, 0.0020, 0.0060),
    ]):
        bm_el = bmesh_cyl_z(ex, ey, 0.0026, 0.0026 + eh, er, 24)
        create_mesh_obj(f"Electrolytic_Cap_{idx+1}", bm_el, col_av, mats["cap_electrolytic"], parent=grp_av)
        bm_et = bmesh_cyl_z(ex, ey, 0.0026 + eh, 0.0028 + eh, er * 0.90, 24)
        create_mesh_obj(f"Electrolytic_Top_{idx+1}", bm_et, col_av, mats["rf_shield"], parent=grp_av)

    # 2x Square Ferrite Power Inductors (beveled) + 3x Secondary ICs + 3x JST-GH Connectors
    for idx, (lx, ly) in enumerate([(-0.088, -0.011), (-0.026, -0.018)]):
        bm_ind = bmesh_beveled_box(lx, ly, 0.0041, 0.0050, 0.0050, 0.0030, 0.0003)
        create_mesh_obj(f"Ferrite_Inductor_{idx+1}", bm_ind, col_av, mats["ferrite"], parent=grp_av)

    for idx, (ix, iy) in enumerate([(-0.036, 0.018), (-0.026, 0.014), (0.002, -0.022)]):
        bm_ic = bmesh_beveled_box(ix, iy, 0.0032, 0.0050, 0.0040, 0.0014, 0.00015)
        create_mesh_obj(f"Secondary_IC_{idx+1}", bm_ic, col_av, mats["ic_pkg"], parent=grp_av)
    for idx, (jx, jy) in enumerate([(-0.018, 0.015), (-0.035, -0.015), (0.031, 0.002)]):
        bm_jst = bmesh_beveled_box(jx, jy, 0.0040, 0.0065, 0.0045, 0.0032, 0.0002)
        create_mesh_obj(f"JST_GH_Header_{idx+1}", bm_jst, col_av, mats["wire_white"], parent=grp_av)

    # --- Emissive SMD Status LEDs with Clear Acrylic Domes ---
    for lname, lx, ly, lmat in [
        ("LED_Power_Green", -0.096, 0.019, mats["led_green"]),
        ("LED_GNSS_Blue", -0.088, 0.019, mats["led_blue"]),
        ("LED_Pyro_Amber", -0.080, 0.019, mats["led_amber"]),
    ]:
        bm_led = bmesh_box(lx, ly, 0.0031, 0.0014, 0.0008, 0.0008)
        create_mesh_obj(lname, bm_led, col_av, lmat, parent=grp_av, smooth=False)
        bm_lens = bmesh_beveled_box(lx, ly, 0.0033, 0.0022, 0.0014, 0.0012, 0.0003)
        create_mesh_obj(lname + "_Lens", bm_lens, col_av, mats["led_lens"], parent=grp_av)

    # --- 2S 7.4V 850mAh LiPo (56 x 30 x 14.5 mm) + Label + Velcro Strap + XT30U ---
    bm_lipo = bmesh_beveled_box(-0.052, 0.0, -0.0125, 0.056, 0.030, 0.0145, 0.0012)
    obj_lipo = create_mesh_obj("LiPo_2S_850mAh", bm_lipo, col_av, mats["lipo_wrap"], parent=grp_av)
    assign_planar_top_uv(obj_lipo.data, -0.080, -0.024, -0.015, 0.015)
    # Black Velcro battery strap wrapping LiPo & sled
    bm_vel = bmesh_beveled_box(-0.052, 0.0, -0.0115, 0.012, 0.033, 0.0175, 0.0006)
    create_mesh_obj("LiPo_Velcro_Strap", bm_vel, col_av, mats["rubber"], parent=grp_av)
    bm_xt30 = bmesh_beveled_box(-0.016, -0.010, -0.010, 0.011, 0.009, 0.005, 0.0004)
    create_mesh_obj("XT30U_Connector", bm_xt30, col_av, mats["xt30_yellow"], parent=grp_av)

    # --- Helically-Twisted 1:1 Wire Harnesses, Zip Ties with Heads/Tails, Translucent Kapton & RTV ---
    gps_base = [(-0.018, 0.015, 0.005), (-0.028, 0.022, 0.009), (-0.042, 0.019, 0.012), (-0.054, 0.013, 0.010), (-0.058, 0.008, 0.008)]
    build_twisted_pair("Wire_GPS_Pwr", gps_base, 4.5, 0.0006, 0.00048, col_av, mats["wire_red"], mats["wire_black"], grp_av)
    build_twisted_pair("Wire_GPS_Data", [(p[0], p[1] + 0.0012, p[2] + 0.0005) for p in gps_base], 4.5, 0.0006, 0.00048, col_av, mats["wire_yellow"], mats["wire_green"], grp_av)

    build_twisted_pair("Wire_Pyro_Fwd", [(0.020, -0.016, 0.008), (0.032, -0.017, 0.013), (0.041, 0.000, 0.011), (0.048, 0.014, 0.002)], 4.0, 0.0008, 0.00072, col_av, mats["wire_orange"], mats["wire_black"], grp_av)
    build_twisted_pair("Wire_Pyro_Aft", [(0.005, -0.016, 0.008), (-0.024, -0.026, 0.012), (-0.070, -0.023, 0.008), (-0.114, -0.013, 0.007), (-0.125, 0.011, 0.002)], 6.0, 0.0008, 0.00072, col_av, mats["wire_red"], mats["wire_black"], grp_av)

    # Thick 16 AWG LiPo power pair + 3-wire JST-XH balance lead wrapping around sled edge
    build_wire_curve("Wire_LiPo_Pos", [(-0.016, -0.010, -0.010), (-0.020, -0.029, -0.006), (-0.028, -0.028, 0.005), (-0.036, -0.022, 0.007)], 0.0012, col_av, mats["wire_red"], grp_av)
    build_wire_curve("Wire_LiPo_Neg", [(-0.016, -0.007, -0.010), (-0.022, -0.031, -0.004), (-0.032, -0.026, 0.006), (-0.044, -0.021, 0.006)], 0.0012, col_av, mats["wire_black"], grp_av)
    build_wire_curve("Wire_Bal_1", [(-0.078, 0.012, -0.010), (-0.088, 0.029, -0.004), (-0.096, 0.025, 0.006)], 0.0005, col_av, mats["wire_red"], grp_av)
    build_wire_curve("Wire_Bal_2", [(-0.078, 0.010, -0.010), (-0.090, 0.031, -0.002), (-0.099, 0.024, 0.007)], 0.0005, col_av, mats["wire_white"], grp_av)
    build_wire_curve("Wire_Bal_3", [(-0.078, 0.008, -0.010), (-0.091, 0.028, 0.000), (-0.101, 0.022, 0.005)], 0.0005, col_av, mats["wire_black"], grp_av)

    # 3-wire JR servo harness + blue Kynar bodge wire
    build_wire_curve("Wire_Servo_Sig", [(-0.042, 0.022, 0.004), (0.005, 0.026, 0.003), (0.045, 0.024, 0.002)], 0.0006, col_av, mats["wire_orange"], grp_av)
    build_wire_curve("Wire_Servo_Gnd", [(-0.042, 0.020, 0.004), (0.005, 0.024, 0.004), (0.045, 0.022, 0.002)], 0.0006, col_av, mats["wire_black"], grp_av)
    build_wire_curve("Wire_Kynar_Bodge", [(-0.085, -0.004, 0.009), (-0.068, 0.012, 0.014), (-0.048, 0.016, 0.008), (-0.036, 0.014, 0.004)], 0.00035, col_av, mats["wire_blue"], grp_av)

    # Detailed Nylon Zip Ties (loop + locking head + 4mm trimmed tail)
    for idx, zx in enumerate([-0.068, -0.022, 0.032]):
        create_mesh_obj(f"ZipTie_{idx+1}", bmesh_beveled_box(zx, -0.023, 0.002, 0.0028, 0.011, 0.014, 0.0002), col_av, mats["heatshrink"], parent=grp_av)
        create_mesh_obj(f"ZipTie_Head_{idx+1}", bmesh_beveled_box(zx, -0.028, 0.008, 0.0042, 0.0042, 0.0036, 0.0002), col_av, mats["heatshrink"], parent=grp_av)
        create_mesh_obj(f"ZipTie_Tail_{idx+1}", bmesh_box(zx, -0.029, 0.012, 0.0022, 0.0010, 0.0045), col_av, mats["heatshrink"], parent=grp_av, smooth=False)

    # Translucent Amber Kapton Tape strips + RTV silicone strain relief blobs
    for idx, (kx, ky, kz, sx, sy, rz) in enumerate([
        (-0.092, 0.020, 0.0055, 0.014, 0.010, 0.18),
        (-0.025, -0.024, 0.0080, 0.016, 0.009, -0.14),
        (-0.056, 0.011, 0.0115, 0.007, 0.005, 0.35),
    ]):
        bm_kap = bmesh_box(0, 0, 0, sx, sy, 0.00035)
        bmesh.ops.rotate(bm_kap, cent=(0, 0, 0), matrix=Matrix.Rotation(rz, 3, "Z"), verts=bm_kap.verts)
        bmesh.ops.translate(bm_kap, vec=(kx, ky, kz), verts=bm_kap.verts)
        create_mesh_obj(f"Kapton_Tape_{idx+1}", bm_kap, col_av, mats["kapton_tape"], parent=grp_av, smooth=False)

    for idx, (rx, ry, rz) in enumerate([(-0.106, -0.005, 0.003), (0.020, -0.012, 0.004), (-0.018, 0.015, 0.0045)]):
        bm_rtv = bmesh.new()
        bmesh.ops.create_icosphere(bm_rtv, subdivisions=2, diameter=0.0052)
        bmesh.ops.scale(bm_rtv, vec=(1.2, 0.9, 0.6), verts=bm_rtv.verts)
        bmesh.ops.translate(bm_rtv, vec=(rx, ry, rz), verts=bm_rtv.verts)
        create_mesh_obj(f"RTV_StrainRelief_{idx+1}", bm_rtv, col_av, mats["rtv_silicone"], parent=grp_av)

    # =========================================================================
    # 7. PROPULSION: AEROTECH 38MM RMS-38/360 + NOZZLE + RETAINER (03_Propulsion)
    # =========================================================================
    # Motor casing (X = -0.478 -> -0.262 m, OD 38.0 mm)
    bm_mot = bmesh_cyl_x(-0.478, -0.262, 0.0190, 48)
    create_mesh_obj("AeroTech_38_360_Case", bm_mot, col_prop, mats["motor_red"], parent=grp_booster)

    # Graphite Phenolic Nozzle (X = -0.500 -> -0.478 m)
    noz_prof = [
        (-0.500, 0.009),
        (-0.500, 0.0155),
        (-0.482, 0.0185),
        (-0.478, 0.0185),
    ]
    bm_noz = bmesh_revolve_x(noz_prof, segs=48)
    create_mesh_obj("Graphite_Nozzle_38mm", bm_noz, col_prop, mats["graphite"], parent=grp_booster)

    # CNC Gunmetal 38mm Motor Retainer (X = -0.488 -> -0.466 m, OD 50 mm, ID 38.2 mm) + 6x M3 SHCS Bolts
    bm_ret = bmesh_tube_x(-0.488, -0.466, 0.0191, 0.0250, segs=48)
    obj_ret = create_mesh_obj("Motor_Retainer_38mm", bm_ret, col_prop, mats["alu_gunmetal"], parent=grp_booster)
    for k in range(6):
        ang = math.radians(k * 60)
        bm_mb = bmesh_cyl_x(-0.490, -0.486, 0.0016, 10)
        bmesh.ops.translate(bm_mb, vec=(0.0, 0.022 * math.cos(ang), 0.022 * math.sin(ang)), verts=bm_mb.verts)
        create_mesh_obj(f"Retainer_Bolt_{k+1}", bm_mb, col_prop, mats["steel"], parent=grp_booster, smooth=False)

    # =========================================================================
    # 8. RECOVERY & NOSECONE PAYLOAD SLED + MG90S SERVO (04_Recovery_Payload)
    # =========================================================================
    # Packed Main & Drogue Parachutes
    bm_main = bmesh_cyl_x(0.080, 0.220, 0.031, 32)
    create_mesh_obj("Main_Parachute_Packed", bm_main, col_rec, mats["chute_orange"], parent=grp_upper)
    bm_drogue = bmesh_cyl_x(-0.245, -0.145, 0.030, 32)
    create_mesh_obj("Drogue_Parachute_Packed", bm_drogue, col_rec, mats["kevlar"], parent=grp_booster)

    # Nosecone Payload Sled (X = +0.260 -> +0.370 m)
    bm_psled = bmesh_box(0.315, 0.0, -0.004, 0.110, 0.044, 0.0020)
    obj_psled = create_mesh_obj("Payload_Sled_MG90S", bm_psled, col_rec, mats["g10_sled"], parent=grp_payload, smooth=False)

    # Real TowerPro MG90S Micro Servo (22.8 x 12.2 x 28.5 mm)
    bm_srv = bmesh_box(0.305, 0.0, 0.0112, 0.0228, 0.0122, 0.0285)
    create_mesh_obj("TowerPro_MG90S_Body", bm_srv, col_rec, mats["servo_blue"], parent=grp_payload, smooth=False)
    bm_horn = bmesh_box(0.312, 0.0, 0.0270, 0.014, 0.004, 0.002)
    create_mesh_obj("MG90S_Alu_Horn", bm_horn, col_rec, mats["alu_clear"], parent=grp_payload, smooth=False)

    # =========================================================================
    # 9. HANGAR STUDIO, V-BLOCK STANDS & LIGHTING (05_Hangar_Studio)
    # =========================================================================
    # Dark concrete floor (Z = 0.0)
    bpy.ops.mesh.primitive_plane_add(size=8.0, location=(0.0, 0.0, 0.0))
    floor = bpy.context.active_object
    floor.name = "Hangar_Floor"
    link_obj(floor, col_stu)
    floor.data.materials.append(mats["floor"])

    # Dark matte backdrop wall at Y = +1.4 m
    bpy.ops.mesh.primitive_plane_add(size=8.0, location=(0.0, 1.4, 1.5), rotation=(math.pi / 2, 0.0, 0.0))
    wall = bpy.context.active_object
    wall.name = "Hangar_Backdrop"
    link_obj(wall, col_stu)
    wall.data.materials.append(mats["backdrop"])

    # Standalone Electronics ESD Workbench Mat (hidden by default; shown in standalone electronics shots)
    bpy.ops.mesh.primitive_plane_add(size=0.60, location=(-0.04, 0.0, CENTER_Z - 0.021))
    esd = bpy.context.active_object
    esd.name = "Workbench_ESD_Mat"
    link_obj(esd, col_stu)
    esd.data.materials.append(mats["esd_mat"])
    esd.hide_render = True
    esd.hide_viewport = True

    # =========================================================================
    # 80/20 T-SLOT AEROSPACE STATIC-FIRE & INTEGRATION RIG (replaces basic pillars)
    # =========================================================================
    grp_rig = make_empty("GRP_Integration_Rig", col_stu, loc=(0.0, 0.0, 0.0))

    def make_t_slot_beam(name, cx, cy, cz, lx, ly, lz):
        """40x40 mm black-anodized extruded aluminum T-slot profile with recessed grooves."""
        bm = bmesh_box(cx, cy, cz, lx, ly, lz)
        create_mesh_obj(name, bm, col_stu, mats["alu_gunmetal"], parent=grp_rig, smooth=False)
        # Subtle silver/dark recessed T-slot accent strips along outer faces
        if lx >= max(ly, lz):  # longitudinal X beam
            for sy in (-ly * 0.502, ly * 0.502):
                create_mesh_obj(name + "_SlotY", bmesh_box(cx, cy + sy, cz, lx * 0.98, 0.002, 0.008), col_stu, mats["ic_pkg"], parent=grp_rig, smooth=False)
            create_mesh_obj(name + "_SlotZ", bmesh_box(cx, cy, cz + lz * 0.502, lx * 0.98, 0.008, 0.002), col_stu, mats["ic_pkg"], parent=grp_rig, smooth=False)
        elif lz >= max(lx, ly):  # vertical Z riser
            for sy in (-ly * 0.502, ly * 0.502):
                create_mesh_obj(name + "_SlotY", bmesh_box(cx, cy + sy, cz, 0.008, 0.002, lz * 0.96), col_stu, mats["ic_pkg"], parent=grp_rig, smooth=False)
            for sx in (-lx * 0.502, lx * 0.502):
                create_mesh_obj(name + "_SlotX", bmesh_box(cx + sx, cy, cz, 0.002, 0.008, lz * 0.96), col_stu, mats["ic_pkg"], parent=grp_rig, smooth=False)

    # 2x Longitudinal 40x40 mm base rails (X = -0.56 -> +0.34 m, Y = +/-0.11 m, Z = 0.032 m)
    for side, yr in [("L", -0.11), ("R", +0.11)]:
        make_t_slot_beam(f"Rig_BaseRail_{side}", -0.11, yr, 0.032, 0.90, 0.040, 0.040)
        # 2x Rubber leveling feet per rail (Z = 0.0 -> 0.012 m)
        for fx in (-0.50, +0.28):
            create_mesh_obj(f"Rig_Foot_{side}", bmesh_cyl_z(fx, yr, 0.0, 0.012, 0.022, 24), col_stu, mats["rubber"], parent=grp_rig)
            create_mesh_obj(f"Rig_FootStem_{side}", bmesh_cyl_z(fx, yr, 0.010, 0.020, 0.006, 12), col_stu, mats["steel"], parent=grp_rig)

    # 3x Cross-members connecting rails (X = -0.52, -0.24, +0.258 m) + Corner Gussets & M6 Bolts
    for idx, x_cm in enumerate([-0.52, -0.24, +0.258]):
        make_t_slot_beam(f"Rig_CrossMember_{idx+1}", x_cm, 0.0, 0.032, 0.040, 0.180, 0.040)
        for sy in (-0.082, +0.082):
            create_mesh_obj(f"Rig_Gusset_{idx+1}", bmesh_box(x_cm, sy, 0.056, 0.034, 0.018, 0.014), col_stu, mats["alu_gunmetal"], parent=grp_rig, smooth=False)
            create_mesh_obj(f"Rig_Bolt_{idx+1}", bmesh_cyl_z(x_cm, sy, 0.062, 0.066, 0.0035, 6), col_stu, mats["steel"], parent=grp_rig, smooth=False)

    # 2x Vertical 40x40 mm Risers + CNC Delrin Split-Ring V-Clamps + Stainless Toggle Latches
    for idx, x_st in enumerate([-0.24, +0.258]):
        # Vertical 4040 column from Z=0.052 to Z=0.195 m
        make_t_slot_beam(f"Rig_Riser_{idx+1}", x_st, 0.0, 0.1235, 0.040, 0.040, 0.143)
        # Base flange plate + 4x M6 bolts
        create_mesh_obj(f"Rig_RiserPlate_{idx+1}", bmesh_box(x_st, 0.0, 0.054, 0.064, 0.064, 0.006), col_stu, mats["alu_gunmetal"], parent=grp_rig, smooth=False)
        # Lower CNC Delrin V-saddle cradle (Z = 0.195 -> 0.240 m, hugging R=37.6 mm airframe)
        bm_sad = bmesh_tube_x(x_st - 0.018, x_st + 0.018, 0.0376, 0.050, segs=32, theta_start=math.pi, theta_end=2.0 * math.pi)
        bmesh.ops.translate(bm_sad, vec=(0.0, 0.0, CENTER_Z), verts=bm_sad.verts)
        create_mesh_obj(f"Rig_ClampLower_{idx+1}", bm_sad, col_stu, mats["ic_pkg"], parent=grp_rig)
        # Saddle mounting block bridging riser to V-clamp
        create_mesh_obj(f"Rig_SaddleBlock_{idx+1}", bmesh_box(x_st, 0.0, 0.196, 0.036, 0.098, 0.014), col_stu, mats["alu_gunmetal"], parent=grp_rig, smooth=False)
        # Upper Delrin split-ring strap (theta: 0.15 -> pi - 0.15)
        bm_top = bmesh_tube_x(x_st - 0.014, x_st + 0.014, 0.0376, 0.046, segs=28, theta_start=0.15, theta_end=math.pi - 0.15)
        bmesh.ops.translate(bm_top, vec=(0.0, 0.0, CENTER_Z), verts=bm_top.verts)
        create_mesh_obj(f"Rig_ClampUpper_{idx+1}", bm_top, col_stu, mats["ic_pkg"], parent=grp_rig)
        # Side clamping ears + Stainless toggle latches & knurled thumbscrews
        for sy in (-0.045, +0.045):
            create_mesh_obj(f"Rig_Ear_{idx+1}", bmesh_box(x_st, sy, CENTER_Z, 0.026, 0.012, 0.016), col_stu, mats["alu_gunmetal"], parent=grp_rig, smooth=False)
            create_mesh_obj(f"Rig_Thumbscrew_{idx+1}", bmesh_cyl_z(x_st, sy, CENTER_Z + 0.008, CENTER_Z + 0.022, 0.0055, 16), col_stu, mats["steel"], parent=grp_rig)

    # Aft Load-Cell Thrust Reaction Block (X = -0.52 m, Z = 0.052 -> 0.275 m)
    make_t_slot_beam("Rig_ThrustColumn", -0.52, 0.0, 0.1635, 0.040, 0.040, 0.223)
    # Brushed stainless load cell facing the aft motor retainer
    create_mesh_obj("Rig_LoadCell", bmesh_cyl_x(-0.505, -0.494, 0.018, 24), col_stu, mats["steel"], parent=grp_rig)
    bpy.data.objects["Rig_LoadCell"].location = (0.0, 0.0, CENTER_Z)

    # Braided black instrumentation umbilical cable snaking from load cell down to floor
    build_wire_curve(
        "Rig_Umbilical_Cable",
        [(-0.51, 0.018, CENTER_Z - 0.02), (-0.54, 0.06, 0.14), (-0.58, 0.14, 0.02), (-0.72, 0.28, 0.006), (-0.95, 0.45, 0.006)],
        0.005,
        col_stu,
        mats["rubber"],
        grp_rig,
    )

    # Studio World (dark neutral ambient)
    world = bpy.data.worlds.new("Enigma_World")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.010, 0.012, 0.015, 1.0)
        bg.inputs[1].default_value = 0.04

    # 3-Point + Avionics Macro Practical Lighting
    def add_area_light(name, loc, target, energy, size_x, size_y, color=(1.0, 1.0, 1.0)):
        ldata = bpy.data.lights.new(name, type="AREA")
        ldata.energy = energy
        ldata.shape = "RECTANGLE"
        ldata.size = size_x
        ldata.size_y = size_y
        ldata.color = color
        lobj = bpy.data.objects.new(name, ldata)
        lobj.location = loc
        direction = Vector(target) - Vector(loc)
        lobj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        link_obj(lobj, col_stu)
        return lobj

    # Key softbox (front-top-left)
    add_area_light("Light_Key_Softbox", (-0.35, -1.15, 1.25), (0.02, 0.0, CENTER_Z), 32.0, 1.4, 0.6, (1.0, 0.98, 0.96))
    # Cool rim strip (rear-top)
    add_area_light("Light_Rim_Strip", (0.10, 0.95, 1.05), (0.0, 0.0, CENTER_Z), 52.0, 1.8, 0.25, (0.80, 0.90, 1.0))
    # Subtle low fill (front-right)
    add_area_light("Light_Fill_Low", (0.65, -1.10, 0.38), (0.05, 0.0, CENTER_Z), 4.5, 0.9, 0.5, (0.90, 0.94, 1.0))
    # Raking low-angle warm pin-spot for avionics bay micro-shadows (no blown-out white)
    add_area_light("Light_Avionics_Macro", (-0.18, -0.20, 0.44), (-0.03, 0.0, CENTER_Z), 2.6, 0.16, 0.10, (1.0, 0.94, 0.86))

    # Compositor: Subtle Fog Glow for SMD status LEDs
    scene = bpy.context.scene
    scene.use_nodes = True
    cnt = scene.node_tree
    cnt.nodes.clear()
    rl = cnt.nodes.new("CompositorNodeRLayers")
    gl = cnt.nodes.new("CompositorNodeGlare")
    gl.glare_type = "FOG_GLOW"
    gl.quality = "HIGH"
    gl.threshold = 2.0
    gl.mix = -0.75
    comp = cnt.nodes.new("CompositorNodeComposite")
    cnt.links.new(rl.outputs["Image"], gl.inputs["Image"])
    cnt.links.new(gl.outputs["Image"], comp.inputs["Image"])

    # Color management
    scene.view_settings.view_transform = "Filmic"
    try:
        scene.view_settings.look = "Medium High Contrast"
    except Exception:
        pass
    scene.view_settings.exposure = 0.05

    # =========================================================================
    # 10. EXPORT 10 WATERTIGHT 1:1 MM STLs
    # =========================================================================
    stl_exports = [
        (obj_nc, "nosecone_von_karman.stl"),
        (obj_tip, "nosecone_tip_alu.stl"),
        (obj_psled, "payload_sled_mg90s.stl"),
        (obj_sled, "avionics_sled_1to1.stl"),
        (obj_bh_fwd, "avionics_bulkhead_fwd.stl"),
        (obj_bh_aft, "avionics_bulkhead_aft.stl"),
        (obj_sb, "switch_band_75mm.stl"),
        (obj_fin_export, "fin_clipped_delta.stl"),
        (obj_cr_export, "centering_ring_72_38.stl"),
        (obj_ret, "motor_retainer_38mm.stl"),
    ]
    for ob, fname in stl_exports:
        export_stl_1to1(ob, fname)
    # Remove temporary canonical fin export helper from scene
    bpy.data.objects.remove(obj_fin_export, do_unlink=True)

    blend_path = os.path.join(CAD_DIR, "ENIGMA-08.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print("Saved blend:", blend_path)
    print("Exported", len(stl_exports), "STLs to", STL_DIR)


if __name__ == "__main__":
    build_rocket()
