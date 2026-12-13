#!/usr/bin/env python3
"""Headless Blender 5.x EEVEE renderer for In This Town scene plans.

Usage:
  blender -b -P scripts/render_blender.py -- --scene scene_plan.json --tex-dir /tmp/tex --output /tmp/raw.mp4 [--duration 72.38] [--fps 30]
  blender -b -P scripts/render_blender.py -- --scene scene_plan.json --tex-dir /tmp/tex --times 2,20,63 --out-prefix output/inspection/snap
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Vector


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from shadow_story_props import build_shadow_prop, animate_shadow_prop
from story_stage import build_stage, animate_stage


def parse_args() -> argparse.Namespace:
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]
    else:
        argv = []
    parser = argparse.ArgumentParser()
    parser.add_argument("--scene", required=True)
    parser.add_argument("--tex-dir", required=True)
    parser.add_argument("--output", default=None)
    parser.add_argument("--duration", type=float, default=0.0)
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument('--start-time',type=float,default=0,help='Global timeline offset for repairing a video segment')
    parser.add_argument("--times", default=None)
    parser.add_argument("--out-prefix", default="output/inspection/snap")
    parser.add_argument("--samples", type=int, default=12)
    parser.add_argument('--preview-scale', type=int, default=100, help='Still storyboard previews only; final videos stay 1080x1920')
    return parser.parse_args(argv)


# ---------------------------------------------------------------------------
# Color, coordinate, and math helpers (Three.js Y-up -> Blender Z-up)
# ---------------------------------------------------------------------------

def t2b(x: float, y: float, z: float) -> tuple[float, float, float]:
    """Convert Three.js (x, y_up, z_front) to Blender (x, -z, y_up)."""
    return (float(x), -float(z), float(y))


def t2b_vec(pos) -> Vector:
    return Vector((float(pos[0]), -float(pos[2]), float(pos[1])))


def hex_to_rgba(hex_str: str, alpha: float = 1.0) -> tuple[float, float, float, float]:
    s = (hex_str or "#ffffff").strip().lstrip("#")
    if len(s) == 3:
        s = "".join(c * 2 for c in s)
    if len(s) != 6:
        return (1.0, 1.0, 1.0, alpha)
    r = int(s[0:2], 16) / 255.0
    g = int(s[2:4], 16) / 255.0
    b = int(s[4:6], 16) / 255.0
    return (srgb_to_linear(r), srgb_to_linear(g), srgb_to_linear(b), alpha)


def srgb_to_linear(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def scale_hex(hex_str: str, factor: float) -> str:
    s = (hex_str or "#ffffff").strip().lstrip("#")
    if len(s) == 3:
        s = "".join(c * 2 for c in s)
    if len(s) != 6:
        return "#808080"
    vals = [max(0, min(255, int(int(s[i : i + 2], 16) * factor))) for i in (0, 2, 4)]
    return f"#{vals[0]:02x}{vals[1]:02x}{vals[2]:02x}"


def set_three_rot(obj: bpy.types.Object, rx: float = 0.0, ry: float = 0.0, rz: float = 0.0) -> None:
    obj.rotation_mode = "XZY"
    obj.rotation_euler = Euler((rx, -rz, ry), "XZY")


def clamp(v: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, v))


def smoothstep(edge0: float, edge1: float, x: float) -> float:
    t = clamp((x - edge0) / max(1e-6, edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


# ---------------------------------------------------------------------------
# Material & Mesh Caches
# ---------------------------------------------------------------------------

class AssetStore:
    def __init__(self, tex_dir: Path, root_collection: bpy.types.Collection):
        self.tex_dir = tex_dir
        self.manifest = json.loads((tex_dir / "manifest.json").read_text(encoding="utf-8"))
        self.root_col = root_collection
        self.mats: dict[str, bpy.types.Material] = {}
        self.images: dict[str, bpy.types.Image] = {}
        self.meshes: dict[str, bpy.types.Mesh] = {}
        self.glb_templates: dict[str, bpy.types.Collection | None] = {}
        self.glb_col = bpy.data.collections.new("GLB_Templates")
        bpy.context.scene.collection.children.link(self.glb_col)
        self.glb_col.hide_viewport = True
        self.glb_col.hide_render = True
        self._init_unit_meshes()

    def _init_unit_meshes(self) -> None:
        # Unit cube centered at origin (1x1x1)
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        mesh = bpy.data.meshes.new("UnitCube")
        bm.to_mesh(mesh)
        bm.free()
        self.meshes["cube"] = mesh

        # Unit plane facing -Y (Three.js +Z front), 1x1 in XZ
        bm = bmesh.new()
        v1 = bm.verts.new((-0.5, 0.0, -0.5))
        v2 = bm.verts.new((0.5, 0.0, -0.5))
        v3 = bm.verts.new((0.5, 0.0, 0.5))
        v4 = bm.verts.new((-0.5, 0.0, 0.5))
        f = bm.faces.new((v1, v2, v3, v4))
        uv_layer = bm.loops.layers.uv.new("UVMap")
        uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
        for loop, uv in zip(f.loops, uvs):
            loop[uv_layer].uv = uv
        mesh = bpy.data.meshes.new("UnitPlane")
        bm.to_mesh(mesh)
        bm.free()
        self.meshes["plane"] = mesh

        # Unit sphere (radius 0.5 -> diameter 1.0)
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=12, radius=0.5)
        for face in bm.faces:
            face.smooth = True
        mesh = bpy.data.meshes.new("UnitSphere")
        bm.to_mesh(mesh)
        bm.free()
        self.meshes["sphere"] = mesh

        # Unit icosphere
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
        mesh = bpy.data.meshes.new("UnitIco")
        bm.to_mesh(mesh)
        bm.free()
        self.meshes["ico"] = mesh

    def get_bevel_box_mesh(self, sx: float, sy: float, sz: float, radius: float = 0.03) -> bpy.types.Mesh:
        """Create/cache a uniformly beveled box mesh (Blender coords: sx, sy_depth, sz_height)."""
        rx, ry, rz = round(float(sx), 3), round(float(sy), 3), round(float(sz), 3)
        r = round(min(float(radius), min(rx, ry, rz) * 0.28), 4)
        key = f"bbox:{rx}:{ry}:{rz}:{r}"
        if key not in self.meshes:
            bm = bmesh.new()
            bmesh.ops.create_cube(bm, size=1.0)
            for v in bm.verts:
                v.co.x *= rx
                v.co.y *= ry
                v.co.z *= rz
            if r >= 0.004:
                bmesh.ops.bevel(
                    bm, geom=bm.edges[:], offset=r, segments=2,
                    profile=0.5, affect="EDGES", clamp_overlap=True
                )
            for face in bm.faces:
                face.smooth = True
            mesh = bpy.data.meshes.new(key)
            bm.to_mesh(mesh)
            bm.free()
            self.meshes[key] = mesh
        return self.meshes[key]

    def get_cyl_mesh(self, r_top: float, r_bot: float, sides: int = 12) -> bpy.types.Mesh:
        key = f"cyl:{r_top:.4f}:{r_bot:.4f}:{sides}"
        if key not in self.meshes:
            bm = bmesh.new()
            bmesh.ops.create_cone(
                bm, cap_ends=True, cap_tris=False, segments=sides,
                radius1=r_bot, radius2=r_top, depth=1.0
            )
            mesh = bpy.data.meshes.new(key)
            bm.to_mesh(mesh)
            bm.free()
            self.meshes[key] = mesh
        return self.meshes[key]

    def get_cone_mesh(self, r_bot: float, sides: int = 12, open_ended: bool = False) -> bpy.types.Mesh:
        key = f"cone:{r_bot:.4f}:{sides}:{open_ended}"
        if key not in self.meshes:
            bm = bmesh.new()
            bmesh.ops.create_cone(
                bm, cap_ends=not open_ended, cap_tris=False, segments=sides,
                radius1=r_bot, radius2=0.0, depth=1.0
            )
            mesh = bpy.data.meshes.new(key)
            bm.to_mesh(mesh)
            bm.free()
            self.meshes[key] = mesh
        return self.meshes[key]

    def get_ring_mesh(self, inner: float, outer: float, segs: int = 28) -> bpy.types.Mesh:
        key = f"ring:{inner:.4f}:{outer:.4f}:{segs}"
        if key not in self.meshes:
            bm = bmesh.new()
            in_verts = []
            out_verts = []
            for i in range(segs):
                a = (i / segs) * math.pi * 2.0
                ca, sa = math.cos(a), math.sin(a)
                in_verts.append(bm.verts.new((ca * inner, sa * inner, 0.0)))
                out_verts.append(bm.verts.new((ca * outer, sa * outer, 0.0)))
            for i in range(segs):
                ni = (i + 1) % segs
                bm.faces.new((in_verts[i], out_verts[i], out_verts[ni], in_verts[ni]))
            mesh = bpy.data.meshes.new(key)
            bm.to_mesh(mesh)
            bm.free()
            self.meshes[key] = mesh
        return self.meshes[key]

    def get_roblox_head_mesh(self, radius: float = 0.70, height: float = 1.34, sides: int = 28) -> bpy.types.Mesh:
        key = f"rblx_head:{radius:.3f}:{height:.3f}:{sides}"
        if key not in self.meshes:
            bm = bmesh.new()
            bmesh.ops.create_cone(
                bm, cap_ends=True, cap_tris=False, segments=sides,
                radius1=radius, radius2=radius, depth=height
            )
            cap_edges = [e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 0.01]
            if cap_edges:
                bmesh.ops.bevel(
                    bm, geom=cap_edges, offset=0.14, segments=3,
                    profile=0.55, affect="EDGES", clamp_overlap=True
                )
            for face in bm.faces:
                face.smooth = True
            mesh = bpy.data.meshes.new(key)
            bm.to_mesh(mesh)
            bm.free()
            self.meshes[key] = mesh
        return self.meshes[key]

    def get_curved_face_mesh(self, radius: float = 0.708, height: float = 1.10, arc: float = 1.38, cols: int = 12) -> bpy.types.Mesh:
        key = f"cface:{radius:.3f}:{height:.3f}:{arc:.3f}:{cols}"
        if key not in self.meshes:
            bm = bmesh.new()
            uv_layer = bm.loops.layers.uv.new("UVMap")
            bot_verts = []
            top_verts = []
            for i in range(cols + 1):
                u = i / cols
                theta = -arc * 0.5 + u * arc
                x = radius * math.sin(theta)
                y = -radius * math.cos(theta)
                bot_verts.append(bm.verts.new((x, y, -height * 0.5)))
                top_verts.append(bm.verts.new((x, y, height * 0.5)))
            for i in range(cols):
                u0 = i / cols
                u1 = (i + 1) / cols
                f = bm.faces.new((bot_verts[i], bot_verts[i + 1], top_verts[i + 1], top_verts[i]))
                f.smooth = True
                for loop, uv in zip(f.loops, [(u0, 0.0), (u1, 0.0), (u1, 1.0), (u0, 1.0)]):
                    loop[uv_layer].uv = uv
            mesh = bpy.data.meshes.new(key)
            bm.to_mesh(mesh)
            bm.free()
            self.meshes[key] = mesh
        return self.meshes[key]

    def get_image(self, path_str: str) -> bpy.types.Image | None:
        if path_str in self.images:
            return self.images[path_str]
        p = Path(path_str)
        if not p.is_absolute():
            p = ROOT / p
        if not p.exists():
            self.images[path_str] = None
            return None
        img = bpy.data.images.load(str(p), check_existing=True)
        self.images[path_str] = img
        return img

    def get_std_mat(
        self,
        color_hex: str,
        roughness: float = 0.72,
        metalness: float = 0.04,
        alpha: float = 1.0,
        unlit: bool = False,
        coat: float = 0.0,
        sheen: float = 0.0,
        subsurface: float = 0.0,
        emission_strength: float = 0.0,
    ) -> bpy.types.Material:
        key = f"std:{color_hex}:{roughness:.2f}:{metalness:.2f}:{alpha:.2f}:{unlit}:{coat:.2f}:{sheen:.2f}:{subsurface:.2f}:{emission_strength:.2f}"
        if key in self.mats:
            return self.mats[key]
        m = bpy.data.materials.new(key)
        if not m.use_nodes:
            m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        rgba = hex_to_rgba(color_hex, 1.0)
        if unlit:
            if alpha < 0.999:
                mix = nt.nodes.new("ShaderNodeMixShader")
                mix.inputs["Fac"].default_value = alpha
                tr = nt.nodes.new("ShaderNodeBsdfTransparent")
                em = nt.nodes.new("ShaderNodeEmission")
                em.inputs["Color"].default_value = rgba
                em.inputs["Strength"].default_value = max(1.0, emission_strength)
                nt.links.new(tr.outputs["BSDF"], mix.inputs[1])
                nt.links.new(em.outputs["Emission"], mix.inputs[2])
                nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
            else:
                em = nt.nodes.new("ShaderNodeEmission")
                em.inputs["Color"].default_value = rgba
                em.inputs["Strength"].default_value = max(1.0, emission_strength)
                nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
        else:
            bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
            bsdf.inputs["Base Color"].default_value = rgba
            bsdf.inputs["Roughness"].default_value = roughness
            bsdf.inputs["Metallic"].default_value = metalness
            bsdf.inputs["Alpha"].default_value = alpha
            if coat > 0 and "Coat Weight" in bsdf.inputs:
                bsdf.inputs["Coat Weight"].default_value = coat
            if sheen > 0 and "Sheen Weight" in bsdf.inputs:
                bsdf.inputs["Sheen Weight"].default_value = sheen
            if subsurface > 0 and "Subsurface Weight" in bsdf.inputs:
                bsdf.inputs["Subsurface Weight"].default_value = subsurface
            if emission_strength > 0 and "Emission Color" in bsdf.inputs:
                bsdf.inputs["Emission Color"].default_value = rgba
                bsdf.inputs["Emission Strength"].default_value = emission_strength
            nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        self.mats[key] = m
        return m

    def get_tex_mat(self, path_str: str, transparent: bool = False, unlit: bool = True, roughness: float = 0.8) -> bpy.types.Material:
        key = f"tex:{path_str}:{transparent}:{unlit}:{roughness:.2f}"
        if key in self.mats:
            return self.mats[key]
        m = bpy.data.materials.new(key)
        if not m.use_nodes:
            m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        tex = nt.nodes.new("ShaderNodeTexImage")
        img = self.get_image(path_str)
        if img:
            tex.image = img
        if unlit:
            em = nt.nodes.new("ShaderNodeEmission")
            em.inputs["Strength"].default_value = 1.0
            nt.links.new(tex.outputs["Color"], em.inputs["Color"])
            if transparent:
                mix = nt.nodes.new("ShaderNodeMixShader")
                tr = nt.nodes.new("ShaderNodeBsdfTransparent")
                nt.links.new(tex.outputs["Alpha"], mix.inputs["Fac"])
                nt.links.new(tr.outputs["BSDF"], mix.inputs[1])
                nt.links.new(em.outputs["Emission"], mix.inputs[2])
                nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
            else:
                nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
        else:
            bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
            bsdf.inputs["Roughness"].default_value = roughness
            nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
            if transparent:
                nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
            nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        self.mats[key] = m
        return m

    def get_face_mat(self, expr: str) -> bpy.types.Material:
        face_png = ROOT / "assets/faces" / f"{expr}.png"
        if face_png.exists():
            return self.get_tex_mat(str(face_png), transparent=True, unlit=True)
        fb = self.manifest.get(f"face:{expr}")
        if fb:
            return self.get_tex_mat(fb, transparent=True, unlit=True)
        neutral = ROOT / "assets/faces/neutral.png"
        return self.get_tex_mat(str(neutral), transparent=True, unlit=True)

    def get_sign_mat(self, main_text: str, sub_text: str = "", bg: str = "#d91e36", border: str = "#ffd60a") -> bpy.types.Material:
        raw = json.dumps([main_text, sub_text, bg, border], sort_keys=True)
        path_str = self.manifest.get(f"sign:{raw}")
        if path_str:
            return self.get_tex_mat(path_str, transparent=False, unlit=True)
        return self.get_std_mat(bg, unlit=True)

    def get_holo_mat(self, title: str, lines: list[str], accent: str = "#22d3ee", with_code: bool = False) -> bpy.types.Material:
        raw = json.dumps([title, lines, accent, with_code])
        path_str = self.manifest.get(f"holo:{raw}")
        if path_str:
            return self.get_tex_mat(path_str, transparent=True, unlit=True)
        return self.get_std_mat(accent, alpha=0.85, unlit=True)

    def resolve_glb(self, rel_path: str | None) -> Path | None:
        if not rel_path:
            return None
        if rel_path.startswith("assets/"):
            p = ROOT / rel_path
        elif rel_path.endswith(".glb"):
            if rel_path.startswith("character-"):
                p = ROOT / "assets/models/characters" / rel_path
            else:
                p = ROOT / "assets/models/town" / rel_path
        else:
            p = ROOT / rel_path
        return p if p.exists() else None

    def load_glb_template(self, rel_path: str) -> bpy.types.Collection | None:
        p = self.resolve_glb(rel_path)
        if not p:
            return None
        key = str(p)
        if key in self.glb_templates:
            return self.glb_templates[key]
        bpy.ops.object.select_all(action="DESELECT")
        prev_objs = set(bpy.data.objects)
        try:
            bpy.ops.import_scene.gltf(filepath=str(p))
        except Exception:
            self.glb_templates[key] = None
            return None
        new_objs = [o for o in bpy.data.objects if o not in prev_objs]
        sub_col = bpy.data.collections.new(f"GLB_{p.stem}")
        self.glb_col.children.link(sub_col)
        for o in new_objs:
            for c in list(o.users_collection):
                c.objects.unlink(o)
            sub_col.objects.link(o)
            if o.type == "MESH" and o.data:
                for m in o.data.materials:
                    if m and m.node_tree:
                        for node in m.node_tree.nodes:
                            if node.type == "BSDF_PRINCIPLED":
                                r_in = node.inputs.get("Roughness")
                                if r_in and not r_in.is_linked:
                                    r_in.default_value = min(0.8, r_in.default_value)
        self.glb_templates[key] = sub_col
        return sub_col

    def spawn_glb_clone(
        self,
        rel_path: str,
        scale=1.0,
        pos=(0.0, 0.0, 0.0),
        rot_y: float = 0.0,
        parent: bpy.types.Object | None = None,
        collection: bpy.types.Collection | None = None,
    ) -> tuple[bpy.types.Object, dict[str, bpy.types.Object]] | None:
        tpl_col = self.load_glb_template(rel_path)
        if not tpl_col:
            return None
        col = collection or self.root_col
        wrap = bpy.data.objects.new(f"glb_{Path(rel_path).stem}", None)
        col.objects.link(wrap)
        if parent:
            wrap.parent = parent
        wrap.location = t2b(*pos)
        set_three_rot(wrap, 0.0, rot_y, 0.0)
        if isinstance(scale, (int, float)):
            wrap.scale = (float(scale), float(scale), float(scale))
        else:
            wrap.scale = (float(scale[0]), float(scale[2]), float(scale[1]))

        mapping: dict[bpy.types.Object, bpy.types.Object] = {}
        named: dict[str, bpy.types.Object] = {}
        for src in tpl_col.objects:
            dup = src.copy()
            col.objects.link(dup)
            mapping[src] = dup
            base_name = src.name.split(".")[0]
            named[base_name] = dup
        for src, dup in mapping.items():
            if src.parent and src.parent in mapping:
                dup.parent = mapping[src.parent]
            else:
                dup.parent = wrap
        return wrap, named


# ---------------------------------------------------------------------------
# Scene Builder Helpers
# ---------------------------------------------------------------------------

class SceneBuilder:
    def __init__(self, assets: AssetStore):
        self.assets = assets

    def empty(self, name: str, pos=(0.0, 0.0, 0.0), parent=None, col=None) -> bpy.types.Object:
        obj = bpy.data.objects.new(name, None)
        (col or self.assets.root_col).objects.link(obj)
        if parent:
            obj.parent = parent
        obj.location = t2b(*pos)
        return obj

    def mesh_obj(
        self,
        name: str,
        mesh: bpy.types.Mesh,
        material: bpy.types.Material,
        pos=(0.0, 0.0, 0.0),
        scale=(1.0, 1.0, 1.0),
        parent=None,
        col=None,
        cast_shadow: bool = True,
    ) -> bpy.types.Object:
        obj = bpy.data.objects.new(name, mesh)
        (col or self.assets.root_col).objects.link(obj)
        if parent:
            obj.parent = parent
        obj.location = t2b(*pos)
        obj.scale = scale
        if obj.data.materials:
            obj.data = obj.data.copy()
            obj.data.materials.clear()
        else:
            obj.data = obj.data.copy()
        obj.data.materials.append(material)
        obj.visible_shadow = cast_shadow
        return obj

    def box(
        self,
        name: str,
        size,
        color,
        pos=(0.0, 0.0, 0.0),
        parent=None,
        col=None,
        cast: bool = True,
        unlit: bool = False,
        alpha: float = 1.0,
        bevel: float = 0.025,
    ) -> bpy.types.Object:
        mat = color if isinstance(color, bpy.types.Material) else self.assets.get_std_mat(color, unlit=unlit, alpha=alpha)
        sx, sy, sz = float(size[0]), float(size[2]), float(size[1])
        if bevel > 0:
            mesh = self.assets.get_bevel_box_mesh(sx, sy, sz, bevel)
            sc = (1.0, 1.0, 1.0)
        else:
            mesh = self.assets.meshes["cube"]
            sc = (sx, sy, sz)
        return self.mesh_obj(
            name, mesh, mat, pos=pos, scale=sc,
            parent=parent, col=col, cast_shadow=cast
        )

    def cylinder(
        self,
        name: str,
        r_top: float,
        r_bot: float,
        height: float,
        color,
        pos=(0.0, 0.0, 0.0),
        parent=None,
        col=None,
        sides: int = 12,
        cast: bool = True,
        unlit: bool = False,
    ) -> bpy.types.Object:
        mat = color if isinstance(color, bpy.types.Material) else self.assets.get_std_mat(color, unlit=unlit)
        mesh = self.assets.get_cyl_mesh(r_top, r_bot, sides)
        return self.mesh_obj(
            name, mesh, mat, pos=pos, scale=(1.0, 1.0, float(height)),
            parent=parent, col=col, cast_shadow=cast
        )

    def plane(
        self,
        name: str,
        width: float,
        height: float,
        material: bpy.types.Material,
        pos=(0.0, 0.0, 0.0),
        parent=None,
        col=None,
        cast: bool = False,
    ) -> bpy.types.Object:
        return self.mesh_obj(
            name, self.assets.meshes["plane"], material, pos=pos,
            scale=(float(width), 1.0, float(height)),
            parent=parent, col=col, cast_shadow=cast
        )

    def sign_board(
        self,
        name: str,
        w: float,
        h: float,
        d: float,
        main_text: str,
        sub_text: str = "",
        bg: str = "#d91e36",
        border: str = "#ffd60a",
        pos=(0.0, 0.0, 0.0),
        parent=None,
        col=None,
    ) -> bpy.types.Object:
        grp = self.empty(name, pos=pos, parent=parent, col=col)
        self.box(f"{name}_back", [w, h, d], border, pos=(0.0, 0.0, 0.0), parent=grp, col=col, cast=True)
        mat = self.assets.get_sign_mat(main_text, sub_text, bg, border)
        self.plane(f"{name}_face", w * 0.99, h * 0.99, mat, pos=(0.0, 0.0, d / 2.0 + 0.01), parent=grp, col=col, cast=False)
        return grp

    # -----------------------------------------------------------------------
    # Shared Environments (Town, Interior, Space)
    # -----------------------------------------------------------------------

    def make_tree(self, x: float, z: float, variant: int, parent, col) -> None:
        g = self.empty("tree", (x, 0.0, z), parent, col)
        self.cylinder("trunk", 0.28, 0.38, 2.4, "#8d4f2b", (0, 1.2, 0), g, col, sides=8)
        leaf_colors = ["#2ecc53", "#49de62", "#25b84b"]
        c = leaf_colors[variant % len(leaf_colors)]
        self.box("crown-1", [2.4, 1.5, 2.4], c, (0, 2.9, 0), g, col)
        self.box("crown-2", [1.7, 1.2, 1.7], "#62eb73", (0, 4.0, 0), g, col)

    def make_proc_car(self, color: str, pos, rot_y: float, parent, col) -> bpy.types.Object:
        car = self.empty("car", pos, parent, col)
        set_three_rot(car, 0.0, rot_y, 0.0)
        self.box("car-body", [2.4, 1.0, 4.4], color, (0, 0.85, 0), car, col)
        self.box("car-cabin", [2.05, 0.9, 2.3], "#e8f7ff", (0, 1.75, -0.2), car, col)
        self.box("car-roof", [2.1, 0.18, 2.35], color, (0, 2.22, -0.2), car, col)
        for wx, wz in [(-1.1, -1.3), (1.1, -1.3), (-1.1, 1.3), (1.1, 1.3)]:
            w = self.cylinder("wheel", 0.42, 0.42, 0.35, "#1d222b", (wx, 0.42, wz), car, col, sides=12)
            set_three_rot(w, 0.0, 0.0, math.pi / 2.0)
        return car

    def make_proc_building(self, x: float, z: float, rot_y: float, index: int, parent, col) -> None:
        palette = ["#ff5969", "#ffb238", "#2eb8dc", "#9a65e6", "#3ecf7e", "#f55da0"]
        h = 6.5 + (index % 3) * 2.4
        g = self.empty("proc_bldg", (x, 0.0, z), parent, col)
        set_three_rot(g, 0.0, rot_y, 0.0)
        color = palette[index % len(palette)]
        self.box("b-body", [6.8, h, 6.2], color, (0, h / 2, 0), g, col)
        self.box("b-roof", [7.3, 0.55, 6.7], "#fff2c2" if index % 2 else "#e63f52", (0, h + 0.27, 0), g, col)
        self.box("b-awning", [4.2, 0.45, 1.1], "#ffffff", (0, 2.7, 3.4), g, col)
        self.box("b-door", [1.4, 2.2, 0.15], "#3d281e", (0, 1.1, 3.12), g, col)
        for r in range(1, int(h // 2.2)):
            for wx in (-1.8, 0.0, 1.8):
                self.box("b-win", [1.05, 1.1, 0.14], "#ccf3ff", (wx, 1.8 + r * 2.1, 3.12), g, col)

    def build_town(self) -> tuple[bpy.types.Collection, list[dict]]:
        col = bpy.data.collections.new("TownLayer")
        bpy.context.scene.collection.children.link(col)
        moving_cars = []

        self.box("ground", [110, 0.6, 110], "#57cc5c", (0, -0.3, 0), col=col, cast=False)
        self.box("sidewalk-main", [13.2, 0.14, 96], "#dcdde3", (0, 0.04, 0), col=col, cast=False)
        self.box("sidewalk-cross", [96, 0.14, 12.2], "#dcdde3", (0, 0.04, -9), col=col, cast=False)
        self.box("road-main", [8.6, 0.16, 96], "#3c4452", (0, 0.06, 0), col=col, cast=False)
        self.box("road-cross", [96, 0.17, 8.2], "#3c4452", (0, 0.065, -9), col=col, cast=False)

        z = -42.0
        while z <= 42.0:
            if abs(z + 9.0) >= 6.0:
                self.box("dash-z", [0.24, 0.04, 2.1], "#ffe45e", (0, 0.15, z), col=col, cast=False)
            z += 4.5
        x = -42.0
        while x <= 42.0:
            if abs(x) >= 6.5:
                self.box("dash-x", [2.1, 0.04, 0.24], "#ffe45e", (x, 0.155, -9), col=col, cast=False)
            x += 4.5
        s = -3.2
        while s <= 3.21:
            self.box("zebra-n", [0.55, 0.045, 2.1], "#f8fafc", (s, 0.16, -4.1), col=col, cast=False)
            self.box("zebra-s", [0.55, 0.045, 2.1], "#f8fafc", (s, 0.16, -13.9), col=col, cast=False)
            s += 1.05

        b_models = [f"assets/models/town/building-{c}.glb" for c in "abcdefgh"]
        lots = [
            (-11.2, -23, math.pi / 2), (11.2, -23, -math.pi / 2),
            (-11.2, -15.5, math.pi / 2), (11.2, -15.5, -math.pi / 2),
            (-11.2, -1.5, math.pi / 2), (11.2, -1.5, -math.pi / 2),
            (-11.2, 7.0, math.pi / 2), (11.2, 7.0, -math.pi / 2),
            (-11.2, 15.5, math.pi / 2), (11.2, 15.5, -math.pi / 2),
        ]
        for i, (bx, bz, rot) in enumerate(lots):
            if not self.assets.spawn_glb_clone(b_models[i % len(b_models)], 8.6, (bx, 0.1, bz), rot, collection=col):
                self.make_proc_building(bx, bz, rot, i, None, col)

        if not self.assets.spawn_glb_clone("assets/models/town/building-skyscraper-a.glb", 9.5, (-9.5, 0, -34), 0, collection=col):
            self.make_proc_building(-9.5, -34, 0, 1, None, col)
        if not self.assets.spawn_glb_clone("assets/models/town/building-skyscraper-b.glb", 9.5, (10.5, 0, -36), 0, collection=col):
            self.make_proc_building(10.5, -36, 0, 2, None, col)

        for lx, lz, r in [(-5.2, -15, math.pi / 2), (5.2, -15, -math.pi / 2), (-5.2, 3.5, math.pi / 2), (5.2, 3.5, -math.pi / 2)]:
            if not self.assets.spawn_glb_clone("assets/models/town/light-curved.glb", 7.5, (lx, 0.1, lz), r, collection=col):
                self.cylinder("lamp-pole", 0.1, 0.12, 5.2, "#485366", (lx, 2.6, lz), col=col, sides=8)
        self.assets.spawn_glb_clone("assets/models/town/traffic-light.glb", 7.5, (5.1, 0.1, -4.8), -math.pi / 4, collection=col)

        for i, (tx, tz) in enumerate([(-6.2, -20), (6.2, -20), (-6.2, -4.2), (6.2, -3.5), (-6.2, 11.2), (6.2, 11.2), (-18, -15), (18, -15)]):
            self.make_tree(tx, tz, i, None, col)

        if not self.assets.spawn_glb_clone("assets/models/town/taxi.glb", 1.85, (-2.3, 0.14, -18), 0, collection=col):
            self.make_proc_car("#ffcc29", (-2.3, 0.14, -18), 0, None, col)
        if not self.assets.spawn_glb_clone("assets/models/town/police.glb", 1.85, (2.4, 0.14, -25), math.pi, collection=col):
            self.make_proc_car("#2e6bff", (2.4, 0.14, -25), math.pi, None, col)

        cross_res = self.assets.spawn_glb_clone("assets/models/town/sedan.glb", 1.85, (-14, 0.14, -10.8), math.pi / 2, collection=col)
        cross_obj = cross_res[0] if cross_res else self.make_proc_car("#ff4769", (-14, 0.14, -10.8), math.pi / 2, None, col)
        moving_cars.append({"obj": cross_obj, "baseX": -14.0, "speed": 3.4})

        for cx, cy, cz in [(-8, 22, -26), (9, 25, -30), (-2, 28, -35)]:
            cloud = self.empty("cloud", (cx, cy, cz), None, col)
            self.box("c1", [5.2, 1.4, 2.6], "#ffffff", (0, 0, 0), cloud, col, cast=False, unlit=True)
            self.box("c2", [3.2, 1.1, 2.2], "#ffffff", (-1.2, 0.9, 0), cloud, col, cast=False, unlit=True)
            self.box("c3", [2.8, 0.9, 2.0], "#ffffff", (1.1, 0.7, 0), cloud, col, cast=False, unlit=True)

        return col, moving_cars

    def build_interior(self) -> tuple[bpy.types.Collection, list[bpy.types.Object]]:
        col = bpy.data.collections.new("InteriorLayer")
        bpy.context.scene.collection.children.link(col)
        self.box("floor", [22, 0.4, 20], "#d99b66", (0, -0.2, 0), col=col, cast=False)
        self.box("back-wall", [22, 14, 0.5], "#fff4dc", (0, 7, -5.5), col=col, cast=False)
        self.box("left-wall", [0.5, 14, 20], "#ffe8c2", (-9.5, 7, 0), col=col, cast=False)
        self.box("right-wall", [0.5, 14, 20], "#ffe8c2", (9.5, 7, 0), col=col, cast=False)
        self.box("window-frame", [4.6, 3.8, 0.25], "#ffffff", (0, 6.4, -5.2), col=col, cast=False)
        self.box("window-sky", [4.0, 3.2, 0.3], "#7be0ff", (0, 6.4, -5.18), col=col, cast=False, unlit=True)
        furniture = []
        furniture.append(self.box("table-top", [4.2, 0.28, 2.2], "#8c4f2b", (0, 1.85, -2.8), col=col))
        for lx, lz in [(-1.8, -3.6), (1.8, -3.6), (-1.8, -2.0), (1.8, -2.0)]:
            furniture.append(self.box("table-leg", [0.24, 1.85, 0.24], "#6e3b1e", (lx, 0.92, lz), col=col))
        furniture.append(self.box("rug", [8, 0.05, 5], "#ff6b8b", (0, 0.03, 0.2), col=col, cast=False))
        return col, furniture

    def build_space(self) -> bpy.types.Collection:
        col = bpy.data.collections.new("SpaceLayer")
        bpy.context.scene.collection.children.link(col)
        self.mesh_obj("moon", self.assets.meshes["ico"], self.assets.get_std_mat("#d9dce6", roughness=0.9), pos=(0, -5.0, -7.5), scale=(3.4, 3.4, 3.4), col=col)
        self.mesh_obj("planet", self.assets.meshes["sphere"], self.assets.get_std_mat("#ff7b54", roughness=0.7), pos=(5.5, 8.5, -18), scale=(4.4, 4.4, 4.4), col=col)
        ring = self.mesh_obj("ring", self.assets.get_ring_mesh(2.8, 4.1, 32), self.assets.get_std_mat("#ffe39f", unlit=True), pos=(5.5, 8.5, -18), col=col, cast_shadow=False)
        set_three_rot(ring, 1.15, 0.35, 0.0)
        for i in range(110):
            sz = (0.03 + ((i * 37) % 7) * 0.014) * 2.0
            scol = "#9be2ff" if i % 5 == 0 else ("#ffe680" if i % 7 == 0 else "#ffffff")
            sx = ((i * 47) % 100) / 3.5 - 14
            sy = ((i * 71) % 100) / 3.2 - 10
            szp = -4 - ((i * 29) % 24)
            self.mesh_obj("star", self.assets.meshes["sphere"], self.assets.get_std_mat(scol, unlit=True), pos=(sx, sy, szp), scale=(sz, sz, sz), col=col, cast_shadow=False)
        return col

    # -----------------------------------------------------------------------
    # Characters
    # -----------------------------------------------------------------------

    def infer_expression(self, spec: dict) -> str:
        valid = {
            "neutral", "happy", "shocked", "panicked", "angry", "serious", "restrained", "remorseful",
            "roblox_chill", "roblox_talk", "roblox_smile",
        }
        if spec.get("face") in valid:
            return spec["face"]
        if spec.get("expression") in valid:
            return spec["expression"]
        anim = spec.get("animation", "idle")
        return {
            "cry": "panicked", "panic": "panicked", "refuse": "angry",
            "fall": "shocked", "launch": "shocked", "jump": "happy",
            "type": "happy", "cheer": "happy", "wave": "happy",
            "offer": "shocked", "point": "angry",
        }.get(anim, "neutral")

    def add_role_accessory(self, role_str: str, head, hair_color: str, col, spec: dict | None = None) -> None:
        spec = spec or {}
        role = (role_str or "").lower()
        if any(k in role for k in ("mayor", "vip", "boss")):
            self.cylinder("tophat-brim", 0.92, 0.92, 0.14, "#1e2230", (0, 0.74, 0), head, col, 16)
            self.cylinder("tophat-top", 0.62, 0.66, 0.95, "#1e2230", (0, 1.22, 0), head, col, 16)
            self.cylinder("tophat-band", 0.65, 0.65, 0.16, "#ffd23f", (0, 0.86, 0), head, col, 16)
        elif any(k in role for k in ("chef", "waiter", "baker")):
            self.cylinder("chef-hat", 0.68, 0.58, 0.85, "#ffffff", (0, 1.08, 0), head, col, 14)
        elif any(k in role for k in ("mail", "police", "guard", "officer")):
            self.box("cap-top", [1.42, 0.34, 1.35], "#1e4fff", (0, 0.78, 0.02), head, col)
            self.box("cap-visor", [1.3, 0.12, 0.48], "#14203d", (0, 0.66, 0.78), head, col)
        elif any(k in role for k in ("tourist", "kid")):
            self.box("cap-top", [1.4, 0.32, 1.32], "#ffb703", (0, 0.77, 0), head, col)
            self.box("cap-visor", [1.25, 0.11, 0.45], "#fb8500", (0, 0.66, 0.76), head, col)
        elif any(k in role for k in ("girlfriend", "girl", "woman")):
            self.box("hair-top", [1.48, 0.38, 1.38], hair_color, (0, 0.76, -0.02), head, col)
            self.box("hair-back", [1.46, 1.65, 0.36], hair_color, (0, -0.05, -0.58), head, col)
            self.box("hair-side-l", [0.24, 1.45, 1.15], hair_color, (-0.74, -0.04, -0.06), head, col)
            self.box("hair-side-r", [0.24, 1.45, 1.15], hair_color, (0.74, -0.04, -0.06), head, col)
            self.box("headband", [1.52, 0.16, 0.42], "#fff0f6", (0, 0.86, 0.16), head, col)
        elif any(k in role for k in ("ram", "bully")):
            self.box("hair-base", [1.46, 0.34, 1.36], "#181414", (0, 0.76, -0.02), head, col)
            self.box("hair-back", [1.42, 0.65, 0.24], "#181414", (0, 0.35, -0.58), head, col)
            for si, sx in enumerate((-0.45, -0.15, 0.15, 0.45)):
                sp = self.box(f"spike-{si}", [0.26, 0.36 + (si % 2) * 0.12, 0.28], "#181414", (sx, 0.98, 0.22 - (si % 2) * 0.16), head, col, cast=False)
                set_three_rot(sp, 0.22, 0.0, (si - 1.5) * 0.18)
        elif spec.get("hairStyle") == "orange_fade":
            # Buzz fade sides/back + bright orange textured top
            self.cylinder("fade-cap", 0.71, 0.71, 0.34, "#1e1b18", (0, 0.45, 0), head, col, 28)
            self.cylinder("orange-top", 0.67, 0.73, 0.28, hair_color, (0, 0.70, 0), head, col, 24)
            for ti, (tx, ty, tz, rx, rz) in enumerate([
                (-0.34, 0.88, 0.24, 0.18, 0.22),
                (0.0, 0.92, 0.28, 0.22, 0.0),
                (0.34, 0.88, 0.24, 0.18, -0.22),
                (-0.26, 0.89, -0.12, -0.10, 0.15),
                (0.26, 0.89, -0.12, -0.10, -0.15),
                (0.0, 0.94, 0.02, 0.06, 0.08),
            ]):
                tuft = self.box(f"otuft-{ti}", [0.34, 0.26, 0.32], hair_color, (tx, ty, tz), head, col, cast=False, bevel=0.04)
                set_three_rot(tuft, rx, 0.0, rz)
        else:
            if spec.get("robloxHead"):
                self.cylinder("hair-cap-r", 0.735, 0.735, 0.42, hair_color, (0, 0.56, -0.02), head, col, 28)
                self.cylinder("hair-top-r", 0.66, 0.735, 0.14, hair_color, (0, 0.78, -0.02), head, col, 28)
                self.box("hair-back-r", [1.38, 0.75, 0.38], hair_color, (0, 0.18, -0.56), head, col, bevel=0.06)
            else:
                self.box("hair", [1.44, 0.36, 1.34], hair_color, (0, 0.76, -0.02), head, col)

        if any(k in role for k in ("night_cap", "guard_cap")) or spec.get("capColor"):
            cap_col = spec.get("capColor", "#4c1d95")
            vis_col = scale_hex(cap_col, 0.65)
            self.box("custom-cap-top", [1.48, 0.36, 1.40], cap_col, (0, 0.80, 0.0), head, col, bevel=0.03)
            self.box("custom-cap-visor", [1.32, 0.12, 0.48], vis_col, (0, 0.67, 0.78), head, col, bevel=0.02)

        if spec.get("hairStyle") == "bun":
            self.box("hair-bun", [0.68, 0.56, 0.56], hair_color, (0, 0.46, -0.78), head, col, bevel=0.04)
        elif spec.get("hairStyle") == "spiky":
            for si, sx in enumerate((-0.44, -0.14, 0.16, 0.44)):
                sp = self.box(f"hspike-{si}", [0.25, 0.34 + (si % 2) * 0.12, 0.26], hair_color, (sx, 0.96, 0.20 - (si % 2) * 0.14), head, col, cast=False)
                set_three_rot(sp, 0.2, 0.0, (si - 1.5) * 0.16)

        if spec.get("headphones"):
            hp_col = spec.get("headphoneColor", "#facc15")
            self.box("hp-band-top", [1.56, 0.14, 0.24], "#1e293b", (0, 0.86, 0.0), head, col, bevel=0.03)
            for hx in (-0.78, 0.78):
                self.box("hp-arm", [0.12, 0.72, 0.18], "#1e293b", (hx, 0.48, 0.0), head, col, bevel=0.02)
                cup = self.cylinder("hp-cup", 0.32, 0.32, 0.22, hp_col, (hx * 1.04, 0.06, 0.0), head, col, 14)
                set_three_rot(cup, 0, 0, math.pi / 2)

        if spec.get("glasses"):
            frame_col = spec.get("glassesColor", "#1e293b")
            gy = 0.10 if spec.get("robloxHead") else 0.04
            gz = 0.735 if spec.get("robloxHead") else 0.668
            for cx in (-0.23, 0.23):
                w, h, t, z = 0.38, 0.24, 0.036, gz
                self.box("gl-top", [w, t, 0.035], frame_col, (cx, gy + h / 2, z), head, col, cast=False, bevel=0.0)
                self.box("gl-bot", [w, t, 0.035], frame_col, (cx, gy - h / 2, z), head, col, cast=False, bevel=0.0)
                self.box("gl-l", [t, h, 0.035], frame_col, (cx - w / 2, gy, z), head, col, cast=False, bevel=0.0)
                self.box("gl-r", [t, h, 0.035], frame_col, (cx + w / 2, gy, z), head, col, cast=False, bevel=0.0)
            self.box("gl-br", [0.09, 0.035, 0.035], frame_col, (0, gy + 0.05, gz), head, col, cast=False, bevel=0.0)

    def make_wheelchair_structure(self, parent, accent: str, col) -> tuple[bpy.types.Object, bpy.types.Object]:
        chair = self.empty("wheelchair", (0, 0, 0), parent, col)
        self.box("wc-seat", [1.56, 0.18, 1.34], "#1e293b", (0, 1.26, 0.08), chair, col)
        self.box("wc-cushion", [1.44, 0.14, 1.24], accent, (0, 1.39, 0.08), chair, col)
        self.box("wc-back", [1.52, 1.55, 0.18], "#1e293b", (0, 2.12, -0.54), chair, col)
        self.box("wc-back-pad", [1.34, 1.26, 0.12], accent, (0, 2.15, -0.44), chair, col)
        for sx in (-0.82, 0.82):
            self.box("wc-post-b", [0.1, 1.85, 0.1], "#cbd5e1", (sx, 2.05, -0.58), chair, col)
            self.box("wc-handle", [0.1, 0.1, 0.44], "#334155", (sx, 2.94, -0.78), chair, col)
            self.box("wc-arm", [0.14, 0.12, 1.28], "#334155", (sx, 1.98, 0.05), chair, col)
            self.box("wc-arm-post", [0.1, 0.72, 0.1], "#cbd5e1", (sx, 1.62, 0.62), chair, col)
            self.box("wc-lower-bar", [0.1, 0.1, 1.3], "#94a3b8", (sx, 0.85, 0.1), chair, col)
            self.box("wc-foot-bar", [0.1, 0.86, 0.1], "#cbd5e1", (sx * 0.84, 0.82, 0.82), chair, col)
        self.box("wc-footrest", [1.38, 0.09, 0.42], "#334155", (0, 0.4, 1.02), chair, col)

        def make_big_wheel(name: str, x: float) -> bpy.types.Object:
            w = self.empty(name, (x, 0.85, -0.14), chair, col)
            for cname, rad, h, ccol, seg in [
                ("tire", 0.85, 0.18, "#181c26", 20),
                ("rim", 0.68, 0.21, "#e2e8f0", 18),
                ("inner", 0.56, 0.22, "#475569", 18),
                ("hub", 0.16, 0.26, accent, 12),
            ]:
                m = self.cylinder(cname, rad, rad, h, ccol, (0, 0, 0), w, col, sides=seg)
                set_three_rot(m, 0, 0, math.pi / 2)
            self.box("spoke-1", [0.24, 1.28, 0.08], "#cbd5e1", (0, 0, 0), w, col, cast=False)
            self.box("spoke-2", [0.24, 0.08, 1.28], "#cbd5e1", (0, 0, 0), w, col, cast=False)
            return w

        wheel_l = make_big_wheel("wheelL", -0.98)
        wheel_r = make_big_wheel("wheelR", 0.98)

        for cx in (-0.74, 0.74):
            cw = self.cylinder("caster", 0.28, 0.28, 0.14, "#181c26", (cx, 0.28, 0.78), chair, col, sides=14)
            set_three_rot(cw, 0, 0, math.pi / 2)
            ch = self.cylinder("caster-hub", 0.12, 0.12, 0.16, "#cbd5e1", (cx, 0.28, 0.78), chair, col, sides=10)
            set_three_rot(ch, 0, 0, math.pi / 2)
        return wheel_l, wheel_r

    def make_actor(self, spec: dict, col) -> dict:
        role = (spec.get("role") or "").lower()
        root = self.empty(f"actor-{spec.get('id', 'person')}", (0, 0, 0), None, col)

        if "dog" in role:
            fur = spec.get("color", "#b56935")
            dark_fur = scale_hex(fur, 0.68)
            torso = self.box("torso", [1.1, 0.9, 1.8], fur, (0, 1.15, 0), root, col)
            head = self.empty("head", (0, 1.75, 0.95), root, col)
            self.box("dog-head", [0.95, 0.9, 0.95], fur, (0, 0, 0), head, col)
            self.box("dog-snout", [0.55, 0.42, 0.45], "#f5d2b0", (0, -0.12, 0.58), head, col)
            self.box("dog-nose", [0.22, 0.16, 0.12], "#181c26", (0, -0.02, 0.82), head, col)
            self.box("ear-l", [0.22, 0.48, 0.28], dark_fur, (-0.46, 0.25, -0.05), head, col)
            self.box("ear-r", [0.22, 0.48, 0.28], dark_fur, (0.46, 0.25, -0.05), head, col)
            for ex in (-0.22, 0.22):
                self.box("dog-eye", [0.13, 0.16, 0.08], "#141826", (ex, 0.12, 0.49), head, col)
            def mk_dleg(name, lx, lz):
                p = self.empty(name, (lx, 0.75, lz), root, col)
                self.box(f"{name}-m", [0.3, 0.75, 0.3], dark_fur, (0, -0.375, 0), p, col)
                return p
            return {
                "root": root, "spec": spec, "torso": torso, "head": head,
                "leftArm": mk_dleg("fl", -0.36, 0.62), "rightArm": mk_dleg("fr", 0.36, 0.62),
                "leftLeg": mk_dleg("bl", -0.36, -0.62), "rightLeg": mk_dleg("br", 0.36, -0.62),
                "isDog": True,
            }

        if spec.get("look") == "upamate":
            skin = spec.get("skin", "#e8b68a")
            hair_col = "#16100d"
            shirt_path = self.assets.manifest.get("stripe_upamate")
            shirt_mat = self.assets.get_tex_mat(shirt_path, unlit=False, roughness=0.82) if shirt_path else self.assets.get_std_mat("#f8e49c")
            torso = self.box("torso", [1.5, 1.95, 0.84], shirt_mat, (0, 2.98, 0), root, col)
            self.box("placket", [0.12, 1.8, 0.04], "#ecd27c", (0.06, 3.0, 0.43), root, col, cast=False)
            for by in (3.62, 3.22, 2.82, 2.42):
                self.box("button", [0.09, 0.09, 0.05], "#fffdf3", (0.06, by, 0.45), root, col, cast=False)
            cl = self.box("collar-l", [0.5, 0.16, 0.12], "#f3dc8a", (-0.24, 3.9, 0.4), root, col, cast=False)
            set_three_rot(cl, 0, 0, -0.45)
            cr = self.box("collar-r", [0.5, 0.16, 0.12], "#f3dc8a", (0.24, 3.9, 0.4), root, col, cast=False)
            set_three_rot(cr, 0, 0, 0.45)
            self.box("neck", [0.56, 0.2, 0.5], skin, (0, 4.02, 0), root, col, cast=False)
            strap = self.box("bag-strap", [0.14, 1.95, 0.06], "#15171b", (-0.12, 3.12, 0.45), root, col, cast=False)
            set_three_rot(strap, 0, 0, 0.52)
            self.box("bag", [0.95, 0.62, 0.34], "#2f343b", (0.36, 2.02, 0.62), root, col)
            head = self.empty("head", (0, 4.72, 0), root, col)
            self.box("head-box", [1.36, 1.36, 1.26], skin, (0, 0, 0), head, col)
            face_mat = self.assets.get_face_mat(self.infer_expression(spec))
            self.plane("face", 1.18, 1.18, face_mat, (0, -0.06, 0.642), head, col, cast=False)
            frame_col = "#3b4049"
            gy = 0.03
            for cx in (-0.23, 0.23):
                w, h, t, z = 0.42, 0.32, 0.05, 0.668
                self.box("rim-top", [w, t, 0.04], frame_col, (cx, gy + h / 2, z), head, col, cast=False)
                self.box("rim-bot", [w, t, 0.04], frame_col, (cx, gy - h / 2, z), head, col, cast=False)
                self.box("rim-l", [t, h, 0.04], frame_col, (cx - w / 2, gy, z), head, col, cast=False)
                self.box("rim-r", [t, h, 0.04], frame_col, (cx + w / 2, gy, z), head, col, cast=False)
            self.box("bridge", [0.08, 0.04, 0.04], frame_col, (0, gy + 0.08, 0.668), head, col, cast=False)
            self.box("hair-cap", [1.46, 0.32, 1.36], hair_col, (0, 0.76, -0.02), head, col)
            self.box("hair-back", [1.44, 0.9, 0.3], hair_col, (0, 0.32, -0.56), head, col)
            seed = 7
            for i in range(28):
                seed = (seed * 9301 + 49297) % 233280
                r1 = seed / 233280
                seed = (seed * 9301 + 49297) % 233280
                r2 = seed / 233280
                seed = (seed * 9301 + 49297) % 233280
                r3 = seed / 233280
                s = 0.26 + r1 * 0.12
                front = i < 8
                curl = self.box(
                    "curl", [s, s, s], hair_col,
                    (-0.68 + r1 * 1.36, (0.66 if front else 0.84) + r2 * 0.2, (0.5 + r3 * 0.12) if front else (-0.62 + r3 * 1.1)),
                    head, col, cast=False
                )
                set_three_rot(curl, r1 * 0.8, r2 * 0.8, r3 * 0.8)

            def mk_uarm(name, ax, watch):
                piv = self.empty(name, (ax, 3.82, 0), root, col)
                self.box(f"{name}-slv", [0.54, 0.66, 0.62], shirt_mat, (0, -0.3, 0), piv, col)
                self.box(f"{name}-fore", [0.4, 0.5, 0.44], skin, (0, -0.86, 0), piv, col)
                self.box(f"{name}-hand", [0.42, 0.24, 0.46], skin, (0, -1.2, 0.02), piv, col)
                if watch:
                    self.box(f"{name}-watch", [0.46, 0.13, 0.5], "#c7ccd4", (0, -1.0, 0), piv, col)
                return piv

            def mk_uleg(name, lx):
                piv = self.empty(name, (lx, 1.95, 0), root, col)
                self.box(f"{name}-sh", [0.68, 0.86, 0.66], "#f5f5f1", (0, -0.4, 0), piv, col)
                self.box(f"{name}-cf", [0.48, 0.82, 0.46], skin, (0, -1.24, 0), piv, col)
                self.box(f"{name}-shoe", [0.6, 0.28, 0.82], "#1a1b20", (0, -1.79, 0.1), piv, col)
                self.box(f"{name}-sole", [0.62, 0.08, 0.84], "#e3b94f", (0, -1.91, 0.1), piv, col)
                return piv

            sc = spec.get("scale", 1.0)
            if sc and sc != 1.0:
                root.scale = (sc, sc, sc)
            return {
                "root": root, "spec": spec, "torso": torso, "head": head,
                "leftArm": mk_uarm("leftArm", -1.0, True), "rightArm": mk_uarm("rightArm", 1.0, False),
                "leftLeg": mk_uleg("leftLeg", -0.4), "rightLeg": mk_uleg("rightLeg", 0.4),
            }

        custom_proc_keys = (
            "skin", "color", "pants", "hair", "hairStyle", "capColor",
            "glasses", "headphones", "robloxHead", "shirtTex", "sleeveless",
        )
        has_custom_proc = any(spec.get(k) is not None for k in custom_proc_keys)
        if spec.get("model") and not has_custom_proc and not spec.get("wheelchair") and not spec.get("crutches") and not spec.get("casts"):
            cloned = self.assets.spawn_glb_clone(spec["model"], spec.get("scale", 2.0), (0, 0, 0), 0, parent=root, collection=col)
            if cloned:
                wrap, named = cloned
                torso = named.get("torso", wrap)
                head = named.get("head", torso)
                left_arm = named.get("arm-left") or self.empty("arm-left", (0, 0, 0), wrap, col)
                right_arm = named.get("arm-right") or self.empty("arm-right", (0, 0, 0), wrap, col)
                left_leg = named.get("leg-left") or self.empty("leg-left", (0, 0, 0), wrap, col)
                right_leg = named.get("leg-right") or self.empty("leg-right", (0, 0, 0), wrap, col)
                if head != torso:
                    face_mat = self.assets.get_face_mat(self.infer_expression(spec))
                    self.plane("decal", 6.2, 5.4, face_mat, (0, 3.65, 4.08), head, col, cast=False)
                return {
                    "root": root, "spec": spec, "torso": torso, "head": head,
                    "leftArm": left_arm, "rightArm": right_arm, "leftLeg": left_leg, "rightLeg": right_leg,
                    "isGLB": True,
                }

        # Standard procedural blocky character with tactile Blender PBR materials + beveled edges
        body_col = spec.get("color", "#ff3b62")
        skin_col = spec.get("skin", "#f3bd83")
        pants_col = spec.get("pants") or scale_hex(body_col, 0.55)
        hair_col = spec.get("hair") or scale_hex(skin_col, 0.42)
        is_wc = bool(spec.get("wheelchair"))
        y_off = -0.58 if is_wc else 0.0
        z_off = -0.04 if is_wc else 0.0

        shirt_mat = self.assets.get_std_mat(body_col, roughness=0.76, sheen=0.45)
        skin_mat = self.assets.get_std_mat(skin_col, roughness=0.52, subsurface=0.08)
        pants_mat = self.assets.get_std_mat(pants_col, roughness=0.82, sheen=0.25)

        wheel_l = wheel_r = None
        if is_wc:
            wheel_l, wheel_r = self.make_wheelchair_structure(root, spec.get("wheelchairColor", "#0284c7"), col)

        torso = self.box("torso", [1.46, 1.95, 0.80], shirt_mat, (0, 2.95 + y_off, z_off), root, col, bevel=0.045)
        if spec.get("shirtStripes"):
            stripe_mat = self.assets.get_std_mat(spec.get("stripeColor", "#596064"), roughness=0.82)
            for si, sy in enumerate((2.55, 3.02, 3.49)):
                self.box(f"shirt-stripe-{si}", [1.34, 0.20, 0.035], stripe_mat, (0, sy + y_off, z_off + 0.415), root, col, cast=False, bevel=0.01)
        stex_key = spec.get("shirtTex")
        stex_path = (self.assets.manifest.get(f"shirt:{stex_key}") or self.assets.manifest.get(stex_key)) if stex_key else None
        if stex_path:
            stex_mat = self.assets.get_tex_mat(stex_path, transparent=False, unlit=False, roughness=0.72)
            self.plane("torso-graphic", 1.40, 1.88, stex_mat, (0, 2.95 + y_off, z_off + 0.406), root, col, cast=False)
        elif not spec.get("sleeveless"):
            self.box("collar", [0.75, 0.22, 0.84], "#ffffff", (0, 3.83 + y_off, z_off), root, col, bevel=0.02)

        head = self.empty("head", (0, 4.66 + y_off, z_off), root, col)
        face_mat = self.assets.get_face_mat(self.infer_expression(spec))
        if spec.get("robloxHead"):
            self.cylinder("neck-r", 0.34, 0.36, 0.24, skin_mat, (0, 4.00 + y_off, z_off), root, col, 18)
            self.mesh_obj("head-cyl", self.assets.get_roblox_head_mesh(), skin_mat, (0, 0, 0), parent=head, col=col)
            self.mesh_obj("face", self.assets.get_curved_face_mesh(), face_mat, (0, 0.02, 0), parent=head, col=col, cast_shadow=False)
        else:
            self.box("head-box", [1.36, 1.36, 1.26], skin_mat, (0, 0, 0), head, col, bevel=0.05)
            self.plane("face", 1.18, 1.18, face_mat, (0, -0.02, 0.642), head, col, cast=False)
        self.add_role_accessory(spec.get("role", ""), head, hair_col, col, spec)

        def mk_limb(name, lx, ly, lmat, w, h, hand_mat=None, short_sleeve=False):
            piv = self.empty(name, (lx, ly, z_off), root, col)
            if short_sleeve and hand_mat:
                self.box(f"{name}-sleeve", [w * 1.06, 0.62, 0.58], lmat, (0, -0.31, 0), piv, col, bevel=0.035)
                self.box(f"{name}-arm", [w * 0.94, h - 0.56, 0.52], hand_mat, (0, -0.56 - (h - 0.56) / 2, 0), piv, col, bevel=0.035)
            else:
                self.box(f"{name}-mesh", [w, h, 0.56], lmat, (0, -h / 2, 0), piv, col, bevel=0.035)
                if hand_mat:
                    self.box(f"{name}-hand", [w * 0.92, 0.36, 0.52], hand_mat, (0, -h + 0.14, 0), piv, col, bevel=0.03)
            return piv

        arm_mat = skin_mat if spec.get("sleeveless") else shirt_mat
        short_slv = bool(spec.get("shortSleeves"))
        arm_w = 0.50 if spec.get("robloxHead") else 0.44
        left_arm = mk_limb("leftArm", -1.00 if spec.get("robloxHead") else -0.98, 3.80 + y_off, arm_mat, arm_w, 1.66, skin_mat, short_sleeve=short_slv)
        right_arm = mk_limb("rightArm", 1.00 if spec.get("robloxHead") else 0.98, 3.80 + y_off, arm_mat, arm_w, 1.66, skin_mat, short_sleeve=short_slv)

        held = spec.get("holding")
        if held == "can":
            can = self.empty("held-can", (0.0, -1.56, 0.34), right_arm, col)
            self.cylinder("can-body", 0.22, 0.22, 0.68, self.assets.get_std_mat("#38bdf8", roughness=0.2, metalness=0.5, emission_strength=1.4), (0, 0, 0), can, col, 14)
            self.cylinder("can-rim", 0.23, 0.23, 0.08, self.assets.get_std_mat("#e2e8f0", roughness=0.25, metalness=0.85), (0, 0.35, 0), can, col, 14)
        elif held == "coin":
            coin = self.cylinder("held-coin", 0.26, 0.26, 0.08, self.assets.get_std_mat("#facc15", roughness=0.2, metalness=0.9), (0.0, -1.62, 0.28), right_arm, col, 16)
            set_three_rot(coin, 0, 0, math.pi / 2)
        elif held == "key":
            key_g = self.empty("held-key", (0.0, -1.62, 0.38), right_arm, col)
            bow = self.cylinder("key-bow", 0.18, 0.18, 0.07, self.assets.get_std_mat("#facc15", roughness=0.25, metalness=0.9), (0, 0, 0), key_g, col, 14)
            set_three_rot(bow, 0, 0, math.pi / 2)
            self.box("key-blade", [0.06, 0.08, 0.46], self.assets.get_std_mat("#facc15", roughness=0.25, metalness=0.9), (0, 0, 0.28), key_g, col, bevel=0.01)
            self.box("key-teeth", [0.06, 0.14, 0.14], self.assets.get_std_mat("#facc15", roughness=0.25, metalness=0.9), (0, -0.07, 0.44), key_g, col, bevel=0.01)
        elif held == "box":
            cbox = self.empty("held-box", (0.0, 2.75 + y_off, 0.88), root, col)
            self.box("hbox-main", [1.35, 1.05, 1.05], "#c58b52", (0, 0, 0), cbox, col, bevel=0.03)
            self.box("hbox-tape", [1.37, 0.12, 0.22], "#e2cba8", (0, 0.48, 0), cbox, col, cast=False, bevel=0.01)
        elif held == "jar":
            jbox = self.empty("held-jar", (0.0, -1.52, 0.42), right_arm, col)
            self.cylinder("jar-glass", 0.32, 0.32, 0.64, self.assets.get_std_mat("#bae6fd", roughness=0.15, alpha=0.65), (0, 0, 0), jbox, col, 14)
            self.cylinder("jar-coins", 0.26, 0.26, 0.38, self.assets.get_std_mat("#facc15", roughness=0.25, metalness=0.85), (0, -0.10, 0), jbox, col, 14)
            self.cylinder("jar-lid", 0.34, 0.34, 0.10, self.assets.get_std_mat("#b91c1c", roughness=0.45), (0, 0.34, 0), jbox, col, 14)
        elif held == "groceries":
            gbag = self.empty("held-groceries", (0.0, 2.55 + y_off, 0.85), root, col)
            self.box("gbag-paper", [1.05, 1.15, 0.72], "#d97706", (0, 0, 0), gbag, col, bevel=0.03)
            self.cylinder("gbag-greens", 0.18, 0.14, 0.52, "#16a34a", (-0.24, 0.68, 0.05), gbag, col, 10)
            self.cylinder("gbag-baguette", 0.14, 0.14, 0.72, "#eab308", (0.24, 0.74, -0.05), gbag, col, 10)
            set_three_rot(gbag.children[-1], 0.0, 0.0, -0.25)

        if spec.get("phone"):
            phone = self.empty("phone", (0, -1.45, 0.38), right_arm, col)
            self.box("phone-body", [0.68, 1.12, 0.10], self.assets.get_std_mat("#18212c", roughness=0.2, metalness=0.6), (0, 0, 0), phone, col, bevel=0.015)
            self.box("reel-screen", [0.56, 0.91, 0.02], self.assets.get_std_mat("#60a5fa", unlit=True, emission_strength=2.2), (0, 0.02, 0.065), phone, col, cast=False, bevel=0.0)
            for j in range(3):
                self.box("reel-ui", [0.33, 0.045, 0.025], "#f1f5f9", (-0.04, -0.13 - j * 0.12, 0.085), phone, col, cast=False, unlit=True, bevel=0.0)
            ph_light_data = bpy.data.lights.new("PhoneGlow", type="POINT")
            ph_light_data.energy = 18.0
            ph_light_data.color = (0.45, 0.72, 1.0)
            ph_light_data.shadow_soft_size = 0.25
            ph_light = bpy.data.objects.new("PhoneGlow", ph_light_data)
            col.objects.link(ph_light)
            ph_light.parent = phone
            ph_light.location = t2b(0, 0.05, 0.35)

        if spec.get("crutches"):
            ccol = spec.get("crutchColor", "#0284c7")
            cr_spec = spec["crutches"]
            c_arms = [(left_arm, -0.18)] if cr_spec == "left" else ([(right_arm, 0.18)] if cr_spec == "right" else [(left_arm, -0.18), (right_arm, 0.18)])
            for arm, sx in c_arms:
                self.cylinder("crutch-pole", 0.075, 0.065, 3.28, "#e2e8f0", (sx, -2.18, 0.16), arm, col, 10)
                self.box("crutch-cuff", [0.26, 0.24, 0.4], ccol, (sx, -0.68, 0.14), arm, col)
                self.box("crutch-grip", [0.18, 0.14, 0.34], "#1e293b", (sx, -1.42, 0.18), arm, col)
                self.cylinder("crutch-tip", 0.095, 0.115, 0.18, "#1e293b", (sx, -3.72, 0.16), arm, col, 10)

        if is_wc:
            def mk_sleg(name, lx):
                piv = self.empty(name, (lx, 1.56, 0.08), root, col)
                self.box(f"{name}-thigh", [0.54, 0.50, 0.96], pants_col, (0, 0, 0.42), piv, col)
                ccal = "#f8fafc" if spec.get("casts") else pants_col
                cw = 0.58 if spec.get("casts") else 0.50
                self.box(f"{name}-calf", [cw, 0.96, cw], ccal, (0, -0.52, 0.84), piv, col)
                if spec.get("casts"):
                    self.box(f"{name}-cb1", [0.60, 0.08, 0.60], "#cbd5e1", (0, -0.28, 0.84), piv, col, cast=False)
                    self.box(f"{name}-cb2", [0.60, 0.08, 0.60], "#cbd5e1", (0, -0.68, 0.84), piv, col, cast=False)
                self.box(f"{name}-shoe", [0.54, 0.26, 0.72], "#1e293b", (0, -1.04, 0.96), piv, col)
                return piv
            left_leg = mk_sleg("leftLeg", -0.38)
            right_leg = mk_sleg("rightLeg", 0.38)
        else:
            if spec.get("danceShorts"):
                def dance_leg(name, x):
                    leg = self.empty(name, (x, 1.95, 0), root, col)
                    self.box("shorts", [0.66, 0.94, 0.66], pants_mat, (0,-0.47,0), leg, col)
                    self.box("calf", [0.48, 0.88, 0.48], skin_mat, (0,-1.37,0), leg, col)
                    self.box("sandal", [0.57, 0.15, 0.78], "#3a3430", (0,-1.875,0.08), leg, col)
                    for sy in (-0.20,-0.55,-0.82):
                        for sx in (-0.18,0.18):
                            tile = self.box("shorts-diamond", [0.12,0.12,0.025], "#e3e7ed", (sx,sy,0.344), leg, col, bevel=0.005)
                            set_three_rot(tile,0,0,0.785)
                    return leg
                left_leg, right_leg = dance_leg("leftLeg",-0.42), dance_leg("rightLeg",0.42)
            else:
                left_leg = mk_limb("leftLeg", -0.42, 1.95, pants_mat, 0.58, 1.95)
                right_leg = mk_limb("rightLeg", 0.42, 1.95, pants_mat, 0.58, 1.95)
            if spec.get("casts"):
                c_legs = [left_leg] if spec["casts"] == "left" else ([right_leg] if spec["casts"] == "right" else [left_leg, right_leg])
                for leg in c_legs:
                    self.box("leg-cast", [0.66, 1.25, 0.66], "#f8fafc", (0, -1.32, 0), leg, col)
                    self.box("leg-cb1", [0.68, 0.08, 0.68], "#cbd5e1", (0, -1.0, 0), leg, col, cast=False)
                    self.box("leg-cb2", [0.68, 0.08, 0.68], "#cbd5e1", (0, -1.45, 0), leg, col, cast=False)

        tear_drops = None
        if spec.get("animation") == "cry" or spec.get("tears"):
            tear_drops = []
            for i in range(12):
                d = self.box(f"tear-{i}", [0.24, 0.32, 0.24], "#38bdf8" if i % 2 == 0 else "#bae6fd", (0, 4.7, 0.7), root, col, cast=False, unlit=True)
                tear_drops.append(d)

        sc = spec.get("scale", 1.0)
        if sc and sc != 1.0:
            root.scale = (sc, sc, sc)

        return {
            "root": root, "spec": spec, "torso": torso, "head": head,
            "leftArm": left_arm, "rightArm": right_arm,
            "leftLeg": left_leg, "rightLeg": right_leg,
            "tearDrops": tear_drops, "isWheelchair": is_wc,
            "hasCrutches": bool(spec.get("crutches")),
            "wheelL": wheel_l, "wheelR": wheel_r,
        }

    # -----------------------------------------------------------------------
    # Props & Story Sets
    # -----------------------------------------------------------------------

    def build_prop(self, prop: dict, idx: int, col) -> list[dict]:
        anims: list[dict] = []
        pos = prop.get("position", [0, 0, 0])
        rot = float(prop.get("rotation", 0.0))
        sc = float(prop.get("scale", 1.0))
        ptype = prop.get("type")

        if ptype == "story_stage":
            return build_stage(self, prop, col, set_three_rot, t2b)

        if ptype in {"shadow_worker", "shadow_worksite", "shadow_floor"}:
            return build_shadow_prop(self, prop, col, set_three_rot, t2b)

        if prop.get("model") and ptype != "floating_taxi":
            if self.assets.spawn_glb_clone(prop["model"], sc, pos, rot, collection=col):
                return anims

        if ptype == "robot_dance_set":
            g = self.empty("robot-dance-set", (0, 0, 0), None, col)
            outside = prop.get("location") == "yard"
            self.box("ground", [34, 0.2, 36], "#977b55" if outside else "#a89e82", (0, -0.11, 0), g, col)
            # A stylized Filipino home, matching the two source locations.
            for row in range(8):
                for j in range(17):
                    x = (j - 8) * 1.05 + (0.5 if row % 2 else 0)
                    color = ["#a8aca3", "#b9bbae", "#959e98"][(j + row) % 3] if outside else ["#a38354", "#b79564", "#947449"][(j + row) % 3]
                    if outside:
                        self.box("concrete-block", [1.01, 0.64, 0.35], color, (x, row * 0.68 + 0.34, -5), g, col, bevel=0.025)
                    elif row == 0:
                        self.box("wood-plank", [1.01, 7, 0.25], color, (x, 3.5, -4), g, col, bevel=0.015)
            if outside:
                self.box("lintel", [18, 1.36, 0.35], "#a8aca3", (0, 6.05, -5), g, col)
            for wx in (-4.0, 3.8):
                self.box("window-recess", [2.7, 2.25, 0.18], "#334344", (wx, 3.5, -4.73 if outside else -3.8), g, col)
                for h in range(6):
                    self.box("window-louver", [2.6, 0.10, 0.12], "#b0b7a4", (wx, 2.5 + h * 0.37, -4.56 if outside else -3.65), g, col)
                for dx in (-1.4, 0, 1.4):
                    self.box("window-bars", [0.075, 2.5, 0.10], "#59635a", (wx + dx, 3.5, -4.45 if outside else -3.55), g, col)
            self.box("door", [1.65, 3.9, 0.3], "#6b6047", (6.4, 1.95, -4.70), g, col)
            self.box("roof", [21, 0.18, 6.5], "#596a6a", (0, 6.8, -5.4), g, col)
            for j in range(38):
                self.box("roof-rib", [0.07, 0.13, 6.5], "#81918a", (-10 + j * 0.54, 6.93, -5.4), g, col, bevel=0.01)
            # Chair at the edge of the stage, away from the dancer.
            for cx in ([4.8] if outside else [4.3, -4.6]):
                for dx in (-0.48, 0.48):
                    for dz in (-0.45, 0.45):
                        self.box("chair-leg", [0.12, 1.25, 0.12], "#e2dcab" if outside else "#785937", (cx + dx, 0.625, -2.5 + dz), g, col)
                self.box("chair-seat", [1.15, 0.16, 1.1], "#e2dcab" if outside else "#785937", (cx, 1.26, -2.5), g, col)
                self.box("chair-back", [1.15, 1.1, 0.15], "#e2dcab" if outside else "#785937", (cx, 1.85, -2.97), g, col)
            if outside:
                for tx, tz in [(-9,-8),(9,-8),(11,-1)]:
                    self.box("tree-trunk", [0.6, 8, 0.7], "#705338", (tx, 4, tz), g, col)
                    for dx, dy, dz in [(0,9,0),(-1.8,8,0.5),(1.7,8.6,-0.4)]:
                        self.box("block-leaves", [4, 2.5, 3.6], "#4d9246" if dx else "#65ad54", (tx+dx,dy,tz+dz), g, col, bevel=0.18)
            else:
                # Diagonal brace and a wooden bench visible behind the indoor dance.
                brace = self.box("diagonal-beam", [0.3, 7, 0.32], "#c2a171", (-3.4, 3.2, -3), g, col)
                set_three_rot(brace, 0, 0, -0.65)
                self.box("bench", [3, 0.2, 0.9], "#775337", (4, 0.9, -0.3), g, col)
                for bx in (2.8,5.2):
                    self.box("bench-leg", [0.18,0.9,0.7], "#775337", (bx,0.45,-0.3), g, col)
            return anims

        if ptype == "elevator_story_set":
            g = self.empty("elevator_set", (0, 0, 0), None, col)
            lobby = prop.get("location") == "lobby"
            floor_mat = self.assets.get_std_mat("#dcd4c6" if lobby else "#c2ccd4", roughness=0.14, metalness=0.05, coat=0.45)
            grout_mat = self.assets.get_std_mat("#8f98a1", roughness=0.65)
            wall_mat = self.assets.get_std_mat("#e8dfd0" if lobby else "#9fb0bd", roughness=0.76)
            trim_mat = self.assets.get_std_mat("#f8fafc" if lobby else "#cbd5e1", roughness=0.42)
            metal_door_mat = self.assets.get_std_mat("#d4dce3", roughness=0.22, metalness=0.88)
            metal_jamb_mat = self.assets.get_std_mat("#263140", roughness=0.26, metalness=0.75)
            led_strip_mat = self.assets.get_std_mat("#ffe8b3", unlit=True, emission_strength=2.2)

            self.box("condo-floor", [32, 0.3, 38], floor_mat, (0, -0.15, -5), g, col, cast=False, bevel=0.0)
            for x in range(-12, 13, 3):
                self.box("fj-x", [0.04, 0.014, 30], grout_mat, (x, 0.008, -5), g, col, cast=False, bevel=0.0)
            for z in range(-15, 7, 3):
                self.box("fj-z", [30, 0.014, 0.04], grout_mat, (0, 0.008, z), g, col, cast=False, bevel=0.0)

            self.box("wall-left", [7, 9, 0.45], wall_mat, (-6.5, 4.5, -4), g, col, bevel=0.02)
            self.box("wall-right", [7, 9, 0.45], wall_mat, (6.5, 4.5, -4), g, col, bevel=0.02)
            self.box("wall-header", [6, 2.2, 0.45], wall_mat, (0, 7.9, -4), g, col, bevel=0.02)
            # Architectural baseboards & subtle horizontal chair-rail molding
            for wx in (-6.5, 6.5):
                self.box("baseboard", [6.8, 0.32, 0.14], trim_mat, (wx, 0.16, -3.72), g, col, bevel=0.02)
                self.box("chair-rail", [6.8, 0.14, 0.12], trim_mat, (wx, 3.15, -3.72), g, col, bevel=0.02)

            self.box("hall-floor", [6, 0.12, 15], floor_mat, (0, -0.02, -10), g, col, cast=False, bevel=0.0)
            self.box("hall-end", [6, 8, 0.3], self.assets.get_std_mat("#f3eadb", roughness=0.72), (0, 4, -11), g, col, bevel=0.02)

            # Warm overhead practical light inside hallway/elevator
            hall_l_data = bpy.data.lights.new("HallLight", type="AREA")
            hall_l_data.energy = 260.0 if lobby else 220.0
            hall_l_data.color = (1.0, 0.94, 0.84) if lobby else (0.86, 0.94, 1.0)
            hall_l_data.size = 4.0
            hall_l = bpy.data.objects.new("HallLight", hall_l_data)
            col.objects.link(hall_l)
            hall_l.parent = g
            hall_l.location = t2b(0, 7.8, -6.5 if lobby else -1.0)

            if not lobby:
                self.box("cabin-ceil", [16, 0.25, 12], self.assets.get_std_mat("#cbd5e1", roughness=0.55), (0, 9, -1), g, col, cast=False, bevel=0.0)
                self.box("ceil-lamp", [5, 0.12, 1.6], self.assets.get_std_mat("#fff6dc", unlit=True, emission_strength=2.8), (0, 8.82, -1), g, col, cast=False, bevel=0.03)
                self.box("cab-l", [0.25, 9, 8], wall_mat, (-7.8, 4.5, -1), g, col, bevel=0.02)
                self.box("cab-r", [0.25, 9, 8], wall_mat, (7.8, 4.5, -1), g, col, bevel=0.02)
                for rx in (-5.2, 5.2):
                    self.box("handrail", [4, 0.15, 0.18], metal_door_mat, (rx, 2.7, -3.66), g, col, bevel=0.035)
                    for sx in (-1.7, 1.7):
                        self.box("hmount", [0.1, 0.1, 0.2], metal_jamb_mat, (rx + sx, 2.7, -3.8), g, col, bevel=0.02)

            self.box("jamb-l", [0.26, 7.1, 0.65], metal_jamb_mat, (-3.14, 3.55, -3.88), g, col, bevel=0.03)
            self.box("jamb-r", [0.26, 7.1, 0.65], metal_jamb_mat, (3.14, 3.55, -3.88), g, col, bevel=0.03)
            self.box("jamb-top", [6.54, 0.26, 0.65], metal_jamb_mat, (0, 7.02, -3.88), g, col, bevel=0.03)
            # Subtle warm LED accent strips framing elevator doorway
            self.box("led-l", [0.05, 6.8, 0.05], led_strip_mat, (-2.98, 3.45, -3.55), g, col, cast=False, bevel=0.0)
            self.box("led-r", [0.05, 6.8, 0.05], led_strip_mat, (2.98, 3.45, -3.55), g, col, cast=False, bevel=0.0)

            doors = []
            for side in (-1, 1):
                leaf = self.empty(f"elev-door-{side}", (side * 1.5, 3.4, -3.68), g, col)
                self.box("leaf-m", [2.98, 6.8, 0.18], metal_door_mat, (0, 0, 0), leaf, col, bevel=0.02)
                self.box("leaf-line", [0.04, 6.3, 0.02], metal_jamb_mat, (0, 0, 0.10), leaf, col, cast=False, bevel=0.0)
                doors.append({"obj": leaf, "side": side})
            open_v = float(prop.get("open", 0))
            anims.append({
                "kind": "elevator_doors", "doors": doors,
                "from": open_v, "to": float(prop.get("openTo", open_v)),
                "seconds": float(prop.get("seconds", 1.4)), "delay": float(prop.get("delay", 0)),
            })
            label = "CONDO LOBBY" if lobby else f"FLOOR {prop.get('floor', '08')}"
            self.plane("elev-label", 4.0, 0.85, self.assets.get_sign_mat(label, "", "#1a2533", "#e2e8f0"), (0, 7.65, -3.68), g, col, cast=False)
            self.box("btn-panel", [0.74, 1.74, 0.16], metal_jamb_mat, (5.6, 3.7, -3.7), g, col, bevel=0.03)
            for j in range(3):
                for k in range(2):
                    btn_mat = self.assets.get_std_mat("#fde047", unlit=True, emission_strength=2.0) if j == 1 else metal_door_mat
                    btn = self.cylinder("fbtn", 0.10, 0.10, 0.05, btn_mat, (5.43 + k * 0.32, 4.18 - j * 0.4, -3.55), g, col, 12)
                    set_three_rot(btn, math.pi / 2, 0, 0)
            return anims

        if ptype == "bakery_story_set":
            g = self.empty("bakery_set", (0, 0, 0), None, col)
            beach = prop.get("location") == "beach"
            self.box("ground", [50, 0.3, 60], "#efd49a" if beach else "#d7ccc0", (0, -0.15, -12), g, col, cast=False)
            if beach:
                self.box("ocean", [48, 0.08, 28], "#1aafcb", (0, 0.015, -19), g, col, cast=False)
                for i in range(5):
                    self.box("surf", [40, 0.025, 0.15], "#d8faff", (0, 0.08, -6 - i * 3.2), g, col, cast=False)
                for px in (-4.7, 4.7):
                    self.cylinder("palm", 0.17, 0.32, 7.0, "#92603d", (px, 3.5, -5), g, col, 10)
                    for j in range(5):
                        lf = self.box("leaf", [0.6, 0.16, 3.7], "#248b55", (px, 6.9, -5), g, col)
                        set_three_rot(lf, 0, j * math.pi * 2 / 5, 0)
            else:
                self.box("bk-l", [10.7, 8.8, 0.4], "#f2c894", (-5.15, 4.4, -3), g, col)
                self.box("bk-r", [7.0, 8.8, 0.4], "#f2c894", (6.7, 4.4, -3), g, col)
                self.box("bk-top", [3.0, 2.7, 0.4], "#f2c894", (1.7, 7.45, -3), g, col)
                self.box("bk-wfr", [4.2, 3.0, 0.2], "#fff6e6", (-3.1, 3.2, -2.72), g, col)
                self.box("bk-win", [3.8, 2.6, 0.1], "#92cedb", (-3.1, 3.2, -2.55), g, col)
                for i in range(3):
                    self.mesh_obj("bread", self.assets.meshes["sphere"], self.assets.get_std_mat("#c98c39"), (-4.25 + i * 1.1, 2.5, -2.4), (0.84 * 1.3, 0.84 * 0.65, 0.84 * 0.6), g, col)
                for i in range(10):
                    self.box("awn", [1.7, 0.25, 1.9], "#fff6e6" if i % 2 else "#b95139", (-7.3 + i * 1.7, 6.1, -2.2), g, col)
                self.plane("bk-sign", 5.0, 1.1, self.assets.get_sign_mat("BAKERY", "FRESH BREAD", "#6b3425", "#f2c894"), (-2.7, 7.2, -2.72), g, col, cast=False)
                self.box("p-sky", [3.1, 6.2, 0.1], "#8edff3", (1.7, 3.1, -3.7), g, col, cast=False, unlit=True)
                tide = bool(prop.get("tide"))
                self.box("p-sea", [3.0, 3.2 if tide else 2.0, 0.1], "#169fbf", (1.7, 1.6 if tide else 1.8, -3.6), g, col, cast=False, unlit=True)
                self.box("p-shore", [3.0, 0.85, 0.1], "#efd49a", (1.7, 0.43, -3.5), g, col, cast=False, unlit=True)
                self.box("p-foam", [3.0, 0.12, 0.1], "#e4ffff", (1.7, 0.9, -3.49), g, col, cast=False, unlit=True)
            door_z = -1.4 if beach else -2.7
            hinge = self.empty("door-hinge", (0.2, 0, door_z), g, col)
            self.box("door-leaf", [2.9, 6.0, 0.18], "#aa382f", (1.45, 3, 0), hinge, col)
            self.box("door-inset", [2.25, 3.5, 0.06], "#bd5140", (1.45, 3.2, 0.12), hinge, col)
            self.box("door-handle", [0.17, 0.55, 0.2], "#edc976", (2.55, 2.7, 0.2), hinge, col)
            for jx in (0.05, 3.35):
                self.box("jamb", [0.22, 6.3, 0.35], "#fff3db", (jx, 3.15, door_z), g, col)
            self.box("header", [3.5, 0.22, 0.35], "#fff3db", (1.7, 6.3, door_z), g, col)
            init_open = float(prop.get("open", 0))
            set_three_rot(hinge, 0, -init_open * math.pi / 2, 0)
            anims.append({
                "kind": "story_door", "hinge": hinge,
                "from": init_open, "to": float(prop.get("openTo", init_open)),
                "delay": float(prop.get("delay", 0.4)), "seconds": float(prop.get("seconds", 1.5)),
                "knock": bool(prop.get("knock")),
            })
            if prop.get("sand"):
                for i in range(8):
                    self.box("sand-fp", [0.42, 0.025, 0.65], "#dfb971", (-1.4 + i * 0.25, 0.035, 0.6 - i * 0.42), g, col, cast=False)
            if prop.get("flood"):
                water = self.box("water-flood", [3, 0.06, 1], "#26b8d0", (1.7, 0.05, -2.4), g, col, cast=False)
                anims.append({"kind": "story_water", "obj": water})
            return anims

        if ptype == "sleep_vending_set":
            g = self.empty("sleep_vending_set", (0, 0, 0), None, col)
            lamp_on = bool(prop.get("lampOn", False))
            win_lit = bool(prop.get("windowsLit", lamp_on))

            # Road & grounded sidewalk (top of sidewalk = 0.14)
            self.box("sv-road", [54, 0.30, 18], "#2d3542", (0, -0.15, 11.2), g, col, cast=False, bevel=0.0)
            for dx in range(-18, 19, 5):
                self.box("sv-dash", [2.4, 0.02, 0.25], "#facc15", (dx, 0.01, 6.2), g, col, cast=False, bevel=0.0)
            self.box("sv-sidewalk", [54, 0.28, 22], "#cfd5de", (0, 0.0, -8.8), g, col, cast=False, bevel=0.0)
            self.box("sv-curb", [54, 0.16, 0.35], "#aeb7c4", (0, 0.08, 2.2), g, col, bevel=0.02)
            grout_mat = self.assets.get_std_mat("#94a3b8", roughness=0.72)
            for gx in range(-16, 17, 4):
                self.box("sv-gx", [0.04, 0.015, 14], grout_mat, (gx, 0.145, -3.5), g, col, cast=False, bevel=0.0)
            for gz in (-4.5, -1.5, 1.5):
                self.box("sv-gz", [36, 0.015, 0.04], grout_mat, (0, 0.145, gz), g, col, cast=False, bevel=0.0)

            # Brick apartment facade (left, pushed cleanly back to z = -10.5) & neighborhood corner (right)
            win_mat = self.assets.get_std_mat("#fde68a", unlit=True, emission_strength=2.2) if win_lit else self.assets.get_std_mat("#7dd3fc", roughness=0.18, metalness=0.15)
            self.box("apt-body", [9.2, 11.2, 4.4], "#a44a3f", (-7.2, 5.74, -10.6), g, col, bevel=0.03)
            self.box("apt-cornice", [9.6, 0.55, 4.7], "#f3ead8", (-7.2, 11.4, -10.6), g, col, bevel=0.03)
            self.box("apt-door", [1.9, 3.3, 0.22], "#292524", (-6.4, 1.79, -8.35), g, col, bevel=0.02)
            for ai in range(7):
                self.box("apt-awn", [0.65, 0.22, 1.4], "#0f766e" if ai % 2 == 0 else "#f8fafc", (-8.35 + ai * 0.65, 3.85, -7.85), g, col, bevel=0.02)
            for wx in (-9.3, -5.1):
                for wy in (5.6, 8.8):
                    self.box("apt-wfr", [2.0, 1.9, 0.18], "#f8fafc", (wx, wy, -8.36), g, col, bevel=0.02)
                    self.box("apt-win", [1.65, 1.55, 0.14], win_mat, (wx, wy, -8.28), g, col, cast=False, bevel=0.0)
            self.plane("oak-sign", 4.4, 1.15, self.assets.get_sign_mat("OAK CORNER", "APARTMENTS", "#1e293b", "#facc15"), (-7.2, 4.75, -8.28), g, col, cast=False)

            self.box("crn-body", [8.8, 9.6, 4.4], "#e5d7c3", (7.2, 4.94, -10.6), g, col, bevel=0.03)
            self.box("crn-roof", [9.2, 0.50, 4.7], "#334155", (7.2, 9.85, -10.6), g, col, bevel=0.03)
            for wx in (5.0, 9.4):
                for wy in (3.6, 7.0):
                    self.box("crn-wfr", [2.1, 1.9, 0.18], "#1e293b", (wx, wy, -8.36), g, col, bevel=0.02)
                    self.box("crn-win", [1.72, 1.52, 0.14], win_mat, (wx, wy, -8.28), g, col, cast=False, bevel=0.0)
            self.box("mid-wall", [6.2, 5.2, 0.55], "#64748b", (0.2, 2.74, -9.0), g, col, bevel=0.03)
            self.box("mid-cap", [6.5, 0.25, 0.72], "#cbd5e1", (0.2, 5.42, -9.0), g, col, bevel=0.02)
            self.make_tree(-11.8, -6.2, 0, g, col)
            self.make_tree(10.6, -6.0, 2, g, col)

            # Wooden park bench (seat top at world y = 1.15, spans x = -5.6 to -0.8)
            bench = self.empty("park-bench", (-3.2, 0.14, -1.8), g, col)
            for lx in (-2.05, 2.05):
                self.box("b-leg", [0.18, 0.92, 1.05], "#1e293b", (lx, 0.46, 0.0), bench, col, bevel=0.02)
                self.box("b-arm", [0.16, 0.58, 0.95], "#1e293b", (lx, 1.22, -0.05), bench, col, bevel=0.02)
            self.box("b-seat", [4.8, 0.18, 1.20], "#9a5b32", (0, 0.92, 0.05), bench, col, bevel=0.03)
            self.box("b-back", [4.8, 0.95, 0.16], "#9a5b32", (0, 1.65, -0.46), bench, col, bevel=0.03)

            # Curved streetlamp at (-1.1, 0.14, -2.5) or (-6.4, 0.14, 0.6) clear of apartment windows
            lamp = self.empty("street-lamp", (-1.1, 0.14, -3.4), g, col)
            self.cylinder("lp-base", 0.24, 0.34, 0.8, "#1e293b", (0, 0.4, 0), lamp, col, 12)
            self.cylinder("lp-pole", 0.11, 0.15, 7.8, "#1e293b", (0, 4.3, 0), lamp, col, 12)
            self.box("lp-arm", [1.8, 0.16, 0.16], "#1e293b", (-0.82, 8.12, 0), lamp, col, bevel=0.02)
            bulb_mat = self.assets.get_std_mat("#fef08a", unlit=True, emission_strength=3.6) if lamp_on else self.assets.get_std_mat("#cbd5e1", roughness=0.35)
            self.box("lp-hood", [0.82, 0.20, 0.62], "#1e293b", (-1.55, 8.02, 0), lamp, col, bevel=0.02)
            self.box("lp-bulb", [0.64, 0.24, 0.46], bulb_mat, (-1.55, 7.80, 0), lamp, col, cast=False, bevel=0.02)
            if lamp_on:
                lp_data = bpy.data.lights.new("StreetLampGlow", type="POINT")
                lp_data.energy = 520.0
                lp_data.color = (1.0, 0.86, 0.60)
                lp_data.shadow_soft_size = 0.85
                lp_light = bpy.data.objects.new("StreetLampGlow", lp_data)
                col.objects.link(lp_light)
                lp_light.parent = lamp
                lp_light.location = t2b(-1.55, 7.25, 0.5)

            # Hero SLEEP +1H Vending Machine at (1.8, 0.14, -2.2)
            mx, mz = 1.8, -2.2
            vm = self.empty("sleep-vending", (mx, 0.14, mz), g, col)
            body_mat = self.assets.get_std_mat("#0f172a", roughness=0.35, metalness=0.45)
            cyan_mat = self.assets.get_std_mat("#0284c7", roughness=0.28, metalness=0.25, coat=0.4)
            glow_cyan = self.assets.get_std_mat("#38bdf8", unlit=True, emission_strength=2.2)
            gold_mat = self.assets.get_std_mat("#facc15", roughness=0.22, metalness=0.88)

            self.box("vm-body", [2.75, 5.50, 1.85], body_mat, (0, 2.75, 0), vm, col, bevel=0.04)
            self.box("vm-trim-l", [0.22, 5.56, 1.92], cyan_mat, (-1.34, 2.78, 0), vm, col, bevel=0.03)
            self.box("vm-trim-r", [0.22, 5.56, 1.92], cyan_mat, (1.34, 2.78, 0), vm, col, bevel=0.03)
            self.box("vm-cavity", [1.72, 2.65, 0.25], "#082f49", (-0.30, 3.30, 0.84), vm, col, bevel=0.02)
            for row in range(3):
                for col_i in range(3):
                    self.cylinder(
                        f"vm-can-{row}-{col_i}", 0.17, 0.17, 0.56, glow_cyan,
                        (-0.82 + col_i * 0.52, 2.45 + row * 0.82, 0.92), vm, col, 12
                    )
            self.box("vm-shelf-1", [1.66, 0.05, 0.24], "#1e293b", (-0.30, 2.15, 0.90), vm, col, bevel=0.0)
            self.box("vm-shelf-2", [1.66, 0.05, 0.24], "#1e293b", (-0.30, 2.97, 0.90), vm, col, bevel=0.0)
            self.box("vm-shelf-3", [1.66, 0.05, 0.24], "#1e293b", (-0.30, 3.79, 0.90), vm, col, bevel=0.0)
            self.plane("vm-marquee", 2.40, 0.72, self.assets.get_sign_mat("SLEEP +1H", prop.get("marqueeSub", "1 COIN = 60 MIN"), "#0369a1", "#38bdf8"), (0.0, 5.04, 0.96), vm, col, cast=False)

            # Coin bezel + dispense chute
            self.box("vm-coin-panel", [0.56, 1.45, 0.10], gold_mat, (0.92, 3.35, 0.95), vm, col, bevel=0.02)
            self.box("vm-coin-slot", [0.10, 0.34, 0.06], "#0f172a", (0.92, 3.60, 1.01), vm, col, bevel=0.01)
            self.box("vm-chute-frame", [1.72, 0.85, 0.18], "#1e293b", (-0.30, 0.96, 0.94), vm, col, bevel=0.02)
            self.box("vm-chute-well", [1.46, 0.62, 0.22], "#020617", (-0.30, 0.92, 0.96), vm, col, cast=False, bevel=0.01)

            # Fine-print sticker on left side panel (facing -X)
            fp_plane = self.plane("vm-fineprint", 1.38, 0.78, self.assets.get_sign_mat("FINE PRINT", "PAID IN DAYLIGHT", "#7c2d12", "#facc15"), (-1.47, 3.25, 0.0), vm, col, cast=False)
            set_three_rot(fp_plane, 0.0, -math.pi / 2.0, 0.0)

            # Rear service hatch + brass keyhole (NO power cord!)
            hatch_open = bool(prop.get("hatchOpen", False))
            if hatch_open:
                # Build an exposed rear compartment extending cleanly behind vm-body (z = -0.92 -> -1.42)
                self.box("vm-bay-top", [2.10, 0.18, 0.55], "#1e293b", (0.0, 4.10, -1.16), vm, col, bevel=0.02)
                self.box("vm-bay-bot", [2.10, 0.18, 0.55], "#1e293b", (0.0, 1.02, -1.16), vm, col, bevel=0.02)
                self.box("vm-bay-l", [0.18, 3.16, 0.55], "#1e293b", (-0.96, 2.56, -1.16), vm, col, bevel=0.02)
                self.box("vm-bay-r", [0.18, 3.16, 0.55], "#1e293b", (0.96, 2.56, -1.16), vm, col, bevel=0.02)
                self.box("vm-bay-back", [1.90, 3.00, 0.08], "#020617", (0.0, 2.56, -0.94), vm, col, bevel=0.0)
                self.box("vm-bay-shelf", [1.80, 0.08, 0.44], "#334155", (0.0, 2.50, -1.14), vm, col, bevel=0.01)
                for jy in (1.58, 2.94):
                    for jx in (-0.50, 0.0, 0.50):
                        self.cylinder(f"sun-jar-{jx}-{jy}", 0.19, 0.19, 0.62, self.assets.get_std_mat("#fde047", unlit=True, emission_strength=3.4), (jx, jy, -1.18), vm, col, 14)
                        self.cylinder(f"sun-lid-{jx}-{jy}", 0.21, 0.21, 0.09, "#ca8a04", (jx, jy + 0.34, -1.18), vm, col, 14)
                sun_jar_l = bpy.data.lights.new("BottledDaylightGlow", type="POINT")
                sun_jar_l.energy = 380.0
                sun_jar_l.color = (1.0, 0.88, 0.35)
                sun_jar_l.shadow_soft_size = 0.45
                sun_jar_obj = bpy.data.objects.new("BottledDaylightGlow", sun_jar_l)
                col.objects.link(sun_jar_obj)
                sun_jar_obj.parent = vm
                sun_jar_obj.location = t2b(0.0, 2.55, -2.0)
            hatch_hinge = self.empty("vm-hatch-hinge", (0.98, 2.56, -1.42 if hatch_open else -0.96), vm, col)
            self.box("vm-hatch-door", [1.92, 3.00, 0.10], "#334155", (-0.96, 0.0, 0.0), hatch_hinge, col, bevel=0.02)
            self.cylinder("vm-keyhole-plate", 0.22, 0.22, 0.06, gold_mat, (-1.55, 0.0, -0.06), hatch_hinge, col, 14)
            set_three_rot(hatch_hinge.children[-1], math.pi / 2, 0, 0)
            self.box("vm-keyhole-slit", [0.06, 0.20, 0.08], "#0f172a", (-1.55, -0.02, -0.08), hatch_hinge, col, bevel=0.0)
            if hatch_open:
                set_three_rot(hatch_hinge, 0.0, -1.75, 0.0)

            # Dispense animated can(s) or loose cans beside machine
            dispense_n = int(prop.get("dispense", 0))
            if dispense_n > 0:
                can_drop = self.empty("dispense-can", (-0.30, 1.55, 1.12), vm, col)
                self.cylinder("dcan-b", 0.19, 0.19, 0.62, glow_cyan, (0, 0, 0), can_drop, col, 14)
                self.cylinder("dcan-t", 0.20, 0.20, 0.08, "#e2e8f0", (0, 0.32, 0), can_drop, col, 14)
                anims.append({"kind": "dispense_can", "obj": can_drop, "delay": float(prop.get("dispenseDelay", 0.35)), "count": dispense_n})

            loose_n = int(prop.get("looseCans", 0))
            for li in range(loose_n):
                lx = -0.75 + (li % 3) * 0.44
                lz = 1.18 + (li // 3) * 0.42
                self.cylinder(f"loose-can-{li}", 0.17, 0.17, 0.56, glow_cyan, (lx, 0.28, lz), vm, col, 12)

            if prop.get("thankYouNote"):
                note_p = self.plane("vm-note", 1.15, 0.68, self.assets.get_sign_mat("THANK YOU!", "NIGHT SHIFT", "#ca8a04", "#fef08a"), (-0.30, 2.02, 1.04), vm, col, cast=False)

            if prop.get("coinJar"):
                jb = self.empty("bench-coin-jar", (-2.2, 1.12, -1.7), g, col)
                self.cylinder("cj-glass", 0.36, 0.36, 0.72, self.assets.get_std_mat("#bae6fd", roughness=0.12, alpha=0.55), (0, 0.36, 0), jb, col, 14)
                self.cylinder("cj-gold", 0.30, 0.30, 0.48, gold_mat, (0, 0.26, 0), jb, col, 14)
                self.cylinder("cj-lid", 0.38, 0.38, 0.10, "#b91c1c", (0, 0.74, 0), jb, col, 14)

            boxes_state = prop.get("boxes", "none")
            if boxes_state == "stacked":
                for bi, (bx, by, bz) in enumerate([(-1.7, 0.62, 0.1), (-1.65, 1.56, 0.08)]):
                    self.box(f"del-box-{bi}", [1.2, 0.92, 0.96], "#c58b52", (bx, by, bz), g, col, bevel=0.03)
            elif boxes_state == "dropped":
                db = self.box("dropped-box", [1.25, 0.92, 0.98], "#c58b52", (-1.5, 0.58, 0.55), g, col, bevel=0.03)
                set_three_rot(db, 0.12, 0.42, -0.18)

            if prop.get("stars"):
                for si in range(45):
                    sx = ((si * 67) % 100) / 100.0 * 44.0 - 22.0
                    sy = 14.0 + ((si * 43) % 100) / 100.0 * 14.0
                    sz = -34.0 - (si % 12) * 1.4
                    ss = 0.12 + (si % 4) * 0.05
                    scol = "#fef08a" if si % 4 == 0 else "#ffffff"
                    self.mesh_obj(f"sv-star-{si}", self.assets.meshes["sphere"], self.assets.get_std_mat(scol, unlit=True, emission_strength=2.2), (sx, sy, sz), (ss, ss, ss), g, col, cast_shadow=False)

            return anims

        if ptype == "elm_signal_set":
            g = self.empty("elm_signal_set", (0, 0, 0), None, col)
            sig_state = prop.get("signalState", "red")  # "red" | "green" | "alarm"
            booth_open = bool(prop.get("boothOpen", False))
            dusk = bool(prop.get("dusk", False))

            # Road (top = 0.0) & Sidewalk (top = 0.14)
            self.box("elm-road", [56, 0.30, 22], "#2b3340", (0, -0.15, 13.2), g, col, cast=False, bevel=0.0)
            for zx in (-2.1, -0.7, 0.7, 2.1):
                self.box(f"elm-zebra-{zx}", [0.78, 0.025, 4.4], "#f8fafc", (zx, 0.012, 5.2), g, col, cast=False, bevel=0.0)
            self.box("elm-stopline", [0.36, 0.025, 5.2], "#f8fafc", (-3.8, 0.012, 5.6), g, col, cast=False, bevel=0.0)
            for dx in range(-18, 19, 5):
                if abs(dx) > 3:
                    self.box(f"elm-dash-{dx}", [2.2, 0.02, 0.24], "#facc15", (dx, 0.01, 8.8), g, col, cast=False, bevel=0.0)
            self.box("elm-sidewalk", [56, 0.28, 16], "#d1d5db", (0, 0.0, -5.8), g, col, cast=False, bevel=0.0)
            self.box("elm-curb", [56, 0.16, 0.35], "#9ca3af", (0, 0.08, 2.2), g, col, bevel=0.02)
            grout_mat = self.assets.get_std_mat("#94a3b8", roughness=0.72)
            for gx in range(-16, 17, 4):
                self.box(f"elm-gx-{gx}", [0.04, 0.015, 12], grout_mat, (gx, 0.145, -3.5), g, col, cast=False, bevel=0.0)
            for gz in (-4.5, -1.5, 1.5):
                self.box(f"elm-gz-{gz}", [36, 0.015, 0.04], grout_mat, (0, 0.145, gz), g, col, cast=False, bevel=0.0)

            # Storefronts cleanly at z = -10.8
            win_mat = self.assets.get_std_mat("#fde68a", unlit=True, emission_strength=2.2) if dusk else self.assets.get_std_mat("#7dd3fc", roughness=0.18, metalness=0.15)
            self.box("cafe-body", [9.0, 10.6, 4.4], "#b45309", (-7.2, 5.44, -10.8), g, col, bevel=0.03)
            self.box("cafe-roof", [9.4, 0.55, 4.7], "#fef3c7", (-7.2, 10.8, -10.8), g, col, bevel=0.03)
            self.box("cafe-door", [1.9, 3.3, 0.22], "#292524", (-6.4, 1.79, -8.55), g, col, bevel=0.02)
            for ai in range(7):
                self.box(f"cafe-awn-{ai}", [0.65, 0.22, 1.4], "#dc2626" if ai % 2 == 0 else "#f8fafc", (-8.35 + ai * 0.65, 3.85, -8.05), g, col, bevel=0.02)
            for wx in (-9.3, -5.1):
                for wy in (5.6, 8.6):
                    self.box("cafe-wfr", [2.0, 1.85, 0.18], "#f8fafc", (wx, wy, -8.56), g, col, bevel=0.02)
                    self.box("cafe-win", [1.65, 1.50, 0.14], win_mat, (wx, wy, -8.48), g, col, cast=False, bevel=0.0)
            self.plane("cafe-sign", 4.4, 1.15, self.assets.get_sign_mat("ELM ST CAFE", "OPEN DAILY", "#7c2d12", "#facc15"), (-7.2, 4.65, -8.48), g, col, cast=False)

            self.box("press-body", [8.8, 9.8, 4.4], "#334155", (7.4, 5.04, -10.8), g, col, bevel=0.03)
            self.box("press-roof", [9.2, 0.50, 4.7], "#1e293b", (7.4, 9.95, -10.8), g, col, bevel=0.03)
            for wx in (5.2, 9.6):
                for wy in (3.8, 7.0):
                    self.box("press-wfr", [2.1, 1.85, 0.18], "#e2e8f0", (wx, wy, -8.56), g, col, bevel=0.02)
                    self.box("press-win", [1.72, 1.48, 0.14], win_mat, (wx, wy, -8.48), g, col, cast=False, bevel=0.0)
            self.plane("press-sign", 4.4, 1.15, self.assets.get_sign_mat("CITY PRESS", "NEWSSTAND", "#1e3a8a", "#93c5fd"), (7.4, 5.35, -8.48), g, col, cast=False)
            self.box("elm-wall", [6.4, 4.6, 0.55], "#64748b", (0.1, 2.44, -9.2), g, col, bevel=0.03)
            self.box("elm-cap", [6.7, 0.25, 0.72], "#cbd5e1", (0.1, 4.82, -9.2), g, col, bevel=0.02)
            self.make_tree(-11.8, -6.2, 0, g, col)
            self.make_tree(11.0, -6.0, 2, g, col)

            # Hero Confession Crosswalk Signal + Control Booth at (1.8, 0.14, -1.6)
            sig = self.empty("elm-signal", (1.8, 0.14, -1.6), g, col)
            steel_mat = self.assets.get_std_mat("#1e293b", roughness=0.32, metalness=0.65)
            trim_mat = self.assets.get_std_mat("#334155", roughness=0.36, metalness=0.45)
            gold_mat = self.assets.get_std_mat("#facc15", roughness=0.22, metalness=0.88)

            # Cabinet walls (width 3.0, height 6.0, depth 2.4 -> interior space 2.5 x 5.4 x 2.0)
            self.box("sig-cab-back", [3.0, 6.0, 0.24], steel_mat, (0, 3.0, -1.08), sig, col, bevel=0.03)
            self.box("sig-cab-l", [0.24, 6.0, 2.4], steel_mat, (-1.38, 3.0, 0), sig, col, bevel=0.03)
            self.box("sig-cab-r", [0.24, 6.0, 2.4], steel_mat, (1.38, 3.0, 0), sig, col, bevel=0.03)
            self.box("sig-cab-top", [3.15, 0.36, 2.55], trim_mat, (0, 5.95, 0), sig, col, bevel=0.03)
            self.box("sig-cab-floor", [3.0, 0.14, 2.4], "#0f172a", (0, 0.07, 0), sig, col, bevel=0.01)

            # Hinged front vault door (left hinge at x = -1.26, z = 1.15)
            door_hinge = self.empty("sig-vault-hinge", (-1.26, 3.0, 1.15), sig, col)
            self.box("sig-vault-leaf", [2.52, 5.56, 0.18], trim_mat, (1.26, 0.0, 0.0), door_hinge, col, bevel=0.03)
            self.box("sig-vault-stripe", [2.20, 0.26, 0.05], gold_mat, (1.26, -1.65, 0.10), door_hinge, col, bevel=0.01)
            self.box("sig-vault-handle", [0.16, 0.72, 0.18], gold_mat, (2.22, 0.0, 0.16), door_hinge, col, bevel=0.02)
            if booth_open:
                set_three_rot(door_hinge, 0.0, -2.05, 0.0)
                # Console desk inside open booth + SECRETS: 412 screen + big green button
                self.box("rk-desk", [2.1, 0.18, 0.85], "#475569", (0.0, 1.95, 0.42), sig, col, bevel=0.02)
                self.plane("rk-screen", 0.92, 0.52, self.assets.get_sign_mat("SECRETS: 412", "GOSSIP LEDGER", "#064e3b", "#4ade80"), (-0.64, 2.72, 0.58), sig, col, cast=False)
                btn_col = self.assets.get_std_mat("#22c55e", unlit=True, emission_strength=3.2)
                self.cylinder("rk-green-btn", 0.24, 0.26, 0.16, btn_col, (0.55, 2.12, 0.56), sig, col, 16)
                bl = bpy.data.lights.new("BoothGlow", type="POINT")
                bl.energy = 360.0
                bl.color = (0.72, 1.0, 0.82)
                bl.shadow_soft_size = 0.75
                bl_obj = bpy.data.objects.new("BoothGlow", bl)
                col.objects.link(bl_obj)
                bl_obj.parent = sig
                bl_obj.location = t2b(0.0, 5.0, 1.45)

            # Upper mast, LED Marquee, and Red/Green Traffic Signal Head
            self.cylinder("sig-mast", 0.22, 0.26, 3.6, steel_mat, (0, 7.6, 0.15), sig, col, 12)
            self.plane(
                "sig-marquee",
                2.9,
                0.95,
                self.assets.get_sign_mat(
                    prop.get("signalTitle", "WAIT: CONFESS"),
                    prop.get("signalSub", "SPEAK INTO MIC"),
                    prop.get("signalBg", "#7f1d1d"),
                    prop.get("signalBorder", "#f87171"),
                ),
                (0, 6.72, 1.32),
                sig,
                col,
                cast=False,
            )
            self.box("sig-head", [1.45, 2.65, 1.15], "#0f172a", (0, 8.65, 0.68), sig, col, bevel=0.05)
            red_active = sig_state in ("red", "alarm")
            green_active = sig_state == "green"
            red_mat = self.assets.get_std_mat("#ef4444", unlit=True, emission_strength=4.5) if red_active else self.assets.get_std_mat("#450a0a", roughness=0.5)
            green_mat = self.assets.get_std_mat("#22c55e", unlit=True, emission_strength=4.5) if green_active else self.assets.get_std_mat("#052e16", roughness=0.5)
            r_bulb = self.cylinder("sig-red", 0.44, 0.44, 0.22, red_mat, (0, 9.25, 1.24), sig, col, 18)
            set_three_rot(r_bulb, math.pi / 2, 0, 0)
            g_bulb = self.cylinder("sig-green", 0.44, 0.44, 0.22, green_mat, (0, 8.05, 1.24), sig, col, 18)
            set_three_rot(g_bulb, math.pi / 2, 0, 0)
            if sig_state == "alarm":
                self.cylinder("sig-siren", 0.34, 0.38, 0.45, self.assets.get_std_mat("#ff1e42", unlit=True, emission_strength=4.8), (0, 10.2, 0.68), sig, col, 14)

            sl_data = bpy.data.lights.new("SignalGlow", type="POINT")
            sl_data.energy = 380.0
            sl_data.color = (0.25, 1.0, 0.45) if green_active else (1.0, 0.25, 0.25)
            sl_data.shadow_soft_size = 0.65
            sl_obj = bpy.data.objects.new("SignalGlow", sl_data)
            col.objects.link(sl_obj)
            sl_obj.parent = sig
            sl_obj.location = t2b(0, 8.5, 2.2)

            # Brass Confession Mic Stand at (-0.30, 0.14, -0.25)
            mic = self.empty("confess-mic", (-0.30, 0.14, -0.25), g, col)
            self.cylinder("mic-base", 0.42, 0.50, 0.16, steel_mat, (0, 0.08, 0), mic, col, 14)
            self.cylinder("mic-pole", 0.07, 0.09, 3.65, gold_mat, (0, 1.9, 0), mic, col, 12)
            self.box("mic-arm", [0.45, 0.08, 0.08], gold_mat, (-0.18, 3.72, 0), mic, col, bevel=0.01)
            self.mesh_obj("mic-head", self.assets.meshes["sphere"], gold_mat, (-0.42, 3.75, 0), (0.34, 0.34, 0.34), mic, col)
            mic_ring_mat = green_mat if green_active else red_mat
            self.cylinder("mic-ring", 0.18, 0.18, 0.08, mic_ring_mat, (-0.42, 3.55, 0), mic, col, 14)

            # Optional parked delivery van behind the white stop line on the road
            if prop.get("deliveryVan"):
                if not self.assets.spawn_glb_clone("assets/models/town/delivery.glb", 1.85, (-5.8, 0.0, 5.4), math.pi / 2, collection=col):
                    self.make_proc_car("#f59e0b", (-5.8, 0.0, 5.4), math.pi / 2, g, col)

            # Optional mayor's dented mailbox prop for the confession beat
            if prop.get("mailbox"):
                mb = self.empty("mayor-mailbox", (-5.6, 0.14, -2.2), g, col)
                self.box("mb-post", [0.22, 2.2, 0.22], "#1e293b", (0, 1.1, 0), mb, col, bevel=0.02)
                mbox = self.box("mb-box", [0.85, 0.72, 1.15], "#2563eb", (0, 2.45, 0), mb, col, bevel=0.04)
                set_three_rot(mbox, 0.15, 0.0, -0.28)

            if dusk:
                for si in range(36):
                    sx = ((si * 67) % 100) / 100.0 * 44.0 - 22.0
                    sy = 14.0 + ((si * 43) % 100) / 100.0 * 14.0
                    sz = -34.0 - (si % 12) * 1.4
                    ss = 0.12 + (si % 4) * 0.05
                    scol = "#fef08a" if si % 4 == 0 else "#ffffff"
                    self.mesh_obj(f"elm-star-{si}", self.assets.meshes["sphere"], self.assets.get_std_mat(scol, unlit=True, emission_strength=2.0), (sx, sy, sz), (ss, ss, ss), g, col, cast_shadow=False)

            return anims

        if ptype == "vigil_tent_set":
            g = self.empty("vigil_tent_set", (0, 0, 0), None, col)
            tarp_mat = self.assets.get_std_mat("#1e40af", roughness=0.45, sheen=0.35)
            tarp_dark = self.assets.get_std_mat("#172554", roughness=0.6)
            pole_mat = self.assets.get_std_mat("#cbd5e1", roughness=0.3, metalness=0.8)
            cloth_mat = self.assets.get_std_mat("#f8fafc", roughness=0.82, sheen=0.4)
            statue_mat = self.assets.get_std_mat("#f8fafc", roughness=0.42, coat=0.25)
            gold_mat = self.assets.get_std_mat("#fde047", roughness=0.25, metalness=0.8)
            led_mat = self.assets.get_std_mat("#e0f2fe", unlit=True, emission_strength=4.2)

            # Dark outdoor ground & night backdrop behind tent
            self.box("vt-ground", [36, 0.3, 36], "#1e293b", (0, -0.15, -4), g, col, cast=False)
            self.box("vt-backwall", [26, 12, 0.3], "#0f172a", (0, 6.0, -9.5), g, col, cast=False)
            self.box("vt-tarp-back", [15.5, 4.6, 0.2], tarp_dark, (0, 6.2, -5.6), g, col)

            # Blue canopy tent roof (angled gables) + metal poles
            roof_l = self.box("vt-roof-l", [7.6, 0.16, 13.5], tarp_mat, (-3.1, 7.65, -0.2), g, col)
            set_three_rot(roof_l, 0.0, 0.0, 0.28)
            roof_r = self.box("vt-roof-r", [7.6, 0.16, 13.5], tarp_mat, (3.1, 7.65, -0.2), g, col)
            set_three_rot(roof_r, 0.0, 0.0, -0.28)
            self.box("vt-ridge", [0.4, 0.22, 13.5], tarp_dark, (0, 8.65, -0.2), g, col)
            for px in (-6.1, 6.1):
                for pz in (-5.2, 4.4):
                    self.cylinder("vt-pole", 0.08, 0.08, 6.8, pole_mat, (px, 3.4, pz), g, col, 10)
            self.box("vt-truss", [12.4, 0.12, 0.12], pole_mat, (0, 6.65, -5.2), g, col)

            # Overhead cool-white LED tubes + tent lighting
            for lx in (-2.4, 2.4):
                self.box("vt-led", [0.16, 0.12, 8.5], led_mat, (lx, 7.35, -0.5), g, col, cast=False)
            tent_l = bpy.data.lights.new("TentKeyLight", type="AREA")
            tent_l.energy = 420.0
            tent_l.color = (0.78, 0.90, 1.0)
            tent_l.size = 5.0
            tl_obj = bpy.data.objects.new("TentKeyLight", tent_l)
            col.objects.link(tl_obj)
            tl_obj.parent = g
            tl_obj.location = t2b(0.0, 6.8, 2.4)
            tl_obj.rotation_mode = "QUATERNION"
            tl_obj.rotation_quaternion = (t2b_vec((0.0, 3.5, 0.2)) - tl_obj.location).to_track_quat("-Z", "Y")

            altar_l = bpy.data.lights.new("AltarAccentLight", type="POINT")
            altar_l.energy = 160.0
            altar_l.color = (1.0, 0.96, 0.88)
            altar_l.shadow_soft_size = 0.8
            al_obj = bpy.data.objects.new("AltarAccentLight", altar_l)
            col.objects.link(al_obj)
            al_obj.parent = g
            al_obj.location = t2b(-0.4, 5.8, -2.5)

            # White-draped memorial altar table
            self.box("vt-table", [7.6, 2.7, 2.2], cloth_mat, (-0.1, 1.35, -4.1), g, col, bevel=0.05)
            self.box("vt-step", [1.7, 1.6, 1.4], cloth_mat, (-0.25, 3.3, -4.0), g, col, bevel=0.04)

            # Tall white Virgin Mary / Fatima-style blocky statue on center pedestal
            st = self.empty("vt-statue", (-0.25, 4.1, -3.95), g, col)
            self.cylinder("st-base", 0.64, 0.72, 0.24, gold_mat, (0, 0.12, 0), st, col, 16)
            self.cylinder("st-robe", 0.40, 0.62, 2.55, statue_mat, (0, 1.48, 0), st, col, 16)
            self.box("st-mantle", [0.88, 1.95, 0.52], statue_mat, (0, 1.82, -0.10), st, col, bevel=0.08)
            self.mesh_obj("st-head", self.assets.meshes["sphere"], statue_mat, (0, 3.02, 0.08), (0.58, 0.60, 0.58), st, col)
            self.box("st-veil", [0.68, 0.82, 0.44], statue_mat, (0, 2.92, -0.14), st, col, bevel=0.08)
            self.cylinder("st-crown", 0.22, 0.16, 0.22, gold_mat, (0, 3.42, 0.06), st, col, 14)

            # Framed memorial portraits & glowing pillar candles on altar table
            for fi, (fx, fy, fz, pkey) in enumerate([
                (-2.1, 3.45, -3.5, "altar_photo:1"),
                (1.15, 3.45, -3.5, "altar_photo:2"),
            ]):
                self.box(f"vt-frame-{fi}", [1.10, 1.38, 0.12], "#334155", (fx, fy, fz), g, col, bevel=0.02)
                ppath = self.assets.manifest.get(pkey)
                pmat = self.assets.get_tex_mat(ppath, unlit=True) if ppath else self.assets.get_std_mat("#cbd5e1", unlit=True)
                self.plane(f"vt-pic-{fi}", 0.92, 1.18, pmat, (fx, fy, fz + 0.07), g, col, cast=False)

            candle_glow = self.assets.get_std_mat("#fef08a", unlit=True, emission_strength=3.6)
            for cx in (-1.3, 0.50, 1.90):
                self.cylinder("vt-candle", 0.15, 0.15, 0.68, "#f8fafc", (cx, 3.04, -3.22), g, col, 12)
                self.mesh_obj("vt-flame", self.assets.meshes["sphere"], candle_glow, (cx, 3.48, -3.22), (0.13, 0.22, 0.13), g, col, cast_shadow=False)

            # Hanging white floral garlands along the back backdrop
            vine_mat = self.assets.get_std_mat("#22c55e", roughness=0.75)
            blossom_mat = self.assets.get_std_mat("#f8fafc", roughness=0.45)
            for gi in range(26):
                gx = -4.8 + gi * 0.39
                gy = 6.75 - abs(math.sin(gi * 0.55)) * 0.85
                gz = -4.55
                self.mesh_obj(f"vt-vine-{gi}", self.assets.meshes["sphere"], vine_mat, (gx, gy + 0.22, gz), (0.42, 0.45, 0.35), g, col, cast_shadow=False)
                self.mesh_obj(f"vt-blossom-{gi}", self.assets.meshes["sphere"], blossom_mat, (gx, gy - 0.05, gz + 0.12), (0.36, 0.48, 0.36), g, col, cast_shadow=False)

            # Potted plants & bright yellow sunflowers on the right side
            self.cylinder("vt-pot-r", 0.55, 0.42, 0.95, "#78350f", (2.15, 0.48, -2.25), g, col, 12)
            self.mesh_obj("vt-bush-r", self.assets.meshes["sphere"], self.assets.get_std_mat("#16a34a", roughness=0.75), (2.15, 2.05, -2.25), (1.45, 1.9, 1.25), g, col)
            for sfi, (sx, sy, sz) in enumerate([(1.78, 3.85, -1.75), (2.28, 4.35, -1.88), (1.98, 3.30, -1.65)]):
                self.cylinder(f"sf-stem-{sfi}", 0.05, 0.06, 1.6, "#15803d", (sx, sy - 0.8, sz), g, col, 8)
                # Face sunflower disk toward camera (+Z -> Blender -Y)
                petal = self.cylinder(f"sf-petal-{sfi}", 0.44, 0.44, 0.08, "#facc15", (sx, sy, sz), g, col, 14)
                set_three_rot(petal, 1.35, -0.18, 0.0)
                core = self.cylinder(f"sf-core-{sfi}", 0.20, 0.20, 0.12, "#713f12", (sx - 0.01, sy, sz + 0.03), g, col, 12)
                set_three_rot(core, 1.35, -0.18, 0.0)

            return anims

        g = self.empty(f"prop-{ptype}-{idx}", pos, None, col)
        set_three_rot(g, 0.0, rot, 0.0)

        if ptype == "banner":
            self.sign_board("banner", 5.2 * sc, 1.95 * sc, 0.2 * sc, prop.get("text", "BANNER"), prop.get("subtext", ""), prop.get("bg", "#1d4ed8"), prop.get("border", "#facc15"), (0, 0, 0), g, col)
            if prop.get("posts"):
                self.box("bpost-l", [0.25 * sc, pos[1], 0.25 * sc], "#64748b", (-2.2 * sc, -pos[1] / 2, -0.1), g, col)
                self.box("bpost-r", [0.25 * sc, pos[1], 0.25 * sc], "#64748b", (2.2 * sc, -pos[1] / 2, -0.1), g, col)
        elif ptype == "holo_screen":
            mat = self.assets.get_holo_mat(prop.get("text", "SYSTEM"), prop.get("lines", []), prop.get("color", "#22d3ee"), bool(prop.get("code")))
            self.plane("holo", 2.6 * sc, 1.625 * sc, mat, (0, 0, 0), g, col, cast=False)
            anims.append({"kind": "holo", "obj": g, "baseY": float(pos[1]), "delay": float(prop.get("delay", 0)), "phase": idx * 0.9})
        elif ptype == "desk":
            dh = float(prop.get("height", 1.62 * sc))
            self.box("desk-top", [2.8 * sc, 0.18 * sc, 1.5 * sc], prop.get("color", "#f1f5f9"), (0, dh, 0), g, col)
            for lx, lz in [(-1.25, -0.6), (1.25, -0.6), (-1.25, 0.6), (1.25, 0.6)]:
                self.box("desk-leg", [0.14 * sc, dh, 0.14 * sc], "#64748b", (lx * sc, dh / 2, lz * sc), g, col)
        elif ptype == "laptop":
            self.box("l-base", [1.6 * sc, 0.08 * sc, 1.1 * sc], "#a7b0bf", (0, 0.04 * sc, 0), g, col)
            self.box("l-keys", [1.36 * sc, 0.02 * sc, 0.56 * sc], "#2a2f3a", (0, 0.09 * sc, 0.12 * sc), g, col, cast=False)
            hinge = self.empty("l-hinge", (0, 0.08 * sc, -0.53 * sc), g, col)
            set_three_rot(hinge, -0.22, 0, 0)
            self.box("l-lid", [1.6 * sc, 1.04 * sc, 0.06 * sc], "#a7b0bf", (0, 0.52 * sc, 0), hinge, col)
            seed_val = int(prop.get("seed", idx + 3))
            cpath = self.assets.manifest.get(f"code:{seed_val}") or self.assets.manifest.get("code:3")
            if cpath:
                self.plane("l-scr", 1.46 * sc, 0.9 * sc, self.assets.get_tex_mat(cpath, unlit=True), (0, 0.52 * sc, 0.035 * sc), hinge, col, cast=False)
        elif ptype == "shop_stall":
            ctr = prop.get("counter", "#f59e0b")
            sa, sb = prop.get("stripeA", "#ffffff"), prop.get("stripeB", ctr)
            self.box("s-cnt", [4.4 * sc, 1.8 * sc, 1.9 * sc], ctr, (0, 0.9 * sc, 0), g, col)
            self.box("s-top", [4.6 * sc, 0.18 * sc, 2.1 * sc], "#fde7c4", (0, 1.88 * sc, 0), g, col)
            for px, pz in [(-2.05, -0.8), (2.05, -0.8), (-2.05, 0.8), (2.05, 0.8)]:
                self.box("s-post", [0.18 * sc, 2.6 * sc, 0.18 * sc], "#e5e7eb", (px * sc, 3.15 * sc, pz * sc), g, col)
            for i in range(-2, 3):
                self.box("s-awn", [0.96 * sc, 0.32 * sc, 2.5 * sc], sa if i % 2 == 0 else sb, (i * 0.95 * sc, 4.45 * sc, 0.1 * sc), g, col)
            self.sign_board("s-sign", 4.5 * sc, 1.45 * sc, 0.24 * sc, prop.get("text", "SHOP"), prop.get("subtext", ""), prop.get("signBg", ctr), prop.get("signBorder", "#ffffff"), (0, 5.45 * sc, 0.35 * sc), g, col)
            if prop.get("goods") == "bread":
                for i, (bx, bz) in enumerate([(-1.5, 0.2), (-0.9, -0.2), (-0.3, 0.25), (0.3, -0.15)]):
                    lf = self.box("loaf", [0.62 * sc, 0.34 * sc, 0.38 * sc], "#c98a3d" if i % 2 else "#dba35a", (bx * sc, 2.15 * sc, bz * sc), g, col)
                    set_three_rot(lf, 0, 0.3 * i, 0)
            elif prop.get("goods") == "clinic":
                self.box("cr-v", [0.3 * sc, 0.9 * sc, 0.1 * sc], "#ef4444", (-1.3 * sc, 1.0 * sc, 0.96 * sc), g, col, cast=False)
                self.box("cr-h", [0.9 * sc, 0.3 * sc, 0.1 * sc], "#ef4444", (-1.3 * sc, 1.0 * sc, 0.96 * sc), g, col, cast=False)
        elif ptype == "wheelchair_ramp":
            self.box("ramp-plat", [2.6 * sc, 0.72 * sc, 2.8 * sc], "#cbd5e1", (-1.8 * sc, 0.36 * sc, 0), g, col)
            self.box("ramp-curb", [2.65 * sc, 0.1 * sc, 2.85 * sc], "#facc15", (-1.8 * sc, 0.75 * sc, 0), g, col, cast=False)
            sl = self.box("ramp-slope", [2.85 * sc, 0.18 * sc, 2.55 * sc], "#e2e8f0", (0.8 * sc, 0.38 * sc, 0), g, col)
            set_three_rot(sl, 0, 0, -0.26)
            self.box("ramp-strip", [0.35 * sc, 0.06 * sc, 2.55 * sc], "#facc15", (2.15 * sc, 0.05 * sc, 0), g, col, cast=False)
            for rz in (-1.32, 1.32):
                self.box("rp-l", [0.1 * sc, 1.2 * sc, 0.1 * sc], "#475569", (-0.4 * sc, 1.25 * sc, rz * sc), g, col)
                self.box("rp-r", [0.1 * sc, 1.2 * sc, 0.1 * sc], "#475569", (1.9 * sc, 0.65 * sc, rz * sc), g, col)
                rl = self.box("r-bar", [2.6 * sc, 0.1 * sc, 0.1 * sc], "#94a3b8", (0.75 * sc, 1.48 * sc, rz * sc), g, col)
                set_three_rot(rl, 0, 0, -0.26)
            self.cylinder("s-pole", 0.08 * sc, 0.08 * sc, 4.7 * sc, "#64748b", (-1.2 * sc, 2.35 * sc, -1.25 * sc), g, col, 10)
            self.sign_board("r-sign", 2.6 * sc, 1.05 * sc, 0.16 * sc, prop.get("text", "PWD RAMP"), prop.get("subtext", "KEEP CLEAR"), "#0369a1", "#facc15", (-1.2 * sc, 4.75 * sc, -1.25 * sc), g, col)
        elif ptype == "crate_pile":
            crates = []
            for ci, (cx, cy, cz) in enumerate([(-0.62, 0.56, 0.1), (0.62, 0.56, -0.08), (0.0, 1.66, 0.02)]):
                cr = self.empty(f"crate-{ci}", (cx * sc, cy * sc, cz * sc), g, col)
                self.box("cr-b", [1.1 * sc, 1.1 * sc, 1.1 * sc], "#b45309" if ci % 2 == 0 else "#d97706", (0, 0, 0), cr, col)
                self.box("cr-th", [1.14 * sc, 0.16 * sc, 1.14 * sc], "#78350f", (0, 0, 0), cr, col, cast=False)
                self.box("cr-tv", [0.16 * sc, 1.14 * sc, 1.14 * sc], "#78350f", (0, 0, 0), cr, col, cast=False)
                crates.append({"obj": cr, "basePos": [cx * sc, cy * sc, cz * sc], "idx": ci})
            if prop.get("clear"):
                anims.append({"kind": "clear_crates", "crates": crates, "delay": float(prop.get("delay", 0.35)), "dir": float(prop.get("dir", 1.0))})
        elif ptype == "hospital_bed":
            self.box("hb-fr", [3.2 * sc, 0.32 * sc, 2.0 * sc], "#cbd5e1", (0, 0.95 * sc, 0), g, col)
            for lx, lz in [(-1.45, -0.85), (1.45, -0.85), (-1.45, 0.85), (1.45, 0.85)]:
                self.box("hb-lg", [0.16 * sc, 0.95 * sc, 0.16 * sc], "#64748b", (lx * sc, 0.48 * sc, lz * sc), g, col)
            self.box("hb-hd", [0.22 * sc, 1.95 * sc, 2.05 * sc], "#e2e8f0", (-1.58 * sc, 1.65 * sc, 0), g, col)
            self.box("hb-ft", [0.18 * sc, 1.15 * sc, 2.05 * sc], "#e2e8f0", (1.56 * sc, 1.3 * sc, 0), g, col)
            self.box("hb-mt", [3.0 * sc, 0.42 * sc, 1.88 * sc], "#ffffff", (0, 1.3 * sc, 0), g, col)
            self.box("hb-bl", [2.1 * sc, 0.46 * sc, 1.92 * sc], "#38bdf8", (0.42 * sc, 1.32 * sc, 0), g, col)
            self.box("hb-pl", [0.78 * sc, 0.28 * sc, 1.3 * sc], "#f8fafc", (-1.02 * sc, 1.62 * sc, 0), g, col)
            self.cylinder("iv-pole", 0.05 * sc, 0.06 * sc, 4.4 * sc, "#94a3b8", (-2.15 * sc, 2.2 * sc, -0.85 * sc), g, col, 8)
            self.box("iv-base", [0.8 * sc, 0.08 * sc, 0.8 * sc], "#64748b", (-2.15 * sc, 0.06 * sc, -0.85 * sc), g, col)
            self.box("iv-bar", [0.75 * sc, 0.06 * sc, 0.06 * sc], "#94a3b8", (-2.15 * sc, 4.35 * sc, -0.85 * sc), g, col)
            self.box("iv-bag", [0.34 * sc, 0.56 * sc, 0.16 * sc], "#bae6fd", (-1.88 * sc, 3.92 * sc, -0.85 * sc), g, col)
            self.box("mon-st", [0.65 * sc, 2.2 * sc, 0.65 * sc], "#cbd5e1", (2.3 * sc, 1.1 * sc, -0.85 * sc), g, col)
            self.box("mon-bx", [1.15 * sc, 0.9 * sc, 0.42 * sc], "#1e293b", (2.3 * sc, 2.62 * sc, -0.85 * sc), g, col)
            self.plane("mon-sc", 0.98 * sc, 0.68 * sc, self.assets.get_holo_mat("VITALS: OK", ["HR: 78 BPM", "RECOVERY"], "#22c55e", False), (2.3 * sc, 2.62 * sc, -0.62 * sc), g, col, cast=False)
        elif ptype == "speeding_truck":
            if not self.assets.spawn_glb_clone(prop.get("model", "assets/models/town/truck.glb"), 2.2 * sc, (0, 0, 0), 0, parent=g, collection=col):
                self.make_proc_car("#dc2626", (0, 0, 0), 0, g, col)
            for hx in (-0.75 * sc, 0.75 * sc):
                beam = self.mesh_obj("beam", self.assets.get_cone_mesh(0.95 * sc, 12, open_ended=True), self.assets.get_std_mat("#fef08a", alpha=0.32, unlit=True), pos=(hx, 1.1 * sc, 4.4 * sc), scale=(1, 1, 4.2 * sc), parent=g, col=col, cast_shadow=False)
                set_three_rot(beam, -math.pi / 2, 0, 0)
            anims.append({"kind": "speed_truck", "obj": g, "basePos": list(pos), "vx": float(prop.get("vx", 0)), "vz": float(prop.get("vz", 0)), "stopAt": prop.get("stopAt")})
        elif ptype == "emergency_ambulance":
            if not self.assets.spawn_glb_clone("assets/models/town/ambulance.glb", 2.15 * sc, (0, 0, 0), 0, parent=g, collection=col):
                self.make_proc_car("#ffffff", (0, 0, 0), 0, g, col)
            red = self.box("siren-r", [0.62 * sc, 0.28 * sc, 0.45 * sc], "#ff1e42", (-0.45 * sc, 2.75 * sc, 0.75 * sc), g, col, cast=False, unlit=True)
            blue = self.box("siren-b", [0.62 * sc, 0.28 * sc, 0.45 * sc], "#0ea5e9", (0.45 * sc, 2.75 * sc, 0.75 * sc), g, col, cast=False, unlit=True)
            anims.append({"kind": "siren", "red": red, "blue": blue, "obj": g, "basePos": list(pos), "vx": float(prop.get("vx", 0)), "vz": float(prop.get("vz", 0))})
        elif ptype == "floating_taxi":
            res = self.assets.spawn_glb_clone("assets/models/town/taxi.glb", 1.9 * sc, (0, 0, 0), 0, parent=g, collection=col)
            if not res:
                self.make_proc_car("#ffcc29", (0, 0, 0), 0, g, col)
            anims.append({"kind": "float_car", "obj": g, "basePos": list(pos), "baseRot": rot})
        elif ptype == "rain":
            drops = []
            n = int(prop.get("count", 55))
            mat = self.assets.get_std_mat("#bae6fd", alpha=0.72, unlit=True)
            for i in range(n):
                dr = self.box(f"rain-{i}", [0.055, 0.75, 0.055], mat, (0, 6, 0), g, col, cast=False)
                set_three_rot(dr, 0, 0, 0.16)
                drops.append({"obj": dr, "x": ((i * 37) % 100) / 100.0 * 14.0 - 7.0, "z": ((i * 53) % 100) / 100.0 * 10.0 - 5.0, "phase": (i * 0.19) % 1.0})
            anims.append({"kind": "rain", "drops": drops})
        elif ptype == "sparkles":
            bits = []
            n = int(prop.get("count", 16))
            for i in range(n):
                scol = "#ffffff" if i % 3 == 0 else ("#fde047" if i % 3 == 1 else "#67e8f9")
                bits.append(self.box(f"sp-{i}", [0.16 * sc, 0.16 * sc, 0.16 * sc], scol, (0, 0, 0), g, col, cast=False, unlit=True))
            anims.append({"kind": "sparkles", "obj": g, "bits": bits, "delay": float(prop.get("delay", 0)), "radius": float(prop.get("radius", 2.2)) * sc})
        elif ptype == "checkmark":
            ccol = prop.get("color", "#22c55e")
            disc = self.cylinder("chk-disc", 0.9 * sc, 0.9 * sc, 0.14 * sc, ccol, (0, 0, 0), g, col, 24, cast=False, unlit=True)
            set_three_rot(disc, math.pi / 2, 0, 0)
            sb = self.box("chk-s", [0.22 * sc, 0.55 * sc, 0.1 * sc], "#ffffff", (-0.22 * sc, -0.08 * sc, 0.1 * sc), g, col, cast=False, unlit=True)
            set_three_rot(sb, 0, 0, 0.75)
            lb = self.box("chk-l", [0.22 * sc, 1.0 * sc, 0.1 * sc], "#ffffff", (0.18 * sc, 0.06 * sc, 0.1 * sc), g, col, cast=False, unlit=True)
            set_three_rot(lb, 0, 0, -0.62)
            anims.append({"kind": "pop", "obj": g, "delay": float(prop.get("delay", 0)), "baseY": float(pos[1])})
        elif ptype == "paper_stack":
            n = int(prop.get("count", 14))
            for i in range(n):
                sh = self.box(f"p-{i}", [1.1 * sc, 0.16 * sc, 0.8 * sc], "#f8fafc" if i % 3 == 0 else "#e2e8f0", (math.sin(i * 2.3) * 0.06 * sc, (0.08 + i * 0.165) * sc, math.cos(i * 1.7) * 0.05 * sc), g, col)
                set_three_rot(sh, 0, math.sin(i * 1.3) * 0.12, 0)
            if prop.get("shrink"):
                anims.append({"kind": "shrink", "obj": g, "delay": float(prop.get("delay", 0)), "rate": float(prop["shrink"])})
        elif ptype == "flying_papers":
            sheets = []
            n = int(prop.get("count", 10))
            for i in range(n):
                sheets.append(self.box(f"fp-{i}", [0.55 * sc, 0.03 * sc, 0.4 * sc], prop.get("color", "#ffffff"), (0, 0, 0), g, col, cast=False))
            anims.append({"kind": "papers", "obj": g, "sheets": sheets, "delay": float(prop.get("delay", 0)), "spread": float(prop.get("spread", 1)), "rise": float(prop.get("rise", 3.6))})
        elif ptype == "tear_puddle":
            py = max(0.17, float(pos[1]) if pos[1] else 0.17)
            g.location = t2b(pos[0], py, pos[2])
            pud = self.cylinder("puddle", 2.2 * sc, 2.3 * sc, 0.08, "#38bdf8", (0, 0, 0), g, col, 24, cast=False)
            rng = self.mesh_obj("ring", self.assets.get_ring_mesh(1.4 * sc, 1.62 * sc, 28), self.assets.get_std_mat("#e0f2fe", unlit=True), (0, 0.05, 0), (1, 1, 1), g, col, cast_shadow=False)
            anims.append({"kind": "puddle", "puddle": pud, "ring": rng})
        elif ptype == "impact_burst":
            for i in range(10):
                ang = (i / 10.0) * math.pi * 2.0
                sp = self.mesh_obj(f"ib-{i}", self.assets.get_cone_mesh(0.45 * sc, 4), self.assets.get_std_mat("#facc15" if i % 2 == 0 else "#ef4444", unlit=True), (math.cos(ang) * 0.9 * sc, math.sin(ang) * 0.9 * sc, 0), (1, 1, 2.1 * sc), g, col, cast_shadow=False)
                set_three_rot(sp, 0, 0, ang - math.pi / 2)
            self.mesh_obj("ib-core", self.assets.meshes["sphere"], self.assets.get_std_mat("#ffffff", unlit=True), (0, 0, 0), (1.7 * sc, 1.7 * sc, 1.7 * sc), g, col, cast_shadow=False)
            anims.append({"kind": "pop", "obj": g, "delay": float(prop.get("delay", 0)), "baseY": float(pos[1])})
        elif ptype == "door":
            dc = prop.get("color", "#ffcc29")
            self.box("df-l", [0.22 * sc, 3.4 * sc, 0.28 * sc], "#f8fafc", (-1.05 * sc, 1.7 * sc, 0), g, col)
            self.box("df-r", [0.22 * sc, 3.4 * sc, 0.28 * sc], "#f8fafc", (1.05 * sc, 1.7 * sc, 0), g, col)
            self.box("df-t", [2.3 * sc, 0.22 * sc, 0.28 * sc], "#f8fafc", (0, 3.35 * sc, 0), g, col)
            self.box("d-pan", [1.85 * sc, 3.05 * sc, 0.18 * sc], dc, (0, 1.55 * sc, 0.04 * sc), g, col)
            self.box("d-knb", [0.16 * sc, 0.16 * sc, 0.16 * sc], "#facc15", (0.62 * sc, 1.55 * sc, 0.16 * sc), g, col)
            self.sign_board("d-sgn", 2.15 * sc, 0.7 * sc, 0.08 * sc, prop.get("label", "DOOR"), prop.get("destination", "WRONG PLACE"), dc, "#facc15", (0, 4.0 * sc, 0), g, col)
        elif ptype == "chair":
            self.box("ch-s", [1.5 * sc, 0.22 * sc, 1.2 * sc], "#7c3aed", (0, 1.0 * sc, 0), g, col)
            self.box("ch-b", [1.5 * sc, 1.8 * sc, 0.22 * sc], "#a78bfa", (0, 1.85 * sc, -0.5 * sc), g, col)
            for lx, lz in [(-0.55, 0.45), (0.55, 0.45), (-0.55, -0.45), (0.55, -0.45)]:
                self.box("ch-l", [0.16 * sc, 1.0 * sc, 0.16 * sc], "#4c1d95", (lx * sc, 0.5 * sc, lz * sc), g, col)
        elif ptype == "folded_town":
            self.box("tb", [5.6 * sc, 1.4 * sc, 4.1 * sc], "#c08457", (0, 0.7 * sc, 0), g, col)
            self.box("tl", [5.8 * sc, 0.18 * sc, 4.3 * sc], "#f59e0b", (0, 1.48 * sc, 0), g, col)
            for mx, mz, mc in [(-1.7, -1.0, "#ef4444"), (0, 0.2, "#2563eb"), (1.6, -0.8, "#22c55e")]:
                self.box("mb", [0.9 * sc, 2.8 * sc, 0.9 * sc], mc, (mx * sc, 2.9 * sc, mz * sc), g, col)
            self.sign_board("ft-sgn", 3.8 * sc, 0.85 * sc, 0.08 * sc, "TOWN IN A BOX", "DO NOT OPEN", "#7c2d12", "#facc15", (0, 1.7 * sc, 2.08 * sc), g, col)
        elif ptype == "wheelchair_prop":
            self.make_wheelchair_structure(g, prop.get("color", "#0284c7"), col)
            if sc != 1.0:
                g.scale = (sc, sc, sc)
        elif ptype in ("coin", "trophy"):
            cn = self.cylinder("coin", 0.65 * sc, 0.65 * sc, 0.2 * sc, "#ffd60a", (0, 1.2, 0), g, col, 18)
            set_three_rot(cn, math.pi / 2, 0, 0)
        elif ptype == "table":
            self.box("tt", [2.6 * sc, 0.22 * sc, 1.6 * sc], "#8d4f2b", (0, 1.4 * sc, 0), g, col)
            self.box("tl", [0.3 * sc, 1.4 * sc, 0.3 * sc], "#5c331b", (0, 0.7 * sc, 0), g, col)
        elif ptype == "car":
            self.make_proc_car(prop.get("color", "#ffcc29"), (0, 0, 0), 0, g, col)
        else:
            self.box("p-box", [1.1 * sc, 1.1 * sc, 1.1 * sc], prop.get("color", "#ffcc29"), (0, 0.55 * sc, 0), g, col)

        return anims


# ---------------------------------------------------------------------------
# Animation Evaluation (Matches Three.js Renderer Choreography)
# ---------------------------------------------------------------------------

def set_hidden_recursive(obj: bpy.types.Object, hidden: bool) -> None:
    obj.hide_render = hidden
    for ch in obj.children:
        set_hidden_recursive(ch, hidden)


def animate_props(anims: list[dict], local_t: float) -> None:
    for item in anims:
        k = item["kind"]
        if k == "stage_node":
            animate_stage(item, local_t, set_three_rot, t2b)
        elif k.startswith("shadow_"):
            animate_shadow_prop(item, local_t, set_three_rot, t2b)
        elif k == "elevator_doors":
            v = smoothstep(item["delay"], item["delay"] + item["seconds"], local_t)
            op = item["from"] + (item["to"] - item["from"]) * v
            for d in item["doors"]:
                d["obj"].location = t2b(d["side"] * (1.5 + op * 3.1), 3.4, -3.68)
        elif k == "story_door":
            v = smoothstep(item["delay"], item["delay"] + item["seconds"], local_t)
            ang = -(item["from"] + (item["to"] - item["from"]) * v) * math.pi / 2.0
            if item["knock"] and 1.5 < local_t < 2.25:
                ang += math.sin((local_t - 1.5) * 32.0) * 0.035
            set_three_rot(item["hinge"], 0.0, ang, 0.0)
        elif k == "story_water":
            length = 1.0 + min(6.0, local_t * 1.8)
            item["obj"].scale = (3.0, length, 0.06)
            item["obj"].location = t2b(1.7, 0.05, -2.4 + length / 2.0)
        elif k == "dispense_can":
            lt = local_t - item["delay"]
            set_hidden_recursive(item["obj"], lt < 0)
            if lt >= 0:
                prog = clamp(lt / 0.35, 0.0, 1.0)
                y = 1.55 - prog * 0.68 + abs(math.sin(prog * math.pi * 1.5)) * 0.10 * (1.0 - prog)
                item["obj"].location = t2b(-0.30, y, 1.12)
                set_three_rot(item["obj"], 0.18 * (1.0 - prog), local_t * 2.5, 0.0)
        elif k == "puddle":
            grow = 1.0 + min(0.28, local_t * 0.08)
            item["puddle"].scale = (grow, grow, 0.08)
            rip = 0.75 + ((local_t * 0.7) % 0.6)
            item["ring"].scale = (rip, rip, 1.0)
        elif k == "float_car":
            bp = item["basePos"]
            item["obj"].location = t2b(bp[0] + local_t * 1.35, bp[1] + 0.18 + math.sin(local_t * 5.2) * 0.18, bp[2])
            set_three_rot(item["obj"], math.cos(local_t * 3.7) * 0.09, item["baseRot"] + math.sin(local_t * 1.8) * 0.22, math.sin(local_t * 4.3) * 0.14)
        elif k == "holo":
            lt = local_t - item["delay"]
            set_hidden_recursive(item["obj"], lt < 0)
            if lt >= 0:
                pop = (0.4 + (lt / 0.3) * 0.75) if lt < 0.3 else (1.15 - min(0.15, (lt - 0.3) * 0.75))
                s = max(0.05, pop)
                item["obj"].scale = (s, s, s)
                cur = item["obj"].location
                item["obj"].location = (cur.x, cur.y, item["baseY"] + math.sin(local_t * 2.2 + item["phase"]) * 0.12)
        elif k == "shrink":
            lt = max(0.0, local_t - item["delay"])
            sy = max(0.04, 1.0 - lt * item["rate"])
            item["obj"].scale = (1.0, 1.0, sy)
        elif k == "papers":
            lt = local_t - item["delay"]
            set_hidden_recursive(item["obj"], lt < 0)
            n = len(item["sheets"])
            for i, sh in enumerate(item["sheets"]):
                cyc = ((max(0.0, lt) * 0.9) + i / n) % 1.0
                ang = i * 2.39996
                sh.location = t2b(math.cos(ang) * cyc * 1.6 * item["spread"], cyc * item["rise"], math.sin(ang) * cyc * 0.9 * item["spread"])
                set_three_rot(sh, cyc * 5 + i, cyc * 3, cyc * 4)
        elif k == "pop":
            lt = local_t - item["delay"]
            set_hidden_recursive(item["obj"], lt < 0)
            if lt >= 0:
                s = max(0.05, (lt / 0.25) * 1.25 if lt < 0.25 else 1.25 - min(0.25, (lt - 0.25) * 1.2))
                item["obj"].scale = (s, s, s)
                cur = item["obj"].location
                item["obj"].location = (cur.x, cur.y, item["baseY"] + math.sin(local_t * 3.0) * 0.08)
                set_three_rot(item["obj"], 0.0, math.sin(local_t * 2.0) * 0.25, 0.0)
        elif k == "sparkles":
            lt = local_t - item["delay"]
            set_hidden_recursive(item["obj"], lt < 0)
            n = len(item["bits"])
            for i, bit in enumerate(item["bits"]):
                a = (i / n) * math.pi * 2.0 + local_t * 0.9
                r = item["radius"] * (0.75 + 0.25 * math.sin(local_t * 2.0 + i))
                bit.location = t2b(math.cos(a) * r, math.sin(i * 1.7 + local_t * 1.6) * 1.1, math.sin(a) * r * 0.45)
                set_three_rot(bit, local_t * 3 + i, local_t * 2, 0)
        elif k == "clear_crates":
            lt = max(0.0, local_t - item["delay"])
            prog = min(1.0, lt * 0.9)
            for cr in item["crates"]:
                sp = (cr["idx"] + 1) * 1.25 * item["dir"]
                bp = cr["basePos"]
                cr["obj"].location = t2b(bp[0] + sp * prog, bp[1] + math.sin(prog * math.pi) * 0.9, bp[2] - prog * 1.4)
                set_three_rot(cr["obj"], 0, prog * (1.1 if cr["idx"] % 2 == 0 else -0.9), 0)
                sc = max(0.05, 1.0 - max(0.0, prog - 0.55) * 2.1)
                cr["obj"].scale = (sc, sc, sc)
        elif k == "speed_truck":
            dt = min(local_t, float(item["stopAt"])) if item["stopAt"] is not None else local_t
            bp = item["basePos"]
            item["obj"].location = t2b(bp[0] + item["vx"] * dt, bp[1] + abs(math.sin(local_t * 16.0)) * 0.04, bp[2] + item["vz"] * dt)
        elif k == "siren":
            bp = item["basePos"]
            item["obj"].location = t2b(bp[0] + item["vx"] * local_t, bp[1] + abs(math.sin(local_t * 10.0)) * 0.03, bp[2] + item["vz"] * local_t)
        elif k == "rain":
            for d in item["drops"]:
                cyc = (local_t * 2.1 + d["phase"]) % 1.0
                d["obj"].location = t2b(d["x"] - cyc * 1.8, 12.0 - cyc * 12.2, d["z"])


def animate_actor(actor: dict, idx: int, local_t: float, in_space: bool, in_interior: bool, env: str) -> None:
    s = actor["spec"]
    anim = s.get("animation", "idle")
    speed = 9.5 if anim == "run" else (8.5 if anim == "cry" else 5.4)
    wave = math.sin(local_t * speed + idx * 0.7)
    raw_pos = s.get("position", [0, 0, 0])
    ground_floor = 0.14 if (not in_space and not in_interior and env != "story") else (0.14 if env == "story" and raw_pos[1] > 0 else 0.0)
    base_y = float(raw_pos[1]) if in_space else max(ground_floor, float(raw_pos[1] or ground_floor))
    px, py, pz = float(raw_pos[0] or 0.0), base_y, float(raw_pos[2] or 0.0)
    root_rot_y = float(s.get("rotation", 0.0))
    root_rot_x = root_rot_z = 0.0

    la = [0.0, 0.0, 0.0]
    ra = [0.0, 0.0, 0.0]
    ll = [0.0, 0.0, 0.0]
    rl = [0.0, 0.0, 0.0]
    hd = [0.0, 0.0, 0.0]

    is_glb = bool(actor.get("isGLB"))
    is_wc = bool(actor.get("isWheelchair"))
    has_cr = bool(actor.get("hasCrutches"))
    glb_arm_up = 2.5 if is_glb else -2.5

    if actor.get("tearDrops"):
        oy = 4.10 if is_wc else 4.72
        for di, drop in enumerate(actor["tearDrops"]):
            side = -1.0 if di % 2 == 0 else 1.0
            cyc = (local_t * 1.9 + di * 0.17) % 1.0
            drop.location = t2b(side * (0.48 + cyc * 1.65), oy + cyc * 0.95 - cyc * cyc * 4.8, 0.68 + cyc * 0.55)
            set_three_rot(drop, cyc * 4, cyc * 3, 0)

    if anim == 'story_push_wedge':
        # The planted right foot moves with the wedge; the left foot shuffles.
        ll[0]=.28*math.sin(local_t*6)
        rl[0]=0
        la[0],ra[0]=-.25,-.25
    elif anim == "pedal":
        ll[0], rl[0] = .7 + .4 * wave, .7 - .4 * wave
        la[0], ra[0] = .65, .65
    elif anim == "scroll":
        ra[0], la[0], la[2], hd[0] = -1.15, -1.15, 0.6 + math.sin(local_t * 7.0) * 0.035, 0.25
    elif anim == "suppress":
        ra[0], ra[2], hd[2] = -1.65, 0.35, math.sin(local_t * 9.0) * 0.025
    elif anim == "apologize":
        hd[0] = 0.28 + math.sin(local_t * 3.2) * 0.08
        hd[1] = math.sin(local_t * 1.9) * 0.14
        la[0] = -0.35 + math.sin(local_t * 3.4) * 0.16
        ra[0] = -0.35 - math.sin(local_t * 3.4) * 0.16
        la[2], ra[2] = 0.18, -0.18
        root_rot_x = 0.10 + math.sin(local_t * 2.2) * 0.04
        root_rot_z = math.sin(local_t * 1.7 + idx) * 0.04
    elif anim == "speak":
        # Fluid, lively storytelling posture: expressive gesturing arms, natural head nods/turns, torso weight shift
        gest = math.sin(local_t * 4.4 + idx)
        gest2 = math.sin(local_t * 2.6 + idx * 1.3)
        hd[0] = math.sin(local_t * 5.2 + idx) * 0.10
        hd[1] = math.sin(local_t * 2.1 + idx) * 0.18
        hd[2] = math.sin(local_t * 2.9) * 0.07
        la[0] = -0.58 + gest * 0.34
        ra[0] = -0.52 - gest2 * 0.32
        la[2] = -0.22 - abs(gest) * 0.18
        ra[2] = 0.22 + abs(gest2) * 0.18
        root_rot_x = 0.05 + math.sin(local_t * 2.4) * 0.04
        root_rot_y += math.sin(local_t * 1.8 + idx) * 0.12
        root_rot_z = math.sin(local_t * 2.1 + idx) * 0.05
        ll[0], rl[0] = math.sin(local_t * 2.1) * 0.08, -math.sin(local_t * 2.1) * 0.08
        py = base_y + abs(math.sin(local_t * 4.2 + idx)) * 0.045
    elif anim == "dynamic_talk":
        # Extra-energetic conversational motion with emphatic alternating hands & leaning weight shifts
        g1 = math.sin(local_t * 5.8 + idx)
        g2 = math.cos(local_t * 3.7 + idx)
        hd[0] = 0.04 + math.sin(local_t * 6.5) * 0.12
        hd[1] = math.sin(local_t * 2.8 + idx) * 0.26
        hd[2] = math.sin(local_t * 3.5) * 0.10
        la[0] = -0.95 + g1 * 0.48
        ra[0] = -0.85 + g2 * 0.45
        la[2] = -0.35 - max(0.0, g1) * 0.28
        ra[2] = 0.35 + max(0.0, g2) * 0.28
        root_rot_x = 0.08 + math.sin(local_t * 3.2) * 0.06
        root_rot_y += math.sin(local_t * 2.4 + idx) * 0.18
        root_rot_z = math.sin(local_t * 2.8 + idx) * 0.08
        ll[0], rl[0] = g2 * 0.14, -g2 * 0.14
        py = base_y + abs(g1) * 0.06
    elif anim == "hero_fly":
        # Dynamic soaring superhero flight: banked turns, forward pitch, fist raised ahead, trailing legs
        hover = math.sin(local_t * 3.8 + idx)
        bank = math.sin(local_t * 2.1 + idx)
        py = base_y + 1.6 + hover * 0.42
        root_rot_x = 0.62 + math.sin(local_t * 2.7) * 0.10
        root_rot_z = bank * 0.24
        root_rot_y += bank * 0.14
        ra[0] = -2.65 + hover * 0.14
        ra[2] = 0.16
        la[0] = -0.55 - hover * 0.18
        la[2] = -0.45
        ll[0] = 0.38 + math.sin(local_t * 4.5) * 0.14
        rl[0] = 0.18 - math.sin(local_t * 4.5) * 0.14
        hd[0] = -0.42 + hover * 0.06
        hd[1] = bank * 0.18
    elif anim == "combat_fight":
        # Energetic martial/superhero brawl: alternating jab-cross punches, bob-and-weave, torso snap
        cyc = local_t * 8.2 + idx * 1.1
        p1 = math.sin(cyc)
        p2 = math.sin(cyc + math.pi)
        bob = abs(math.sin(cyc * 0.5))
        la[0] = -1.15 - max(0.0, p1) * 0.85
        ra[0] = -1.15 - max(0.0, p2) * 0.85
        la[2] = -0.25 - max(0.0, p1) * 0.25
        ra[2] = 0.25 + max(0.0, p2) * 0.25
        root_rot_y += p1 * 0.38
        root_rot_x = 0.16 + bob * 0.10
        root_rot_z = p1 * 0.10
        ll[0] = 0.32 + p1 * 0.28
        rl[0] = -0.28 - p1 * 0.28
        hd[1] = -p1 * 0.22
        hd[0] = 0.06
        py = base_y + bob * 0.16
    elif anim == "energy_blast":
        # Charge-up lean back -> double-arm repulsor/magic blast thrust with recoil vibration
        u = clamp(local_t / max(0.01, float(s.get("_scene_duration", 3.0))), 0.0, 1.0)
        charge = smoothstep(0.0, 0.35, u)
        fire = smoothstep(0.32, 0.52, u)
        vib = math.sin(local_t * 36.0) * 0.05 * fire
        root_rot_x = -0.18 * charge + 0.30 * fire
        root_rot_z = vib
        la[0] = -0.7 * charge - 0.95 * fire + vib
        ra[0] = -0.7 * charge - 0.95 * fire - vib
        la[2] = -0.65 * charge + 0.45 * fire
        ra[2] = 0.65 * charge - 0.45 * fire
        ll[0], rl[0] = 0.28 * fire, -0.32 * fire
        hd[0] = -0.12 * charge + 0.10 * fire
        py = base_y + 0.10 * math.sin(local_t * 6.0) * charge
    elif anim == "hammer_swing":
        # Big overhead superhero hammer/shield/sword swing with windup and follow-through
        u = (local_t * 0.85) % 1.0
        wind = math.sin(u * math.pi * 2.0)
        ra[0] = -1.65 - wind * 1.15
        ra[2] = 0.35 + wind * 0.28
        la[0] = -0.65 + wind * 0.35
        la[2] = -0.35
        root_rot_y += wind * 0.48
        root_rot_x = 0.12 + max(0.0, -wind) * 0.22
        ll[0], rl[0] = 0.25 * wind, -0.25 * wind
        hd[1] = -wind * 0.25
        py = base_y + abs(wind) * 0.12
    elif anim == "hero_pose":
        # Powerful alive superhero stance: wide footing, scanning head, chest heave, ready-arm flex
        sw = math.sin(local_t * 2.4 + idx)
        la[0] = -0.45 + sw * 0.18
        ra[0] = -0.85 - sw * 0.22
        la[2], ra[2] = -0.32 - abs(sw) * 0.10, 0.36 + abs(sw) * 0.12
        ll[0], rl[0] = 0.18, -0.18
        root_rot_x = 0.08 + sw * 0.03
        root_rot_y += math.sin(local_t * 1.4 + idx) * 0.16
        root_rot_z = sw * 0.05
        hd[1] = math.sin(local_t * 1.9 + idx) * 0.32
        hd[0] = -0.06 + math.sin(local_t * 3.1) * 0.05
        py = base_y + abs(sw) * 0.05
    elif anim == "dramatic_reveal":
        # Sweeping arms wide open with confident step & heroic head lift
        u = clamp(local_t / max(0.01, float(s.get("_scene_duration", 3.0))), 0.0, 1.0)
        op = smoothstep(0.08, 0.65, u)
        sw = math.sin(local_t * 3.0)
        la[0], ra[0] = -0.75 * op + sw * 0.10, -0.75 * op - sw * 0.10
        la[2], ra[2] = -1.35 * op - sw * 0.12, 1.35 * op + sw * 0.12
        root_rot_x = -0.10 * op
        root_rot_y += math.sin(local_t * 2.0) * 0.14
        hd[0] = -0.15 * op + sw * 0.05
        ll[0], rl[0] = 0.20 * op, -0.20 * op
        py = base_y + op * 0.08 + abs(sw) * 0.03
    elif anim == "sneak":
        # Crouched stealth creep with scanning head and sneaky arm balance
        st = math.sin(local_t * 5.2 + idx)
        py = base_y - 0.12 + abs(st) * 0.07
        root_rot_x = 0.30 + abs(st) * 0.06
        root_rot_z = st * 0.08
        la[0] = -0.75 + st * 0.38
        ra[0] = -0.75 - st * 0.38
        la[2], ra[2] = -0.35, 0.35
        ll[0], rl[0] = -st * 0.55, st * 0.55
        hd[0] = -0.22
        hd[1] = math.sin(local_t * 3.2) * 0.42
    elif anim == "shock_recoil":
        # Sudden dramatic jolt backward, hands flying up defensively
        u = clamp(local_t / max(0.01, float(s.get("_scene_duration", 3.0))), 0.0, 1.0)
        jolt = smoothstep(0.05, 0.30, u)
        trem = math.sin(local_t * 16.0) * 0.06
        root_rot_x = -0.22 * jolt + trem
        root_rot_z = math.sin(local_t * 7.0) * 0.08 * jolt
        la[0] = -1.85 * jolt + trem * 2.0
        ra[0] = -1.85 * jolt - trem * 2.0
        la[2], ra[2] = -0.45 * jolt, 0.45 * jolt
        hd[0] = -0.18 * jolt
        hd[1] = math.sin(local_t * 6.5) * 0.22 * jolt
        ll[0], rl[0] = -0.24 * jolt, 0.24 * jolt
        py = base_y + max(0.0, math.sin(min(1.0, u * 3.0) * math.pi)) * 0.35
    elif anim == "sit_talk":
        # Seated animated conversation (not frozen!)
        g = math.sin(local_t * 4.6 + idx)
        py = base_y - 0.55 + abs(g) * 0.02
        ll[0], rl[0] = 1.35, 1.35
        la[0] = -0.75 + g * 0.36
        ra[0] = -0.68 - math.cos(local_t * 3.5 + idx) * 0.34
        la[2], ra[2] = -0.22, 0.22
        hd[0] = math.sin(local_t * 4.2) * 0.10
        hd[1] = math.sin(local_t * 2.2 + idx) * 0.22
        root_rot_x = 0.06 + math.sin(local_t * 2.4) * 0.05
        root_rot_z = math.sin(local_t * 2.0) * 0.05
    elif anim == "hold_door":
        ra[2], ra[0] = -0.3, 0.8
    elif anim == "yawn":
        hd[0] = -0.25 + math.sin(local_t * 2.2) * 0.08
        ra[0], ra[2] = -1.65, 0.45
        la[0] = -0.25
        py = base_y + math.sin(local_t * 1.8) * 0.04
    elif anim == "drink":
        ra[0] = -2.1 + math.sin(local_t * 4.5) * 0.14
        ra[2] = 0.42
        hd[0] = -0.22
        la[0] = -0.15
    elif anim == "carry":
        la[0], ra[0] = -1.05, -1.05
        la[2], ra[2] = 0.24, -0.24
        if s.get("motion"):
            ll[0], rl[0] = -wave * 0.48, wave * 0.48
            py = base_y + abs(math.sin(local_t * speed)) * 0.08
        else:
            py = base_y + math.sin(local_t * 4.0) * 0.04
            hd[0] = 0.16
    elif anim == "shiver":
        trem = math.sin(local_t * 26.0) * 0.09
        la[0], ra[0] = -0.85, -0.85
        la[2], ra[2] = -0.62, 0.62
        hd[1] = trem
        root_rot_z = trem * 0.35
    elif anim == "inspect":
        sw = math.sin(local_t * 3.2 + idx)
        ra[0] = -1.25 + sw * 0.28
        ra[2] = 0.18 + sw * 0.12
        la[0] = -0.35 - sw * 0.16
        hd[0] = 0.14 + math.sin(local_t * 2.5) * 0.08
        hd[1] = math.sin(local_t * 2.0 + idx) * 0.26
        root_rot_x = 0.12 + math.sin(local_t * 2.4) * 0.04
        root_rot_y += math.sin(local_t * 1.6 + idx) * 0.14
        py = base_y + abs(sw) * 0.035
    elif anim in ('story_sit','story_sit_sleep'):
        py=base_y-.55
        ll[0],rl[0]=1.35,1.35
        la[0],ra[0]=.6,.6
        hd[0]=.32 if anim=='story_sit_sleep' else .03
        if anim=='story_sit_sleep':hd[2]=math.sin(local_t*1.2)*.035
    elif anim == 'story_trip':
        progress=smoothstep(.2,1.1,local_t)
        py=base_y+.35*progress
        root_rot_x=progress*math.pi/2
        la[0],ra[0]=.5+progress,.5+progress
        ll[0],rl[0]=-.2*(1-progress),.2*(1-progress)
    elif anim == 'story_stumble':
        wobble=max(0,math.sin(min(1,local_t/1.2)*math.pi))
        root_rot_x=wobble*.45
        la[0],ra[0]=.6+wobble,.6+wobble
        ll[0],rl[0]=-.25*wobble,.25*wobble
    elif anim in ('story_reach','story_inspect','story_point'):
        la[0],ra[0]=-.9,-.9
        hd[0]=.1
        if anim=='story_inspect':ra[0]=-1.2
        if anim=='story_point':la[0]=-.1;ra[0]=-1.35
    elif anim == "bench_sleep":
        root_rot_x = 0.0
        root_rot_y = 0.0
        root_rot_z = math.pi / 2.0
        px, py, pz = -1.15, 2.24 + math.sin(local_t * 1.8) * 0.02, -1.68
        la[0], la[2] = -0.35, 1.75
        ra[0], ra[2] = -0.35, -0.45
        ll[0], rl[0] = -0.32, -0.22
        hd[2] = 0.08
    elif anim in ("walk", "run"):
        amp = 0.95 if anim == "run" else 0.56
        direction = float(s.get("moveDirection", 1.0))
        mspd = float(s.get("speed", 2.1 if anim == "run" else 1.05))
        if is_wc:
            la[0] = -0.35 + wave * 0.45
            ra[0] = -0.35 + wave * 0.45
            if actor.get("wheelL"):
                set_three_rot(actor["wheelL"], local_t * 3.4 * direction, 0, 0)
                set_three_rot(actor["wheelR"], local_t * 3.4 * direction, 0, 0)
        else:
            la[0], ra[0] = wave * amp, -wave * amp
            ll[0], rl[0] = -wave * amp, wave * amp
            py = base_y + abs(math.sin(local_t * speed)) * (0.18 if anim == "run" else 0.08)
        if s.get("moveAxis") == "z":
            pz += local_t * mspd * direction
        else:
            px += local_t * mspd * direction
    elif anim == "roll":
        direction = float(s.get("moveDirection", 1.0))
        mspd = float(s.get("speed", 1.45))
        la[0] = -0.3 + math.sin(local_t * 6.5) * 0.42
        ra[0] = -0.3 + math.sin(local_t * 6.5) * 0.42
        if actor.get("wheelL"):
            set_three_rot(actor["wheelL"], local_t * 3.6 * abs(direction), 0, 0)
            set_three_rot(actor["wheelR"], local_t * 3.6 * abs(direction), 0, 0)
        if s.get("moveAxis") == "z":
            pz += local_t * mspd * direction
        else:
            px += local_t * mspd * direction
    elif anim == "laugh":
        ra[0], ra[2] = -1.28 + math.sin(local_t * 11.0) * 0.12, (-0.22 if is_glb else 0.22)
        la[0], la[2] = -0.78, (-0.42 if is_glb else 0.42)
        hd[0], hd[2] = -0.22 + math.sin(local_t * 14.0) * 0.14, math.sin(local_t * 9.0) * 0.12
        py = base_y + abs(math.sin(local_t * 11.0)) * 0.16
    elif anim == "jump":
        jd = float(s.get("jumpDuration", 0.95))
        cyc = (local_t % jd) / jd
        py = base_y + max(0.0, math.sin(cyc * math.pi)) * 1.95
        la[2], ra[2], ll[0], rl[0] = glb_arm_up, -glb_arm_up, -0.25, 0.25
    elif anim == "panic":
        if has_cr:
            la[0], ra[0], hd[2] = -0.18 + wave * 0.14, -0.18 - wave * 0.14, wave * 0.22
            root_rot_y += wave * 0.08
        else:
            la[2], ra[2], hd[2] = glb_arm_up + wave * 0.35, -glb_arm_up - wave * 0.35, wave * 0.18
            if not is_wc:
                ll[0], rl[0] = wave * 0.45, -wave * 0.45
                py = base_y + abs(wave) * 0.14
                root_rot_y += wave * 0.15
    elif anim == "cry":
        if has_cr:
            la[0], ra[0] = -0.28 + wave * 0.08, -0.28 - wave * 0.08
            hd[0], hd[2] = 0.15 + math.sin(local_t * 10.0) * 0.1, wave * 0.2
        else:
            la[0], ra[0] = -2.15 + wave * 0.25, -2.15 - wave * 0.25
            la[2], ra[2] = (0.45 if is_glb else -0.45), (-0.45 if is_glb else 0.45)
            if not is_wc:
                ll[0], rl[0] = wave * 0.3, -wave * 0.3
                py = base_y + abs(wave) * 0.12
            hd[0], hd[2] = -0.22 + math.sin(local_t * 10.0) * 0.1, wave * 0.22
    elif anim == "refuse":
        la[0], ra[0] = -1.2, -1.2
        la[2], ra[2] = (-0.55 if is_glb else 0.55), (0.55 if is_glb else -0.55)
        hd[1] = math.sin(local_t * 11.0) * 0.38
    elif anim == "type":
        la[0] = -0.85 + math.sin(local_t * 17.0) * 0.09
        ra[0] = -0.85 + math.sin(local_t * 17.0 + math.pi) * 0.09
        hd[0] = 0.1 + math.sin(local_t * 1.6) * 0.03
        hd[1] = math.sin(local_t * 0.9) * 0.06
    elif anim == "cheer":
        if has_cr:
            la[0], ra[0] = -0.15 + wave * 0.12, -0.15 - wave * 0.12
            py = base_y + abs(math.sin(local_t * 5.0 + idx)) * 0.14
            hd[2] = wave * 0.1
        else:
            la[2], ra[2], hd[2] = glb_arm_up + wave * 0.22, -glb_arm_up - wave * 0.22, wave * 0.08
            if not is_wc:
                py = base_y + abs(math.sin(local_t * 6.0 + idx)) * 0.32
    elif anim == "wave":
        up = -2.5 if is_glb else 2.5
        if has_cr:
            ra[0], hd[2] = -0.35 + math.sin(local_t * 6.0) * 0.12, math.sin(local_t * 3.0) * 0.08
        else:
            ra[2] = up + math.sin(local_t * 9.0) * 0.35
            la[0], hd[2] = math.sin(local_t * 2.0) * 0.06, math.sin(local_t * 3.0) * 0.06
    elif anim == "offer":
        if has_cr:
            la[0], ra[0], hd[2] = -0.12, -1.05 + math.sin(local_t * 3.0) * 0.06, 0.08
        else:
            la[0] = -0.95 + math.sin(local_t * 3.0) * 0.06
            ra[0] = -0.95 - math.sin(local_t * 3.0) * 0.06
            hd[0], hd[2] = 0.12, 0.12
    elif anim == "fall":
        dd = 0.75
        if local_t < dd:
            k = local_t / dd
            py = base_y + (1.0 - k * k) * 6.5
            root_rot_z = math.sin(local_t * 14.0) * 0.35
            la[2], ra[2] = glb_arm_up + wave * 0.5, -glb_arm_up - wave * 0.5
            ll[0], rl[0] = wave * 0.8, -wave * 0.8
        else:
            bounce = math.exp(-(local_t - dd) * 6.0) * abs(math.sin((local_t - dd) * 12.0)) * 0.6
            py = max(0.45, base_y + bounce)
            root_rot_x = -(math.pi / 2.0) * min(1.0, (local_t - dd) * 5.0)
    elif anim == "point":
        sw = math.sin(local_t * 4.8 + idx)
        ra[0] = -1.42 + sw * 0.22
        ra[2] = (-0.24 if is_glb else 0.24) + sw * 0.10
        la[0] = -0.32 - sw * 0.18
        la[2] = -0.16
        hd[0] = math.sin(local_t * 4.0) * 0.08
        hd[1] = math.sin(local_t * 2.3 + idx) * 0.16
        hd[2] = sw * 0.07
        root_rot_x = 0.09 + sw * 0.04
        root_rot_y += math.sin(local_t * 2.2) * 0.10
        py = base_y + abs(sw) * 0.04
    elif anim == "spin":
        root_rot_y += local_t * 5.6
        la[2], ra[2] = (1.45 if is_glb else -1.45), (-1.45 if is_glb else 1.45)
    elif anim == "launch":
        py = base_y + local_t * local_t * 6.8
        root_rot_z = local_t * 4.0
        la[2], ra[2] = glb_arm_up, -glb_arm_up
    elif anim == "hair_fix":
        # Raise screen-left arm (leftArm at -X) up to brush/fix orange hair cleanly
        blend = smoothstep(0.0, 0.35, local_t)
        la[0] = -2.25 * blend + math.sin(local_t * 4.5) * 0.14 * blend
        la[2] = -0.38 * blend - math.sin(local_t * 3.8) * 0.08 * blend
        ra[0] = math.sin(local_t * 1.8) * 0.05
        hd[0] = 0.05 * blend
        hd[2] = 0.05 * blend + math.sin(local_t * 2.2) * 0.03
        py = base_y + math.sin(local_t * 2.0 + idx) * 0.02
    elif anim == "selfie_wave":
        # Right arm (+X) holds selfie camera forward; left arm (-X, closer to center) gestures/waves warmly
        ra[0], ra[2] = -0.95, -0.22
        la[0] = -1.52 + math.sin(local_t * 5.2) * 0.14
        la[2] = 0.30 + math.sin(local_t * 7.5) * 0.22
        hd[0] = math.sin(local_t * 6.0) * 0.05
        hd[1] = -0.06 + math.sin(local_t * 2.4) * 0.05
        py = base_y + math.sin(local_t * 2.8) * 0.025
    elif anim == "selfie_point":
        # Right arm (+X) holds selfie camera; left arm (-X) gestures toward Kerwin while looking left
        ra[0], ra[2] = -0.95, -0.22
        la[0] = -1.62 + math.sin(local_t * 4.0) * 0.08
        la[1] = -0.35
        la[2] = 0.42 + math.sin(local_t * 5.5) * 0.10
        hd[1] = 0.28 * smoothstep(0.0, 0.3, local_t)
        hd[0] = -0.04
        py = base_y + math.sin(local_t * 2.6) * 0.02
    elif anim == "wheelchair_dance":
        # Seated rhythmic performance: keep the torso anchored in the chair,
        # animate the arms and head, and give the wheels a small beat-driven
        # rock so the wheelchair reads as part of the dance.
        t = local_t + float(s.get("danceOffset", 0))
        beat = t * 2.1
        snapped = math.sin(math.floor(beat * 3) / 3 * math.pi)
        hand_wave = math.sin(t * 5.2)
        la[0] = -0.72 - hand_wave * 0.42 - max(0, snapped) * 0.24
        ra[0] = -0.72 + hand_wave * 0.42 - max(0, -snapped) * 0.24
        la[2] = -0.24 - hand_wave * 0.16
        ra[2] = 0.24 + hand_wave * 0.16
        hd[0] = snapped * 0.06
        hd[1] = snapped * 0.12
        root_rot_z = snapped * 0.035
        py = base_y + abs(snapped) * 0.018
        if actor.get("wheelL"):
            set_three_rot(actor["wheelL"], math.sin(t * 2.1) * 0.05, 0, 0)
            set_three_rot(actor["wheelR"], math.sin(t * 2.1) * 0.05, 0, 0)
    elif anim == "robot_dance":
        # Deliberate held poses, shoulder isolations, side turns and mechanical steps.
        t = local_t + float(s.get("danceOffset", 0))
        beat = t * 2.1
        snapped = math.sin(math.floor(beat * 3) / 3 * math.pi)
        step = math.sin(beat * math.pi)
        mode = s.get("danceMode", "pose")
        if mode == "approach":
            k = smoothstep(0, 15, local_t)
            pz += 7.8 * k
            px += 0.24 * snapped
            ll[0], rl[0] = -step * 0.28, step * 0.28
            la[0], ra[0] = step * 0.26, -step * 0.26
            la[2], ra[2] = -0.08, 0.08
            root_rot_y += snapped * 0.12
            py += abs(step) * 0.055
        else:
            px += snapped * 0.22
            root_rot_y += (0.80 if t < 2 else (-0.25 if t < 6 else (1.10 if t < 11 else 0.30))) + snapped * 0.13
            root_rot_z = snapped * 0.055
            la[0], ra[0] = -0.25 - max(0, snapped) * 0.32, -0.25 - max(0, -snapped) * 0.32
            la[2], ra[2] = -0.30 - max(0, snapped) * 0.20, 0.30 + max(0, -snapped) * 0.20
            ll[0], rl[0] = -step * 0.10, step * 0.10
            py += abs(step) * 0.025
        hd[1] = -root_rot_y * 0.6
        hd[0] = snapped * 0.045
    elif anim == "chill_nod":
        la[0] = math.sin(local_t * 1.8) * 0.04
        ra[0] = -math.sin(local_t * 1.8) * 0.04
        hd[0] = 0.14 * math.sin(clamp(local_t * 3.8, 0.0, math.pi))
        hd[1] = float(s.get("headYaw", 0.0))
        py = base_y + math.sin(local_t * 2.2 + idx) * 0.02
    else:
        # Lively organic idle: natural breathing, head glance, subtle arm sway & torso weight shift
        br = math.sin(local_t * 2.6 + idx)
        sw = math.sin(local_t * 1.7 + idx * 1.4)
        py = base_y + abs(br) * 0.045
        la[0] = -0.14 + math.sin(local_t * 2.4 + idx) * 0.18
        ra[0] = -0.14 - math.sin(local_t * 2.4 + idx) * 0.18
        la[2], ra[2] = -0.10 - abs(sw) * 0.06, 0.10 + abs(sw) * 0.06
        hd[0] = br * 0.06
        hd[1] = sw * 0.22
        hd[2] = math.sin(local_t * 2.1) * 0.05
        root_rot_y += sw * 0.10
        root_rot_z = sw * 0.045
        ll[0], rl[0] = sw * 0.06, -sw * 0.06

    if s.get("motion"):
        m = s["motion"]
        mt = clamp((local_t - float(m.get("delay", 0.0))) / max(1e-4, float(m["seconds"])), 0.0, 1.0)
        sm = mt * mt * (3.0 - 2.0 * mt)
        f, to = m["from"], m["to"]
        px, py, pz = [f[k] + (to[k] - f[k]) * sm for k in range(3)]
        # Add subtle stride bounce when moving on ground unless flying/tripping
        if anim not in ("hero_fly", "story_trip", "bench_sleep", "fall", "launch") and 0.01 < mt < 0.99:
            py += abs(math.sin(local_t * 7.5 + idx)) * 0.09
            if anim not in ("walk", "run", "sneak", "combat_fight"):
                st_m = math.sin(local_t * 7.5 + idx)
                ll[0] += -st_m * 0.42
                rl[0] += st_m * 0.42

    if s.get("keyframes"):
        kfs = s["keyframes"]
        u = clamp(local_t / max(0.001, float(s.get("_scene_duration", 1.0))), 0.0, 1.0)
        ka, kb = kfs[0], kfs[-1]
        for j in range(len(kfs) - 1):
            if float(kfs[j]["t"]) <= u <= float(kfs[j + 1]["t"]):
                ka, kb = kfs[j], kfs[j + 1]
                break
        kv = smoothstep(float(ka["t"]), float(kb["t"]), u) if float(kb["t"]) > float(ka["t"]) else 1.0
        if "pos" in ka and "pos" in kb:
            pa, pb = ka["pos"], kb["pos"]
            px = pa[0] + (pb[0] - pa[0]) * kv
            py = (pa[1] + (pb[1] - pa[1]) * kv) + (py - base_y)
            pz = pa[2] + (pb[2] - pa[2]) * kv
            dist = math.hypot(pb[0] - pa[0], pb[2] - pa[2])
            if dist > 0.25 and 0.02 < kv < 0.98 and anim not in ("hero_fly", "story_trip"):
                st_k = math.sin(local_t * 8.0 + idx)
                ll[0], rl[0] = -st_k * 0.52, st_k * 0.52
                py += abs(st_k) * 0.09
        if "rot" in ka and "rot" in kb:
            root_rot_y = float(ka["rot"]) + (float(kb["rot"]) - float(ka["rot"])) * kv

    if s.get("lookAtX") is not None:
        hd[1] = float(s["lookAtX"])
        hd[0] = 0.18 if anim == "apologize" else 0.0

    actor["root"].location = t2b(px, py, pz)
    set_three_rot(actor["root"], root_rot_x, root_rot_y, root_rot_z)
    set_three_rot(actor["leftArm"], *la)
    set_three_rot(actor["rightArm"], *ra)
    set_three_rot(actor["leftLeg"], *ll)
    set_three_rot(actor["rightLeg"], *rl)
    set_three_rot(actor["head"], *hd)
    # Explicit world-space hand contacts: solve the block arm direction and
    # length from its shoulder, rather than hoping a stock pose meets a prop.
    for side in ('left','right'):
        arm=actor[side+'Arm'];arm.scale=(1,1,1)
        target=s.get('hand_targets',{}).get(side)
        if target is None:continue
        if isinstance(target,dict):
            u=clamp(local_t/max(.001,float(s['_scene_duration'])),0,1)
            if 'arc' in target:
                arc=target['arc'];v=smoothstep(target.get('start',.15),target.get('end',.8),u)
                angle=arc['from']+(arc['to']-arc['from'])*v;pivot=arc['pivot'];r=arc['radius']
                target=[pivot[0]-r*math.sin(angle),pivot[1]+r*math.cos(angle),pivot[2]]
            elif 'keys' in target:
                keys=target['keys'];a,b=keys[0],keys[-1]
                for j in range(len(keys)-1):
                    if keys[j][0]<=u<=keys[j+1][0]:a,b=keys[j],keys[j+1];break
                v=smoothstep(a[0],b[0],u)
                target=[x+(y-x)*v for x,y in zip(a[1],b[1])]
            else:
                v=smoothstep(target.get('start',.15),target.get('end',.8),u)
                target=[x+(y-x)*v for x,y in zip(target['from'],target['to'])]
        world=t2b_vec(target)-actor['root'].location
        local=actor['root'].rotation_euler.to_matrix().inverted()@world
        local/=float(s.get('scale',1))
        direction=local-arm.location
        arm.rotation_mode='QUATERNION'
        arm.rotation_quaternion=direction.to_track_quat('-Z','Y')
        arm.scale=(1,1,direction.length/1.52)


PRESETS = {
    "wideTown": {"p": [2.8, 8.2, 17.5], "t": [0, 3.0, -1.5], "fov": 45},
    "wide_town": {"p": [2.8, 8.2, 17.5], "t": [0, 3.0, -1.5], "fov": 45},
    "street": {"p": [3.6, 5.0, 12.2], "t": [0, 3.1, 0], "fov": 41},
    "medium_follow": {"p": [3.4, 4.9, 11.8], "t": [0, 3.1, 0], "fov": 41, "follow": True},
    "lowAngle": {"p": [3.4, 2.2, 8.8], "t": [0, 3.6, 0], "fov": 46},
    "low_angle": {"p": [3.4, 2.2, 8.8], "t": [0, 3.6, 0], "fov": 46},
    "closeUp": {"p": [1.8, 4.6, 7.2], "t": [0, 4.1, 0], "fov": 36},
    "closeup_face": {"p": [1.6, 4.6, 6.9], "t": [0, 4.2, 0], "fov": 36},
    "dramaticZoom": {"p": [3.2, 4.8, 10.2], "t": [0, 3.6, 0], "fov": 37, "zoomCurve": True},
    "dramatic_zoom": {"p": [3.2, 4.8, 10.2], "t": [0, 3.6, 0], "fov": 37, "zoomCurve": True},
    "shake": {"p": [3.0, 4.5, 9.8], "t": [0, 3.4, 0], "fov": 40, "defaultShake": 0.75},
    "overhead": {"p": [0.1, 24.0, 9.0], "t": [0, 0, -1], "fov": 47},
    "interior": {"p": [0, 4.8, 9.2], "t": [0, 3.1, -0.5], "fov": 42},
    "space": {"p": [0, 4.5, 13], "t": [0, 2.5, 0], "fov": 43},
}


def setup_world_and_lights() -> tuple[bpy.types.Object, bpy.types.World]:
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1080
    scene.render.resolution_y = 1920
    scene.render.resolution_percentage = 100
    scene.eevee.use_raytracing = True
    scene.eevee.ray_tracing_options.resolution_scale = "2"
    scene.eevee.ray_tracing_options.use_denoise = True
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = 0.2

    # Compositor subtle cinema Bloom glare
    comp_tree = bpy.data.node_groups.new("BlockClipComp", "CompositorNodeTree")
    scene.compositing_node_group = comp_tree
    comp_tree.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    rl = comp_tree.nodes.new("CompositorNodeRLayers")
    glare = comp_tree.nodes.new("CompositorNodeGlare")
    glare.inputs["Type"].default_value = "Bloom"
    glare.inputs["Threshold"].default_value = 1.15
    glare.inputs["Strength"].default_value = 0.22
    glare.inputs["Size"].default_value = 6
    comp_out = comp_tree.nodes.new("NodeGroupOutput")
    comp_tree.links.new(rl.outputs["Image"], glare.inputs["Image"])
    comp_tree.links.new(glare.outputs["Image"], comp_out.inputs["Image"])

    world = bpy.data.worlds.new("TownWorld")
    scene.world = world
    if not world.use_nodes:
        world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = hex_to_rgba("#6fd6ff")
    bg.inputs["Strength"].default_value = 0.45
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # 3-Point Cinema Lighting: Warm Key + Cool Sky Fill + Edge Rim Light
    sun_data = bpy.data.lights.new("SunKey", type="SUN")
    sun_data.energy = 2.6
    sun_data.color = (1.0, 0.95, 0.86)
    sun_data.angle = math.radians(4.5)
    sun = bpy.data.objects.new("SunKey", sun_data)
    scene.collection.objects.link(sun)
    sun.location = t2b(12, 22, 16)
    sun.rotation_mode = "QUATERNION"
    sun.rotation_quaternion = (t2b_vec((0, 0, 0)) - sun.location).to_track_quat("-Z", "Y")

    fill_data = bpy.data.lights.new("CoolFill", type="SUN")
    fill_data.energy = 0.75
    fill_data.color = (0.72, 0.88, 1.0)
    fill_data.use_shadow = False
    fill = bpy.data.objects.new("CoolFill", fill_data)
    scene.collection.objects.link(fill)
    fill.location = t2b(-14, 12, 14)
    fill.rotation_mode = "QUATERNION"
    fill.rotation_quaternion = (t2b_vec((0, 0, 0)) - fill.location).to_track_quat("-Z", "Y")

    rim_data = bpy.data.lights.new("RimLight", type="AREA")
    rim_data.energy = 520.0
    rim_data.color = (0.85, 0.94, 1.0)
    rim_data.size = 6.0
    rim = bpy.data.objects.new("RimLight", rim_data)
    scene.collection.objects.link(rim)
    rim.location = t2b(-4.5, 9.0, -7.5)
    rim.rotation_mode = "QUATERNION"
    rim.rotation_quaternion = (t2b_vec((0, 3.5, 0)) - rim.location).to_track_quat("-Z", "Y")

    cam_data = bpy.data.cameras.new("MainCamera")
    cam_data.sensor_fit = "VERTICAL"
    cam_data.sensor_height = 24.0
    cam_data.clip_start = 0.1
    cam_data.clip_end = 220.0
    cam_data.dof.use_dof = True
    cam_data.dof.aperture_fstop = 4.5
    cam = bpy.data.objects.new("MainCamera", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    return cam, world, sun, fill, rim


def main() -> None:
    args = parse_args()
    plan = json.loads(Path(args.scene).read_text(encoding="utf-8"))
    tex_dir = Path(args.tex_dir)

    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)

    root_col = bpy.context.scene.collection
    assets = AssetStore(tex_dir, root_col)
    builder = SceneBuilder(assets)
    cam, world, sun, fill, rim = setup_world_and_lights()
    bg_node = world.node_tree.nodes.get("Background")

    scenes_data = plan.get("scenes", [])
    lazy=bool(plan.get('lazyScenes'))
    if lazy and all(s.get('environment')=='story' for s in scenes_data):
        def empty_layer(name):
            col=bpy.data.collections.new(name);root_col.children.link(col);return col
        town_col,interior_col,space_col=[empty_layer(n) for n in ('TownLayer','InteriorLayer','SpaceLayer')]
        moving_cars=[];interior_furniture=[]
    else:
        town_col, moving_cars = builder.build_town()
        interior_col, interior_furniture = builder.build_interior()
        space_col = builder.build_space()

    def compile_scene(s_idx):
        s_data=scenes_data[s_idx]
        sc_col = bpy.data.collections.new(f"Scene_{s_idx:02d}")
        root_col.children.link(sc_col)
        actors = [builder.make_actor(dict(a,_scene_duration=float(s_data['duration'])), sc_col) for a in s_data.get("actors", [])]
        prop_anims: list[dict] = []
        for p_idx, p in enumerate(s_data.get("props", [])):
            if p.get('type') == 'story_stage':
                p = dict(p, _scene_duration=float(s_data['duration']))
            prop_anims.extend(builder.build_prop(p, p_idx, sc_col))
        sc_col.hide_render = True
        return {
            "data": s_data,
            "col": sc_col,
            "actors": actors,
            "prop_anims": prop_anims,
        }

    compiled_scenes=[dict(data=s,col=None,actors=[],prop_anims=[]) for s in scenes_data]
    if not lazy:
        compiled_scenes=[compile_scene(i) for i in range(len(scenes_data))]

    def activate_scene(idx):
        if compiled_scenes[idx]['col'] is not None:return
        for item in compiled_scenes:
            col=item['col']
            if col is None:continue
            for obj in list(col.objects):
                mesh=obj.data if obj.type=='MESH' else None
                bpy.data.objects.remove(obj,do_unlink=True)
                if mesh is not None and mesh.users==0:bpy.data.meshes.remove(mesh)
            bpy.data.collections.remove(col)
            item.update(col=None,actors=[],prop_anims=[])
        compiled_scenes[idx]=compile_scene(idx)

    fps = int(args.fps)
    duration = float(args.duration) if args.duration > 0 else float(plan.get("duration", 30.0))

    def apply_time(t: float) -> None:
        idx = next((i for i, s in enumerate(scenes_data) if s["start"] <= t < s["start"] + s["duration"]), max(0, len(scenes_data) - 1))
        if lazy:activate_scene(idx)
        cur = compiled_scenes[idx]
        s_data = cur["data"]
        env = s_data.get("environment") or ("space" if s_data.get("camera") == "space" else ("interior" if s_data.get("camera") == "interior" else "town"))
        in_space = env == "space"
        in_interior = env == "interior"
        local_t = max(0.0, t - float(s_data["start"]))

        town_col.hide_render = in_space or in_interior or env == "story"
        interior_col.hide_render = not in_interior
        space_col.hide_render = not in_space
        if in_interior:
            has_hosp = any(pr.get("type") == "hospital_bed" for pr in s_data.get("props", []))
            hide_furn = has_hosp or bool(s_data.get("hideInteriorFurniture"))
            for fobj in interior_furniture:
                fobj.hide_render = hide_furn

        for si, item in enumerate(compiled_scenes):
            if item['col'] is not None:item["col"].hide_render = (si != idx)

        default_bg = "#050824" if in_space else ("#fff0d6" if in_interior else (plan.get("background") or "#6fd6ff"))
        bg_hex = s_data.get("background") or default_bg
        if bg_node:
            bg_node.inputs["Color"].default_value = hex_to_rgba(bg_hex)
            bg_node.inputs["Strength"].default_value = float(s_data.get("bgStrength", 0.45))

        sun.data.energy = float(s_data.get("sunEnergy", 2.6))
        sun.data.color = hex_to_rgba(s_data.get("sunColor", "#fff2db"))[:3]
        if s_data.get("sunPos"):
            sp = s_data["sunPos"]
            sun.location = t2b(sp[0], sp[1], sp[2])
        else:
            sun.location = t2b(12, 22, 16)
        sun.rotation_quaternion = (t2b_vec((0, 0, 0)) - sun.location).to_track_quat("-Z", "Y")
        fill.data.energy = float(s_data.get("fillEnergy", 0.75))
        rim.data.energy = float(s_data.get("rimEnergy", 520.0))

        for mc in moving_cars:
            nx = ((mc["baseX"] + t * mc["speed"] + 24.0) % 48.0) - 24.0
            mc["obj"].location = t2b(nx, 0.14, -10.8)

        animate_props(cur["prop_anims"], local_t)
        for a_idx, actor in enumerate(cur["actors"]):
            animate_actor(actor, a_idx, local_t, in_space, in_interior, env)

        # Camera
        preset = PRESETS.get(s_data.get("camera", "wide_town"), PRESETS["wideTown"])
        cp = list(s_data.get("cameraPosition") or preset["p"])
        ct = list(s_data.get("cameraTarget") or preset["t"])
        if s_data.get("cameraEndPosition"):
            ce = s_data["cameraEndPosition"]
            dur_s = max(0.1, float(s_data.get("duration", 1.0)))
            kcam = smoothstep(0.0, dur_s, local_t)
            cp = [cp[i] + (ce[i] - cp[i]) * kcam for i in range(3)]
        if s_data.get("cameraEndTarget"):
            te = s_data["cameraEndTarget"]
            dur_s = max(0.1, float(s_data.get("duration", 1.0)))
            kcam = smoothstep(0.0, dur_s, local_t)
            ct = [ct[i] + (te[i] - ct[i]) * kcam for i in range(3)]
        if s_data.get("handheld"):
            cp[0] += math.sin(t * 1.9) * 0.055 + math.sin(t * 4.7) * 0.018
            cp[1] += math.cos(t * 2.3) * 0.045 + math.cos(t * 5.1) * 0.015
            ct[0] += math.sin(t * 1.5 + 0.8) * 0.035
            ct[1] += math.cos(t * 2.1 + 0.4) * 0.030
        if preset.get("follow") and cur["actors"] and not s_data.get("cameraTarget"):
            first_x = cur["actors"][0]["root"].location.x
            ct[0] = first_x * 0.75
            cp[0] += first_x * 0.55

        raw_shake = float(s_data.get("shake", preset.get("defaultShake", 0.0)) or 0.0)
        shake = raw_shake * (0.55 + 0.45 * abs(math.sin(local_t * math.pi * 2.0)))
        def hsh(n: int) -> float:
            return math.sin(n * 91.7 + local_t * 53.1)

        cam_pos = t2b_vec((cp[0] + hsh(1) * shake * 0.24, cp[1] + hsh(2) * shake * 0.18, cp[2] + hsh(3) * shake * 0.24))
        target_pos = t2b_vec(ct)
        cam.location = cam_pos
        cam.rotation_mode = "QUATERNION"
        cam.rotation_quaternion = (target_pos - cam_pos).to_track_quat("-Z", "Y")
        cam.data.dof.focus_distance = max(1.0, (target_pos - cam_pos).length)
        base_fov = float(s_data.get("fov") or preset["fov"])
        fov = base_fov / float(s_data.get("zoom") or 1.0)
        if preset.get("zoomCurve"):
            fov /= 1.0 + min(0.32, local_t * 0.16)
        cam.data.angle = math.radians(fov)

    bscene = bpy.context.scene
    if args.preview_scale != 100:
        if not args.times or not 10 <= args.preview_scale <= 100:
            raise ValueError('--preview-scale is only allowed for still previews (10-100)')
        bscene.render.resolution_percentage = args.preview_scale
    bscene.eevee.taa_render_samples = args.samples
    bscene.render.fps = fps

    if args.times:
        bscene.render.image_settings.media_type = "IMAGE"
        bscene.render.image_settings.file_format = "PNG"
        for tok in args.times.split(","):
            t = float(tok.strip())
            apply_time(t)
            out_file = f"{args.out_prefix}-{tok.strip()}.png"
            Path(out_file).parent.mkdir(parents=True, exist_ok=True)
            bscene.render.filepath = out_file
            bpy.ops.render.render(write_still=True)
            print(out_file, flush=True)
    else:
        if not args.output:
            raise RuntimeError("--output or --times is required")
        out_path = Path(args.output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        frame_count = max(1, round(duration * fps))
        bscene.frame_start = 1
        bscene.frame_end = frame_count
        bscene.render.image_settings.media_type = "VIDEO"
        bscene.render.image_settings.file_format = "FFMPEG"
        bscene.render.ffmpeg.format = "MPEG4"
        bscene.render.ffmpeg.codec = "H264"
        bscene.render.ffmpeg.constant_rate_factor = "HIGH"
        bscene.render.ffmpeg.ffmpeg_preset = "GOOD"
        bscene.render.filepath = str(out_path)

        def on_frame_change(scn, depsgraph=None):
            t = args.start_time+(scn.frame_current - 1) / float(fps)
            apply_time(t)

        bpy.app.handlers.frame_change_pre.clear()
        bpy.app.handlers.frame_change_pre.append(on_frame_change)
        apply_time(args.start_time)
        bpy.ops.render.render(animation=True)
        print(f"Blender rendered {frame_count} frames to {out_path}", flush=True)


if __name__ == "__main__":
    main()
