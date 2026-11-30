import math
import numpy as np
from OpenGL.GL import GL_MODELVIEW_MATRIX, GL_PROJECTION_MATRIX, GL_VIEWPORT, glGetDoublev, glGetIntegerv
from OpenGL.GLU import gluUnProject


def _intersect_terrain_ray(ray_origin, ray_dir, terrain, max_dist=120.0, step_size=0.35):
    """Pronalazi najbliži presek zrake sa površinom terena (y = terrain.get_height_at_world(x, z))."""
    get_h = terrain.get_height_at_world
    prev_t = 0.0
    prev_diff = float(ray_origin[1]) - float(get_h(float(ray_origin[0]), float(ray_origin[2])))

    # Ako zraka već kreće ispod terena
    if prev_diff <= 0.0:
        return float(ray_origin[0]), float(ray_origin[2])

    t = step_size
    while t <= max_dist:
        px = float(ray_origin[0] + t * ray_dir[0])
        py = float(ray_origin[1] + t * ray_dir[1])
        pz = float(ray_origin[2] + t * ray_dir[2])
        diff = py - float(get_h(px, pz))

        if diff <= 0.0:
            # Fino sužavanje intervala [prev_t, t] bisekcijom
            lo, hi = prev_t, t
            for _ in range(10):
                mid = 0.5 * (lo + hi)
                mx_p = float(ray_origin[0] + mid * ray_dir[0])
                my_p = float(ray_origin[1] + mid * ray_dir[1])
                mz_p = float(ray_origin[2] + mid * ray_dir[2])
                if (my_p - float(get_h(mx_p, mz_p))) <= 0.0:
                    hi = mid
                else:
                    lo = mid

            hit_t = 0.5 * (lo + hi)
            hit_x = float(ray_origin[0] + hit_t * ray_dir[0])
            hit_z = float(ray_origin[2] + hit_t * ray_dir[2])
            return hit_x, hit_z

        prev_t = t
        t += step_size

    return None


def screen_to_ground_xz(mx, my, height, terrain=None):
    """
    Pretvara piksel koordinate miša (mx, my) u 3D tačku (x, z) na površini terena
    (ako je prosleđen `terrain` sa `get_height_at_world`), inače na ravni y = 0.
    """
    viewport = glGetIntegerv(GL_VIEWPORT)
    modelview = glGetDoublev(GL_MODELVIEW_MATRIX)
    projection = glGetDoublev(GL_PROJECTION_MATRIX)

    # U OpenGL-u je Y osa okrenuta ka gore, dok je u Pygame-u 0 na vrhu prozora
    gl_y = float(height) - float(my)

    near_pt = gluUnProject(float(mx), gl_y, 0.0, modelview, projection, viewport)
    far_pt = gluUnProject(float(mx), gl_y, 1.0, modelview, projection, viewport)

    ray_origin = np.array(near_pt, dtype=np.float64)
    ray_end = np.array(far_pt, dtype=np.float64)
    ray_vec = ray_end - ray_origin
    ray_len = float(np.linalg.norm(ray_vec))
    if ray_len < 1e-8:
        return None
    ray_dir = ray_vec / ray_len

    if terrain is not None and hasattr(terrain, "get_height_at_world"):
        hit = _intersect_terrain_ray(ray_origin, ray_dir, terrain)
        if hit is not None:
            return hit

    # Fallback na ravan y = 0
    if abs(ray_dir[1]) < 1e-6:
        return None

    t = -ray_origin[1] / ray_dir[1]
    if t < 0.0:
        return None

    hit = ray_origin + t * ray_dir
    return float(hit[0]), float(hit[2])


def pick_entity_at_ground(entities, hit_x, hit_z, padding=0.35):
    """
    Vraća najbliži selektabilni entitet čija XZ zona obuhvata (hit_x, hit_z),
    ili None ako nijedan entitet nije pogođen.
    """
    best_entity = None
    best_dist = float("inf")

    for entity in entities:
        if not getattr(entity, "selectable", False):
            continue

        half_x = float(entity.size[0]) * 0.5 + padding
        half_z = float(entity.size[2]) * 0.5 + padding

        dx = abs(hit_x - float(entity.pos[0]))
        dz = abs(hit_z - float(entity.pos[2]))

        if dx <= half_x and dz <= half_z:
            dist = math.hypot(dx, dz)
            if dist < best_dist:
                best_dist = dist
                best_entity = entity

    return best_entity