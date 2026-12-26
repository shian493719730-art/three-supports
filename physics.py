"""Replay the 1.02–2.12 s suffix from an integration-state checkpoint."""
import math
import numpy as np
import mujoco as mj
from policy import XY, validate

RAMP = np.sin(np.arange(1, 801) / 800 * np.pi / 2)**2
STATE = mj.mjtState.mjSTATE_INTEGRATION
LIMIT = mj.mjtConstraint.mjCNSTR_LIMIT_JOINT


class Rig:
    def __init__(self, xml, checkpoint, scale):
        if mj.__version__ != '3.4.0':
            raise RuntimeError('the saved integration state requires MuJoCo 3.4.0')
        self.c = checkpoint
        self.scale = scale
        m = self.m = mj.MjModel.from_xml_string(xml)
        plate = m.body('plate')
        plate.mass[0] = checkpoint['mass']
        plate.ipos[:] = checkpoint['offset']
        plate.inertia[:] = checkpoint['inertia']
        m.dof_damping[:] = checkpoint['damping']
        m.jnt_stiffness[:] = checkpoint['stiffness']
        m.opt.timestep /= scale
        mj.mj_setConst(m, mj.MjData(m))
        if len(checkpoint['state']) != mj.mj_stateSize(m, STATE) or m.nq != 9:
            raise ValueError('invalid integration state')
        self.pads = {m.geom('pad' + s).id for s in 'ABC'}

    def run(self, position, delta):
        delta = validate(delta, position)
        c, m = self.c, self.m
        d = mj.MjData(m)
        mj.mj_setState(m, d, np.array(c['state']), STATE)
        if abs(d.time - 1.02) > 1e-9 or not np.array_equal(d.ctrl, position):
            raise ValueError('observation and physical state disagree')
        curve = np.array(position) + .001*RAMP[:, None]*np.array(delta)
        speed = 4e6*np.max(np.abs(np.diff(curve, axis=0, prepend=np.array([position]))))
        cap = 2000*math.sin(math.pi/1200)*max(position)*1000
        if not (0 <= curve.min() <= curve.max() <= .012 and speed <= cap + 1e-8):
            raise ValueError('invalid motion')
        normal = d.body('plate').xmat
        low = 1.
        path, prev = c['path'], np.array(c['previous'])
        contact, limited = True, False
        for frame in range(220):
            for tick in range(20):
                if frame < 40:
                    d.ctrl[:] = curve[20*frame + tick]
                for _ in range(self.scale):
                    mj.mj_step(m, d)
                    contact &= d.ncon == 3
                    low = min(low, normal[8])
                    if d.nefc != d.ncon:
                        limited |= bool(np.any(d.efc_type == LIMIT))
            mj.mj_forward(m, d)
            contact &= d.ncon == 3
            low = min(low, normal[8])
            limited |= bool(np.any(d.efc_type == LIMIT))
            now = d.sensordata[::2] * 1000
            path += float(np.abs(now - prev).sum())
            prev = now
        if d.warning.number.any() or abs(d.time - 2.12) > 1e-8 or not np.isfinite(d.qpos).all():
            raise RuntimeError('invalid integration')
        peak = max(c['peak'], math.degrees(math.acos(float(np.clip(low, -1., 1.)))))
        z = d.body('plate').xpos[2]
        error = max(abs(1000*(z - (.005 + (normal[2]*x + normal[5]*y)/1000) / normal[8] - .105))
                    for x, y in XY)
        contact &= self.pads.issubset(set(d.contact.geom.flat))
        ok = contact and not limited and c['min_load'] > 0 and peak <= .8 and error <= .15
        return dict(ok=bool(ok), error=float(error), peak=float(peak), path=float(path))
