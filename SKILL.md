---
name: blueprint-render
description: Generate selective-colour low-poly blueprint PNG illustrations (navy CAD grid, white wireframe, orthographic views, dimensions, ONE part rendered in shaded full colour). Use whenever the user asks for a "blueprint style" image, technical blueprint illustration, or gives a subject plus a part to colour. Claude Code cannot generate pixels directly, so this skill models the subject in code and renders it.
---

# Selective Blueprint 3D Style

Claude cannot paint pixels, so the "image generator" is a small renderer in `scripts/`. You build a low-poly 3D model of the subject in Python, mark one part as the hero, and render a 16:9 PNG.

## Inputs

- **SUBJECT**: what to draw (e.g. "race car", "lighthouse", "sneaker").
- **COLOURED PART**: the one section rendered in full colour. If the user does not name one, pick the most recognisable, well-defined part. Several meshes may be tagged hero if together they form that one section (e.g. nose cone plus front wing).

## Workflow

1. **Research proportions.** Web-search the real dimensions (length, width, height, wheelbase, and so on) and note key features. Use the real numbers so the title block and dimension lines are credible. Use British English in all labels and text.
2. **Plan the parts.** List 8 to 20 named parts. Decide the hero. Keep +X forward, +Y left, +Z up, ground at Z=0, units in mm. Symmetric subjects: model one side and call `.Symmetric()`.
3. **Write the model** to `blueprint_<subject>.py` with a `BuildScene()` function that returns a `Scene`. Start from `examples/race_car.py` (lofts, wings, wheels) or `examples/lighthouse.py` (lathes, tall subjects). See `references/api.md` for every primitive and `references/modelling-guide.md` for modelling advice.
4. **Render**:
   ```bash
   python3 <skill_dir>/scripts/render_blueprint.py blueprint_<subject>.py -o <name>.png
   ```
   This writes both `<name>.png` (blueprint) and `<name>_colour.png` (the whole subject in full colour). Use `--mode blueprint` or `--mode colour` for just one.
   Optional flags: `--azimuth 32 --elevation 21 --fov 22 --layout landscape|compact --width 2560 --height 1440 --seed 3`.
5. **Look at the PNG** with the Read tool and check it against the checklist below. Fix the model and re-render. Expect two or three passes.
6. **Deliver** both PNGs (plus the model `.py` so the user can tweak it). Mention the hero part chosen and the real dimensions used.

Dependencies: `pip install --break-system-packages numpy cairocffi opencv-python-headless`.

## Look checklist (verify on every render)

- Silhouette is recognisable and proportions are right. The subject must read as the subject.
- Exactly one coloured section, which looks 3D (shading, specular, ground shadow), not a flat patch.
- Hero is not hidden behind wireframe. Wires in front of it should cross over it.
- Every wireframe part is line-only: no colour fills.
- Check `<name>_colour.png` too: all parts coloured sensibly, nothing floating or missing.
- Front, side and plan views are all present, not empty, and not clipped. Dimension values match the real subject.
- No stray lines, overlapping labels, or text running into geometry.
- Layout is balanced, with the main view dominant (about 60 per cent of the canvas) and the title block top right.

## Style rules for the model file (user preferences)

- Python functions and methods are PascalCase (`BuildScene`, `MakeWing`). Variables are snake_case.
- No decorative separator comments (no `# -----`). Keep comments minimal and functional.
- British English in comments, labels and notes (`COLOUR`, `METRES`, `GREY`).

## Scene options

- `Scene(title="RACE CAR", units="mm", rows=None, decimals=0, shadow=True)`
  - `rows=[("WHEELBASE:", "3000 mm")]` replaces the title block rows (default is LENGTH / WIDTH / HEIGHT).
  - `shadow=False` when the hero floats high above the ground (a lantern atop a tower, a rotor) so the shadow does not land away from the object.
- `scene.Add(name, mesh, hero=False, color=None, gloss=0.45, shading="flat", triangulate=True)`
  - `color` is sRGB 0 to 1. Give EVERY part a sensible colour: heroes use it in the blueprint, and all parts use it in the full-colour version. Defaults are red for heroes and grey for others. `gloss` 0 (matt) to 1 (mirror-like). `shading="smooth"` for curved hero parts.
  - Per-face colour on a hero: `mesh.Paint(lambda centre, normal: bool, (r, g, b))` (stripes, panels).
- `scene.Note(point, "TEXT", dx, dy, view="main")` adds a leader-line callout. Use 1 to 3, placed in empty space.
- `scene.Decal("1", origin, u_axis, v_axis, height_mm, color)` paints text on a hero surface.
- `scene.Render(path, azimuth=38, elevation=24, fov=26, layout="auto", views=("front","top","side"))`.

## Notes

- The renderer draws wireframe see-through with depth fade, faint glassy facet fills, and neon-free crisp lines. Heroes are depth-buffered, so wires pass correctly in front of or behind them.
- Mesh budget: 300 to 2,500 faces total renders in a few seconds. Wheels and cylinders use 10 to 14 sides for the faceted look.
- Never copy a real brand's logo or trademarked livery onto the model.
