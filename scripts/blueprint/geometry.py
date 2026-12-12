import numpy as np


class Mesh:
    def __init__(self, verts=None, faces=None, colors=None):
        self.verts = np.zeros((0, 3)) if verts is None else np.asarray(verts, float).reshape(-1, 3)
        self.faces = [tuple(int(i) for i in f) for f in (faces or [])]
        self.colors = list(colors) if colors is not None else [None] * len(self.faces)

    def Copy(self):
        return Mesh(self.verts.copy(), list(self.faces), list(self.colors))

    def Translate(self, x=0.0, y=0.0, z=0.0):
        out = self.Copy()
        out.verts = out.verts + np.array([x, y, z], float)
        return out

    def Rotate(self, axis, degrees, about=(0.0, 0.0, 0.0)):
        a = np.radians(degrees)
        c, s = np.cos(a), np.sin(a)
        rot = {
            "x": [[1, 0, 0], [0, c, -s], [0, s, c]],
            "y": [[c, 0, s], [0, 1, 0], [-s, 0, c]],
            "z": [[c, -s, 0], [s, c, 0], [0, 0, 1]],
        }[axis]
        about = np.asarray(about, float)
        out = self.Copy()
        out.verts = (out.verts - about) @ np.array(rot).T + about
        return out

    def Scale(self, sx, sy=None, sz=None, about=(0.0, 0.0, 0.0)):
        sy = sx if sy is None else sy
        sz = sx if sz is None else sz
        about = np.asarray(about, float)
        out = self.Copy()
        out.verts = (out.verts - about) * np.array([sx, sy, sz]) + about
        if sx * sy * sz < 0:
            out.faces = [tuple(reversed(f)) for f in out.faces]
        return out

    def Mirrored(self, axis="y"):
        k = {"x": 0, "y": 1, "z": 2}[axis]
        factors = [1.0, 1.0, 1.0]
        factors[k] = -1.0
        return self.Scale(*factors)

    def Symmetric(self, axis="y"):
        return self + self.Mirrored(axis)

    def __add__(self, other):
        offset = len(self.verts)
        return Mesh(
            np.vstack([self.verts, other.verts]),
            self.faces + [tuple(i + offset for i in f) for f in other.faces],
            self.colors + list(other.colors),
        )

    def Bounds(self):
        return self.verts.min(axis=0), self.verts.max(axis=0)

    def FaceNormals(self):
        normals = np.zeros((len(self.faces), 3))
        areas = np.zeros(len(self.faces))
        for fi, face in enumerate(self.faces):
            pts = self.verts[list(face)]
            nxt = np.roll(pts, -1, axis=0)
            n = np.array(
                [
                    np.sum((pts[:, 1] - nxt[:, 1]) * (pts[:, 2] + nxt[:, 2])),
                    np.sum((pts[:, 2] - nxt[:, 2]) * (pts[:, 0] + nxt[:, 0])),
                    np.sum((pts[:, 0] - nxt[:, 0]) * (pts[:, 1] + nxt[:, 1])),
                ]
            )
            length = np.linalg.norm(n)
            areas[fi] = 0.5 * length
            normals[fi] = n / length if length > 1e-9 else (0.0, 0.0, 1.0)
        return normals, areas

    def SignedVolume(self):
        total = 0.0
        for face in self.faces:
            p0 = self.verts[face[0]]
            for i in range(1, len(face) - 1):
                total += np.dot(p0, np.cross(self.verts[face[i]], self.verts[face[i + 1]])) / 6.0
        return total

    def Orient(self):
        if self.SignedVolume() < 0:
            self.faces = [tuple(reversed(f)) for f in self.faces]
        return self

    def Paint(self, predicate, color):
        out = self.Copy()
        normals, _ = out.FaceNormals()
        for fi, face in enumerate(out.faces):
            centroid = out.verts[list(face)].mean(axis=0)
            if predicate(centroid, normals[fi]):
                out.colors[fi] = tuple(color)
        return out

    def WeldIds(self, tolerance=0.01):
        keys = {}
        ids = np.zeros(len(self.verts), int)
        for i, v in enumerate(np.round(self.verts / tolerance).astype(np.int64)):
            ids[i] = keys.setdefault(tuple(v), len(keys))
        return ids
