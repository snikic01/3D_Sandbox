import math

from OpenGL.GL import (
    GL_BLEND,
    GL_COMPILE,
    GL_LINE_LOOP,
    GL_LINES,
    GL_ONE_MINUS_SRC_ALPHA,
    GL_QUADS,
    GL_SRC_ALPHA,
    glBegin,
    glBlendFunc,
    glCallList,
    glColor3f,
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
    glScalef,
    glTranslatef,
    glVertex3f,
)

try:
    from OpenGL.GL import GL_LIST_INDEX
except ImportError:
    GL_LIST_INDEX = 0x0B33

_UNIT_CUBE_CACHE: dict[tuple[float, float, float], int] = {}
_UNIT_RING_CACHE: dict[int, int] = {}
_GRID_LIST_CACHE: dict[tuple[int, float], int] = {}


def _is_compiling_list() -> bool:
    """Proverava da li je trenutno u toku kompajliranje bilo koje OpenGL display liste."""
    try:
        active_list = glGetIntegerv(GL_LIST_INDEX)
        return bool(active_list and int(active_list) != 0)
    except Exception:
        return False


def clear_primitives_cache():
    for dl in _UNIT_CUBE_CACHE.values():
        if dl:
            glDeleteLists(dl, 1)
    _UNIT_CUBE_CACHE.clear()

    for dl in _UNIT_RING_CACHE.values():
        if dl:
            glDeleteLists(dl, 1)
    _UNIT_RING_CACHE.clear()

    for dl in _GRID_LIST_CACHE.values():
        if dl:
            glDeleteLists(dl, 1)
    _GRID_LIST_CACHE.clear()


def _emit_unit_ring_geometry(segments: int):
    seg = max(6, int(segments))
    glBegin(GL_LINE_LOOP)
    for i in range(seg):
        angle = (2.0 * math.pi * i) / seg
        glVertex3f(math.cos(angle), 0.0, math.sin(angle))
    glEnd()


def _emit_unit_cube_geometry(r: float, g: float, b: float):
    hx, hy, hz = 0.5, 0.5, 0.5
    glBegin(GL_QUADS)
    glColor3f(r, g, b)

    # Zadnja (-Z)
    glVertex3f(-hx, -hy, -hz)
    glVertex3f(hx, -hy, -hz)
    glVertex3f(hx, hy, -hz)
    glVertex3f(-hx, hy, -hz)

    # Prednja (+Z)
    glVertex3f(-hx, -hy, hz)
    glVertex3f(hx, -hy, hz)
    glVertex3f(hx, hy, hz)
    glVertex3f(-hx, hy, hz)

    # Leva (-X)
    glVertex3f(-hx, -hy, -hz)
    glVertex3f(-hx, -hy, hz)
    glVertex3f(-hx, hy, hz)
    glVertex3f(-hx, hy, -hz)

    # Desna (+X)
    glVertex3f(hx, -hy, hz)
    glVertex3f(hx, -hy, -hz)
    glVertex3f(hx, hy, -hz)
    glVertex3f(hx, hy, hz)

    # Gornja (+Y)
    glVertex3f(-hx, hy, hz)
    glVertex3f(hx, hy, hz)
    glVertex3f(hx, hy, -hz)
    glVertex3f(-hx, hy, -hz)

    # Donja (-Y)
    glVertex3f(-hx, -hy, -hz)
    glVertex3f(hx, -hy, -hz)
    glVertex3f(hx, -hy, hz)
    glVertex3f(-hx, -hy, hz)

    glEnd()


def _get_unit_ring_list(segments: int) -> int | None:
    if _is_compiling_list():
        return None
    seg = max(6, int(segments))
    dl = _UNIT_RING_CACHE.get(seg)
    if dl is None:
        dl = glGenLists(1)
        glNewList(dl, GL_COMPILE)
        _emit_unit_ring_geometry(seg)
        glEndList()
        _UNIT_RING_CACHE[seg] = dl
    return dl


def draw_ghost_building(x, z, size=(1.5, 1.5, 1.5), color=(0.30, 0.80, 0.50), alpha=0.45):
    """Crta providni 3D prikaz zgrade na podlozi (y = 0) ispod kursora."""
    sx, sy, sz = size
    cx, cy, cz = x, sy * 0.5, z
    hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5

    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)

    glBegin(GL_QUADS)
    glColor4f(color[0], color[1], color[2], alpha)

    # Prednja (+Z) i zadnja (-Z) strana
    glVertex3f(cx - hx, cy - hy, cz + hz)
    glVertex3f(cx + hx, cy - hy, cz + hz)
    glVertex3f(cx + hx, cy + hy, cz + hz)
    glVertex3f(cx - hx, cy + hy, cz + hz)

    glVertex3f(cx + hx, cy - hy, cz - hz)
    glVertex3f(cx - hx, cy - hy, cz - hz)
    glVertex3f(cx - hx, cy + hy, cz - hz)
    glVertex3f(cx + hx, cy + hy, cz - hz)

    # Leva (-X) i desna (+X) strana
    glVertex3f(cx - hx, cy - hy, cz - hz)
    glVertex3f(cx - hx, cy - hy, cz + hz)
    glVertex3f(cx - hx, cy + hy, cz + hz)
    glVertex3f(cx - hx, cy + hy, cz - hz)

    glVertex3f(cx + hx, cy - hy, cz + hz)
    glVertex3f(cx + hx, cy - hy, cz - hz)
    glVertex3f(cx + hx, cy + hy, cz - hz)
    glVertex3f(cx + hx, cy + hy, cz + hz)

    # Gornja (+Y) strana
    glVertex3f(cx - hx, cy + hy, cz + hz)
    glVertex3f(cx + hx, cy + hy, cz + hz)
    glVertex3f(cx + hx, cy + hy, cz - hz)
    glVertex3f(cx - hx, cy + hy, cz - hz)
    glEnd()

    glDisable(GL_BLEND)

    # Kontura na podlozi da lakše proceniš tačnu poziciju
    draw_selection_ring(x, z, radius=max(sx, sz) * 0.65, y=0.03, color=color)


def draw_selection_ring(center_x, center_z, radius=1.0, y=0.02, segments=32, color=(0.2, 0.95, 0.4)):
    """Crta prsten na podlozi oko selektovanog entiteta koristeći keširanu display listu."""
    r = float(radius)
    if r <= 1e-5:
        return
    dl = _get_unit_ring_list(segments)
    glColor3f(*color)
    glPushMatrix()
    glTranslatef(float(center_x), float(y), float(center_z))
    glScalef(r, 1.0, r)
    if dl is not None:
        glCallList(dl)
    else:
        _emit_unit_ring_geometry(segments)
    glPopMatrix()


def draw_grid(size=20, step=1.0):
    """Crta referentnu mrežu na podlozi (ravan Y = 0) radi lakše orijentacije u 3D prostoru."""
    if _is_compiling_list():
        glBegin(GL_LINES)
        glColor3f(0.3, 0.3, 0.35)
        for i in range(-size, size + 1):
            coord = i * step
            glVertex3f(-size * step, 0.0, coord)
            glVertex3f(size * step, 0.0, coord)
            glVertex3f(coord, 0.0, -size * step)
            glVertex3f(coord, 0.0, size * step)
        glEnd()
        return

    key = (int(size), round(float(step), 4))
    dl = _GRID_LIST_CACHE.get(key)
    if dl is None:
        dl = glGenLists(1)
        glNewList(dl, GL_COMPILE)
        glBegin(GL_LINES)
        glColor3f(0.3, 0.3, 0.35)
        for i in range(-size, size + 1):
            coord = i * step
            glVertex3f(-size * step, 0.0, coord)
            glVertex3f(size * step, 0.0, coord)
            glVertex3f(coord, 0.0, -size * step)
            glVertex3f(coord, 0.0, size * step)
        glEnd()
        glEndList()
        _GRID_LIST_CACHE[key] = dl
    glCallList(dl)


def draw_cube(center=(0.0, 0.0, 0.0), size=(1.0, 1.0, 1.0), color=(0.2, 0.6, 0.9)):
    """Crta osno poravnat kvadar/kocku zadanog centra, dimenzija i RGB boje."""
    r, g, b = float(color[0]), float(color[1]), float(color[2])

    glPushMatrix()
    glTranslatef(float(center[0]), float(center[1]), float(center[2]))
    glScalef(float(size[0]), float(size[1]), float(size[2]))

    if _is_compiling_list():
        _emit_unit_cube_geometry(r, g, b)
    else:
        key = (round(r, 4), round(g, 4), round(b, 4))
        dl = _UNIT_CUBE_CACHE.get(key)
        if dl is None:
            dl = glGenLists(1)
            glNewList(dl, GL_COMPILE)
            _emit_unit_cube_geometry(r, g, b)
            glEndList()
            _UNIT_CUBE_CACHE[key] = dl
        glCallList(dl)

    glPopMatrix()