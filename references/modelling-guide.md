# Modelling guide

Goal: a faceted, geometric low-poly model with correct silhouette and proportions, not a high-detail replica.

1. **Silhouette first.** Block in the 3 to 5 largest parts, render, compare against the reference proportions, then add detail.
2. **Pick the primitive by shape.**
   - Long streamlined bodies (cars, planes, boats, bottles): `Loft` with 4 to 8 rings and chamfered `Ring`s.
   - Round or tower-like (lamps, rockets, vases, lighthouses): `Lathe`.
   - Flat plates, wings, fins, signs, blades: `Extrude` a profile polygon (convex only).
   - Frames, legs, struts, cables: `Rod`.
3. **Chamfer everything.** Chamfers (`chamfer=20..80`) catch light and give the sharp geometric look. Zero-chamfer rings are fine for boxy parts.
4. **Face counts.** Round parts use 10 to 14 sides. More makes the wireframe dense and noisy.
5. **Hero part.**
   - Must be a clearly bounded, visible section (nose cone, lens housing, shoe upper, cockpit canopy, bonnet).
   - Choose a saturated colour with good contrast against navy: red, orange, yellow, lime, magenta. Avoid blue.
   - Add contrast with `Paint` (a stripe or panel in white or a second colour) and a second dark hero part if it helps (a grey wing beside a red nose).
   - Give it enough faces (6 to 40) that the flat shading shows facets.
6. **Parts that touch the hero** should overlap or meet it cleanly. Gaps show as blueprint lines through the hero's edge.
7. **Dimension honesty.** The dimension lines and title block come from the real mesh bounds, so model to the researched numbers. The auto-computed LENGTH/WIDTH/HEIGHT must match the facts.
8. **Camera.** Default azimuth 38, elevation 24, fov 26. Long low subjects: `--azimuth 32 --elevation 21 --fov 22`. Tall subjects: `--elevation 12 --fov 20`. The subject's front should point toward the viewer and to the left.
9. **Common fixes.**
   - Hero hidden or tiny: raise the elevation or rotate the azimuth so the hero faces the camera.
   - Hero shadow far from the object: `Scene(shadow=False)`.
   - Messy lines on round parts: lower `sides`, or pass `triangulate=False`.
   - Stripe missing: use `Ring(top_split=...)` on every ring of that loft so the point counts match.
