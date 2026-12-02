"""The Part 7b arena (draft section 2), built for the premise checks.

I build the NeuroMechFly legs-only locomotion configuration on flat
ground, spawn (0, 0, 0.8), plus the one food geom the draft registers:
a flat ground-level disc, radius 2.0 mm, height 0.05 mm, centre 30 mm
ahead of the spawn point on the straight walking line, at (30.0, 0.0) mm.

The radius changed from 0.5 mm to 2.0 mm when the P2 diagnosis
showed the 0.5 mm disc is narrower than the front-foot stance
pattern it has to intercept. On straight walks the closest any
front-tarsus segment comes to the disc centre measures 0.20 to
0.60 mm across the walks I ran, and the two front feet stand about
1.8 mm apart, so a 0.5 mm disc can be stepped over by gait-phase
luck even when the fly walks straight over it: one straight
decoder-profile walk grazed it for fewer than 10 physics steps and
never turned the event on. A 2.0 mm radius spans the stance gap
with margin over the worst graze measured, and contact stays a
sharp event: first force and event ON fall in the same chunk in
the check runs. The centre, height and flat ground-level form are
unchanged, and the disc is still the only food geom.

The controller initialisation changed with the same diagnosis.
The packaged controller starts its six CPG phases from a fixed
random draw, far from the tripod pattern its own phase biases
define: the two front legs start almost in phase instead of in
antiphase. At full command the first steps yaw the body about 11
degrees left, and with no heading feedback the heading stays
wrong for the whole walk. I reset the controller to the tripod
starting phases before every run: legs lf, lm, lh, rf, rm, rh at
0, pi, 0, pi, 0, pi, which is the pattern the network's own
tripod biases state, not a value I fitted. The phases advance in
lockstep during settle, so the relative pattern at t = 0 is the
tripod pattern whatever the settle length. With this reset the
scripted walk heads 0.4 degrees and the decoder-profile walk
heads 0.6 degrees, against 9.9 and 3.0 degrees before. Every
driver under this freeze builds its controller through
make_7b_controller below, so the reset is one shared definition,
not a step each driver has to remember.

Pairs: the disc is paired with the fly's contact-preset geoms exactly
as the ground plane is (the q5 pattern in the Part 5 arena builder),
same ContactParams, so the disc is a physical, contact-reporting
object. The front-tarsus subset (lf/rf tarsus1-5) is the set P2
verifies by geom name. The disc is NOT added to world.ground_geoms
(that list must stay length 1 or the leg ground-contact sensors the
settle protocol reads are disabled).

This module is the repo's Part 7b arena (draft section 2): it
was promoted here from the premise-check harness so every embodied
driver under this freeze builds its arena and controller from one
shared definition in the repo. The choices that are mine rather
than the draft's: the disc is paired with the full ground preset
(not front-tarsus only), following the q5 precedent that arena
geoms are paired exactly as the ground plane is; and the disc
centre height puts its top at ground + 0.05 mm (pos z 0.025,
half-height 0.025), the ground-level reading of the draft's
"flat ground-level disc".
"""
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src" / "body_qualification"))

import mujoco as mj  # noqa: E402
from flygym.compose.physics import ContactParams  # noqa: E402
from flygym.compose.world.flat_ground import FlatGroundWorld  # noqa: E402
from flygym.simulation import Simulation  # noqa: E402
from flygym.utils.math import Rotation3D  # noqa: E402
from flygym.utils.mjcf import GEOM_TYPES  # noqa: E402
from flygym_demo.complex_terrain import make_locomotion_fly  # noqa: E402
from flygym_demo.complex_terrain import HybridTurningController  # noqa: E402

from gate_common3 import food_contact_forces, geom_ids_for_bodies  # noqa: E402

FLY_NAME = "nmf"
SPAWN = (0.0, 0.0, 0.8)
DISC_CENTRE_XY_MM = (30.0, 0.0)
DISC_RADIUS_MM = 2.0
DISC_HEIGHT_MM = 0.05
# Tripod starting phases for the CPG, legs lf, lm, lh, rf, rm, rh:
# the two tripod groups (lf, rm, lh) and (rf, lm, rh) in antiphase.
# This is the pattern the network's own tripod phase biases state.
TRIPOD_START_PHASES = np.array([0.0, np.pi, 0.0, np.pi, 0.0, np.pi])


def make_7b_controller(sim):
    """The walk/halt controller for every run under this freeze.

    The packaged controller as constructed starts its CPG phases
    from a fixed random draw, which yaws the fly about 11 degrees
    left at full command. I reset it to the tripod starting phases
    above before any stepping, so the walk starts in tripod
    coordination and heads straight.
    """
    controller = HybridTurningController(timestep=sim.timestep)
    controller.reset(init_phases=TRIPOD_START_PHASES)
    return controller
FRONT_TARSUS_BODIES = tuple(
    f"nmf/{leg}_tarsus{n}" for leg in ("lf", "rf") for n in range(1, 6))


def build_7b_arena():
    """Build the Part 7b arena. Returns (fly, world, sim, record)."""
    world = FlatGroundWorld()
    cx, cy = DISC_CENTRE_XY_MM
    world.mjcf_root.worldbody.add_geom(
        type=GEOM_TYPES["cylinder"], name="food",
        pos=(cx, cy, DISC_HEIGHT_MM / 2.0),
        size=(DISC_RADIUS_MM, DISC_HEIGHT_MM / 2.0, 0))
    fly = make_locomotion_fly(name=FLY_NAME)
    world.add_fly(fly, SPAWN, Rotation3D("quat", (1, 0, 0, 0)))
    preset = type(fly).CONTACT_BODIES_PRESET_CLASS(
        "legs_thorax_abdomen_head")
    params = ContactParams()

    def add_pair(geom_name, arena_name):
        world.mjcf_root.add_pair(
            geomname1=geom_name, geomname2=arena_name,
            name=f"{geom_name}-{arena_name}",
            friction=params.get_friction_tuple(),
            solref=params.get_solref_tuple(),
            solimp=params.get_solimp_tuple(),
            margin=params.margin)

    paired_geoms = []
    for seg in preset.to_body_segments_list():
        for geom in fly.bodyseg_to_mjcfgeom[seg]:
            add_pair(geom.name, "food")
            paired_geoms.append(geom.name)
    sim = Simulation(world)
    sim.reset()
    m = sim.mj_model

    def gname(gid):
        return mj.mj_id2name(m, mj.mjtObj.mjOBJ_GEOM, gid) or ""

    pairs = set()
    for i in range(m.npair):
        pairs.add((gname(m.pair_geom1[i]), gname(m.pair_geom2[i])))
    front_tarsus_geoms = sorted(
        f"nmf/{leg}_tarsus{n}" for leg in ("lf", "rf")
        for n in range(1, 6))
    coverage = {}
    for g in front_tarsus_geoms:
        coverage[g] = bool((g, "food") in pairs or ("food", g) in pairs)
    record = {
        "disc": {"name": "food", "type": "cylinder",
                 "radius_mm": DISC_RADIUS_MM,
                 "height_mm": DISC_HEIGHT_MM,
                 "centre_xy_mm": list(DISC_CENTRE_XY_MM),
                 "centre_z_mm": DISC_HEIGHT_MM / 2.0,
                 "top_z_mm": DISC_HEIGHT_MM},
        "spawn": list(SPAWN),
        "paired_geoms_with_food": sorted(paired_geoms),
        "n_pairs_total": len(pairs),
        "front_tarsus_coverage_by_geom_name": coverage,
        "front_tarsus_all_paired": bool(all(coverage.values())),
        "food_geom_present": bool(
            mj.mj_name2id(m, mj.mjtObj.mjOBJ_GEOM, "food") >= 0),
    }
    return fly, world, sim, record


def front_tarsus_geom_ids(sim):
    """Geom ids of the front-tarsus segments on this sim."""
    return geom_ids_for_bodies(sim, FRONT_TARSUS_BODIES)


def food_forces(sim, food_gid, tarsus_gids):
    """(labrum_N, front_tarsus_N) vs the food geom; labrum is empty
    on this body, so the first value is always 0.0."""
    return food_contact_forces(sim, food_gid, set(), tarsus_gids)
