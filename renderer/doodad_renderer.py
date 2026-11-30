from __future__ import annotations

from OpenGL.GL import (
    GL_COMPILE,
    GL_MODELVIEW,
    glCallList,
    glColor3f,
    glDeleteLists,
    glEndList,
    glGenLists,
    glMatrixMode,
    glNewList,
    glPopMatrix,
    glPushMatrix,
    glScalef,
    glTranslatef,
)
from OpenGL.GLU import (
    GLU_FILL,
    GLU_SMOOTH,
    gluNewQuadric,
    gluQuadricDrawStyle,
    gluQuadricNormals,
    gluSphere,
)

from renderer.primitives import draw_cube
from world.doodads import get_doodad_spec

_QUADRIC = None
_DOODAD_LIST_CACHE: dict[tuple, int] = {}


def _get_quadric():
    global _QUADRIC
    if _QUADRIC is None:
        _QUADRIC = gluNewQuadric()
        gluQuadricDrawStyle(_QUADRIC, GLU_FILL)
        gluQuadricNormals(_QUADRIC, GLU_SMOOTH)
    return _QUADRIC


def _clamp01(v: float) -> float:
    return min(1.0, max(0.0, float(v)))


def _shift_color(col, shift=(0.0, 0.0, 0.0)):
    return (
        _clamp01(col[0] + shift[0]),
        _clamp01(col[1] + shift[1]),
        _clamp01(col[2] + shift[2]),
    )


def _apply_tint(base_color, tint=None, tint_strength: float = 0.0):
    r, g, b = float(base_color[0]), float(base_color[1]), float(base_color[2])
    if tint is None or tint_strength <= 0.0:
        return (r, g, b)
    t = min(1.0, max(0.0, float(tint_strength)))
    tr, tg, tb = float(tint[0]), float(tint[1]), float(tint[2])
    return (
        r * (1.0 - t) + tr * t,
        g * (1.0 - t) + tg * t,
        b * (1.0 - t) + tb * t,
    )


def _resolve_vec3(raw, fallback: tuple[float, float, float]) -> tuple[float, float, float]:
    if raw is not None and len(raw) >= 3:
        return (float(raw[0]), float(raw[1]), float(raw[2]))
    return (float(fallback[0]), float(fallback[1]), float(fallback[2]))


def _draw_sphere_part(
    center: tuple[float, float, float],
    radii: tuple[float, float, float],
    color: tuple[float, float, float],
    slices: int = 10,
    stacks: int = 8,
):
    rx, ry, rz = float(radii[0]), float(radii[1]), float(radii[2])
    if rx <= 1e-4 or ry <= 1e-4 or rz <= 1e-4:
        return

    try:
        q = _get_quadric()
        glMatrixMode(GL_MODELVIEW)
        glPushMatrix()
        glTranslatef(float(center[0]), float(center[1]), float(center[2]))
        glScalef(rx, ry, rz)
        glColor3f(_clamp01(color[0]), _clamp01(color[1]), _clamp01(color[2]))
        gluSphere(q, 1.0, slices, stacks)
        glPopMatrix()
    except Exception:
        draw_cube(center=center, size=(rx * 2.0, ry * 2.0, rz * 2.0), color=color)


def _render_doodad_local(spec, sx: float, sy: float, sz: float, main_col, trunk_col):
    """Iscrtava delove doodad-a u lokalnim koordinatama oko (0, base_offset_y, 0)."""
    base_y = -sy * 0.5
    for part in spec.parts:
        ox = float(part.offset[0]) * sx
        oy = base_y + float(part.offset[1]) * sy
        oz = float(part.offset[2]) * sz

        raw_base = trunk_col if part.use_trunk_color else main_col
        part_col = _shift_color(raw_base, part.color_shift)

        if part.shape == "sphere":
            _draw_sphere_part(
                center=(ox, oy, oz),
                radii=(float(part.dims[0]) * sx, float(part.dims[1]) * sy, float(part.dims[2]) * sz),
                color=part_col,
            )
        else:
            draw_cube(
                center=(ox, oy, oz),
                size=(float(part.dims[0]) * sx, float(part.dims[1]) * sy, float(part.dims[2]) * sz),
                color=part_col,
            )


def clear_doodad_cache():
    for dl in _DOODAD_LIST_CACHE.values():
        if dl:
            glDeleteLists(dl, 1)
    _DOODAD_LIST_CACHE.clear()


def draw_doodad(entity, alpha: float = 1.0, tint=None, tint_strength: float = 0.0):
    raw_id = getattr(entity, "doodad_id", None) or getattr(entity, "type", None)
    spec = get_doodad_spec(raw_id)

    sx, sy, sz = _resolve_vec3(getattr(entity, "size", None), spec.size)
    default_pos = (0.0, sy * 0.5, 0.0)
    px, py, pz = _resolve_vec3(getattr(entity, "pos", None), default_pos)

    base_col = _resolve_vec3(getattr(entity, "color", None), spec.color)
    main_col = _apply_tint(base_col, tint=tint, tint_strength=tint_strength)
    trunk_col = _apply_tint((0.42, 0.25, 0.12), tint=tint, tint_strength=tint_strength)

    if spec.parts:
        can_cache = alpha >= 0.999 and (tint is None or tint_strength <= 0.0)
        if can_cache:
            cache_key = (
                str(raw_id),
                round(sx, 4),
                round(sy, 4),
                round(sz, 4),
                round(main_col[0], 4),
                round(main_col[1], 4),
                round(main_col[2], 4),
            )
            dl = _DOODAD_LIST_CACHE.get(cache_key)
            if dl is None:
                dl = glGenLists(1)
                glNewList(dl, GL_COMPILE)
                _render_doodad_local(spec, sx, sy, sz, main_col, trunk_col)
                glEndList()
                _DOODAD_LIST_CACHE[cache_key] = dl

            glMatrixMode(GL_MODELVIEW)
            glPushMatrix()
            glTranslatef(px, py, pz)
            glCallList(dl)
            glPopMatrix()
        else:
            glMatrixMode(GL_MODELVIEW)
            glPushMatrix()
            glTranslatef(px, py, pz)
            _render_doodad_local(spec, sx, sy, sz, main_col, trunk_col)
            glPopMatrix()
        return

    draw_cube(center=(px, py, pz), size=(sx, sy, sz), color=main_col)