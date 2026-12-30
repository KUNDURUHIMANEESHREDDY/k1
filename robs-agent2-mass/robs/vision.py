"""Vision: locate the block from the humanoid's head camera.

Renders the head-camera image with MuJoCo's offscreen renderer, thresholds the
block's distinctive colour with OpenCV, and unprojects the blob centroid to a
world position by intersecting the camera ray with the block's resting plane.

Callable every step; returns None (and never crashes) when the block is not in
view.
"""

from __future__ import annotations

import cv2
import mujoco
import numpy as np

# Distinctive block colour (green, set in robs/scene.py) as HSV bounds.
_BLOCK_HSV_LOWER = np.array([45, 60, 60], dtype=np.uint8)
_BLOCK_HSV_UPPER = np.array([85, 255, 255], dtype=np.uint8)
_MIN_BLOB_AREA = 25  # pixels; ignore noise specks

# Height (m) of the plane the block rests on (block centre z at its elevated
# placement). The camera ray is intersected with this plane to obtain a world
# position, since a single RGB image has no per-pixel depth.
_RESTING_Z = 0.72

# The head camera is mounted at y = 0.06 m while the block sits on the y = 0 m
# centreline, so the unprojected y is biased toward the camera height. The arm
# rotates about Y and lives at y = 0, so compensate the camera offset for the
# unprojected y to match the block's true y = 0 m; otherwise dist never drops
# below _CLOSE_THRESHOLD and the grasp never closes.
_CAMERA_Y_OFFSET = 0.06

# Diagnostics: consecutive steps the block was not found. Reset to 0 on a find.
not_found_count = 0

# One offscreen renderer per model (created lazily, reused across steps).
_RENDERERS: dict[int, mujoco.Renderer] = {}


def _get_renderer(model):
    key = id(model)
    renderer = _RENDERERS.get(key)
    if renderer is None:
        renderer = mujoco.Renderer(model, width=640, height=480)
        _RENDERERS[key] = renderer
    return renderer


def locate_object(model, data, camera_name="head_cam"):
    """Return the block world position (x, y, z) or None if not visible.

    The block is located by colour-thresholding the head-camera image. The
    centroid pixel is unprojected to a camera ray (camera looks down its local
    -Z) and intersected with the block's resting plane to obtain a world
    position. Returns None when the block is not in view.
    """
    global not_found_count

    # Keep camera extrinsics current (needed on the first call, before any
    # mj_step has run).
    mujoco.mj_forward(model, data)

    cid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_CAMERA, camera_name)
    renderer = _get_renderer(model)
    renderer.update_scene(data, camera=camera_name)
    rgb = renderer.render()  # (H, W, 3) uint8 RGB

    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)
    mask = cv2.inRange(hsv, _BLOCK_HSV_LOWER, _BLOCK_HSV_UPPER)
    num, _labels, stats, cents = cv2.connectedComponentsWithStats(mask)

    best_area = 0
    best_cent = None
    for i in range(1, num):
        area = int(stats[i, cv2.CC_STAT_AREA])
        if area >= _MIN_BLOB_AREA and area > best_area:
            best_area = area
            best_cent = cents[i]

    if best_cent is None:
        not_found_count += 1
        return None

    not_found_count = 0
    u = float(best_cent[0])
    v = float(best_cent[1])

    H, W = rgb.shape[:2]
    cam_pos = data.cam_xpos[cid].copy()
    cam_mat = data.cam_xmat[cid].reshape(3, 3).copy()
    fovy = float(model.cam_fovy[cid])

    f = (H / 2.0) / np.tan(np.deg2rad(fovy) / 2.0)
    # Pinhole ray in camera space (camera looks down local -Z), then to world.
    ray_cam = np.array([(u - W / 2.0) / f, (v - H / 2.0) / f, -1.0])
    ray_cam /= np.linalg.norm(ray_cam)
    ray_world = cam_mat @ ray_cam

    if ray_world[2] >= -1e-6:
        # Camera not looking down toward the resting plane.
        not_found_count += 1
        return None
    t = (_RESTING_Z - cam_pos[2]) / ray_world[2]
    if t <= 0:
        not_found_count += 1
        return None
    pt = cam_pos + t * ray_world
    # Compensate the head-camera y-offset so the unprojected y matches the
    # block's true y = 0 m centreline (the arm lives at y = 0).
    return (float(pt[0]), float(pt[1] - _CAMERA_Y_OFFSET), float(pt[2]))


def close_renderers():
    """Close all cached offscreen renderers.

    Call at shutdown so the GLFW contexts are released before interpreter
    teardown; otherwise they can race with the onscreen viewer's
    ``glfw.terminate()`` on Windows (access violation at exit).
    """
    global _RENDERERS
    for renderer in _RENDERERS.values():
        renderer.close()
    _RENDERERS = {}
