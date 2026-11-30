import math
from OpenGL.GL import (
    GL_BLEND,
    GL_COMPILE,
    GL_ONE_MINUS_SRC_ALPHA,
    GL_QUADS,
    GL_SRC_ALPHA,
    GL_TRIANGLE_FAN,
    glBegin,
    glBindTexture,
    glBlendFunc,
    glCallList,
    glColor4f,
    glDeleteLists,
    glDisable,
    glEnable,
    glEnd,
    glEndList,
    glGenLists,
    glNewList,
    glPopMatrix,
    glPushMatrix,
    glRotatef,
    glScalef,
    glTranslatef,
    glVertex3f,
)

_FARM_LIST_CACHE: dict[tuple, int] = {}


def _rgba(color, alpha=1.0, tint=None, tint_strength=0.0):
    """Vraća (r, g, b, a) uz opcioni kolorni preliv za ghost preview."""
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
        (((-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz)), 1.03),
        (((hx, -hy, -hz), (-hx, -hy, -hz), (-hx, hy, -hz), (hx, hy, -hz)), 0.74),
        (((-hx, hy, hz), (hx, hy, hz), (hx, hy, -hz), (-hx, hy, -hz)), 1.12),
        (((-hx, -hy, -hz), (hx, -hy, -hz), (hx, -hy, hz), (-hx, -hy, hz)), 0.64),
        (((hx, -hy, hz), (hx, -hy, -hz), (hx, hy, -hz), (hx, hy, hz)), 0.95),
        (((-hx, -hy, -hz), (-hx, -hy, hz), (-hx, hy, hz), (-hx, hy, -hz)), 0.84),
    ]

    glBegin(GL_QUADS)
    for quad, shade in faces:
        glColor4f(
            min(1.0, r * shade),
            min(1.0, g * shade),
            min(1.0, b * shade),
            a,
        )
        for vx, vy, vz in quad:
            glVertex3f(vx, vy, vz)
    glEnd()
    glPopMatrix()


def _draw_cylinder(radius, height, rgba, segments=16, axis="y", capped=True):
    """Cilindar sa zatvorenim krajevima i blagim sjenčenjem."""
    glPushMatrix()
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
        glColor4f(
            min(1.0, r * shade),
            min(1.0, g * shade),
            min(1.0, b * shade),
            a,
        )
        glVertex3f(x0, -half_h, z0)
        glVertex3f(x1, -half_h, z1)
        glVertex3f(x1, half_h, z1)
        glVertex3f(x0, half_h, z0)
    glEnd()

    if capped:
        glColor4f(min(1.0, r * 1.08), min(1.0, g * 1.08), min(1.0, b * 1.08), a)
        glBegin(GL_TRIANGLE_FAN)
        glVertex3f(0.0, half_h, 0.0)
        for i in range(segments + 1):
            ang = (2.0 * math.pi * i) / segments
            glVertex3f(math.cos(ang) * radius, half_h, math.sin(ang) * radius)
        glEnd()

    glPopMatrix()


def _draw_barrel(x, y, z, radius, height, body_rgba, hoop_rgba):
    """Bure/cisterna sa gornjim i donjim metalnim obručem."""
    glPushMatrix()
    glTranslatef(x, y + height * 0.5, z)
    _draw_cylinder(radius, height, body_rgba, segments=16, axis="y")
    for hy in (-height * 0.30, 0.0, height * 0.30):
        glPushMatrix()
        glTranslatef(0.0, hy, 0.0)
        _draw_cylinder(radius * 1.05, height * 0.08, hoop_rgba, segments=16, axis="y")
        glPopMatrix()
    glPopMatrix()


def _draw_rugged_cabin(wood_rgba, dark_wood_rgba, roof_rgba, rust_rgba, metal_rgba):
    """1/4 površine: detaljna rugged kućica sa krovom, dimnjakom, vratima i opremom."""
    cx, cz = -0.23, -0.23
    w, d, h = 0.44, 0.44, 0.28

    _draw_box((cx, 0.025, cz), (w + 0.06, 0.05, d + 0.06), dark_wood_rgba)
    _draw_box((cx, 0.05 + h * 0.5, cz), (w, h, d), wood_rgba)
    for py in (0.10, 0.17, 0.24):
        _draw_box((cx, py, cz + d * 0.5 + 0.004), (w + 0.01, 0.014, 0.01), dark_wood_rgba)
        _draw_box((cx, py, cz - d * 0.5 - 0.004), (w + 0.01, 0.014, 0.01), dark_wood_rgba)

    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            _draw_box(
                (cx + sx * (w * 0.5), 0.05 + h * 0.5, cz + sz * (d * 0.5)),
                (0.052, h + 0.03, 0.052),
                dark_wood_rgba,
            )

    door_x = cx - 0.09
    door_y = 0.05 + 0.10
    door_z = cz + d * 0.5 + 0.01
    _draw_box((door_x, door_y, door_z), (0.11, 0.20, 0.022), dark_wood_rgba)
    _draw_box(
        (door_x, door_y, door_z + 0.008),
        (0.11, 0.02, 0.015),
        wood_rgba,
        rot_deg=(0.0, 0.0, 28.0),
    )

    win_x = cx + 0.09
    win_y = 0.05 + 0.165
    win_z = cz + d * 0.5 + 0.01
    _draw_box((win_x, win_y, win_z), (0.11, 0.09, 0.02), metal_rgba)
    for rx in (-0.03, 0.0, 0.03):
        _draw_box((win_x + rx, win_y, win_z + 0.008), (0.012, 0.095, 0.012), rust_rgba)
    _draw_box(
        (win_x, win_y, win_z + 0.014),
        (0.135, 0.022, 0.014),
        wood_rgba,
        rot_deg=(0.0, 0.0, -16.0),
    )

    roof_base_y = 0.05 + h + 0.055
    _draw_box(
        (cx - 0.10, roof_base_y, cz),
        (w * 0.66, 0.036, d + 0.10),
        roof_rgba,
        rot_deg=(0.0, 0.0, -22.0),
    )
    _draw_box(
        (cx + 0.10, roof_base_y, cz),
        (w * 0.66, 0.036, d + 0.10),
        roof_rgba,
        rot_deg=(0.0, 0.0, 22.0),
    )
    _draw_box(
        (cx + 0.12, roof_base_y + 0.015, cz + 0.05),
        (0.14, 0.02, 0.15),
        rust_rgba,
        rot_deg=(0.0, 0.0, 22.0),
    )
    _draw_box((cx, roof_base_y + 0.095, cz), (0.055, 0.035, d + 0.11), metal_rgba)

    chim_x, chim_z = cx - 0.12, cz - 0.09
    glPushMatrix()
    glTranslatef(chim_x, roof_base_y + 0.15, chim_z)
    _draw_cylinder(0.038, 0.22, metal_rgba, segments=16, axis="y")
    glTranslatef(0.0, 0.06, 0.0)
    _draw_cylinder(0.044, 0.025, rust_rgba, segments=16, axis="y")
    glPopMatrix()

    _draw_barrel(cx + w * 0.5 + 0.08, 0.0, cz + 0.08, 0.055, 0.15, rust_rgba, metal_rgba)
    _draw_box((cx + w * 0.5 + 0.08, 0.055, cz - 0.07), (0.11, 0.11, 0.11), wood_rgba)
    _draw_box((cx + w * 0.5 + 0.09, 0.145, cz - 0.07), (0.08, 0.07, 0.08), dark_wood_rgba)


def _draw_fence(fence_rgba, post_rgba, rust_rgba):
    """Čvrsta ograda oko cele parcele sa stubovima, podupiračima i kapijom."""
    half = 0.485
    post_h = 0.18
    coords = [-0.485, -0.323, -0.161, 0.0, 0.161, 0.323, 0.485]

    for c in coords:
        _draw_box((c, post_h * 0.5, -half), (0.04, post_h, 0.04), post_rgba)
        if abs(c) > 0.06:
            _draw_box((c, post_h * 0.5, half), (0.04, post_h, 0.04), post_rgba)
        _draw_box((-half, post_h * 0.5, c), (0.04, post_h, 0.04), post_rgba)
        _draw_box((half, post_h * 0.5, c), (0.04, post_h, 0.04), post_rgba)

    for rail_y in (0.065, 0.14):
        _draw_box((0.0, rail_y, -half), (half * 2.0, 0.025, 0.02), fence_rgba)
        _draw_box((-0.28, rail_y, half), (0.42, 0.025, 0.02), fence_rgba)
        _draw_box((0.28, rail_y, half), (0.42, 0.025, 0.02), fence_rgba)
        _draw_box((-half, rail_y, 0.0), (0.02, 0.025, half * 2.0), fence_rgba)
        _draw_box((half, rail_y, 0.0), (0.02, 0.025, half * 2.0), fence_rgba)

    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            _draw_box(
                (sx * (half - 0.05), 0.08, sz * (half - 0.05)),
                (0.025, 0.14, 0.025),
                rust_rgba,
                rot_deg=(sz * 32.0, 0.0, -sx * 32.0),
            )


def _draw_crops_field(soil_rgba, furrow_rgba, stalk_rgba, leaf_rgba, grain_rgba, rust_rgba):
    """3/4 površine: bogate brazde, kukuruz i žito + strašilo/znak."""
    _draw_box((0.0, 0.012, 0.0), (0.95, 0.024, 0.95), soil_rgba)

    for row in range(7):
        z_pos = -0.37 + row * 0.123
        x_start = 0.02 if z_pos < -0.01 else -0.41
        x_end = 0.41
        length_x = max(0.06, x_end - x_start)
        center_x = (x_start + x_end) * 0.5

        _draw_box((center_x, 0.028, z_pos), (length_x, 0.018, 0.062), furrow_rgba)

        num_plants = max(3, int(length_x / 0.075))
        for p in range(num_plants):
            t = p / max(1, num_plants - 1)
            px = x_start + 0.035 + t * max(0.0, length_x - 0.07)
            pz = z_pos + (0.014 if (p + row) % 2 == 0 else -0.014)

            is_corn = (row + p) % 2 == 0
            stalk_h = 0.18 if is_corn else 0.14

            glPushMatrix()
            glTranslatef(px, 0.035 + stalk_h * 0.5, pz)
            _draw_cylinder(0.013, stalk_h, stalk_rgba, segments=8, axis="y")
            glPopMatrix()

            _draw_box(
                (px + 0.022, 0.035 + stalk_h * 0.48, pz),
                (0.055, 0.013, 0.024),
                leaf_rgba,
                rot_deg=(0.0, 0.0, -26.0),
            )
            _draw_box(
                (px - 0.022, 0.035 + stalk_h * 0.65, pz),
                (0.055, 0.013, 0.024),
                leaf_rgba,
                rot_deg=(0.0, 0.0, 26.0),
            )

            if is_corn:
                _draw_box((px + 0.014, 0.035 + stalk_h * 0.58, pz + 0.01), (0.024, 0.045, 0.024), grain_rgba)
                _draw_box((px, 0.035 + stalk_h + 0.022, pz), (0.026, 0.042, 0.026), grain_rgba)
            else:
                _draw_box((px, 0.035 + stalk_h + 0.026, pz), (0.034, 0.052, 0.026), grain_rgba)

    sx, sz = 0.30, 0.30
    _draw_box((sx, 0.13, sz), (0.028, 0.22, 0.028), rust_rgba)
    _draw_box((sx, 0.17, sz), (0.14, 0.024, 0.024), rust_rgba)
    _draw_box((sx, 0.24, sz), (0.065, 0.065, 0.065), grain_rgba)


def _render_farm_geometry(wood_rgba, dark_wood_rgba, roof_rgba, rust_rgba, metal_rgba, fence_rgba, soil_rgba, furrow_rgba, stalk_rgba, leaf_rgba, grain_rgba):
    _draw_crops_field(soil_rgba, furrow_rgba, stalk_rgba, leaf_rgba, grain_rgba, rust_rgba)
    _draw_rugged_cabin(wood_rgba, dark_wood_rgba, roof_rgba, rust_rgba, metal_rgba)
    _draw_fence(fence_rgba, dark_wood_rgba, rust_rgba)


def clear_farm_cache():
    for dl in _FARM_LIST_CACHE.values():
        if dl:
            glDeleteLists(dl, 1)
    _FARM_LIST_CACHE.clear()


def draw_portable_farm(entity, alpha=1.0, tint=None, tint_strength=0.0):
    """Iscrtava veliku, detaljnu farmu: 1/4 rugged kućica i 3/4 ograđeno polje sa usevima."""
    pos = entity.pos
    size = entity.size
    base = tuple(entity.color) if getattr(entity, "color", None) else (0.44, 0.32, 0.20)

    sx = float(size[0]) if len(size) > 0 else 4.0
    sy = float(size[1]) if len(size) > 1 else 1.5
    sz = float(size[2]) if len(size) > 2 else 4.0

    visual_scale_xz = 1.0
    visual_scale_y = 1.0

    wood_rgba = _rgba(base, alpha, tint, tint_strength)
    dark_wood_rgba = _rgba(
        (max(0.08, base[0] * 0.55), max(0.06, base[1] * 0.52), max(0.05, base[2] * 0.48)),
        alpha,
        tint,
        tint_strength,
    )
    roof_rgba = _rgba((0.28, 0.32, 0.36), alpha, tint, tint_strength)
    metal_rgba = _rgba((0.46, 0.50, 0.54), alpha, tint, tint_strength)
    rust_rgba = _rgba((0.70, 0.26, 0.14), alpha, tint, tint_strength)
    fence_rgba = _rgba((0.55, 0.41, 0.25), alpha, tint, tint_strength)
    soil_rgba = _rgba((0.25, 0.17, 0.10), alpha, tint, tint_strength)
    furrow_rgba = _rgba((0.18, 0.12, 0.07), alpha, tint, tint_strength)
    stalk_rgba = _rgba((0.34, 0.55, 0.17), alpha, tint, tint_strength)
    leaf_rgba = _rgba((0.23, 0.43, 0.13), alpha, tint, tint_strength)
    grain_rgba = _rgba((0.92, 0.75, 0.22), alpha, tint, tint_strength)

    use_blend = alpha < 0.999
    if use_blend:
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)

    glPushMatrix()
    glTranslatef(float(pos[0]), float(pos[1]) - sy * 0.5, float(pos[2]))
    glScalef(sx * visual_scale_xz, max(0.8, sy * 0.75 * visual_scale_y), sz * visual_scale_xz)

    if not use_blend and tint_strength <= 0.0:
        cache_key = (
            round(float(base[0]), 4),
            round(float(base[1]), 4),
            round(float(base[2]), 4),
        )
        dl = _FARM_LIST_CACHE.get(cache_key)
        if dl is None:
            dl = glGenLists(1)
            glNewList(dl, GL_COMPILE)
            _render_farm_geometry(
                wood_rgba,
                dark_wood_rgba,
                roof_rgba,
                rust_rgba,
                metal_rgba,
                fence_rgba,
                soil_rgba,
                furrow_rgba,
                stalk_rgba,
                leaf_rgba,
                grain_rgba,
            )
            glEndList()
            _FARM_LIST_CACHE[cache_key] = dl
        glCallList(dl)
    else:
        _render_farm_geometry(
            wood_rgba,
            dark_wood_rgba,
            roof_rgba,
            rust_rgba,
            metal_rgba,
            fence_rgba,
            soil_rgba,
            furrow_rgba,
            stalk_rgba,
            leaf_rgba,
            grain_rgba,
        )

    glPopMatrix()

    if use_blend:
        glDisable(GL_BLEND)