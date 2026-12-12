import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import numpy as np

from blueprint import Box, BoxMinMax, Extrude, Loft, Ring, Rod, Scene, Sphere, Wheel


def BuildScene():
    scene = Scene(title="RACE CAR")

    nose_rings = [
        Ring(2170, -60, 60, 120, 230, 16, top_split=22),
        Ring(1850, -130, 130, 120, 300, 36, top_split=22),
        Ring(1450, -215, 215, 130, 390, 60, top_split=22),
        Ring(1050, -290, 290, 140, 470, 80, top_split=22),
    ]
    nose = Loft(nose_rings)
    nose = nose.Paint(lambda c, n: abs(c[1]) < 24 and n[2] > 0.3, (0.9, 0.9, 0.93))
    scene.Add("nose", nose, hero=True, color=(0.80, 0.05, 0.06), gloss=0.6)

    wing = Extrude([(2340, 95), (2060, 165), (1980, 95), (2000, 60), (2340, 50)], "xz", -880, 880)
    flap = Extrude([(2300, 235), (2050, 265), (2020, 210), (2300, 190)], "xz", -800, 800)
    plate = Extrude([(2340, 40), (1960, 40), (1980, 330), (2320, 250)], "xz", 860, 900).Symmetric()
    scene.Add("front_wing", wing + flap + plate, hero=True, color=(0.11, 0.11, 0.15), gloss=0.4)

    tub_rings = [
        Ring(1050, -260, 260, 150, 450, 70),
        Ring(500, -330, 330, 110, 520, 90),
        Ring(-150, -340, 340, 100, 560, 90),
        Ring(-600, -300, 300, 130, 620, 100),
        Ring(-1250, -220, 220, 150, 560, 80),
        Ring(-1950, -130, 130, 200, 420, 40),
    ]
    scene.Add("monocoque", Loft(tub_rings), color=(0.78, 0.05, 0.06), gloss=0.5)

    hoop = Extrude([(-120, 520), (-40, 840), (160, 840), (330, 560)], "xz", -80, 80)
    scene.Add("airbox", hoop, color=(0.78, 0.05, 0.06))

    pod = Loft([
        Ring(760, 330, 600, 130, 420, 60),
        Ring(300, 340, 790, 120, 470, 90),
        Ring(-400, 330, 760, 130, 470, 90),
        Ring(-1100, 260, 480, 150, 380, 60),
    ]).Symmetric()
    scene.Add("sidepods", pod, color=(0.72, 0.05, 0.06), gloss=0.5)

    scene.Add("floor", BoxMinMax(-1950, 1350, -560, 560, 30, 80), color=(0.1, 0.1, 0.12))
    scene.Add("diffuser", Extrude([(-1950, 60), (-2200, 190), (-2200, 120), (-1700, 40)], "xz", -400, 400), color=(0.1, 0.1, 0.12))

    rear_wing = Extrude([(-2260, 960), (-1950, 900), (-1930, 820), (-2260, 880)], "xz", -480, 480)
    lower_flap = Extrude([(-2220, 840), (-1970, 780), (-1960, 720), (-2220, 760)], "xz", -420, 420)
    rear_plate = BoxMinMax(-2260, -1880, 470, 495, 560, 980).Symmetric()
    pylon = BoxMinMax(-2060, -1960, -35, 35, 400, 780)
    scene.Add("rear_wing", rear_wing + lower_flap + rear_plate + pylon, color=(0.11, 0.11, 0.15), gloss=0.4)

    scene.Add("helmet", Sphere((330, 0, 590), 120, 8, 4), color=(0.95, 0.85, 0.15), gloss=0.7)

    front_wheel = Wheel((1450, 715, 330), 330, 360, "y", 12)
    rear_wheel = Wheel((-1500, 675, 360), 360, 450, "y", 12)
    scene.Add("front_wheels", front_wheel + front_wheel.Mirrored("y"), color=(0.08, 0.08, 0.09), gloss=0.15)
    scene.Add("rear_wheels", rear_wheel + rear_wheel.Mirrored("y"), color=(0.08, 0.08, 0.09), gloss=0.15)

    arms = None
    for x, hub_y, hub_z, body_y, spread in ((1450, 560, 330, 230, 150), (-1500, 460, 360, 270, 180)):
        for dz in (-90, 90):
            for dx in (-spread, spread):
                rod = Rod((x + dx, body_y, 270 + dz * 0.4 + 60), (x, hub_y, hub_z + dz * 0.2), 4, 3)
                arms = rod if arms is None else arms + rod
    scene.Add("suspension", arms.Symmetric(), color=(0.5, 0.52, 0.56))

    scene.Note((1450, 895, 150), "FRONT WHEEL DIA. 660 mm", dx=110, dy=90)
    return scene


if __name__ == "__main__":
    BuildScene().Render(sys.argv[1] if len(sys.argv) > 1 else "race_car.png")
