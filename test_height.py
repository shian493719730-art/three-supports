"""Calibrate the height score. The ray test is optional and requires the physics environment."""

import importlib.util
import math
import unittest

from plate_height import height_errors
from policy import XY


class HeightTests(unittest.TestCase):
    def test_absolute_reference(self):
        for centre_m, lift_error_mm in ((.105, -5.), (.110, 0.), (.1102, .2)):
            for error in height_errors(centre_m, (0., 0., 1.), XY):
                self.assertAlmostEqual(error, lift_error_mm, places=10)

    def test_tilt_about_y(self):
        # The underside at x=0 is exactly on target. Slope is -1 mm per metre.
        tilt = math.atan(.001)
        centre = .105 + .005 / math.cos(tilt)
        normal = (math.sin(tilt), 0., math.cos(tilt))
        for actual, expected in zip(height_errors(centre, normal, XY), (-.060, .030, .030)):
            self.assertAlmostEqual(actual, expected, places=10)

    def test_slope_along_y(self):
        # The two rear supports are on opposite sides of y=0.
        tilt = math.atan(.001)
        centre = .105 + .005 / math.cos(tilt)
        normal = (0., math.sin(tilt), math.cos(tilt))
        h = .03 * math.sqrt(3)
        for actual, expected in zip(height_errors(centre, normal, XY), (0., -h, h)):
            self.assertAlmostEqual(actual, expected, places=10)

    def test_rotating_points_and_normal_together(self):
        a, b = .001, -.002
        c = math.sqrt(1 - a*a - b*b)
        rotated = tuple((-x, -y) for x, y in XY)
        original = height_errors(.110, (a, b, c), XY)
        self.assertEqual(original, height_errors(.110, (-a, -b, c), rotated))
        wrong = height_errors(.110, (-a, -b, c), XY)
        self.assertGreater(max(abs(x-y) for x, y in zip(original, wrong)), .1)

    def test_invalid_pose(self):
        for normal in ((0, 0, 0), (0, 0, -1), (math.nan, 0, 1)):
            with self.assertRaises(ValueError):
                height_errors(.110, normal, XY)

    @unittest.skipUnless(importlib.util.find_spec("mujoco") and importlib.util.find_spec("numpy"),
                         "install requirements.txt for the MuJoCo ray check")
    def test_rays_at_all_saved_handoffs(self):
        import mujoco as mj
        import numpy as np
        from physics import Rig, STATE
        from run import KEYS, load

        archive = load("physics")
        self.assertEqual(set(archive["worlds"]), set(KEYS))
        up = np.array([0., 0., 1.])
        checked = 0
        for key in KEYS:
            name, rate, _ = key.split("/")
            saved = archive["worlds"][key]
            m = Rig(archive["xml"][name], saved, int(rate)).m
            data = mj.MjData(m)
            mj.mj_setState(m, data, np.asarray(saved["state"]), STATE)
            mj.mj_forward(m, data)
            plate = data.body("plate")
            errors = height_errors(plate.xpos[2], plate.xmat[2::3], XY)
            geom, box = m.geom("object"), data.geom("object")
            self.assertEqual(int(geom.type[0]), int(mj.mjtGeom.mjGEOM_BOX))
            for i, label in enumerate("ABC"):
                # Read actual pad coordinates independently of the scoring points.
                origin = data.geom("pad" + label).xpos.copy()
                origin[2] = 0.
                distance = mj.mju_rayGeom(box.xpos, box.xmat, geom.size, origin, up, geom.type[0])
                self.assertGreater(distance, 0., key)
                self.assertAlmostEqual(errors[i], 1000*distance - 105, delta=1e-8,
                                       msg=key + " at pad " + label)
                checked += 1
        self.assertEqual(checked, 1152)


if __name__ == "__main__":
    unittest.main()
