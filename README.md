# blueprint-render

Selective-colour, low-poly **blueprint illustrations** as PNGs, built for use with Claude Code.

Claude Code cannot paint pixels, so this repo gives it a small renderer. Claude models a subject in Python, marks one part as the coloured "hero", and the renderer outputs:

- `NAME.png`: navy CAD grid, white see-through wireframe, front/side/plan views, dimension lines, title block, and the hero part in shaded full colour.
- `NAME_colour.png`: the same model with every part in full colour.

![Race car blueprint](docs/showcase/race_car.png)

## Showcase

Each model produces a blueprint sheet and a full-colour version.

### Race car

Nose cone and front wing are the coloured section.

| Blueprint | Full colour |
|---|---|
| ![Race car blueprint](docs/showcase/race_car.png) | ![Race car colour](docs/showcase/race_car_colour.png) |

### Lighthouse

The lantern room is the coloured section. Built entirely from lathe shapes.

| Blueprint | Full colour |
|---|---|
| ![Lighthouse blueprint](docs/showcase/lighthouse.png) | ![Lighthouse colour](docs/showcase/lighthouse_colour.png) |

Showcase images are downsized to 1600 px wide. Run the examples for the full 2560 px output.

## Install

```bash
pip install -r requirements.txt
```

Python 3.10+ is required.

Cairo is the drawing backend. On Windows, `pycairo` ships with Cairo bundled, so the command above is all you need. On Linux and macOS, `cairocffi` needs the system Cairo library (`sudo apt install libcairo2` or `brew install cairo`). If `pycairo` is installed it is used in preference to `cairocffi`.

## Use with Claude Code

Copy or symlink this folder into your skills directory:

```bash
mkdir -p ~/.claude/skills
ln -s "$(pwd)" ~/.claude/skills/blueprint-render
```

Then ask, for example:

> Make a blueprint render of a vintage motorbike with the fuel tank in colour.

Claude researches the real dimensions, writes a model file, renders, inspects the PNG and iterates. See `SKILL.md` for the full workflow.

## Use directly

```bash
python3 scripts/render_blueprint.py examples/race_car.py -o out.png --azimuth 32 --elevation 21 --fov 22
```

| Flag | Default | Meaning |
|---|---|---|
| `--mode` | `both` | `blueprint`, `colour` or `both` |
| `--width` / `--height` | 2560 / 1440 | Output size (16:9) |
| `--azimuth` / `--elevation` / `--fov` | 38 / 24 / 26 | Main-view camera |
| `--layout` | `auto` | `landscape`, `compact` or `auto` |
| `--seed` | 3 | Background noise seed |

A model file defines `BuildScene()` returning a `Scene`. See `references/api.md` for the primitives and `references/modelling-guide.md` for modelling advice.

## Layout

```
SKILL.md                 Claude Code skill instructions
scripts/render_blueprint.py   CLI
scripts/blueprint/       Library (geometry, shapes, scene, renderer)
examples/                race_car.py, lighthouse.py
docs/showcase/           Rendered example images
references/              API and modelling guides
```

## Licence

Public domain ([Unlicense](LICENSE)). Do whatever you want with it.
