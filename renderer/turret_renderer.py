import math
from OpenGL.GL import (
    GL_BLEND,
    GL_LINES,
    GL_ONE_MINUS_SRC_ALPHA,
    GL_QUADS,
    GL_SRC_ALPHA,
    GL_TRIANGLE_FAN,
    glBegin,
    glBlendFunc,
    glColor4f,
    glDisable,
    glEnable,
    glEnd,
    glPopMatrix,
    glPushMatrix,
    glRotatef,
    glScalef,
    glTranslatef,
    glVertex3f,
)


def _rgba(color, alpha=1.0, tint=None, tint_strength=0.0):
    """Vraća (r, g, b, a) uz opcioni kolorni preliv za ghost preview (crveno / zeleno)."""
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
        # Prednja (+Z) i zadnja (-Z)
        (((-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz)), 1.02),
        (((hx, -hy, -hz), (-hx, -hy, -hz), (-hx, hy, -hz), (hx, hy, -hz)), 0.76),
        # Gornja (+Y) i donja (-Y)
        (((-hx, hy, hz), (hx, hy, hz), (hx, hy, -hz), (-hx, hy, -hz)), 1.10),
        (((-hx, -hy, -hz), (hx, -hy, -hz), (hx, -hy, hz), (-hx, -hy, hz)), 0.64),
        # Desna (+X) i leva (-X)
        (((hx, -hy, hz), (hx, -hy, -hz), (hx, hy, -hz), (hx, hy, hz)), 0.94),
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


def _draw_cylinder(radius, height, rgba, segments=20, axis="y", capped=True):
    """Kvalitetniji cilindar višeg broja segmenata sa zatvorenim krajevima i sjenčenjem."""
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
        # Gornji poklopac
        glColor4f(min(1.0, r * 1.08), min(1.0, g * 1.08), min(1.0, b * 1.08), a)
        glBegin(GL_TRIANGLE_FAN)
        glVertex3f(0.0, half_h, 0.0)
        for i in range(segments + 1):
            ang = (2.0 * math.pi * i) / segments
            glVertex3f(math.cos(ang) * radius, half_h, math.sin(ang) * radius)
        glEnd()

        # Donji poklopac
        glColor4f(min(1.0, r * 0.72), min(1.0, g * 0.72), min(1.0, b * 0.72), a)
        glBegin(GL_TRIANGLE_FAN)
        glVertex3f(0.0, -half_h, 0.0)
        for i in range(segments + 1):
            ang = -(2.0 * math.pi * i) / segments
            glVertex3f(math.cos(ang) * radius, -half_h, math.sin(ang) * radius)
        glEnd()

    glPopMatrix()


def _draw_segment_between(p0, p1, radius, rgba, segments=14):
    """Crtanje cilindra tačno između dve 3D tačke p0 i p1."""
    dx = p1[0] - p0[0]
    dy = p1[1] - p0[1]
    dz = p1[2] - p0[2]
    length = math.sqrt(dx * dx + dy * dy + dz * dz)
    if length < 1e-5:
        return

    mx = (p0[0] + p1[0]) * 0.5
    my = (p0[1] + p1[1]) * 0.5
    mz = (p0[2] + p1[2]) * 0.5

    horiz = math.hypot(dx, dz)
    # Ugao od +Y ose (0, 1, 0) ka vektoru (dx, dy, dz)
    tilt_deg = math.degrees(math.atan2(horiz, dy))
    # Smer u XZ ravni (0 radijana = +Z)
    yaw_deg = math.degrees(math.atan2(dx, dz))

    glPushMatrix()
    glTranslatef(mx, my, mz)
    glRotatef(yaw_deg, 0.0, 1.0, 0.0)
    glRotatef(tilt_deg, 1.0, 0.0, 0.0)
    _draw_cylinder(radius, length, rgba, segments=segments, axis="y", capped=True)
    glPopMatrix()

def _draw_rugged_tripod(frame_rgba, dark_rgba, rust_rgba, battery_rgba):
    """Teški tripod sa precizno spojenim nogama na tlu, poprečnim ojačanjima i baterijom."""
    hub_y = 0.38
    foot_y = 0.03
    foot_r = 0.52

    # Centralna glava tronošca i prsten za zaključavanje
    glPushMatrix()
    glTranslatef(0.0, hub_y, 0.0)
    _draw_cylinder(0.14, 0.14, dark_rgba, segments=20, axis="y")
    _draw_cylinder(0.165, 0.04, frame_rgba, segments=20, axis="y")
    glPopMatrix()

    # Donja teška kutija / akumulator ispod tronošca + nosač
    _draw_box((0.0, 0.28, 0.0), (0.10, 0.06, 0.10), dark_rgba)
    _draw_box((0.0, 0.17, 0.0), (0.23, 0.16, 0.19), battery_rgba)
    # Ojačanja i upozoravajući/survival detalj na kutiji
    _draw_box((0.0, 0.245, 0.0), (0.245, 0.025, 0.205), dark_rgba)
    _draw_box((0.0, 0.10, 0.0), (0.245, 0.025, 0.205), dark_rgba)
    _draw_box((0.0, 0.18, 0.102), (0.10, 0.05, 0.015), rust_rgba)

    # Tri noge tronošca (0°, 120°, 240°) povezano od centralnog prstena do stopice na y=foot_y
    for angle_deg in (0.0, 120.0, 240.0):
        glPushMatrix()
        glRotatef(angle_deg, 0.0, 1.0, 0.0)

        top_pt = (0.0, hub_y - 0.02, 0.11)
        bot_pt = (0.0, foot_y, foot_r)

        # Glavna cev noge
        _draw_segment_between(top_pt, bot_pt, radius=0.036, rgba=frame_rgba, segments=14)

        # Unutrašnja ojačavajuća šipka / amortizer
        mid_top = (0.0, hub_y - 0.03, 0.09)
        mid_bot = (0.0, (hub_y + foot_y) * 0.52, foot_r * 0.56)
        _draw_segment_between(mid_top, mid_bot, radius=0.022, rgba=dark_rgba, segments=12)

        # Poprečna spona između noge i centralnog donjeg nosača
        brace_start = (0.0, 0.20, 0.06)
        brace_end = (0.0, 0.18, foot_r * 0.54)
        _draw_segment_between(brace_start, brace_end, radius=0.020, rgba=dark_rgba, segments=10)

        # Šira stopica sa kandžom/zarezom na tlu
        _draw_box((0.0, 0.025, foot_r), (0.16, 0.05, 0.18), dark_rgba)
        _draw_box((0.0, 0.055, foot_r), (0.10, 0.025, 0.12), rust_rgba)

        glPopMatrix()


def _draw_muzzle_flash(z_pos, alpha=1.0):
    """Izrazit bljesak na vrhu cevi pri opaljenju."""
    glPushMatrix()
    glTranslatef(0.0, 0.0, z_pos)

    glColor4f(1.0, 0.78, 0.18, alpha)
    glBegin(GL_LINES)
    rays = [
        (0.0, 0.0, 0.30),
        (0.16, 0.0, 0.14),
        (-0.16, 0.0, 0.14),
        (0.0, 0.16, 0.14),
        (0.0, -0.16, 0.14),
        (0.12, 0.12, 0.16),
        (-0.12, 0.12, 0.16),
        (0.12, -0.12, 0.16),
        (-0.12, -0.12, 0.16),
    ]
    for dx, dy, dz in rays:
        glVertex3f(0.0, 0.0, 0.0)
        glVertex3f(dx, dy, dz)
    glEnd()

    _draw_box((0.0, 0.0, 0.05), (0.11, 0.11, 0.14), (1.0, 0.90, 0.35, alpha))
    glPopMatrix()


def draw_portable_turret(entity, alpha=1.0, tint=None, tint_strength=0.0):
    """Iscrtava detaljni, rugged tripod mitraljez za zombie survival RTS."""
    pos = entity.pos
    size = entity.size
    base = tuple(entity.color) if getattr(entity, "color", None) else (0.34, 0.38, 0.40)

    sx = float(size[0]) if len(size) > 0 else 1.0
    sy = float(size[1]) if len(size) > 1 else 1.0
    sz = float(size[2]) if len(size) > 2 else 1.0
    uniform_scale = max(0.35, min(sx, sz))

    raw_yaw = float(getattr(entity, "aim_yaw", 0.0))
    aim_yaw_deg = math.degrees(raw_yaw) if abs(raw_yaw) <= (2.0 * math.pi + 0.01) else raw_yaw

    recoil = max(0.0, float(getattr(entity, "recoil", 0.0)))
    recoil_offset = min(0.22, recoil)

    is_firing = alpha >= 0.99 and bool(
        getattr(entity, "muzzle_flash", False)
        or getattr(entity, "is_firing", False)
        or recoil > 0.08
    )

    # Rugged post-apokaliptična paleta (čelik, tamno gvožđe, maslinasta kutija, zarđali/crveni akcenti)
    frame_rgba = _rgba(base, alpha, tint, tint_strength)
    dark_rgba = _rgba(
        (max(0.06, base[0] * 0.50), max(0.06, base[1] * 0.50), max(0.06, base[2] * 0.54)),
        alpha,
        tint,
        tint_strength,
    )
    steel_rgba = _rgba(
        (min(0.95, base[0] * 1.28 + 0.10), min(0.95, base[1] * 1.28 + 0.10), min(0.95, base[2] * 1.28 + 0.10)),
        alpha,
        tint,
        tint_strength,
    )
    shield_rgba = _rgba((0.28, 0.33, 0.36), alpha, tint, tint_strength)
    ammo_rgba = _rgba((0.30, 0.39, 0.20), alpha, tint, tint_strength)
    bullet_rgba = _rgba((0.90, 0.72, 0.20), alpha, tint, tint_strength)
    rust_rgba = _rgba((0.68, 0.25, 0.14), alpha, tint, tint_strength)

    use_blend = alpha < 0.999
    if use_blend:
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)

    glPushMatrix()
    glTranslatef(float(pos[0]), float(pos[1]) - sy * 0.5, float(pos[2]))
    glScalef(uniform_scale, sy, uniform_scale)

    # 1. Tronožac i donja oprema
    _draw_rugged_tripod(frame_rgba, dark_rgba, rust_rgba, ammo_rgba)

    # 2. Rotirajuća kupola / mitraljez (okreće se oko Y ose ka meti; cev ide u +Z)
    glPushMatrix()
    glTranslatef(0.0, 0.45, 0.0)
    glRotatef(aim_yaw_deg, 0.0, 1.0, 0.0)

    # Obrtni ležaj i kolevka mitraljeza
    _draw_cylinder(0.11, 0.12, dark_rgba, segments=20, axis="y")
    _draw_box((0.0, 0.10, 0.02), (0.18, 0.05, 0.24), dark_rgba)

    # Glavno kućište mitraljeza
    _draw_box((0.0, 0.17, 0.02), (0.19, 0.16, 0.36), frame_rgba)

    # Zavareni oklopni štitnik ispred glave (nagnut blago unazad da odbija metke/krhotine)
    _draw_box(
        (0.0, 0.19, 0.22),
        (0.36, 0.22, 0.035),
        shield_rgba,
        rot_deg=(-10.0, 0.0, 0.0),
    )
    # Ojačavajuće rebro na štitniku i donji prorez za cev
    _draw_box(
        (0.0, 0.24, 0.232),
        (0.34, 0.03, 0.02),
        dark_rgba,
        rot_deg=(-10.0, 0.0, 0.0),
    )
    _draw_box(
        (0.0, 0.12, 0.215),
        (0.34, 0.03, 0.02),
        dark_rgba,
        rot_deg=(-10.0, 0.0, 0.0),
    )

    # Gornji poklopac, nišan i zadnja ručka za rukovanje
    _draw_box((0.0, 0.265, 0.01), (0.15, 0.035, 0.26), steel_rgba)
    _draw_box((0.0, 0.295, 0.14), (0.04, 0.04, 0.04), rust_rgba)      # prednji nišan
    _draw_box((0.0, 0.305, -0.15), (0.14, 0.07, 0.05), dark_rgba)     # zadnja ručka

    # Bočna kutija za municiju (-X) i zakrivljeni redenik ka kućištu
    _draw_box((-0.17, 0.12, -0.03), (0.12, 0.16, 0.18), ammo_rgba)
    _draw_box((-0.17, 0.205, -0.03), (0.13, 0.025, 0.19), dark_rgba)
    _draw_box((-0.17, 0.035, -0.03), (0.13, 0.025, 0.19), dark_rgba)

    for i in range(6):
        t = i / 5.0
        bx = -0.14 + t * 0.085
        by = 0.18 + math.sin(t * math.pi * 0.85) * 0.045
        bz = 0.03 + t * 0.04
        _draw_box((bx, by, bz), (0.032, 0.028, 0.028), bullet_rgba)

    # 3. Teška cev sa trzajem (-Z pri recoil-u)
    glPushMatrix()
    glTranslatef(0.0, 0.16, -recoil_offset)

    # Glavna čelična cev
    glPushMatrix()
    glTranslatef(0.0, 0.0, 0.44)
    _draw_cylinder(0.036, 0.52, steel_rgba, segments=20, axis="z")
    glPopMatrix()

    # Prstenasta ojačanja / rebra duž cevi
    for rz in (0.28, 0.42, 0.56):
        glPushMatrix()
        glTranslatef(0.0, 0.0, rz)
        _draw_cylinder(0.052, 0.038, dark_rgba, segments=20, axis="z")
        glPopMatrix()

    # Teška kočnica na vrhu cevi (muzzle brake)
    glPushMatrix()
    glTranslatef(0.0, 0.0, 0.72)
    _draw_cylinder(0.058, 0.11, dark_rgba, segments=20, axis="z")
    glPopMatrix()

    # 4. Muzzle flash
    if is_firing:
        _draw_muzzle_flash(z_pos=0.80, alpha=alpha)

    glPopMatrix()  # kraj cevi + recoil
    glPopMatrix()  # kraj kupole
    glPopMatrix()  # kraj celog turret-a

    if use_blend:
        glDisable(GL_BLEND)