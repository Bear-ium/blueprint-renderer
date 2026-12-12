import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from blueprint import BoxMinMax, Cylinder, Lathe, Scene, Sphere


def BuildScene():
    scene = Scene(title="LIGHTHOUSE", shadow=False)
    scene.Add("base", Lathe([(0, 0), (4200, 0), (4200, 500), (3600, 700), (3400, 1200), (0, 1200)], 12), color=(0.45, 0.46, 0.5))
    scene.Add("tower", Lathe([(0, 1200), (2900, 1200), (2300, 17000), (0, 17000)], 12), color=(0.93, 0.93, 0.9))
    scene.Add("door", BoxMinMax(2780, 3050, -450, 450, 1200, 3300), color=(0.5, 0.12, 0.1))
    for i, z in enumerate((5200, 8600, 12000)):
        scene.Add(f"window_{i}", BoxMinMax(2420 - 0.038 * (z - 5200), 2800 - 0.038 * (z - 5200), -260, 260, z, z + 1300), color=(0.12, 0.16, 0.25))
    scene.Add("gallery", Lathe([(0, 17000), (3700, 17000), (3700, 17450), (2500, 17450), (2500, 17900), (0, 17900)], 12), color=(0.25, 0.26, 0.3))
    scene.Add("lantern", Cylinder((0, 0, 19900), 1700, 4000, "z", 12), hero=True, color=(0.98, 0.78, 0.18), gloss=0.9)
    scene.Add("roof", Lathe([(2300, 21900), (2300, 22000), (0, 24200)], 12), color=(0.7, 0.1, 0.1))
    scene.Add("lamp", Sphere((0, 0, 19900), 900, 10, 5), color=(1.0, 0.95, 0.6), gloss=0.9)
    scene.Add("finial", Sphere((0, 0, 24500), 280, 6, 3), color=(0.25, 0.26, 0.3))
    return scene


if __name__ == "__main__":
    BuildScene().Render(sys.argv[1] if len(sys.argv) > 1 else "lighthouse.png")
