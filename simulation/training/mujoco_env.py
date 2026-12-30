"""MuJoCo training-interface wrapper for ATLAS-01 (K1-M10-A).

Implements the proposed reset()/step() training contract from
docs/K1/ai_training_interface_spec.md section 3 over the canonical,
read-only MuJoCo model (simulation/mujoco/atlas01.xml). Observation and
action spaces follow section 2; safety clipping follows section 6;
reproducibility metadata follows section 3.3; reward and termination
follow section 4 (all PROPOSED, unverified placeholders).

This wrapper establishes interface compatibility for the MuJoCo path only.
It does NOT establish standing, locomotion, grasping, or physical validation,
and does not modify any canonical file on disk (the MJCF is read-only here;
the loaded model is not structurally modified).

Status / provenance
-------------------
All robot numbers (joint order, limits, torque_max_nm, velocity_max_rad_s,
timestep, gravity, floor friction, sensors) come from
requirements/atlas01_config.json and the generated MJCF at runtime via
atlas_core; nothing is duplicated or hard-coded.

Actuation is PROVISIONAL PROVISIONAL_ASSUMED_ACTUATOR_PARAMETERS
(source ASSUMED_CONTROL_DESIGN_PLACEHOLDER_NOT_SUPPLIER_DATA; static-load-case
sizing targets, no supplier data, no hardware selected). Sensor values are
provisional (simulation/sensors/sensor_models.py: supplier_data = False) with
a documented replacement trigger. Neither is supplier-verified.

Unresolved / PROPOSED decisions (not tuned, not validated):
- reward weights (section 4.1): placeholder weights below, TBD by implementer;
- fall threshold pelvis_z (section 4.2): PROPOSED_FALL_THRESHOLD_M below, TBD;
- max_episode_steps (section 3.2): PROPOSED_MAX_EPISODE_STEPS below, mirrors
  requirements/scenarios/nominal.json (5000 steps @ 0.002 s = 10.0 s);
- out-of-range actions are rejected with ValueError (fail-fast safety) rather
  than silently clipped per section 6.1; this is the acceptance-criteria
  interpretation ("Reject malformed, non-finite, or out-of-range actions");
- camera observations O12/O13 require future implementation (section 2.1) and
  are not part of the observation;
- actuator-variation scaling (section 1.3) is not applied by default; it is a
  documented future hook, not wired into step().

Design notes
------------
- Joint/action order is config.joints order (25 hinge joints): waist, neck,
  right arm (5), left arm (5), right leg (6), left leg (6).
- The root is a free joint on the pelvis: qpos[0:3] position, qpos[3:7] unit
  quaternion (w,x,y,z), qvel[0:3] linear velocity, qvel[3:6] angular velocity.
- Sensors are read from data.sensordata via the MJCF sensor addresses:
  imu_torso_acc, imu_torso_gyro, foot_contact_left, foot_contact_right.
- torso_tilt (O9) is computed from the torso_link orientation (arccos of the
  world z-axis dot product) because the sensor bridge (sensor_models.py) is
  not part of this wrapper; marked provisional.
"""

from __future__ import annotations

import sys
from pathlib import Path

import mujoco
import numpy as np

_REPO_ROOT = Path(__file__).resolve().parent.parent.parent
_SCRIPTS_DIR = _REPO_ROOT / "scripts"
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

import atlas_core as core

MJCF_REL = Path("simulation") / "mujoco" / "atlas01.xml"
CONFIG_REL = Path("requirements") / "atlas01_config.json"

# ---------------------------------------------------------------------------
# PROPOSED thresholds / horizons (section 4). All unverified placeholders.
# ---------------------------------------------------------------------------

# Nominal pelvis z ~0.9 m (MJCF zero-pose comment). PROPOSED fall threshold,
# well below standing height. Must be fixed before evaluation and never tuned
# after seeing results (spec section 3.3 / Mission 007 discipline).
PROPOSED_FALL_THRESHOLD_M = 0.40

# Mirrors requirements/scenarios/nominal.json: 5000 steps @ 0.002 s = 10.0 s.
PROPOSED_MAX_EPISODE_STEPS = 5000

# Mirrors scenario max_joint_limit_violation_rad <= 0.001 rad.
PROPOSED_JOINT_LIMIT_VIOLATION_TOL_RAD = 0.001

# PROPOSED reward weights (section 4.1). TBD; all terms unverified.
PROPOSED_REWARD_WEIGHTS = {
    "r_upright": 1.0,
    "r_height": 1.0,
    "r_progress": 0.5,
    "r_effort": 0.1,
    "r_contact": 0.5,
    "r_limits": 1.0,
}

# Observation field keys (section 2.1, O1-O11; O12/O13 cameras future work).
OBS_JOINT_POSITION = "joint_position"
OBS_JOINT_VELOCITY = "joint_velocity"
OBS_PELVIS_POSITION = "pelvis_position"
OBS_PELVIS_ORIENTATION = "pelvis_orientation"
OBS_PELVIS_LINEAR_VELOCITY = "pelvis_linear_velocity"
OBS_PELVIS_ANGULAR_VELOCITY = "pelvis_angular_velocity"
OBS_IMU_ACCELEROMETER = "imu_accelerometer"
OBS_IMU_GYRO = "imu_gyro"
OBS_TORSO_TILT = "torso_tilt"
OBS_LEFT_FOOT_CONTACT = "left_foot_contact"
OBS_RIGHT_FOOT_CONTACT = "right_foot_contact"

NUMERIC_OBS_FIELDS = (
    OBS_JOINT_POSITION,
    OBS_JOINT_VELOCITY,
    OBS_PELVIS_POSITION,
    OBS_PELVIS_ORIENTATION,
    OBS_PELVIS_LINEAR_VELOCITY,
    OBS_PELVIS_ANGULAR_VELOCITY,
    OBS_IMU_ACCELEROMETER,
    OBS_IMU_GYRO,
)
# O1-O8 concatenated numeric vector size (section 2.1): 69 floats.
NUMERIC_OBS_SIZE = 25 + 25 + 3 + 4 + 3 + 3 + 3 + 3  # 69


class MuJoCoTrainingEnv:
    """Gymnasium-style MuJoCo environment over the canonical ATLAS-01 MJCF.

    Parameters
    ----------
    mjcf_path:
        Path to the MuJoCo MJCF. Defaults to the generated canonical
        simulation/mujoco/atlas01.xml (read-only; never modified).
    config_path:
        Path to the robot config. Defaults to requirements/atlas01_config.json
        (single source of truth; never modified).
    max_episode_steps:
        Episode truncation horizon. Defaults to PROPOSED_MAX_EPISODE_STEPS
        (5000 @ 0.002 s = 10.0 s, mirroring nominal.json).
    fall_threshold_m:
        Pelvis-z fall termination threshold (m). Defaults to
        PROPOSED_FALL_THRESHOLD_M (0.40 m).
    """

    def __init__(
        self,
        mjcf_path=None,
        config_path=None,
        max_episode_steps=None,
        fall_threshold_m=None,
    ):

        self.mujoco = mujoco
        self.cfg = core.load_config(config_path)
        self.mjcf_path = Path(mjcf_path) if mjcf_path else (_REPO_ROOT / MJCF_REL)
        self.config_path = (
            Path(config_path) if config_path else (_REPO_ROOT / CONFIG_REL)
        )

        self.model = self.mujoco.MjModel.from_xml_path(str(self.mjcf_path))
        self.data = self.mujoco.MjData(self.model)

        self.max_episode_steps = (
            int(max_episode_steps)
            if max_episode_steps is not None
            else PROPOSED_MAX_EPISODE_STEPS
        )
        self.fall_threshold_m = (
            float(fall_threshold_m)
            if fall_threshold_m is not None
            else PROPOSED_FALL_THRESHOLD_M
        )

        self._setup_model_references()
        self._setup_spaces()

        # Episode state.
        self.step_count = 0
        self.seed = None
        self.scenario_id = None
        self.rng = None

        # Reproducibility metadata (section 3.3), captured at construction so it
        # is stable across reset() calls for the same process.
        self.repro_info = {
            "config_sha256": core.config_sha256(self.config_path),
            "mujoco_version": self.mujoco.__version__,
            "timestep_s": float(self.model.opt.timestep),
            "gravity_m_s2": float(abs(self.model.opt.gravity[2])),
            "integrator": mujoco.mjtIntegrator(int(self.model.opt.integrator))
            .name.lower()
            .removeprefix("mjint_"),
            "floor_friction": [
                float(v) for v in self.cfg["simulation_defaults"]["floor_friction"]
            ],
            "simulation_only": True,
        }

    # ------------------------------------------------------------------ setup

    def _setup_model_references(self):
        """Resolve named model elements and validate the required objects exist.

        Reads everything from the config + generated model; raises ValueError
        with a clear message if any required object is missing or mismatched.
        """
        model = self.model
        cfg = self.cfg
        joints = cfg["joints"]
        self.joint_names = [joint["name"] for joint in joints]
        self.n_joints = len(self.joint_names)
        if self.n_joints != 25:
            raise ValueError(
                f"expected 25 hinge joints in config, found {self.n_joints}"
            )

        self.joint_qpos_adr = np.zeros(self.n_joints, dtype=int)
        self.joint_dof_adr = np.zeros(self.n_joints, dtype=int)
        self.act_ids = np.zeros(self.n_joints, dtype=int)
        self.torque_max = np.zeros(self.n_joints, dtype=float)
        self.velocity_max = np.zeros(self.n_joints, dtype=float)
        self.limit_lo = np.zeros(self.n_joints, dtype=float)
        self.limit_hi = np.zeros(self.n_joints, dtype=float)

        mjOBJ_JOINT = self.mujoco.mjtObj.mjOBJ_JOINT
        mjOBJ_ACTUATOR = self.mujoco.mjtObj.mjOBJ_ACTUATOR
        mjOBJ_BODY = self.mujoco.mjtObj.mjOBJ_BODY
        mjOBJ_GEOM = self.mujoco.mjtObj.mjOBJ_GEOM
        mjOBJ_SENSOR = self.mujoco.mjtObj.mjOBJ_SENSOR
        mjJNT_HINGE = self.mujoco.mjtJoint.mjJNT_HINGE
        mjTRN_JOINT = self.mujoco.mjtTrn.mjTRN_JOINT

        for index, joint in enumerate(joints):
            name = joint["name"]
            joint_id = int(self.mujoco.mj_name2id(model, mjOBJ_JOINT, name))
            if joint_id < 0:
                raise ValueError(f"joint {name!r} not found in the generated model")
            if int(model.jnt_type[joint_id]) != int(mjJNT_HINGE):
                raise ValueError(f"joint {name!r} is not a MuJoCo hinge")
            actuator_name = f"{name}_actuator"
            actuator_id = int(
                self.mujoco.mj_name2id(model, mjOBJ_ACTUATOR, actuator_name)
            )
            if actuator_id < 0:
                raise ValueError(
                    f"actuator {actuator_name!r} not found in the generated model"
                )
            if (
                int(model.actuator_trntype[actuator_id]) != int(mjTRN_JOINT)
                or int(model.actuator_trnid[actuator_id, 0]) != joint_id
            ):
                raise ValueError(
                    f"actuator {actuator_name!r} does not drive joint {name!r}"
                )
            lo, hi = [float(v) for v in joint["limit_rad"]]
            self.joint_qpos_adr[index] = int(model.jnt_qposadr[joint_id])
            self.joint_dof_adr[index] = int(model.jnt_dofadr[joint_id])
            self.act_ids[index] = actuator_id
            self.torque_max[index] = float(joint["torque_max_nm"])
            self.velocity_max[index] = float(joint["velocity_max_rad_s"])
            self.limit_lo[index] = lo
            self.limit_hi[index] = hi

        # Exactly 25 actuators, one per hinge joint, in config order.
        if int(model.nu) != self.n_joints:
            raise ValueError(
                f"expected {self.n_joints} actuators, found {int(model.nu)}"
            )
        actuator_names = [
            self.mujoco.mj_id2name(model, mjOBJ_ACTUATOR, int(aid))
            for aid in self.act_ids
        ]
        expected_actuator_names = [f"{name}_actuator" for name in self.joint_names]
        if actuator_names != expected_actuator_names:
            raise ValueError("MJCF actuator order does not match config.joints order")

        # Scene bodies / geoms for contact and tilt computations.
        root_link = cfg["frames"]["root_link"]
        root_body_id = int(self.mujoco.mj_name2id(model, mjOBJ_BODY, root_link))
        self.root_body_id = root_body_id
        for link_name in ("torso_link", "right_foot_link", "left_foot_link"):
            body_id = int(self.mujoco.mj_name2id(model, mjOBJ_BODY, link_name))
            setattr(self, f"body_{link_name}", body_id)

        self.floor_geom_id = int(self.mujoco.mj_name2id(model, mjOBJ_GEOM, "floor"))
        if self.floor_geom_id < 0:
            raise ValueError("floor geom 'floor' not found in the generated model")

        self.foot_geom_ids = set()
        for link_name in ("right_foot_link", "left_foot_link"):
            body_id = getattr(self, f"body_{link_name}")
            start = int(model.body_geomadr[body_id])
            count = int(model.body_geomnum[body_id])
            for gid in range(start, start + count):
                if (
                    int(model.geom_contype[gid]) != 0
                    or int(model.geom_conaffinity[gid]) != 0
                ):
                    self.foot_geom_ids.add(int(gid))
        if not self.foot_geom_ids:
            raise ValueError("foot bodies have no collision geoms")

        # Sensor addresses for slicing data.sensordata.
        mjOBJ_SENSOR = self.mujoco.mjtObj.mjOBJ_SENSOR
        self.sensor_adr = {}
        self.sensor_dim = {}
        for sname in (
            "imu_torso_acc",
            "imu_torso_gyro",
            "foot_contact_left",
            "foot_contact_right",
        ):
            sid = int(self.mujoco.mj_name2id(model, mjOBJ_SENSOR, sname))
            if sid < 0:
                raise ValueError(f"sensor {sname!r} not found in the generated model")
            self.sensor_adr[sname] = int(model.sensor_adr[sid])
            self.sensor_dim[sname] = int(model.sensor_dim[sid])

    def _setup_spaces(self):
        """Document the observation/action shapes (section 2). No gymnasium import."""
        self.action_shape = (self.n_joints,)  # (25,), N*m, one torque per joint
        self.observation_shapes = {
            OBS_JOINT_POSITION: (self.n_joints,),  # rad
            OBS_JOINT_VELOCITY: (self.n_joints,),  # rad/s
            OBS_PELVIS_POSITION: (3,),  # m
            OBS_PELVIS_ORIENTATION: (4,),  # unit quat w,x,y,z
            OBS_PELVIS_LINEAR_VELOCITY: (3,),  # m/s
            OBS_PELVIS_ANGULAR_VELOCITY: (3,),  # rad/s
            OBS_IMU_ACCELEROMETER: (3,),  # m/s^2
            OBS_IMU_GYRO: (3,),  # rad/s
            OBS_TORSO_TILT: (),  # rad (scalar)
            OBS_LEFT_FOOT_CONTACT: (),  # bool
            OBS_RIGHT_FOOT_CONTACT: (),  # bool
        }

    # ------------------------------------------------------------------ reset

    def reset(self, options=None):
        """Reset the simulation to the zero configuration.

        Parameters
        ----------
        options:
            Optional dict with keys ``seed`` (int), ``scenario_id`` (str) and
            ``initial_pose`` (array-like of 25 joint positions in rad, defaults
            to the zero pose). ``initial_pose`` is PROPOSED (spec section 3.1).

        Returns
        -------
        observation:
            Dict of observation fields (section 2.1) at the zero configuration.
        info:
            Reproducibility metadata (section 3.3) plus reset semantics.
        """
        options = options or {}
        seed = options.get("seed", None)
        self.scenario_id = options.get("scenario_id", None)
        self.seed = seed
        self.rng = (
            np.random.default_rng(seed) if seed is not None else np.random.default_rng()
        )
        self.step_count = 0

        data = self.data
        model = self.model
        self.mujoco.mj_resetData(model, data)

        root_link = self.cfg["frames"]["root_joint"]
        root_id = int(
            self.mujoco.mj_name2id(model, self.mujoco.mjtObj.mjOBJ_JOINT, root_link)
        )
        root_qpos_adr = int(model.jnt_qposadr[root_id])

        # Zero pose: pelvis at [0, 0, 0.9], unit quaternion, zero velocity,
        # every hinged joint at 0 rad (or initial_pose if provided).
        data.qpos[root_qpos_adr + 0] = 0.0
        data.qpos[root_qpos_adr + 1] = 0.0
        data.qpos[root_qpos_adr + 2] = float(
            core.root_height_offset(self.cfg)
        )  # ~0.9 m, derived from geometry
        data.qpos[root_qpos_adr + 3] = 1.0  # quat w
        data.qpos[root_qpos_adr + 4] = 0.0
        data.qpos[root_qpos_adr + 5] = 0.0
        data.qpos[root_qpos_adr + 6] = 0.0
        data.qvel[:] = 0.0

        initial_pose = options.get("initial_pose", None)
        if initial_pose is not None:
            initial_pose = np.asarray(initial_pose, dtype=float)
            if initial_pose.ndim != 1 or initial_pose.shape[0] != self.n_joints:
                raise ValueError(
                    f"initial_pose must be a 1-D array of {self.n_joints} joint "
                    f"positions, got shape {initial_pose.shape}"
                )
            if not np.all(np.isfinite(initial_pose)):
                raise ValueError("initial_pose contains non-finite values")
            if np.any(initial_pose < self.limit_lo) or np.any(
                initial_pose > self.limit_hi
            ):
                raise ValueError("initial_pose is outside joint position limits")
            data.qpos[self.joint_qpos_adr] = initial_pose

        self.mujoco.mj_forward(model, data)

        observation = self._get_observation()
        info = self._info(episode_complete=False)
        info.update(
            {
                "reset": True,
                "reset_semantics": "zero configuration: all hinged joints at 0 rad, "
                "pelvis at zero pose (z ~0.9 m), zero velocity",
                "seed": self.seed,
                "scenario_id": self.scenario_id,
                "initial_pose": initial_pose is not None,
            }
        )
        return observation, info

    # ------------------------------------------------------------------ step

    def step(self, action):
        """Advance the simulation by one timestep.

        Parameters
        ----------
        action:
            joint_torque_command[25] in N*m, one torque per hinge joint in
            config.joints order (section 2.2). Must be finite and within
            per-joint [-torque_max_nm, +torque_max_nm]; out-of-range actions are
            rejected (ValueError) rather than silently clipped.

        Returns
        -------
        (observation, reward, terminated, truncated, info)
        """
        command = self._validate_action(action)

        data = self.data
        model = self.model
        data.ctrl[self.act_ids] = command
        self.mujoco.mj_step(model, data)
        self.step_count += 1

        observation = self._get_observation()
        joint_limit_violation = self._joint_limit_violation()
        terminated = self._is_terminated(observation, joint_limit_violation)
        truncated = bool(self.step_count >= self.max_episode_steps)
        reward = self._compute_reward(observation, command, joint_limit_violation)
        info = self._info(episode_complete=terminated or truncated)
        info.update(
            {
                "step": int(self.step_count),
                "timestep_s": float(model.opt.timestep),
                "time_s": float(data.time),
                "pelvis_z_m": float(observation[OBS_PELVIS_POSITION][2]),
                "torso_tilt_rad": float(observation[OBS_TORSO_TILT]),
                "left_foot_contact": bool(observation[OBS_LEFT_FOOT_CONTACT]),
                "right_foot_contact": bool(observation[OBS_RIGHT_FOOT_CONTACT]),
                "both_feet_contact": bool(
                    observation[OBS_LEFT_FOOT_CONTACT]
                    and observation[OBS_RIGHT_FOOT_CONTACT]
                ),
                "non_foot_floor_contact": bool(self._non_foot_contact()),
                "max_utilisation": float(np.max(np.abs(command) / self.torque_max)),
                "max_commanded_torque_nm": float(np.max(np.abs(command))),
                "max_applied_torque_nm": float(
                    np.max(np.abs(data.actuator_force[self.act_ids]))
                ),
                "max_joint_limit_violation_rad": float(joint_limit_violation),
                "max_hinge_speed_rad_s": float(
                    np.max(np.abs(data.qvel[self.joint_dof_adr]))
                ),
                "max_command_excess_nm": 0.0,  # actions are validated; never exceed limits
                "max_applied_excess_nm": float(
                    max(
                        0.0,
                        np.max(
                            np.abs(data.actuator_force[self.act_ids]) - self.torque_max
                        ),
                    )
                ),
                "terminated": bool(terminated),
                "truncated": bool(truncated),
                "reward": float(reward),
            }
        )
        return observation, float(reward), bool(terminated), bool(truncated), info

    # ------------------------------------------------------------------ action validation

    def _validate_action(self, action):
        """Validate and return a contiguous float64 action array.

        Rejects malformed (wrong shape), non-finite, and out-of-range actions
        with ValueError (fail-fast safety per acceptance criteria).
        """
        arr = np.asarray(action, dtype=float)
        if arr.ndim != 1 or arr.shape[0] != self.n_joints:
            raise ValueError(
                f"action must be a 1-D array of {self.n_joints} torques (N*m), "
                f"got shape {arr.shape}"
            )
        if not np.all(np.isfinite(arr)):
            raise ValueError("action contains non-finite values (NaN or Inf)")
        if np.any(np.abs(arr) > self.torque_max):
            over = int(np.argmax(np.abs(arr) - self.torque_max > 0.0))
            raise ValueError(
                f"action[{over}] for joint {self.joint_names[over]!r} = "
                f"{float(arr[over]):.3f} N*m exceeds torque_max_nm "
                f"{float(self.torque_max[over]):.3f} N*m"
            )
        return arr

    # ------------------------------------------------------------------ observation

    def _get_observation(self):
        """Assemble the observation vector from mjData (section 2.1)."""
        data = self.data
        qpos = data.qpos
        qvel = data.qvel

        joint_position = np.array(
            [float(qpos[self.joint_qpos_adr[i]]) for i in range(self.n_joints)],
            dtype=float,
        )
        joint_velocity = np.array(
            [float(qvel[self.joint_dof_adr[i]]) for i in range(self.n_joints)],
            dtype=float,
        )

        pelvis_position = np.array(qpos[0:3], dtype=float).copy()
        pelvis_orientation = np.array(qpos[3:7], dtype=float).copy()  # w,x,y,z
        pelvis_linear_velocity = np.array(qvel[0:3], dtype=float).copy()
        pelvis_angular_velocity = np.array(qvel[3:6], dtype=float).copy()

        acc_adr = self.sensor_adr["imu_torso_acc"]
        acc_dim = self.sensor_dim["imu_torso_acc"]
        gyro_adr = self.sensor_adr["imu_torso_gyro"]
        gyro_dim = self.sensor_dim["imu_torso_gyro"]
        imu_accelerometer = np.array(
            data.sensordata[acc_adr : acc_adr + acc_dim], dtype=float
        ).copy()
        imu_gyro = np.array(
            data.sensordata[gyro_adr : gyro_adr + gyro_dim], dtype=float
        ).copy()

        left_adr = self.sensor_adr["foot_contact_left"]
        right_adr = self.sensor_adr["foot_contact_right"]
        left_foot_contact = bool(float(data.sensordata[left_adr]) > 0.0)
        right_foot_contact = bool(float(data.sensordata[right_adr]) > 0.0)

        torso_tilt = self._torso_tilt_rad()

        return {
            OBS_JOINT_POSITION: joint_position,
            OBS_JOINT_VELOCITY: joint_velocity,
            OBS_PELVIS_POSITION: pelvis_position,
            OBS_PELVIS_ORIENTATION: pelvis_orientation,
            OBS_PELVIS_LINEAR_VELOCITY: pelvis_linear_velocity,
            OBS_PELVIS_ANGULAR_VELOCITY: pelvis_angular_velocity,
            OBS_IMU_ACCELEROMETER: imu_accelerometer,
            OBS_IMU_GYRO: imu_gyro,
            OBS_TORSO_TILT: float(torso_tilt),
            OBS_LEFT_FOOT_CONTACT: left_foot_contact,
            OBS_RIGHT_FOOT_CONTACT: right_foot_contact,
        }

    def _torso_tilt_rad(self):
        """Torso tilt from the torso_link world orientation (radians).

        O9 is nominally bridge-derived from the IMU (sensor_models.py bridge);
        the bridge is not part of this wrapper, so tilt is computed from the
        torso_link xmat z-axis. Provisional.
        """
        xmat = np.asarray(self.data.xmat[self.body_torso_link], dtype=float).reshape(
            3, 3
        )
        cos_angle = float(np.clip(xmat[2, 2], -1.0, 1.0))
        return float(np.arccos(cos_angle))

    # ------------------------------------------------------------------ reward / termination

    def _joint_limit_violation(self):
        """Maximum joint position-limit violation (rad), 0.0 when within limits."""
        q = np.array(
            [
                float(self.data.qpos[self.joint_qpos_adr[i]])
                for i in range(self.n_joints)
            ],
            dtype=float,
        )
        return float(
            np.max(np.maximum(np.maximum(self.limit_lo - q, q - self.limit_hi), 0.0))
        )

    def _non_foot_contact(self):
        """True if any non-foot geom is in contact with the floor."""
        data = self.data
        floor = self.floor_geom_id
        for index in range(int(data.ncon)):
            contact = data.contact[index]
            g1, g2 = int(contact.geom1), int(contact.geom2)
            if g1 == floor:
                other = g2
            elif g2 == floor:
                other = g1
            else:
                continue
            if other not in self.foot_geom_ids:
                return True
        return False

    def _is_terminated(self, observation, joint_limit_violation):
        """Evaluate proposed termination conditions (section 4.2)."""
        pelvis_z = float(observation[OBS_PELVIS_POSITION][2])
        if pelvis_z < self.fall_threshold_m:
            return True
        if joint_limit_violation > PROPOSED_JOINT_LIMIT_VIOLATION_TOL_RAD:
            return True
        if self._non_foot_contact():
            return True
        state_finite = bool(
            np.all(np.isfinite(self.data.qpos))
            and np.all(np.isfinite(self.data.qvel))
            and np.all(np.isfinite(self.data.ctrl))
        )
        return bool(not state_finite)

    def _compute_reward(self, observation, command, joint_limit_violation):
        """Proposed weighted reward (section 4.1). All weights are TBD placeholders."""
        weights = PROPOSED_REWARD_WEIGHTS
        torso_tilt = float(observation[OBS_TORSO_TILT])
        pelvis_z = float(observation[OBS_PELVIS_POSITION][2])
        standing_height = float(core.root_height_offset(self.cfg))

        r_upright = -abs(torso_tilt)
        r_height = -abs(pelvis_z - standing_height)
        r_progress = float(observation[OBS_PELVIS_LINEAR_VELOCITY][0])  # forward +X
        utilisation = np.abs(command) / self.torque_max
        r_effort = -float(np.sum(utilisation * utilisation))
        r_contact = (
            1.0
            if (
                bool(observation[OBS_LEFT_FOOT_CONTACT])
                and bool(observation[OBS_RIGHT_FOOT_CONTACT])
            )
            else 0.0
        )
        r_limits = -float(joint_limit_violation)

        reward = (
            weights["r_upright"] * r_upright
            + weights["r_height"] * r_height
            + weights["r_progress"] * r_progress
            + weights["r_effort"] * r_effort
            + weights["r_contact"] * r_contact
            + weights["r_limits"] * r_limits
        )
        return float(reward)

    # ------------------------------------------------------------------ info

    def _info(self, episode_complete=False):
        info = dict(self.repro_info)
        info.update(
            {
                "episode_complete": bool(episode_complete),
                "max_episode_steps": int(self.max_episode_steps),
                "fall_threshold_m": float(self.fall_threshold_m),
                "joint_limit_violation_tol_rad": float(
                    PROPOSED_JOINT_LIMIT_VIOLATION_TOL_RAD
                ),
            }
        )
        return info

    # ------------------------------------------------------------------ introspection

    def action_space(self):
        """Return the documented action space (section 2.2)."""
        return {
            "shape": self.action_shape,
            "dtype": "float64",
            "units": "N*m",
            "low": [-float(v) for v in self.torque_max],
            "high": [float(v) for v in self.torque_max],
            "description": "joint_torque_command[25], one torque per hinge joint in config.joints order",
        }

    def observation_space(self):
        """Return the documented observation space (section 2.1)."""
        return {
            "fields": dict(self.observation_shapes),
            "numeric_vector_size": NUMERIC_OBS_SIZE,
            "numeric_fields": list(NUMERIC_OBS_FIELDS),
            "note": "O12/O13 camera images require future implementation (section 2.1)",
        }
