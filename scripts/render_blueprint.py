import argparse
import runpy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from blueprint import Scene


def Main():
    parser = argparse.ArgumentParser(description="Render a blueprint-style PNG from a model script.")
    parser.add_argument("model", help="Python file defining BuildScene() -> Scene, or a top-level `scene`")
    parser.add_argument("-o", "--output", default="blueprint.png")
    parser.add_argument("--width", type=int, default=2560)
    parser.add_argument("--height", type=int, default=1440)
    parser.add_argument("--azimuth", type=float, default=38)
    parser.add_argument("--elevation", type=float, default=24)
    parser.add_argument("--fov", type=float, default=26)
    parser.add_argument("--layout", default="auto", choices=["auto", "landscape", "compact"])
    parser.add_argument("--seed", type=int, default=3)
    parser.add_argument("--mode", default="both", choices=["blueprint", "colour", "both"], help="both writes NAME.png and NAME_colour.png")
    args = parser.parse_args()

    namespace = runpy.run_path(args.model)
    scene = namespace["BuildScene"]() if "BuildScene" in namespace else namespace.get("scene")
    if not isinstance(scene, Scene):
        sys.exit("Model must define BuildScene() returning a Scene, or a top-level `scene`.")
    out = Path(args.output)
    jobs = []
    if args.mode in ("blueprint", "both"):
        jobs.append(("blueprint", out))
    if args.mode in ("colour", "both"):
        jobs.append(("colour", out.with_name(out.stem + "_colour" + out.suffix) if args.mode == "both" else out))
    for mode, path in jobs:
        print(scene.Render(path, args.width, args.height, args.azimuth, args.elevation, args.fov, layout=args.layout, seed=args.seed, mode=mode))


if __name__ == "__main__":
    Main()
