from OpenGL.GL import (
    GL_BLEND,
    GL_ONE_MINUS_SRC_ALPHA,
    GL_SRC_ALPHA,
    glBlendFunc,
    glColor4f,
    glDisable,
    glEnable,
)

from renderer.primitives import draw_cube
from world.units.gate import get_door_open_progress


def _blend_rgb(base, tint, strength):
    t = max(0.0, min(1.0, float(strength)))
    if t <= 0.0:
        return (float(base[0]), float(base[1]), float(base[2]))
    return tuple(
        max(0.0, min(1.0, float(base[i]) * (1.0 - t) + float(tint[i]) * t))
        for i in range(3)
    )


def _draw_part_box(cx, cy, cz, sx, sy, sz, color, alpha=1.0, tint=(1.0, 1.0, 1.0), tint_strength=0.0):
    col = _blend_rgb(color, tint, tint_strength)
    if alpha < 0.999:
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glColor4f(col[0], col[1], col[2], float(alpha))
        draw_cube(center=(float(cx), float(cy), float(cz)), size=(float(sx), float(sy), float(sz)), color=col)
        glDisable(GL_BLEND)
    else:
        draw_cube(center=(float(cx), float(cy), float(cz)), size=(float(sx), float(sy), float(sz)), color=col)


def draw_portable_wall(entity, alpha=1.0, tint=(1.0, 1.0, 1.0), tint_strength=0.0):
    """Brzo crtanje nižeg zida ili kapije sa dva vrata koja se otvaraju u stranu."""
    px, py, pz = float(entity.pos[0]), float(entity.pos[1]), float(entity.pos[2])
    sx, sy, sz = float(entity.size[0]), float(entity.size[1]), float(entity.size[2])
    orientation = str(getattr(entity, "orientation", "horizontal")).lower()
    is_vertical = orientation in ("vertical", "vert", "v", "z") or (sz > sx)
    is_gate = bool(getattr(entity, "is_gate", False))
    open_prog = get_door_open_progress(entity) if is_gate else 0.0

    base_y = py - sy * 0.5

    raw_col = getattr(entity, "color", None)
    if raw_col is not None and len(raw_col) >= 3:
        base_col = (float(raw_col[0]), float(raw_col[1]), float(raw_col[2]))
    else:
        base_col = (0.52, 0.43, 0.30) if is_gate else (0.46, 0.50, 0.56)

    stone_main = base_col if not is_gate else (0.44, 0.48, 0.54)
    stone_dark = tuple(max(0.05, c * 0.72) for c in stone_main)
    stone_light = tuple(min(1.0, c * 1.18 + 0.04) for c in stone_main)

    door_wood = (0.58, 0.37, 0.18)
    door_trim = (0.76, 0.58, 0.24)

    span = sz if is_vertical else sx
    thick = sx if is_vertical else sz
    post_len = max(0.32, min(0.55, span * 0.16))
    post_h = sy * 1.06
    post_thick = thick * 1.22

    post_offset = span * 0.5 - post_len * 0.5
    cap_h = max(0.08, sy * 0.10)

    for sign in (-1.0, 1.0):
        d = sign * post_offset
        ox, oz = (0.0, d) if is_vertical else (d, 0.0)
        _draw_part_box(
            px + ox,
            base_y + post_h * 0.5,
            pz + oz,
            post_thick if is_vertical else post_len,
            post_h,
            post_len if is_vertical else post_thick,
            stone_dark,
            alpha=alpha,
            tint=tint,
            tint_strength=tint_strength,
        )
        _draw_part_box(
            px + ox,
            base_y + post_h + cap_h * 0.5,
            pz + oz,
            post_thick * 1.12 if is_vertical else post_len * 1.12,
            cap_h,
            post_len * 1.12 if is_vertical else post_thick * 1.12,
            stone_light,
            alpha=alpha,
            tint=tint,
            tint_strength=tint_strength,
        )

    inner_span = max(0.4, span - 2.0 * post_len)
    wall_body_h = sy * 0.86
    trim_h = max(0.07, sy * 0.10)

    if not is_gate:
        _draw_part_box(
            px,
            base_y + wall_body_h * 0.5,
            pz,
            thick if is_vertical else inner_span,
            wall_body_h,
            inner_span if is_vertical else thick,
            stone_main,
            alpha=alpha,
            tint=tint,
            tint_strength=tint_strength,
        )
        _draw_part_box(
            px,
            base_y + wall_body_h + trim_h * 0.5,
            pz,
            thick * 1.08 if is_vertical else inner_span,
            trim_h,
            inner_span if is_vertical else thick * 1.08,
            stone_light,
            alpha=alpha,
            tint=tint,
            tint_strength=tint_strength,
        )
    else:
        lintel_h = max(0.18, sy * 0.22)
        lintel_y = base_y + sy - lintel_h * 0.5
        _draw_part_box(
            px,
            lintel_y,
            pz,
            thick * 1.05 if is_vertical else inner_span,
            lintel_h,
            inner_span if is_vertical else thick * 1.05,
            stone_light,
            alpha=alpha,
            tint=tint,
            tint_strength=tint_strength,
        )

        door_h = max(0.35, sy - lintel_h - 0.04)
        door_thick = max(0.14, thick * 0.58)
        single_door_span = inner_span * 0.47
        closed_center_dist = single_door_span * 0.5
        open_center_dist = max(closed_center_dist, inner_span * 0.5 - single_door_span * 0.5)
        door_dist = closed_center_dist + (open_center_dist - closed_center_dist) * open_prog

        band_h = max(0.06, door_h * 0.14)
        for sign in (-1.0, 1.0):
            d = sign * door_dist
            ox, oz = (0.0, d) if is_vertical else (d, 0.0)
            _draw_part_box(
                px + ox,
                base_y + door_h * 0.5,
                pz + oz,
                door_thick if is_vertical else single_door_span,
                door_h,
                single_door_span if is_vertical else door_thick,
                door_wood,
                alpha=alpha,
                tint=tint,
                tint_strength=tint_strength,
            )
            _draw_part_box(
                px + ox,
                base_y + door_h * 0.65,
                pz + oz,
                door_thick * 1.15 if is_vertical else single_door_span * 0.92,
                band_h,
                single_door_span * 0.92 if is_vertical else door_thick * 1.15,
                door_trim,
                alpha=alpha,
                tint=tint,
                tint_strength=tint_strength,
            )