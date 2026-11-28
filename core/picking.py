import math
import numpy as np
from OpenGL.GL import GL_MODELVIEW_MATRIX, GL_PROJECTION_MATRIX, GL_VIEWPORT, glGetDoublev, glGetIntegerv
from OpenGL.GLU import gluUnProject


def screen_to_ground_xz(mx, my, height):
    """
    Pretvara piksel koordinate miša (mx, my) u 3D tačku (x, z)
    na ravni podloge y = 0. Vraća (x, z) ili None ako zraka ne pogađa ravan.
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
    ray_dir = ray_end - ray_origin

    # Ako je zraka gotovo paralelna sa ravni y = 0, nema stabilnog preseka
    if abs(ray_dir[1]) < 1e-6:
        return None

    # Presek zrake: ray_origin.y + t * ray_dir.y = 0  =>  t = -ray_origin.y / ray_dir.y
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