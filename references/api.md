# API reference

Import: `from blueprint import Mesh, Scene, Box, BoxMinMax, Cylinder, Extrude, Lathe, Loft, Ring, Rod, Sphere, Wheel`
In a model file, add `sys.path.insert(0, "<skill_dir>/scripts")` first (see `examples/`).

Axes: +X forward, +Y left, +Z up. Units mm. Ground plane is the lowest Z of the whole scene.

## Primitives (all return closed, outward-oriented `Mesh` objects)

| Call | Purpose |
|---|---|
| `BoxMinMax(x0, x1, y0, y1, z0, z1)` | Axis-aligned box |
| `Box(center, size)` | Box from centre and size |
| `Ring(x, y0, y1, z0, z1, chamfer=0, chamfer_y=None, chamfer_z=None, top_split=None)` | 8-point chamfered cross-section in the plane X=x. `top_split=h` makes it 10 points with a centre strip of half-width h on top (for stripes) |
| `Loft([ring, ring, ...], cap_start=True, cap_end=True)` | Skin through rings with equal point counts. The workhorse for bodies, fuselages, hulls, bottles with flat sections |
| `Lathe([(radius, height), ...], sides=12, axis="z", center=(0,0,0))` | Revolve a profile (towers, vases, lamps, cones, domes). Radius 0 gives an apex |
| `Cylinder(center, radius, length, axis="y", sides=12, radius_end=None)` | Cylinder or cone along an axis |
| `Sphere(center, radius, sides=10, rings=5)` | Low-poly sphere |
| `Rod(p0, p1, radius, sides=4)` | Thin bar between two 3D points (struts, arms, tubes) |
| `Extrude(points_2d, plane="xy"\|"xz"\|"yz", start, end)` | Extrude a convex polygon. `plane="xz"` with y-range makes wings, fins, aerofoils and side profiles |
| `Wheel(center, radius, width, axis="y", sides=12)` | Tyre with hub dish |

## Mesh methods (all return new meshes)

`.Translate(x, y, z)`, `.Rotate("x"|"y"|"z", degrees, about=(0,0,0))`, `.Scale(sx, sy, sz)`, `.Mirrored("y")`, `.Symmetric("y")` (self plus mirror), `+` (merge), `.Paint(predicate, colour)`, `.Bounds()`.

## Layouts

- `landscape` (auto when max(length, width) / height >= 1.35): main view centre, front top-left, plan bottom-left, side bottom-right.
- `compact` (tall or squat-round subjects): main in the centre, front and side stacked on the left, plan on the right.
- Pass a dict of `{"main": (x0, y0, x1, y1), "front": ..., "side": ..., "top": ...}` in 0 to 1 fractions to override.
