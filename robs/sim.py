"""Core MuJoCo simulation loop.

Provides init_sim / step / close for running a timed MuJoCo stepping loop
with a passive GUI viewer, plus load_humanoid for the humanoid MJCF model.
"""

import os
import time

import mujoco
import mujoco.viewer

_model = None
_data = None
_viewer = None

HUMANOID_XML = os.path.join(os.path.dirname(__file__), "models", "humanoid.xml")


def init_sim(model_xml_string_or_path):
    """Initialize the MuJoCo model, data, and passive viewer.

    Accepts either an XML string or a path to an MJCF file (a string ending in
    ".xml" or an existing file path is read from disk).

    Returns the (model, data, viewer) tuple.
    """
    global _model, _data, _viewer
    xml = model_xml_string_or_path
    if isinstance(xml, str) and (xml.endswith(".xml") or os.path.isfile(xml)):
        with open(xml, "r", encoding="utf-8") as fh:
            xml = fh.read()
    _model = mujoco.MjModel.from_xml_string(xml)
    _data = mujoco.MjData(_model)
    _viewer = mujoco.viewer.launch_passive(_model, _data)
    return _model, _data, _viewer


def load_humanoid():
    """Load the humanoid MJCF model from file.

    Reads robs/models/humanoid.xml and returns the (model, data) tuple
    without launching a viewer.
    """
    with open(HUMANOID_XML, "r", encoding="utf-8") as fh:
        xml = fh.read()
    model = mujoco.MjModel.from_xml_string(xml)
    data = mujoco.MjData(model)
    return model, data


def step(seconds, model=None, data=None, viewer=None, control_cb=None):
    """Run mj_step in a timed loop for the given seconds.

    Keeps the viewer alive and rendering for the full duration. model/data/viewer
    fall back to the module globals set by init_sim, so existing callers that rely
    on the globals keep working. An optional control_cb(model, data) is invoked
    before every step (e.g. a minimal standing PD) without mutating any global.
    """
    model = _model if model is None else model
    data = _data if data is None else data
    viewer = _viewer if viewer is None else viewer
    start = time.time()
    while viewer.is_running() and time.time() - start < seconds:
        if control_cb is not None:
            control_cb(model, data)
        mujoco.mj_step(model, data)
        viewer.sync()


def close(viewer=None):
    """Close the viewer cleanly on exit."""
    viewer = _viewer if viewer is None else viewer
    if viewer is not None:
        viewer.close()
