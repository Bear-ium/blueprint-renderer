import numpy as np


class Part:
    def __init__(self, name, mesh, hero, color, gloss, shading, triangulate):
        self.name = name
        self.mesh = mesh
        self.hero = hero
        self.color = tuple(color)
        self.gloss = gloss
        self.shading = shading
        self.triangulate = triangulate


class Scene:
    """Container for a model. Convention: +X forward, +Y left, +Z up, ground at the lowest Z, units in mm."""

    def __init__(self, title="OBJECT", units="mm", rows=None, decimals=0, shadow=True):
        self.shadow = shadow
        self.title = title
        self.units = units
        self.rows = rows
        self.decimals = decimals
        self.parts = []
        self.notes = []
        self.decals = []

    def Add(self, name, mesh, hero=False, color=None, gloss=0.45, shading="flat", triangulate=True):
        if color is None:
            color = (0.85, 0.08, 0.08) if hero else (0.62, 0.64, 0.68)
        self.parts.append(Part(name, mesh, hero, color, gloss, shading, triangulate))
        return self

    def Note(self, point, text, dx=60, dy=-60, view="main"):
        self.notes.append((np.asarray(point, float), text, dx, dy, view))
        return self

    def Decal(self, text, origin, u_axis, v_axis, height, color=(1, 1, 1)):
        self.decals.append((text, np.asarray(origin, float), np.asarray(u_axis, float), np.asarray(v_axis, float), height, color))
        return self

    def AllVerts(self):
        return np.vstack([p.mesh.verts for p in self.parts])

    def Bounds(self):
        v = self.AllVerts()
        return v.min(axis=0), v.max(axis=0)

    def Render(self, path, width=2560, height=1440, azimuth=38, elevation=24, fov=26, views=("front", "top", "side"), layout="auto", seed=3, mode="blueprint"):
        from .render import RenderScene

        return RenderScene(self, path, width, height, azimuth, elevation, fov, views, layout, seed, mode)
