import math

import cv2
import numpy as np

try:
    import cairo
except ImportError:
    import cairocffi as cairo

BG_EDGE = np.array([5, 34, 100]) / 255.0
BG_CENTRE = np.array([18, 76, 172]) / 255.0
GRID = (0.62, 0.78, 1.0)
FONT_CANDIDATES = ("Roboto", "Liberation Sans", "DejaVu Sans", "Sans")

LAYOUTS = {
    "landscape": {
        "main": (0.18, 0.08, 0.95, 0.73),
        "front": (0.035, 0.075, 0.275, 0.34),
        "top": (0.035, 0.70, 0.40, 0.93),
        "side": (0.55, 0.725, 0.955, 0.935),
    },
    "compact": {
        "main": (0.27, 0.07, 0.73, 0.93),
        "front": (0.035, 0.09, 0.235, 0.46),
        "side": (0.035, 0.55, 0.235, 0.91),
        "top": (0.77, 0.50, 0.965, 0.91),
    },
}


class Camera:
    def __init__(self, eye, target, up=(0, 0, 1), ortho=True, fov=26.0):
        self.eye = np.asarray(eye, float)
        fwd = np.asarray(target, float) - self.eye
        self.fwd = fwd / np.linalg.norm(fwd)
        right = np.cross(self.fwd, np.asarray(up, float))
        self.right = right / np.linalg.norm(right)
        self.upv = np.cross(self.right, self.fwd)
        self.ortho = ortho
        self.focal = 1.0 / math.tan(math.radians(fov) / 2)

    def Project(self, pts):
        rel = np.asarray(pts, float) - self.eye
        x, y, z = rel @ self.right, rel @ self.upv, rel @ self.fwd
        if self.ortho:
            return np.stack([x, y, -z], axis=1)
        z = np.maximum(z, 1e-6)
        return np.stack([self.focal * x / z, self.focal * y / z, 1.0 / z], axis=1)


class View:
    def __init__(self, camera, rect, all_verts):
        self.camera = camera
        norm = camera.Project(all_verts)
        lo, hi = norm[:, :2].min(axis=0), norm[:, :2].max(axis=0)
        x0, y0, x1, y1 = rect
        span = np.maximum(hi - lo, 1e-9)
        self.scale = min((x1 - x0) / span[0], (y1 - y0) / span[1])
        self.centre_n = (lo + hi) / 2
        self.centre_px = ((x0 + x1) / 2, (y0 + y1) / 2)
        self.dmin, self.dmax = norm[:, 2].min(), norm[:, 2].max()

    def Px(self, pts):
        n = self.camera.Project(pts)
        out = np.empty_like(n)
        out[:, 0] = self.centre_px[0] + (n[:, 0] - self.centre_n[0]) * self.scale
        out[:, 1] = self.centre_px[1] - (n[:, 1] - self.centre_n[1]) * self.scale
        out[:, 2] = n[:, 2]
        return out


def SurfaceToArray(surface):
    w, h = surface.get_width(), surface.get_height()
    buf = np.frombuffer(surface.get_data(), np.uint8).reshape(h, surface.get_stride() // 4, 4)
    return buf[:, :w].copy()


def ArrayToSurface(arr):
    h, w = arr.shape[:2]
    data = bytearray(np.ascontiguousarray(arr, dtype=np.uint8).tobytes())
    surf = cairo.ImageSurface.create_for_data(data, cairo.FORMAT_ARGB32, w, h, w * 4)
    try:
        surf._keepalive = data
    except AttributeError:
        pass
    return surf


def MakeBackground(w, h, seed):
    ys, xs = np.mgrid[0:h, 0:w].astype(np.float32)
    r = np.sqrt(((xs - w * 0.55) / (w * 0.75)) ** 2 + ((ys - h * 0.5) / (h * 0.85)) ** 2)
    t = np.clip(r, 0, 1)[..., None] ** 1.4
    rgb = BG_CENTRE * (1 - t) + BG_EDGE * t
    rng = np.random.default_rng(seed)
    rgb = rgb + rng.normal(0, 0.004, (h, w, 1))
    out = np.empty((h, w, 4), np.uint8)
    out[..., 0] = np.clip(rgb[..., 2] * 255, 0, 255)
    out[..., 1] = np.clip(rgb[..., 1] * 255, 0, 255)
    out[..., 2] = np.clip(rgb[..., 0] * 255, 0, 255)
    out[..., 3] = 255
    return out


def SetFont(ctx, size, bold=False):
    ctx.select_font_face("Roboto", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(size)


def DrawGrid(ctx, w, h, s):
    step = h / 54.0
    ctx.set_antialias(cairo.ANTIALIAS_DEFAULT)
    count = 0
    x = 0.0
    while x <= w + 1:
        major = count % 5 == 0
        ctx.set_source_rgba(*GRID, 0.20 if major else 0.085)
        ctx.set_line_width((1.5 if major else 1.0) * s)
        px = round(x) + 0.5
        ctx.move_to(px, 0)
        ctx.line_to(px, h)
        ctx.stroke()
        x += step
        count += 1
    count = 0
    y = 0.0
    while y <= h + 1:
        major = count % 5 == 0
        ctx.set_source_rgba(*GRID, 0.20 if major else 0.085)
        ctx.set_line_width((1.5 if major else 1.0) * s)
        py = round(y) + 0.5
        ctx.move_to(0, py)
        ctx.line_to(w, py)
        ctx.stroke()
        y += step
        count += 1


def DrawFrame(ctx, w, h, s):
    m = 0.012 * h
    ctx.set_source_rgba(1, 1, 1, 0.55)
    ctx.set_line_width(1.2 * s)
    ctx.rectangle(m, m, w - 2 * m, h - 2 * m)
    ctx.stroke()
    ctx.set_line_width(2.4 * s)
    c = 0.03 * h
    for sx, sy in ((m, m), (w - m, m), (m, h - m), (w - m, h - m)):
        dx = c if sx < w / 2 else -c
        dy = c if sy < h / 2 else -c
        ctx.set_source_rgba(1, 1, 1, 0.75)
        ctx.move_to(sx + dx, sy)
        ctx.line_to(sx, sy)
        ctx.line_to(sx, sy + dy)
        ctx.stroke()
    ctx.set_source_rgba(1, 1, 1, 0.35)
    ctx.set_line_width(1.0 * s)
    step = h / 54.0 * 5
    x = step
    while x < w - m:
        ctx.move_to(x, m)
        ctx.line_to(x, m + 6 * s)
        ctx.move_to(x, h - m)
        ctx.line_to(x, h - m - 6 * s)
        x += step
    y = step
    while y < h - m:
        ctx.move_to(m, y)
        ctx.line_to(m + 6 * s, y)
        ctx.move_to(w - m, y)
        ctx.line_to(w - m - 6 * s, y)
        y += step
    ctx.stroke()


def BuildEdges(mesh, triangulate, crease_deg=12.0):
    ids = mesh.WeldIds()
    normals, areas = mesh.FaceNormals()
    rep = {}
    for i, wid in enumerate(ids):
        rep.setdefault(wid, i)
    edge_faces = {}
    diagonals = set()
    for fi, face in enumerate(mesh.faces):
        if areas[fi] < 1e-4:
            continue
        k = len(face)
        for j in range(k):
            a, b = ids[face[j]], ids[face[(j + 1) % k]]
            if a != b:
                edge_faces.setdefault((min(a, b), max(a, b)), []).append(fi)
        if triangulate and k == 4:
            for j in range(2, k - 1):
                a, b = ids[face[0]], ids[face[j]]
                if a != b:
                    diagonals.add((min(a, b), max(a, b)))
    cos_crease = math.cos(math.radians(crease_deg))
    feature, soft = [], []
    for key, faces in edge_faces.items():
        is_feature = len(faces) != 2 or np.dot(normals[faces[0]], normals[faces[1]]) < cos_crease
        (feature if is_feature else soft).append(key)
    soft.extend(k for k in diagonals if k not in edge_faces)
    to_arr = lambda keys: np.array([[mesh.verts[rep[a]], mesh.verts[rep[b]]] for a, b in keys]).reshape(-1, 2, 3)
    return to_arr(feature), to_arr(soft)


def CornerNormals(mesh, smooth, crease_deg=38.0):
    normals, areas = mesh.FaceNormals()
    ids = mesh.WeldIds()
    adjacent = {}
    for fi, face in enumerate(mesh.faces):
        for vi in face:
            adjacent.setdefault(ids[vi], []).append(fi)
    cos_crease = math.cos(math.radians(crease_deg))
    out = []
    for fi, face in enumerate(mesh.faces):
        corners = []
        for vi in face:
            if not smooth:
                corners.append(normals[fi])
                continue
            acc = np.zeros(3)
            for f2 in adjacent[ids[vi]]:
                if np.dot(normals[fi], normals[f2]) > cos_crease:
                    acc += normals[f2] * areas[f2]
            length = np.linalg.norm(acc)
            corners.append(acc / length if length > 1e-9 else normals[fi])
        out.append(corners)
    return out


def Smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def Dir(az, el):
    a, e = math.radians(az), math.radians(el)
    return np.array([math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)])


def ShadeVertices(normals, positions, base_srgb, gloss, eye, key_dir, fill_dir):
    n = normals.copy()
    view = eye - positions
    view /= np.linalg.norm(view, axis=1, keepdims=True)
    flip = np.sum(n * view, axis=1) < 0
    n[flip] *= -1
    base = np.power(np.clip(base_srgb, 0, 1), 2.2)
    ndl = np.clip(n @ key_dir, 0, 1)[:, None]
    ndf = np.clip(n @ fill_dir, 0, 1)[:, None]
    sky = np.array([0.50, 0.66, 1.0])
    ground = np.array([0.04, 0.08, 0.22])
    hemi = (n[:, 2:3] * 0.5 + 0.5)
    ambient = ground * (1 - hemi) + sky * hemi
    colour = base * (0.26 * ambient + 1.25 * ndl * np.array([1.0, 0.95, 0.88]) + 0.22 * ndf * np.array([0.7, 0.8, 1.0]))
    half = key_dir + view
    half /= np.linalg.norm(half, axis=1, keepdims=True)
    spec = np.power(np.clip(np.sum(n * half, axis=1), 0, 1), 60)[:, None] * gloss[:, None]
    refl = 2 * np.sum(n * view, axis=1, keepdims=True) * n - view
    env_t = Smoothstep(-0.25, 0.55, refl[:, 2])[:, None]
    env = ground * (1 - env_t) + sky * 1.1 * env_t
    env += 0.5 * np.exp(-((refl[:, 2:3] - 0.12) / 0.10) ** 2)
    fresnel = 0.04 + 0.96 * np.power(1 - np.clip(np.sum(n * view, axis=1, keepdims=True), 0, 1), 5)
    mix = np.clip(gloss[:, None] * (0.06 + 0.7 * fresnel), 0, 0.6)
    colour = colour * (1 - mix) + (env * (0.25 + 0.75 * base)) * mix + spec
    colour = 1 - np.exp(-colour * 1.35)
    return np.clip(np.power(colour, 1 / 2.2), 0, 1)


def Rasterize(tris_px, tris_d, tris_rgb, region, ss):
    rx0, ry0, rw, rh = region
    cw, ch = rw * ss, rh * ss
    colour = np.zeros((ch, cw, 3), np.float32)
    zbuf = np.full((ch, cw), -np.inf, np.float32)
    for t in range(len(tris_px)):
        p = (tris_px[t] - [rx0, ry0]) * ss
        x0, x1 = int(max(0, math.floor(p[:, 0].min()))), int(min(cw - 1, math.ceil(p[:, 0].max())))
        y0, y1 = int(max(0, math.floor(p[:, 1].min()))), int(min(ch - 1, math.ceil(p[:, 1].max())))
        if x1 < x0 or y1 < y0:
            continue
        (ax, ay), (bx, by), (cx, cy) = p
        den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(den) < 1e-9:
            continue
        gx = np.arange(x0, x1 + 1, dtype=np.float32) + 0.5
        gy = (np.arange(y0, y1 + 1, dtype=np.float32) + 0.5)[:, None]
        w0 = ((by - cy) * (gx - cx) + (cx - bx) * (gy - cy)) / den
        w1 = ((cy - ay) * (gx - cx) + (ax - cx) * (gy - cy)) / den
        w2 = 1 - w0 - w1
        eps = -1e-4
        inside = (w0 >= eps) & (w1 >= eps) & (w2 >= eps)
        d = w0 * tris_d[t, 0] + w1 * tris_d[t, 1] + w2 * tris_d[t, 2]
        sl = (slice(y0, y1 + 1), slice(x0, x1 + 1))
        win = inside & (d > zbuf[sl])
        if not win.any():
            continue
        zbuf[sl][win] = d[win]
        for c in range(3):
            col = w0 * tris_rgb[t, 0, c] + w1 * tris_rgb[t, 1, c] + w2 * tris_rgb[t, 2, c]
            colour[sl][..., c][win] = col[win]
    return colour, zbuf


def VisibleRuns(p0, p1, zbuf, region, ss, tol=0.004):
    rx0, ry0, rw, rh = region
    length = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
    n = max(3, int(length) + 2)
    t = np.linspace(0, 1, n)
    sx = p0[0] + (p1[0] - p0[0]) * t
    sy = p0[1] + (p1[1] - p0[1]) * t
    d = p0[2] + (p1[2] - p0[2]) * t
    ix = np.floor((sx - rx0) * ss).astype(int)
    iy = np.floor((sy - ry0) * ss).astype(int)
    inside = (ix >= 0) & (ix < rw * ss) & (iy >= 0) & (iy < rh * ss)
    zb = np.full(n, -np.inf, np.float32)
    zb[inside] = zbuf[iy[inside], ix[inside]]
    with np.errstate(invalid="ignore"):
        vis = (d >= zb - tol * np.abs(zb)) | np.isinf(zb)
    runs = []
    start = None
    for i in range(n):
        if vis[i] and start is None:
            start = i
        if (not vis[i] or i == n - 1) and start is not None:
            end = i if vis[i] else i - 1
            if end > start:
                runs.append(((sx[start], sy[start]), (sx[end], sy[end])))
            start = None
    return runs


def Arrow(ctx, tip, direction, size):
    dx, dy = direction
    px, py = -dy, dx
    ctx.move_to(*tip)
    ctx.line_to(tip[0] - dx * size + px * size * 0.28, tip[1] - dy * size + py * size * 0.28)
    ctx.line_to(tip[0] - dx * size - px * size * 0.28, tip[1] - dy * size - py * size * 0.28)
    ctx.close_path()
    ctx.fill()


def TextExtents(ctx, text):
    x_bearing, _, width, _, _, _ = ctx.text_extents(text)
    return x_bearing, width


def DrawText(ctx, text, x, y, size, alpha=1.0, anchor="middle", angle=0.0, bold=False):
    SetFont(ctx, size, bold)
    x_bearing, width = TextExtents(ctx, text)
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(angle)
    dx = {"middle": -width / 2 - x_bearing, "start": 0, "end": -width - x_bearing}[anchor]
    ctx.move_to(dx, 0)
    ctx.set_source_rgba(1, 1, 1, alpha)
    ctx.show_text(text)
    ctx.new_path()
    ctx.restore()


def DrawDimension(ctx, a, b, offset, text, s, size, side):
    a, b = np.asarray(a, float), np.asarray(b, float)
    u = (b - a) / np.linalg.norm(b - a)
    n = np.array([-u[1], u[0]]) * side
    pa, pb = a + n * offset, b + n * offset
    ctx.set_source_rgba(1, 1, 1, 0.85)
    ctx.set_line_width(1.2 * s)
    for p, q in ((a, pa), (b, pb)):
        start = p + n * 6 * s
        end = q + n * 8 * s
        ctx.move_to(*start)
        ctx.line_to(*end)
    ctx.move_to(*pa)
    ctx.line_to(*pb)
    ctx.stroke()
    arrow = 11 * s
    Arrow(ctx, pa, -u, arrow)
    Arrow(ctx, pb, u, arrow)
    mid = (pa + pb) / 2
    angle = math.atan2(u[1], u[0])
    if abs(angle) > math.pi / 2:
        angle += math.pi
    lift = n * (size * 0.95) * (1 if abs(u[0]) >= abs(u[1]) else 1)
    if abs(u[0]) >= abs(u[1]):
        text_pos = mid + np.array([0, size * 1.25 * (1 if side > 0 else -0.35)])
    else:
        text_pos = mid + np.array([size * 1.25 * (1 if side > 0 else -0.35), 0])
        angle = -math.pi / 2
    DrawText(ctx, text, text_pos[0], text_pos[1], size, 0.95, angle=angle)


def Fmt(value, scene):
    return f"{value:.{scene.decimals}f} {scene.units}"


def RenderScene(scene, path, width, height, azimuth, elevation, fov, views, layout, seed, mode="blueprint"):
    colour_mode = mode == "colour"
    w, h = int(width), int(height)
    s = h / 1080.0
    lo, hi = scene.Bounds()
    size = hi - lo
    centre = (lo + hi) / 2
    radius = float(np.linalg.norm(size)) / 2
    verts_all = scene.AllVerts()
    if layout == "auto":
        layout = "landscape" if max(size[0], size[1]) / max(size[2], 1e-6) >= 1.35 else "compact"
    cells = {k: (v[0] * w, v[1] * h, v[2] * w, v[3] * h) for k, v in (LAYOUTS[layout] if isinstance(layout, str) else layout).items()}

    bg = ArrayToSurface(MakeBackground(w, h, seed))
    ctx = cairo.Context(bg)
    if not colour_mode:
        DrawGrid(ctx, w, h, s)
        DrawFrame(ctx, w, h, s)

    key_dir = Dir(azimuth + 55, 58)
    fill_dir = Dir(azimuth - 110, 14)
    main_cam = Camera(centre + Dir(azimuth, elevation) * radius * 4.0, centre, ortho=False, fov=fov)
    main_view = View(main_cam, (0.05 * w, 0.07 * h, 0.95 * w, 0.90 * h) if colour_mode else cells["main"], verts_all)

    heroes = list(scene.parts) if colour_mode else [p for p in scene.parts if p.hero]
    hero_info = None
    if heroes:
        tris_world, tris_rgb = [], []
        for part in heroes:
            mesh = part.mesh
            corner = CornerNormals(mesh, part.shading == "smooth")
            _, areas = mesh.FaceNormals()
            for fi, face in enumerate(mesh.faces):
                if areas[fi] < 1e-4:
                    continue
                base = np.array(mesh.colors[fi] if mesh.colors[fi] is not None else part.color, float)
                pos = mesh.verts[list(face)]
                nrm = np.array(corner[fi])
                rgb = ShadeVertices(nrm, pos, np.tile(base, (len(face), 1)), np.full(len(face), part.gloss), main_cam.eye, key_dir, fill_dir)
                for i in range(1, len(face) - 1):
                    tris_world.append(pos[[0, i, i + 1]])
                    tris_rgb.append(rgb[[0, i, i + 1]])
        tris_world = np.array(tris_world)
        tris_rgb = np.array(tris_rgb)
        flat = main_view.Px(tris_world.reshape(-1, 3))
        tris_px = flat[:, :2].reshape(-1, 3, 2)
        tris_d = flat[:, 2].reshape(-1, 3)

        ground = lo[2]
        lz = key_dir[2]
        shadow_enabled = getattr(scene, "shadow", True)
        shadow_mask = np.zeros((h, w), np.uint8)
        shadow_world = tris_world - key_dir * ((tris_world[..., 2:3] - ground) / lz)
        shadow_px = main_view.Px(shadow_world.reshape(-1, 3))[:, :2].reshape(-1, 3, 2)
        for tri in shadow_px:
            cv2.fillConvexPoly(shadow_mask, np.round(tri).astype(np.int32), 255)
        wide = cv2.GaussianBlur(shadow_mask, (0, 0), 0.012 * h).astype(np.float32) / 255
        tight = cv2.GaussianBlur(shadow_mask, (0, 0), 0.004 * h).astype(np.float32) / 255
        alpha = np.clip(0.38 * wide + 0.40 * tight, 0, 0.7)
        sh = np.zeros((h, w, 4), np.uint8)
        sh[..., 0] = (50 * alpha)
        sh[..., 1] = (12 * alpha)
        sh[..., 2] = (2 * alpha)
        sh[..., 3] = (255 * alpha)
        if shadow_enabled:
            ctx.set_source_surface(ArrayToSurface(sh))
            ctx.paint()

        ss = 3
        margin = 4
        rx0 = int(max(0, math.floor(tris_px[..., 0].min()) - margin))
        ry0 = int(max(0, math.floor(tris_px[..., 1].min()) - margin))
        rx1 = int(min(w, math.ceil(tris_px[..., 0].max()) + margin))
        ry1 = int(min(h, math.ceil(tris_px[..., 1].max()) + margin))
        region = (rx0, ry0, rx1 - rx0, ry1 - ry0)
        colour, zbuf = Rasterize(tris_px, tris_d, tris_rgb, region, ss)
        cover = np.isfinite(zbuf).astype(np.float32)
        small_cover = cv2.resize(cover, (region[2], region[3]), interpolation=cv2.INTER_AREA)
        small_rgb = cv2.resize(colour * cover[..., None], (region[2], region[3]), interpolation=cv2.INTER_AREA)
        hero_img = np.zeros((h, w, 4), np.uint8)
        sl = (slice(ry0, ry1), slice(rx0, rx1))
        hero_img[sl][..., 0] = np.clip(small_rgb[..., 2] * 255, 0, 255)
        hero_img[sl][..., 1] = np.clip(small_rgb[..., 1] * 255, 0, 255)
        hero_img[sl][..., 2] = np.clip(small_rgb[..., 0] * 255, 0, 255)
        hero_img[sl][..., 3] = np.clip(small_cover * 255, 0, 255)
        hero_info = (region, zbuf, ss, hero_img)

    wires = [] if colour_mode else [p for p in scene.parts if not p.hero]
    geoms = []
    for part in scene.parts:
        feature, soft = BuildEdges(part.mesh, part.triangulate)
        geoms.append((part, feature, soft))

    ctx.save()
    fills = []
    for part in wires:
        normals, areas = part.mesh.FaceNormals()
        for fi, face in enumerate(part.mesh.faces):
            if areas[fi] < 1e-4:
                continue
            pts = main_view.Px(part.mesh.verts[list(face)])
            facing = np.dot(normals[fi], main_cam.eye - part.mesh.verts[face[0]]) > 0
            lam = max(0.0, float(np.dot(normals[fi], key_dir)))
            alpha = (0.05 + 0.20 * lam) if facing else 0.025
            fills.append((pts[:, 2].mean(), pts[:, :2], alpha))
    fills.sort(key=lambda f: f[0])
    for _, poly, alpha in fills:
        ctx.set_source_rgba(0.55, 0.78, 1.0, alpha)
        ctx.move_to(*poly[0])
        for p in poly[1:]:
            ctx.line_to(*p)
        ctx.close_path()
        ctx.fill()
    ctx.restore()

    if hero_info:
        ctx.set_source_surface(ArrayToSurface(hero_info[3]))
        ctx.paint()

    for text, origin, u_axis, v_axis, height_mm, color in scene.decals:
        o = main_view.Px(origin[None])[0]
        pu = main_view.Px((origin + u_axis)[None])[0] - o
        pv = main_view.Px((origin - v_axis)[None])[0] - o
        ctx.save()
        ctx.transform(cairo.Matrix(pu[0], pu[1], pv[0], pv[1], o[0], o[1]))
        SetFont(ctx, height_mm, True)
        x_bearing, width = TextExtents(ctx, text)
        ctx.move_to(-width / 2 - x_bearing, height_mm / 2)
        ctx.set_source_rgb(*color)
        ctx.show_text(text)
        ctx.new_path()
        ctx.restore()

    lines = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    lc = cairo.Context(lines)
    lc.set_line_cap(cairo.LINE_CAP_ROUND)
    lc.set_line_join(cairo.LINE_JOIN_ROUND)

    def StrokeEdges(view, ortho_fade, cull):
        batches = {}
        for part, feature, soft in geoms:
            if part.hero and not ortho_fade:
                continue
            for kind, edges in ((0, feature), (1, soft)):
                if len(edges) == 0:
                    continue
                flat = view.Px(edges.reshape(-1, 3)).reshape(-1, 2, 3)
                for seg in flat:
                    if np.hypot(*(seg[1, :2] - seg[0, :2])) < 0.6:
                        continue
                    if ortho_fade:
                        fade = 1.0
                    else:
                        t = ((seg[:, 2].mean() - view.dmin) / max(view.dmax - view.dmin, 1e-12))
                        fade = 0.45 + 0.55 * float(np.clip(t, 0, 1))
                    pieces = [((seg[0, 0], seg[0, 1]), (seg[1, 0], seg[1, 1]))]
                    if cull is not None:
                        pieces = VisibleRuns(seg[0], seg[1], cull[1], cull[0], cull[2])
                    key = (kind, int(round(fade * 8)))
                    batches.setdefault(key, []).extend(pieces)
        for (kind, fb), segs in batches.items():
            lc.set_line_width((0.9 if kind else 1.45) * s)
            lc.set_source_rgba(1, 1, 1, (0.55 if kind else 1.0) * min(1.0, fb / 8))
            for a, b in segs:
                lc.move_to(*a)
                lc.line_to(*b)
            lc.stroke()

    if not colour_mode:
        StrokeEdges(main_view, False, (hero_info[0], hero_info[1], hero_info[2]) if hero_info else None)

    if hero_info:
        lc.set_source_rgba(1, 1, 1, 0.22)
        lc.set_line_width(0.9 * s)
        for part in heroes:
            feature, _ = BuildEdges(part.mesh, False, 18.0)
            if len(feature) == 0:
                continue
            flat = main_view.Px(feature.reshape(-1, 3)).reshape(-1, 2, 3)
            for seg in flat:
                for a, b in VisibleRuns(seg[0], seg[1], hero_info[1], hero_info[0], hero_info[2], tol=0.0015):
                    lc.move_to(*a)
                    lc.line_to(*b)
        lc.stroke()

    view_specs = {
        "front": ((1, 0, 0), (0, 0, 1), 1, 2, "FRONT ELEVATION"),
        "side": ((0, 1, 0), (0, 0, 1), 0, 2, "SIDE ELEVATION"),
        "top": ((0, 0, 1), (0, -1, 0), 0, 1, "PLAN VIEW"),
    }
    text_size = 0.0158 * h
    placed = {}
    for name in (() if colour_mode else views):
        if name not in view_specs or name not in cells:
            continue
        direction, up, ax_h, ax_v, label = view_specs[name]
        x0, y0, x1, y1 = cells[name]
        pad_r, pad_b = 0.085 * (x1 - x0) + 4 * text_size, 3.2 * text_size
        inner = (x0, y0 + text_size * 1.6, x1 - pad_r, y1 - pad_b)
        cam = Camera(centre + np.array(direction, float) * radius * 6, centre, up=up, ortho=True)
        view = View(cam, inner, verts_all)
        placed[name] = view
        StrokeEdges(view, True, None)
        px = view.Px(verts_all)
        bx0, by0 = px[:, 0].min(), px[:, 1].min()
        bx1, by1 = px[:, 0].max(), px[:, 1].max()
        lc.set_source_rgba(1, 1, 1, 0.38)
        lc.set_line_width(1.0 * s)
        lc.set_dash([14 * s, 4 * s, 2 * s, 4 * s])
        cxm, cym = (bx0 + bx1) / 2, (by0 + by1) / 2
        ext = 0.05 * max(bx1 - bx0, by1 - by0)
        lc.move_to(bx0 - ext, cym)
        lc.line_to(bx1 + ext, cym)
        lc.move_to(cxm, by0 - ext)
        lc.line_to(cxm, by1 + ext)
        lc.stroke()
        lc.set_dash([])
        horiz_value = size[ax_h]
        vert_value = size[ax_v]
        lc.set_source_rgba(1, 1, 1, 0.9)
        DrawDimension(lc, (bx0, by1), (bx1, by1), 1.7 * text_size, Fmt(horiz_value, scene), s, text_size, 1)
        DrawDimension(lc, (bx1, by1), (bx1, by0), 1.7 * text_size, Fmt(vert_value, scene), s, text_size, 1)
        DrawText(lc, label, x0, y0 + text_size * 0.9, text_size * 0.72, 0.6, anchor="start")

    for point, text, dx, dy, view_name in ([] if colour_mode else scene.notes):
        view = main_view if view_name == "main" else placed.get(view_name)
        if view is None:
            continue
        p = view.Px(point[None])[0]
        q = (p[0] + dx * s, p[1] + dy * s)
        lc.set_source_rgba(1, 1, 1, 0.9)
        lc.set_line_width(1.2 * s)
        lc.arc(p[0], p[1], 3.5 * s, 0, 2 * math.pi)
        lc.stroke()
        lc.move_to(p[0], p[1])
        lc.line_to(*q)
        shelf = 6 * text_size * (1 if dx >= 0 else -1) * 0 + (len(text) * text_size * 0.58) * (1 if dx >= 0 else -1)
        lc.line_to(q[0] + shelf, q[1])
        lc.stroke()
        DrawText(lc, text, q[0] + (4 * s if dx >= 0 else -4 * s), q[1] - 0.35 * text_size, text_size * 0.85, 0.95, anchor="start" if dx >= 0 else "end")

    if colour_mode:
        DrawText(lc, scene.title.upper(), 0.04 * w, 0.95 * h, 0.03 * h, 0.9, anchor="start")
    rows = [] if colour_mode else scene.rows or [("LENGTH:", Fmt(size[0], scene)), ("WIDTH:", Fmt(size[1], scene)), ("HEIGHT:", Fmt(size[2], scene))]
    if not colour_mode:
        bw, bh = 0.122 * w, (0.048 + 0.0235 * len(rows)) * h
        bx, by = 0.978 * w - bw, 0.04 * h
        lc.set_source_rgba(1, 1, 1, 0.9)
        lc.set_line_width(1.6 * s)
        lc.rectangle(bx, by, bw, bh)
        lc.stroke()
        lc.set_line_width(1.0 * s)
        lc.move_to(bx, by + 0.044 * h)
        lc.line_to(bx + bw, by + 0.044 * h)
        lc.stroke()
        DrawText(lc, scene.title.upper(), bx + 0.012 * w, by + 0.032 * h, 0.027 * h, 1.0, anchor="start")
        label_w = max(len(r[0]) for r in rows) * text_size * 0.66
        for i, (label, value) in enumerate(rows):
            yy = by + 0.044 * h + (i + 1) * 0.0225 * h
            DrawText(lc, label, bx + 0.012 * w, yy, text_size * 0.95, 0.95, anchor="start")
            DrawText(lc, value, bx + 0.012 * w + label_w + 0.012 * w, yy, text_size * 0.95, 0.95, anchor="start")

    line_arr = SurfaceToArray(lines)
    glow = cv2.GaussianBlur(line_arr, (0, 0), 2.2 * s)
    ctx.set_operator(cairo.OPERATOR_ADD)
    ctx.set_source_surface(ArrayToSurface((glow * 0.32).astype(np.uint8)))
    ctx.paint()
    ctx.set_operator(cairo.OPERATOR_OVER)
    ctx.set_source_surface(lines)
    ctx.paint()
    bg.write_to_png(str(path))
    return str(path)
