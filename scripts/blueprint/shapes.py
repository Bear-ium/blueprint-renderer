import numpy as np

from .geometry import Mesh


def _Basis(direction):
    d = np.asarray(direction, float)
    d = d / np.linalg.norm(d)
    helper = np.array([0.0, 0.0, 1.0]) if abs(d[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
    u = np.cross(helper, d)
    u /= np.linalg.norm(u)
    v = np.cross(d, u)
    return u, v, d


def Ring(x, y0, y1, z0, z1, chamfer=0.0, chamfer_y=None, chamfer_z=None, top_split=None):
    """Octagonal cross-section in the plane X=x. top_split adds two points on the top edge (10 points total) so a centre stripe can be painted."""
    cy = chamfer if chamfer_y is None else chamfer_y
    cz = chamfer if chamfer_z is None else chamfer_z
    cy = max(0.0, min(cy, (y1 - y0) / 2))
    cz = max(0.0, min(cz, (z1 - z0) / 2))
    top = [(x, y1 - cy, z1)]
    if top_split is not None:
        mid = (y0 + y1) / 2
        top += [(x, mid + top_split, z1), (x, mid - top_split, z1)]
    top.append((x, y0 + cy, z1))
    pts = [(x, y0 + cy, z0), (x, y1 - cy, z0), (x, y1, z0 + cz), (x, y1, z1 - cz)] + top + [(x, y0, z1 - cz), (x, y0, z0 + cz)]
    return np.array(pts, float)


def Loft(rings, cap_start=True, cap_end=True):
    rings = [np.asarray(r, float) for r in rings]
    n = len(rings[0])
    verts = np.vstack(rings)
    faces = []
    for r in range(len(rings) - 1):
        a, b = r * n, (r + 1) * n
        for j in range(n):
            k = (j + 1) % n
            faces.append((a + j, a + k, b + k, b + j))
    if cap_start:
        faces.append(tuple(reversed(range(n))))
    if cap_end:
        last = (len(rings) - 1) * n
        faces.append(tuple(range(last, last + n)))
    return Mesh(verts, faces).Orient()


def BoxMinMax(x0, x1, y0, y1, z0, z1):
    return Loft([Ring(x0, y0, y1, z0, z1), Ring(x1, y0, y1, z0, z1)])


def Box(center, size):
    cx, cy, cz = center
    sx, sy, sz = size
    return BoxMinMax(cx - sx / 2, cx + sx / 2, cy - sy / 2, cy + sy / 2, cz - sz / 2, cz + sz / 2)


def Lathe(profile, sides=12, axis="z", center=(0.0, 0.0, 0.0), phase_degrees=0.0):
    profile = [(float(r), float(h)) for r, h in profile]
    angles = np.radians(phase_degrees) + np.linspace(0, 2 * np.pi, sides, endpoint=False)
    verts = []
    index = []
    for r, h in profile:
        if r <= 1e-6:
            index.append([len(verts)] * sides)
            verts.append((0.0, 0.0, h))
        else:
            index.append(list(range(len(verts), len(verts) + sides)))
            verts.extend((r * np.cos(a), r * np.sin(a), h) for a in angles)
    faces = []
    for i in range(len(profile) - 1):
        a, b = index[i], index[i + 1]
        for j in range(sides):
            k = (j + 1) % sides
            quad = [a[j], a[k], b[k], b[j]]
            dedup = [q for n, q in enumerate(quad) if q != quad[n - 1]]
            if len(dedup) >= 3:
                faces.append(tuple(dedup))
    for ring_i in (0, len(profile) - 1):
        if profile[ring_i][0] > 1e-6:
            faces.append(tuple(index[ring_i]))
    mesh = Mesh(np.array(verts), faces).Orient()
    if axis == "x":
        mesh = mesh.Rotate("y", 90)
    elif axis == "y":
        mesh = mesh.Rotate("x", -90)
    return mesh.Translate(*center)


def Cylinder(center, radius, length, axis="y", sides=12, radius_end=None):
    r1 = radius if radius_end is None else radius_end
    return Lathe([(radius, -length / 2), (r1, length / 2)], sides, axis, center)


def Sphere(center, radius, sides=10, rings=5):
    profile = [(0.0, -radius)]
    for i in range(1, rings):
        t = -np.pi / 2 + np.pi * i / rings
        profile.append((radius * np.cos(t), radius * np.sin(t)))
    profile.append((0.0, radius))
    return Lathe(profile, sides, "z", center)


def Rod(p0, p1, radius, sides=4):
    p0 = np.asarray(p0, float)
    p1 = np.asarray(p1, float)
    u, v, d = _Basis(p1 - p0)
    angles = np.radians(45) + np.linspace(0, 2 * np.pi, sides, endpoint=False)
    ring = [radius * (np.cos(a) * u + np.sin(a) * v) for a in angles]
    return Loft([np.array([p0 + r for r in ring]), np.array([p1 + r for r in ring])])


def Extrude(points, plane="xy", start=0.0, end=1.0):
    pts = np.asarray(points, float)
    n = len(pts)

    def Lift(coords, w):
        if plane == "xy":
            return (coords[0], coords[1], w)
        if plane == "xz":
            return (coords[0], w, coords[1])
        return (w, coords[0], coords[1])

    verts = [Lift(p, start) for p in pts] + [Lift(p, end) for p in pts]
    faces = [(j, (j + 1) % n, n + (j + 1) % n, n + j) for j in range(n)]
    faces.append(tuple(reversed(range(n))))
    faces.append(tuple(range(n, 2 * n)))
    return Mesh(np.array(verts), faces).Orient()


def Wheel(center, radius, width, axis="y", sides=12):
    r, w = radius, width
    profile = [
        (0, -0.30 * w), (0.30 * r, -0.30 * w), (0.34 * r, -0.42 * w), (0.60 * r, -0.42 * w),
        (0.64 * r, -0.50 * w), (0.90 * r, -0.50 * w), (r, -0.40 * w), (r, 0.40 * w),
        (0.90 * r, 0.50 * w), (0.64 * r, 0.50 * w), (0.60 * r, 0.42 * w), (0.34 * r, 0.42 * w),
        (0.30 * r, 0.30 * w), (0, 0.30 * w),
    ]
    return Lathe(profile, sides, axis, center)
