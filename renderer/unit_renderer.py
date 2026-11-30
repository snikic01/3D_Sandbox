import math
import time
from OpenGL.GL import (
    GL_BLEND,
    GL_COMPILE,
    GL_ONE_MINUS_SRC_ALPHA,
    GL_QUADS,
    GL_SRC_ALPHA,
    GL_TRIANGLE_FAN,
    glBegin,
    glBlendFunc,
    glCallList,
    glColor4f,
    glDeleteLists,
    glDisable,
    glEnable,
    glEnd,
    glEndList,
    glGenLists,
    glGetIntegerv,
    glNewList,
    glPopMatrix,
    glPushMatrix,
    glRotatef,
    glScalef,
    glTranslatef,
    glVertex3f,
)

try:
    from OpenGL.GL import GL_LIST_INDEX
except ImportError:
    GL_LIST_INDEX = 0x0B33

_CYL_CACHE: dict[tuple, int] = {}
_STATIC_BODY_CACHE: dict[tuple, int] = {}


def _is_compiling_list() -> bool:
    """Proverava da li je trenutno u toku kompajliranje bilo koje OpenGL display liste."""
    try:
        active_list = glGetIntegerv(GL_LIST_INDEX)
        return bool(active_list and int(active_list) != 0)
    except Exception:
        return False


def clear_unit_cache():
    for dl in _CYL_CACHE.values():
        if dl:
            glDeleteLists(dl, 1)
    _CYL_CACHE.clear()

    for dl in _STATIC_BODY_CACHE.values():
        if dl:
            glDeleteLists(dl, 1)
    _STATIC_BODY_CACHE.clear()


def _rgba(color, alpha=1.0, tint=None, tint_strength=0.0):
    """Vraća (r, g, b, a) uz opcioni kolorni preliv."""
    r, g, b = float(color[0]), float(color[1]), float(color[2])
    if tint is not None and tint_strength > 0.0:
        t = max(0.0, min(1.0, tint_strength))
        r = r * (1.0 - t) + float(tint[0]) * t
        g = g * (1.0 - t) + float(tint[1]) * t
        b = b * (1.0 - t) + float(tint[2]) * t
    return (
        max(0.0, min(1.0, r)),
        max(0.0, min(1.0, g)),
        max(0.0, min(1.0, b)),
        max(0.05, min(1.0, float(alpha))),
    )


def _draw_box(offset, scale, rgba, rot_deg=(0.0, 0.0, 0.0)):
    """Crtanje skaliranog, rotiranog i pomerenog kvadra sa eksplicitnom RGBA bojom."""
    glPushMatrix()
    glTranslatef(offset[0], offset[1], offset[2])
    if rot_deg[2] != 0.0:
        glRotatef(rot_deg[2], 0.0, 0.0, 1.0)
    if rot_deg[1] != 0.0:
        glRotatef(rot_deg[1], 0.0, 1.0, 0.0)
    if rot_deg[0] != 0.0:
        glRotatef(rot_deg[0], 1.0, 0.0, 0.0)
    glScalef(scale[0], scale[1], scale[2])

    hx, hy, hz = 0.5, 0.5, 0.5
    r, g, b, a = rgba

    faces = [
        (((-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz)), 1.04),
        (((hx, -hy, -hz), (-hx, -hy, -hz), (-hx, hy, -hz), (hx, hy, -hz)), 0.72),
        (((-hx, hy, hz), (hx, hy, hz), (hx, hy, -hz), (-hx, hy, -hz)), 1.14),
        (((-hx, -hy, -hz), (hx, -hy, -hz), (hx, -hy, hz), (-hx, -hy, hz)), 0.65),
        (((hx, -hy, hz), (hx, -hy, -hz), (hx, hy, -hz), (hx, hy, hz)), 0.95),
        (((-hx, -hy, -hz), (-hx, -hy, hz), (-hx, hy, hz), (-hx, hy, -hz)), 0.84),
    ]

    glBegin(GL_QUADS)
    for quad, shade in faces:
        glColor4f(min(1.0, r * shade), min(1.0, g * shade), min(1.0, b * shade), a)
        for vx, vy, vz in quad:
            glVertex3f(vx, vy, vz)
    glEnd()
    glPopMatrix()


def _emit_cylinder_geometry(radius, height, rgba, segments=10, axis="y"):
    """Emituje geometriju cilindra sa gornjim poklopcem."""
    if axis == "z":
        glRotatef(90.0, 1.0, 0.0, 0.0)
    elif axis == "x":
        glRotatef(-90.0, 0.0, 0.0, 1.0)

    half_h = height * 0.5
    r, g, b, a = rgba

    glBegin(GL_QUADS)
    for i in range(segments):
        a0 = (2.0 * math.pi * i) / segments
        a1 = (2.0 * math.pi * (i + 1)) / segments
        x0, z0 = math.cos(a0) * radius, math.sin(a0) * radius
        x1, z1 = math.cos(a1) * radius, math.sin(a1) * radius
        shade = 0.78 + 0.22 * math.cos((a0 + a1) * 0.5)
        glColor4f(min(1.0, r * shade), min(1.0, g * shade), min(1.0, b * shade), a)
        glVertex3f(x0, -half_h, z0)
        glVertex3f(x1, -half_h, z1)
        glVertex3f(x1, half_h, z1)
        glVertex3f(x0, half_h, z0)
    glEnd()

    glColor4f(min(1.0, r * 1.1), min(1.0, g * 1.1), min(1.0, b * 1.1), a)
    glBegin(GL_TRIANGLE_FAN)
    glVertex3f(0.0, half_h, 0.0)
    for i in range(segments + 1):
        ang = (2.0 * math.pi * i) / segments
        glVertex3f(math.cos(ang) * radius, half_h, math.sin(ang) * radius)
    glEnd()


def _draw_cylinder(radius, height, rgba, segments=10, axis="y"):
    """Cilindar sa gornjim poklopcem (koristi display listu samo kad nije u toku kompilacija druge liste)."""
    glPushMatrix()
    if _is_compiling_list():
        _emit_cylinder_geometry(radius, height, rgba, segments=segments, axis=axis)
    else:
        key = (
            round(float(radius), 4),
            round(float(height), 4),
            int(segments),
            str(axis),
            round(rgba[0], 3),
            round(rgba[1], 3),
            round(rgba[2], 3),
            round(rgba[3], 3),
        )
        dl = _CYL_CACHE.get(key)
        if dl is None:
            dl = glGenLists(1)
            glNewList(dl, GL_COMPILE)
            _emit_cylinder_geometry(radius, height, rgba, segments=segments, axis=axis)
            glEndList()
            _CYL_CACHE[key] = dl
        glCallList(dl)
    glPopMatrix()


def _render_hero_static_torso(armor_rgba, dark_cloth_rgba, metal_rgba, rust_rgba, visor_rgba):
    """Statični trup, ruksak, naramenice i glava heroja u lokalnim koordinatama."""
    _draw_box((0.0, 0.41, 0.0), (0.46, 0.07, 0.28), metal_rgba)
    _draw_box((0.0, 0.60, 0.0), (0.44, 0.34, 0.26), dark_cloth_rgba)
    _draw_box((0.0, 0.62, 0.03), (0.40, 0.26, 0.24), armor_rgba)

    _draw_box((0.0, 0.62, -0.19), (0.34, 0.28, 0.14), rust_rgba)
    glPushMatrix()
    glTranslatef(0.21, 0.63, -0.16)
    _draw_cylinder(0.055, 0.22, metal_rgba, segments=10, axis="y")
    glPopMatrix()

    _draw_box((-0.28, 0.75, 0.0), (0.16, 0.12, 0.28), armor_rgba, rot_deg=(0.0, 0.0, 14.0))
    _draw_box((0.28, 0.75, 0.0), (0.16, 0.12, 0.28), armor_rgba, rot_deg=(0.0, 0.0, -14.0))

    _draw_box((0.0, 0.90, 0.02), (0.28, 0.26, 0.28), armor_rgba)
    _draw_box((0.0, 0.91, 0.155), (0.22, 0.07, 0.03), visor_rgba)


def _render_creep_static_torso(skin_rgba, flesh_rgba, rot_rgba, eye_rgba):
    """Statični pognuti trup i glava creep-a u lokalnim koordinatama oko (0, 0.52, 0.03)."""
    _draw_box((0.0, 0.0, 0.0), (0.38, 0.36, 0.24), flesh_rgba)
    _draw_box((0.0, 0.03, 0.04), (0.32, 0.24, 0.20), skin_rgba)
    _draw_box((-0.06, 0.08, -0.12), (0.14, 0.14, 0.08), rot_rgba)

    _draw_box((0.0, 0.28, 0.10), (0.25, 0.23, 0.24), flesh_rgba)
    _draw_box((-0.06, 0.30, 0.225), (0.05, 0.04, 0.02), eye_rgba)
    _draw_box((0.06, 0.30, 0.225), (0.05, 0.04, 0.02), eye_rgba)


def _infer_facing_yaw(entity):
    """Određuje ugao rotacije oko Y ose (u radijanima): prvo kretanje, pa aktivna meta u borbi."""
    pos = getattr(entity, "pos", None)

    vel = getattr(entity, "vel", None)
    if vel is not None and len(vel) >= 3:
        vx, vz = float(vel[0]), float(vel[2])
        if math.hypot(vx, vz) > 0.08:
            yaw = math.atan2(vx, vz)
            entity.yaw = yaw
            return yaw

    for attr in ("manual_target_pos", "target_pos"):
        tpos = getattr(entity, attr, None)
        if tpos is not None and pos is not None and len(tpos) >= 3 and len(pos) >= 3:
            dx = float(tpos[0]) - float(pos[0])
            dz = float(tpos[2]) - float(pos[2])
            if math.hypot(dx, dz) > 0.12:
                yaw = math.atan2(dx, dz)
                entity.yaw = yaw
                return yaw

    target_entity = getattr(entity, "current_target", None)
    if target_entity is not None and pos is not None and len(pos) >= 3:
        alive = getattr(target_entity, "is_alive", True) and not getattr(target_entity, "is_dying", False)
        visible = getattr(target_entity, "visible", True)
        epos = getattr(target_entity, "pos", None)
        if alive and visible and epos is not None and len(epos) >= 3:
            dx = float(epos[0]) - float(pos[0])
            dz = float(epos[2]) - float(pos[2])
            if math.hypot(dx, dz) > 1e-4:
                yaw = math.atan2(dx, dz)
                entity.yaw = yaw
                return yaw

    return float(getattr(entity, "yaw", 0.0))


def _motion_phase(entity):
    """Vraća (walk_phase, attack_swing) za animaciju hoda i napada."""
    now = time.monotonic()
    vel = getattr(entity, "vel", None)
    speed = 0.0
    if vel is not None and len(vel) >= 3:
        speed = math.hypot(float(vel[0]), float(vel[2]))

    is_moving = speed > 0.08 or getattr(entity, "target_pos", None) is not None
    walk_amp = 1.0 if is_moving else 0.10
    walk_phase = math.sin(now * 9.0) * walk_amp

    attack_cd = float(getattr(entity, "attack_cooldown", 1.2) or 1.2)
    attack_timer = float(getattr(entity, "_attack_timer", 0.0) or 0.0)
    elapsed_since_hit = max(0.0, attack_cd - attack_timer)
    swing = 0.0
    if elapsed_since_hit < 0.25:
        swing = math.sin((elapsed_since_hit / 0.25) * math.pi)

    return walk_phase, swing


def draw_portable_hero(entity, alpha=1.0, tint=None, tint_strength=0.0):
    """Iscrtava rugged survivor heroja sa oklopom, kacigom, ruksakom i oružjem."""
    pos = entity.pos
    size = entity.size
    base = tuple(entity.color) if getattr(entity, "color", None) else (0.95, 0.75, 0.15)

    sx = float(size[0]) if len(size) > 0 else 1.0
    sy = float(size[1]) if len(size) > 1 else 1.0
    sz = float(size[2]) if len(size) > 2 else 1.0
    uniform_scale = max(0.4, min(sx, sz))

    armor_rgba = _rgba(base, alpha, tint, tint_strength)
    dark_cloth_rgba = _rgba((0.20, 0.22, 0.25), alpha, tint, tint_strength)
    metal_rgba = _rgba((0.54, 0.58, 0.62), alpha, tint, tint_strength)
    rust_rgba = _rgba((0.70, 0.28, 0.15), alpha, tint, tint_strength)
    visor_rgba = _rgba((0.22, 0.84, 0.94), alpha, tint, tint_strength)

    yaw_deg = math.degrees(_infer_facing_yaw(entity))
    walk, swing = _motion_phase(entity)

    use_blend = alpha < 0.999
    if use_blend:
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)

    glPushMatrix()
    glTranslatef(float(pos[0]), float(pos[1]) - sy * 0.5, float(pos[2]))
    glRotatef(yaw_deg, 0.0, 1.0, 0.0)
    glScalef(uniform_scale, uniform_scale * (sy / max(0.5, uniform_scale)), uniform_scale)

    bob = abs(walk) * 0.035
    leg_swing = walk * 26.0

    _draw_box((-0.14, 0.20 + bob, 0.0), (0.14, 0.40, 0.16), dark_cloth_rgba, rot_deg=(leg_swing, 0.0, 0.0))
    _draw_box((0.14, 0.20 + bob, 0.0), (0.14, 0.40, 0.16), dark_cloth_rgba, rot_deg=(-leg_swing, 0.0, 0.0))
    _draw_box((-0.14, 0.04 + bob, 0.03), (0.15, 0.08, 0.22), rust_rgba, rot_deg=(leg_swing, 0.0, 0.0))
    _draw_box((0.14, 0.04 + bob, 0.03), (0.15, 0.08, 0.22), rust_rgba, rot_deg=(-leg_swing, 0.0, 0.0))

    can_cache = not use_blend and (tint is None or tint_strength <= 0.0) and not _is_compiling_list()
    glPushMatrix()
    glTranslatef(0.0, bob, 0.0)
    if can_cache:
        key = ("hero", round(float(base[0]), 4), round(float(base[1]), 4), round(float(base[2]), 4))
        dl = _STATIC_BODY_CACHE.get(key)
        if dl is None:
            dl = glGenLists(1)
            glNewList(dl, GL_COMPILE)
            _render_hero_static_torso(armor_rgba, dark_cloth_rgba, metal_rgba, rust_rgba, visor_rgba)
            glEndList()
            _STATIC_BODY_CACHE[key] = dl
        glCallList(dl)
    else:
        _render_hero_static_torso(armor_rgba, dark_cloth_rgba, metal_rgba, rust_rgba, visor_rgba)
    glPopMatrix()

    _draw_box((-0.29, 0.58 + bob, 0.04), (0.12, 0.32, 0.13), dark_cloth_rgba, rot_deg=(-leg_swing * 0.7, 0.0, 0.0))

    arm_pitch = -35.0 - swing * 65.0 + leg_swing * 0.5
    glPushMatrix()
    glTranslatef(0.29, 0.62 + bob, 0.02)
    glRotatef(arm_pitch, 1.0, 0.0, 0.0)
    _draw_box((0.0, -0.10, 0.05), (0.12, 0.28, 0.13), dark_cloth_rgba)
    _draw_box((0.0, -0.16, 0.24), (0.07, 0.09, 0.44), metal_rgba)
    _draw_box((0.0, -0.15, 0.38), (0.09, 0.06, 0.14), rust_rgba)
    glPopMatrix()

    glPopMatrix()

    if use_blend:
        glDisable(GL_BLEND)


def draw_portable_creep(entity, alpha=1.0, tint=None, tint_strength=0.0):
    """Iscrtava pognutog zombie/mutant creep-a sa kandžama i animacijom napada."""
    pos = entity.pos
    size = entity.size
    base = tuple(entity.color) if getattr(entity, "color", None) else (0.85, 0.25, 0.35)

    sx = float(size[0]) if len(size) > 0 else 0.8
    sy = float(size[1]) if len(size) > 1 else 0.8
    sz = float(size[2]) if len(size) > 2 else 0.8
    uniform_scale = max(0.35, min(sx, sz))

    skin_rgba = _rgba(base, alpha, tint, tint_strength)
    flesh_rgba = _rgba((0.42, 0.56, 0.34), alpha, tint, tint_strength)
    rot_rgba = _rgba((0.24, 0.16, 0.16), alpha, tint, tint_strength)
    claw_rgba = _rgba((0.88, 0.84, 0.72), alpha, tint, tint_strength)
    eye_rgba = _rgba((1.0, 0.85, 0.15), alpha, tint, tint_strength)

    yaw_deg = math.degrees(_infer_facing_yaw(entity))
    walk, swing = _motion_phase(entity)

    use_blend = alpha < 0.999
    if use_blend:
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)

    glPushMatrix()
    glTranslatef(float(pos[0]), float(pos[1]) - sy * 0.5, float(pos[2]))
    glRotatef(yaw_deg, 0.0, 1.0, 0.0)
    glScalef(uniform_scale * 1.15, uniform_scale * (sy / max(0.4, uniform_scale)), uniform_scale * 1.15)

    shamble = walk * 24.0
    hunch = 18.0 + swing * 18.0

    _draw_box((-0.13, 0.18, 0.0), (0.12, 0.36, 0.14), rot_rgba, rot_deg=(shamble, 0.0, 0.0))
    _draw_box((0.13, 0.18, 0.0), (0.12, 0.36, 0.14), rot_rgba, rot_deg=(-shamble, 0.0, 0.0))

    glPushMatrix()
    glTranslatef(0.0, 0.52, 0.03)
    glRotatef(hunch, 1.0, 0.0, 0.0)

    can_cache = not use_blend and (tint is None or tint_strength <= 0.0) and not _is_compiling_list()
    if can_cache:
        key = ("creep", round(float(base[0]), 4), round(float(base[1]), 4), round(float(base[2]), 4))
        dl = _STATIC_BODY_CACHE.get(key)
        if dl is None:
            dl = glGenLists(1)
            glNewList(dl, GL_COMPILE)
            _render_creep_static_torso(skin_rgba, flesh_rgba, rot_rgba, eye_rgba)
            glEndList()
            _STATIC_BODY_CACHE[key] = dl
        glCallList(dl)
    else:
        _render_creep_static_torso(skin_rgba, flesh_rgba, rot_rgba, eye_rgba)

    left_reach = -58.0 - swing * 42.0 - shamble * 0.4
    right_reach = -58.0 - swing * 55.0 + shamble * 0.4

    glPushMatrix()
    glTranslatef(-0.24, 0.06, 0.04)
    glRotatef(left_reach, 1.0, 0.0, 0.0)
    _draw_box((0.0, -0.16, 0.0), (0.11, 0.34, 0.11), skin_rgba)
    _draw_box((0.0, -0.35, 0.03), (0.09, 0.08, 0.14), claw_rgba)
    glPopMatrix()

    glPushMatrix()
    glTranslatef(0.24, 0.06, 0.04)
    glRotatef(right_reach, 1.0, 0.0, 0.0)
    _draw_box((0.0, -0.16, 0.0), (0.11, 0.34, 0.11), skin_rgba)
    _draw_box((0.0, -0.35, 0.03), (0.09, 0.08, 0.14), claw_rgba)
    glPopMatrix()

    glPopMatrix()
    glPopMatrix()

    if use_blend:
        glDisable(GL_BLEND)