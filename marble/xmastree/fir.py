"""A real, decorated Christmas fir for any Blender scene (2026-12-13, user: "we gotta have a shit
ton of detail for all of the things in the video … the tree … needs to be extremely high
definition"). Used by marble/musicbox/scene/build_scene.py (background tree) and meant for
marble/xmastree/build_tree.py.

Poly Haven fir_sapling_medium (CC0, scanned-looking fir, 4k textures, ~0.5-0.8 M vertices per
variant) from ~/models/ph/fir_sapling_medium/. Variants a/b/c; joining two rotated variants gives
a fuller, living-room Christmas tree than one natural (sparse) fir.
"""
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

WSL = r"\\wsl.localhost\Ubuntu\home\lm1"
TREE_BLEND = WSL + r"\models\ph\fir_sapling_medium\fir_sapling_medium_4k.blend"


def load_fir(scene, variants=("a", "b"), height=1.8, location=(0, 0, 0), rotation_deg=0.0):
    """Append the variants, stand each on its trunk foot at the origin, scale to `height`, turn the
    extra variants around the trunk so their branches fill each other's gaps, join them."""
    names = [f"fir_sapling_medium_{v}_LOD0" for v in variants]
    with bpy.data.libraries.load(TREE_BLEND, link=False) as (src, dst):
        dst.objects = names
    obs = []
    for i, ob in enumerate(dst.objects):
        scene.collection.objects.link(ob)
        me = ob.data
        co = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
        zmin, zmax = co[:, 2].min(), co[:, 2].max()
        foot = co[co[:, 2] < zmin + 0.02 * (zmax - zmin)].mean(axis=0)
        me.transform(Matrix.Translation((-foot[0], -foot[1], -zmin)))
        me.transform(Matrix.Scale(height / (zmax - zmin), 4))
        me.transform(Matrix.Rotation(math.radians(rotation_deg) + i * 2.2, 4, "Z"))
        ob.location = (0, 0, 0)
        obs.append(ob)
    if len(obs) > 1:
        for ob in bpy.context.view_layer.objects:
            ob.select_set(False)
        for ob in obs:
            ob.select_set(True)
        bpy.context.view_layer.objects.active = obs[0]
        with bpy.context.temp_override(active_object=obs[0], selected_editable_objects=obs, selected_objects=obs):
            bpy.ops.object.join()
    tree = obs[0]
    tree.name = "Christmas Fir"
    tree.location = location
    bpy.context.view_layer.update()       # refresh matrix_world: decorations are placed with it
    # (without this the first try hung every ornament around the scene origin, i.e. the music box)
    return tree


class Foliage:
    """Where the needles really are: outer-surface sampling that skips the transparent parts of
    the needle cards (twig alpha texture sampled at each point's UV)."""

    def __init__(self, tree):
        self.tree = tree
        me = self.me = tree.data
        co = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", co)
        self.co = co.reshape(-1, 3)
        self.r_xy = np.hypot(self.co[:, 0], self.co[:, 1])
        self.twig_idx = {i for i, m in enumerate(me.materials) if m and "twig" in m.name}
        uv = np.empty(len(me.loops) * 3, np.float32)            # asset stores UVs as FLOAT_VECTOR "UVMap"
        me.attributes["UVMap"].data.foreach_get("vector", uv)
        self.uv = uv.reshape(-1, 3)[:, :2]
        img = next(i for i in bpy.data.images if "twigs_alpha" in i.name)
        if img.size[0] != 1024:
            img.scale(1024, 1024)
        self.alpha = np.array(img.pixels[:], np.float32).reshape(1024, 1024, -1)[:, :, 0]
        self.twig_faces = [p.index for p in me.polygons if p.material_index in self.twig_idx]

    def radius_at(self, z):
        band = np.abs(self.co[:, 2] - z) < 0.05
        return float(np.percentile(self.r_xy[band], 95)) if band.sum() > 50 else 0.05

    def solid(self, face_index, point):
        poly = self.me.polygons[face_index]
        if poly.material_index not in self.twig_idx:
            return True
        loops = list(poly.loop_indices)
        pts = [Vector(self.co[self.me.loops[li].vertex_index]) for li in loops]
        for k in range(1, len(pts) - 1):
            a, b, c = pts[0], pts[k], pts[k + 1]
            v0, v1, v2 = b - a, c - a, point - a
            d00, d01, d11, d20, d21 = v0.dot(v0), v0.dot(v1), v1.dot(v1), v2.dot(v0), v2.dot(v1)
            den = d00 * d11 - d01 * d01
            if abs(den) < 1e-14:
                continue
            v = (d11 * d20 - d01 * d21) / den
            w = (d00 * d21 - d01 * d20) / den
            u = 1 - v - w
            if min(u, v, w) >= -0.02:
                uvp = u * self.uv[loops[0]] + v * self.uv[loops[k]] + w * self.uv[loops[k + 1]]
                return self.alpha[int((uvp[1] % 1) * 1023), int((uvp[0] % 1) * 1023)] > 0.5
        return False

    def surface_points(self, n, rng, outer=0.72, top_margin=0.10, keep=lambda p: True, max_tries=60000):
        """n points (world space) on real needles on the outside of the foliage."""
        height = float(self.co[:, 2].max())
        out = []
        for _ in range(max_tries):
            if len(out) >= n:
                break
            poly = self.me.polygons[rng.choice(self.twig_faces)]
            c = Vector(poly.center)
            if c.z > height - top_margin or math.hypot(c.x, c.y) < outer * self.radius_at(c.z):
                continue
            # pick a random point on the card, not its centre, then check the needles are there
            vs = [Vector(self.co[v]) for v in poly.vertices]
            wts = [rng.random() for _ in vs]
            p = sum((v * (w / sum(wts)) for v, w in zip(vs, wts)), Vector())
            if not self.solid(poly.index, p):
                continue
            pw = self.tree.matrix_world @ p
            if keep(pw):
                out.append(pw)
        return out


def decorate(tree, link, sphere, rng, bulb_mats, orn_mats, n_bulbs=400, n_orns=60, star_mat=None,
             keep=lambda p: True):
    """Fairy lights and glass ornaments on the real needles, a star on top. `link(ob)` puts an
    object in the scene, `sphere(name, r, loc, mat, seg)` makes a ball (the caller's helpers)."""
    fol = Foliage(tree)
    for p in fol.surface_points(n_bulbs, rng, outer=0.70, keep=keep):
        sphere("Fairy Light", 0.0055, p, rng.choice(bulb_mats), 10)
    height = float(fol.co[:, 2].max())
    for p in fol.surface_points(n_orns, rng, outer=0.78, top_margin=0.28, keep=keep):
        r = rng.uniform(0.024, 0.034) * (1.0 + 0.4 * (1 - (p.z - tree.location.z) / height))
        sphere("Ornament", r, p - Vector((0, 0, r + 0.008)), rng.choice(orn_mats), 32)
    return fol, height
