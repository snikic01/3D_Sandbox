from OpenGL.GL import (
    GL_BLEND,
    GL_COMPILE,
    GL_ONE_MINUS_SRC_ALPHA,
    GL_SRC_ALPHA,
    glBlendFunc,
    glCallList,
    glColor4f,
    glDeleteLists,
    glDisable,
    glEnable,
    glEndList,
    glGenLists,
    glNewList,
)

from renderer.primitives import draw_cube
from world.units.gate import get_door_open_progress, resolve_gate_faction_color

_WALL_LIST_CACHE: dict[tuple, int] = {}


def clear_wall_cache():
    for dl in _WALL_LIST_CACHE.values():
        if dl:
            glDeleteLists(dl, 1)
    _WALL_LIST_CACHE.clear()


def _blend_rgb(base, tint, strength):
    t = max(0.0, min(1.0, float(strength)))
    if t <= 0.0:
        return (float(base[0]), float(base[1]), float(base[2]))
    return tuple(
        max(0.0, min(1.0, float(base[i]) * (1.0 - t) + float(tint[i]) * t))
        for i in range(3)
    )


def _shade_rgb(base_rgb, factor: float):
    return tuple(max(0.03, min(1.0, float(c) * factor)) for c in base_rgb)


def _stone_cell_rgb(base_rgb, r: int, c: int, seed: int = 0):
    h = ((r * 73856093) ^ (c * 19349663) ^ (seed * 83492791)) & 0xFF
    delta = ((h / 255.0) - 0.5) * 0.10
    return tuple(max(0.04, min(1.0, c_val + delta)) for c_val in base_rgb)


def _draw_box(cx, cy, cz, sx, sy, sz, color, alpha=1.0, tint=(1.0, 1.0, 1.0), tint_strength=0.0):
    col = _blend_rgb(color, tint, tint_strength)
    if alpha < 0.999:
        glColor4f(col[0], col[1], col[2], float(alpha))
    draw_cube(center=(float(cx), float(cy), float(cz)), size=(float(sx), float(sy), float(sz)), color=col)


def _draw_battlements(
    px,
    top_y,
    pz,
    span_len,
    thick,
    is_vertical,
    merlon_h,
    stone_rgb,
    count=5,
    alpha=1.0,
    tint=(1.0, 1.0, 1.0),
    tint_strength=0.0,
):
    if count < 1 or span_len <= 0.1:
        return
    step = span_len / count
    merlon_span = max(0.06, step * 0.56)
    cy = top_y + merlon_h * 0.5

    for i in range(count):
        offset = -span_len * 0.5 + (i + 0.5) * step
        ox, oz = (0.0, offset) if is_vertical else (offset, 0.0)
        _draw_box(
            px + ox,
            cy,
            pz + oz,
            thick * 0.96 if is_vertical else merlon_span,
            merlon_h,
            merlon_span if is_vertical else thick * 0.96,
            stone_rgb,
            alpha=alpha,
            tint=tint,
            tint_strength=tint_strength,
        )


def _draw_stone_blocks(
    px,
    base_y,
    pz,
    span_len,
    height,
    thick,
    is_vertical,
    stone_rgb,
    mortar_rgb,
    rows=3,
    cols=6,
    seed=0,
    alpha=1.0,
    tint=(1.0, 1.0, 1.0),
    tint_strength=0.0,
    fast_ghost=False,
):
    if span_len <= 0.05 or height <= 0.05:
        return

    if fast_ghost:
        _draw_box(
            px,
            base_y + height * 0.5,
            pz,
            thick * 0.98 if is_vertical else span_len,
            height,
            span_len if is_vertical else thick * 0.98,
            stone_rgb,
            alpha=alpha,
            tint=tint,
            tint_strength=tint_strength,
        )
        return

    _draw_box(
        px,
        base_y + height * 0.5,
        pz,
        thick * 0.95 if is_vertical else span_len * 0.99,
        height * 0.98,
        span_len * 0.99 if is_vertical else thick * 0.95,
        mortar_rgb,
        alpha=alpha,
        tint=tint,
        tint_strength=tint_strength,
    )

    row_h = height / rows
    gap_y = min(0.018, row_h * 0.10)
    b_h = max(0.03, row_h - gap_y)

    for r in range(rows):
        ry = base_y + (r + 0.5) * row_h
        stagger = (0.5 / cols) if (r % 2 == 1) else 0.0
        col_w = span_len / cols
        gap_s = min(0.022, col_w * 0.08)
        b_len = max(0.05, col_w - gap_s)

        for c in range(cols):
            frac = ((c + 0.5 + stagger) % cols) / cols
            offset = (frac - 0.5) * span_len
            ox, oz = (0.0, offset) if is_vertical else (offset, 0.0)
            cell_col = _stone_cell_rgb(stone_rgb, r, c, seed=seed)

            _draw_box(
                px + ox,
                ry,
                pz + oz,
                thick if is_vertical else b_len,
                b_h,
                b_len if is_vertical else thick,
                cell_col,
                alpha=alpha,
                tint=tint,
                tint_strength=tint_strength,
            )


def _draw_faction_emblem(
    cx,
    cy,
    cz,
    thick,
    is_vertical,
    faction_rgb,
    alpha=1.0,
    tint=(1.0, 1.0, 1.0),
    tint_strength=0.0,
    fast_ghost=False,
):
    emblem_w = 0.22
    emblem_h = 0.22
    emblem_d = thick * 1.12

    _draw_box(
        cx,
        cy,
        cz,
        emblem_d if is_vertical else emblem_w,
        emblem_h,
        emblem_w if is_vertical else emblem_d,
        faction_rgb,
        alpha=alpha,
        tint=tint,
        tint_strength=tint_strength,
    )

    if fast_ghost:
        return

    pole_h = 0.24
    _draw_box(
        cx,
        cy + emblem_h * 0.5 + pole_h * 0.5,
        cz,
        0.04,
        pole_h,
        0.04,
        (0.28, 0.24, 0.20),
        alpha=alpha,
        tint=tint,
        tint_strength=tint_strength,
    )
    flag_ox = 0.0 if is_vertical else 0.11
    flag_oz = 0.11 if is_vertical else 0.0
    _draw_box(
        cx + flag_ox,
        cy + emblem_h * 0.5 + pole_h * 0.72,
        cz + flag_oz,
        0.03 if is_vertical else 0.18,
        0.11,
        0.18 if is_vertical else 0.03,
        faction_rgb,
        alpha=alpha,
        tint=tint,
        tint_strength=tint_strength,
    )


def _render_wall_or_gate(
    px,
    py,
    pz,
    sx,
    sy,
    sz,
    is_vertical,
    is_gate,
    open_prog,
    faction_col,
    alpha,
    tint,
    tint_strength,
    is_ghost,
):
    base_y = py - sy * 0.5
    stone_base = (0.31, 0.32, 0.35) if not is_gate else (0.29, 0.30, 0.33)
    mortar_col = _shade_rgb(stone_base, 0.55)
    trim_stone = _shade_rgb(stone_base, 1.24)
    slit_col = (0.06, 0.06, 0.08)

    span = sz if is_vertical else sx
    thick = sx if is_vertical else sz
    seed = int(abs(round(px * 17 + pz * 31)))

    if not is_gate:
        wall_h = sy * 0.84
        merlon_h = max(0.11, sy * 0.16)

        _draw_stone_blocks(
            px,
            base_y,
            pz,
            span_len=span,
            height=wall_h,
            thick=thick,
            is_vertical=is_vertical,
            stone_rgb=stone_base,
            mortar_rgb=mortar_col,
            rows=3,
            cols=7,
            seed=seed,
            alpha=alpha,
            tint=tint,
            tint_strength=tint_strength,
            fast_ghost=is_ghost,
        )

        ledge_h = max(0.05, sy * 0.06)
        _draw_box(
            px,
            base_y + wall_h + ledge_h * 0.5,
            pz,
            thick * 1.08 if is_vertical else span * 1.01,
            ledge_h,
            span * 1.01 if is_vertical else thick * 1.08,
            trim_stone,
            alpha=alpha,
            tint=tint,
            tint_strength=tint_strength,
        )

        if not is_ghost:
            _draw_battlements(
                px,
                base_y + wall_h + ledge_h,
                pz,
                span_len=span * 0.94,
                thick=thick * 0.96,
                is_vertical=is_vertical,
                merlon_h=merlon_h,
                stone_rgb=trim_stone,
                count=6,
                alpha=alpha,
                tint=tint,
                tint_strength=tint_strength,
            )

        edge_d = -span * 0.38
        eo_x, eo_z = (0.0, edge_d) if is_vertical else (edge_d, 0.0)
        _draw_faction_emblem(
            px + eo_x,
            base_y + wall_h + ledge_h + merlon_h + 0.08,
            pz + eo_z,
            thick=thick,
            is_vertical=is_vertical,
            faction_rgb=faction_col,
            alpha=alpha,
            tint=tint,
            tint_strength=tint_strength,
            fast_ghost=is_ghost,
        )
        return

    tower_span = max(0.46, min(0.68, span * 0.21))
    tower_h = sy * 1.14
    tower_thick = thick * 1.38
    tower_offset = span * 0.5 - tower_span * 0.5
    merlon_h = max(0.12, sy * 0.16)

    for sign in (-1.0, 1.0):
        d = sign * tower_offset
        ox, oz = (0.0, d) if is_vertical else (d, 0.0)
        tx, tz = px + ox, pz + oz

        _draw_stone_blocks(
            tx,
            base_y,
            tz,
            span_len=tower_span,
            height=tower_h,
            thick=tower_thick,
            is_vertical=is_vertical,
            stone_rgb=_shade_rgb(stone_base, 0.92),
            mortar_rgb=mortar_col,
            rows=4,
            cols=2,
            seed=seed + int((sign + 1) * 10),
            alpha=alpha,
            tint=tint,
            tint_strength=tint_strength,
            fast_ghost=is_ghost,
        )

        if not is_ghost:
            ring_y = base_y + tower_h * 0.58
            _draw_box(
                tx,
                ring_y,
                tz,
                tower_thick * 1.12 if is_vertical else tower_span * 1.06,
                0.07,
                tower_span * 1.06 if is_vertical else tower_thick * 1.12,
                trim_stone,
                alpha=alpha,
                tint=tint,
                tint_strength=tint_strength,
            )

            slit_y = base_y + tower_h * 0.36
            _draw_box(
                tx,
                slit_y,
                tz,
                tower_thick * 1.15 if is_vertical else 0.12,
                0.22,
                0.12 if is_vertical else tower_thick * 1.15,
                slit_col,
                alpha=alpha,
                tint=tint,
                tint_strength=tint_strength,
            )

            _draw_battlements(
                tx,
                base_y + tower_h,
                tz,
                span_len=tower_span * 0.96,
                thick=tower_thick * 0.96,
                is_vertical=is_vertical,
                merlon_h=merlon_h,
                stone_rgb=trim_stone,
                count=3,
                alpha=alpha,
                tint=tint,
                tint_strength=tint_strength,
            )

    inner_span = max(0.5, span - 2.0 * tower_span)
    lintel_h = max(0.24, sy * 0.28)
    lintel_y = base_y + sy - lintel_h * 0.5

    _draw_stone_blocks(
        px,
        base_y + sy - lintel_h,
        pz,
        span_len=inner_span,
        height=lintel_h,
        thick=thick,
        is_vertical=is_vertical,
        stone_rgb=stone_base,
        mortar_rgb=mortar_col,
        rows=1,
        cols=4,
        seed=seed + 55,
        alpha=alpha,
        tint=tint,
        tint_strength=tint_strength,
        fast_ghost=is_ghost,
    )

    if not is_ghost:
        for slit_frac in (-0.28, 0.28):
            s_off = slit_frac * inner_span
            sox, soz = (0.0, s_off) if is_vertical else (s_off, 0.0)
            _draw_box(
                px + sox,
                lintel_y,
                pz + soz,
                thick * 1.12 if is_vertical else 0.09,
                lintel_h * 0.55,
                0.09 if is_vertical else thick * 1.12,
                slit_col,
                alpha=alpha,
                tint=tint,
                tint_strength=tint_strength,
            )

    _draw_faction_emblem(
        px,
        base_y + sy + 0.11,
        pz,
        thick=thick,
        is_vertical=is_vertical,
        faction_rgb=faction_col,
        alpha=alpha,
        tint=tint,
        tint_strength=tint_strength,
        fast_ghost=is_ghost,
    )

    door_h = max(0.35, sy - lintel_h - 0.03)
    door_thick = max(0.14, thick * 0.56)
    single_door_span = inner_span * 0.47
    closed_center_dist = single_door_span * 0.5
    open_center_dist = max(closed_center_dist, inner_span * 0.5 - single_door_span * 0.5)
    door_dist = closed_center_dist + (open_center_dist - closed_center_dist) * open_prog

    door_dark = (0.20, 0.21, 0.24)
    door_iron = (0.44, 0.46, 0.50)

    for sign in (-1.0, 1.0):
        d = sign * door_dist
        ox, oz = (0.0, d) if is_vertical else (d, 0.0)
        dx_pos, dz_pos = px + ox, pz + oz

        _draw_box(
            dx_pos,
            base_y + door_h * 0.5,
            dz_pos,
            door_thick if is_vertical else single_door_span,
            door_h,
            single_door_span if is_vertical else door_thick,
            door_dark,
            alpha=alpha,
            tint=tint,
            tint_strength=tint_strength,
        )

        if not is_ghost:
            for bar_f in (-0.25, 0.25):
                b_off = bar_f * single_door_span
                box, boz = (0.0, b_off) if is_vertical else (b_off, 0.0)
                _draw_box(
                    dx_pos + box,
                    base_y + door_h * 0.5,
                    dz_pos + boz,
                    door_thick * 1.24 if is_vertical else 0.05,
                    door_h * 0.94,
                    0.05 if is_vertical else door_thick * 1.24,
                    door_iron,
                    alpha=alpha,
                    tint=tint,
                    tint_strength=tint_strength,
                )


def draw_portable_wall(entity, alpha=1.0, tint=(1.0, 1.0, 1.0), tint_strength=0.0):
    """Crtanje kamenog zida (bez vrata) ili kapije sa kulama i dva vrata koja se otvaraju."""
    is_ghost = alpha < 0.999
    if is_ghost:
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)

    try:
        px, py, pz = float(entity.pos[0]), float(entity.pos[1]), float(entity.pos[2])
        sx, sy, sz = float(entity.size[0]), float(entity.size[1]), float(entity.size[2])
        orientation = str(getattr(entity, "orientation", "horizontal")).lower()
        is_vertical = orientation in ("vertical", "vert", "v", "z") or (sz > sx)
        is_gate = bool(getattr(entity, "is_gate", False))
        open_prog = get_door_open_progress(entity) if is_gate else 0.0
        faction_col = resolve_gate_faction_color(entity)

        if not is_ghost and tint_strength <= 0.0:
            open_bucket = round(float(open_prog), 2) if is_gate else 0.0
            cache_key = (
                is_gate,
                is_vertical,
                round(sx, 3),
                round(sy, 3),
                round(sz, 3),
                round(px, 2),
                round(py, 2),
                round(pz, 2),
                open_bucket,
                round(float(faction_col[0]), 3),
                round(float(faction_col[1]), 3),
                round(float(faction_col[2]), 3),
            )
            dl = _WALL_LIST_CACHE.get(cache_key)
            if dl is None:
                dl = glGenLists(1)
                glNewList(dl, GL_COMPILE)
                _render_wall_or_gate(
                    px,
                    py,
                    pz,
                    sx,
                    sy,
                    sz,
                    is_vertical,
                    is_gate,
                    open_prog,
                    faction_col,
                    alpha,
                    tint,
                    tint_strength,
                    False,
                )
                glEndList()
                _WALL_LIST_CACHE[cache_key] = dl
            glCallList(dl)
            return

        _render_wall_or_gate(
            px,
            py,
            pz,
            sx,
            sy,
            sz,
            is_vertical,
            is_gate,
            open_prog,
            faction_col,
            alpha,
            tint,
            tint_strength,
            is_ghost,
        )
    finally:
        if is_ghost:
            glDisable(GL_BLEND)