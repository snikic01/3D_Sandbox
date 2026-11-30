from __future__ import annotations

from renderer.primitives import draw_cube
from world.doodads import get_doodad_spec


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


def draw_doodad(entity, alpha: float = 1.0, tint=None, tint_strength: float = 0.0):
    raw_id = getattr(entity, "doodad_id", None) or getattr(entity, "type", None)
    spec = get_doodad_spec(raw_id)
    doodad_id = spec.doodad_id

    sx, sy, sz = _resolve_vec3(getattr(entity, "size", None), spec.size)
    default_pos = (0.0, sy * 0.5, 0.0)
    px, py, pz = _resolve_vec3(getattr(entity, "pos", None), default_pos)
    base_y = py - sy * 0.5

    base_col = _resolve_vec3(getattr(entity, "color", None), spec.color)
    main_col = _apply_tint(base_col, tint=tint, tint_strength=tint_strength)
    trunk_col = _apply_tint((0.42, 0.25, 0.12), tint=tint, tint_strength=tint_strength)

    if spec.category == "trees" or doodad_id in ("tree_oak", "tree_pine"):
        # Stablo u donjem delu
        trunk_h = sy * 0.42
        trunk_w = sx * 0.24
        trunk_d = sz * 0.24
        draw_cube(
            center=(px, base_y + trunk_h * 0.5, pz),
            size=(trunk_w, trunk_h, trunk_d),
            color=trunk_col,
        )

        # Krošnja iznad stabla (specifična širina po tipu drveta)
        canopy_h = sy * 0.65
        canopy_scale = 0.85 if doodad_id == "tree_pine" else 1.0
        canopy_w = sx * canopy_scale
        canopy_d = sz * canopy_scale
        draw_cube(
            center=(px, base_y + trunk_h + canopy_h * 0.42, pz),
            size=(canopy_w, canopy_h, canopy_d),
            color=main_col,
        )
    elif spec.category == "rocks" or doodad_id in ("rock_small", "rock_large"):
        # Glavni blok kamena + manji gornji sloj za reljef
        draw_cube(
            center=(px, base_y + sy * 0.45, pz),
            size=(sx, sy * 0.90, sz),
            color=main_col,
        )
        top_col = _apply_tint(
            (
                min(1.0, main_col[0] + 0.08),
                min(1.0, main_col[1] + 0.08),
                min(1.0, main_col[2] + 0.08),
            ),
            tint=tint,
            tint_strength=tint_strength,
        )
        draw_cube(
            center=(px + sx * 0.08, base_y + sy * 0.82, pz - sz * 0.06),
            size=(sx * 0.58, sy * 0.36, sz * 0.58),
            color=top_col,
        )
    elif doodad_id == "bush":
        draw_cube(
            center=(px, base_y + sy * 0.5, pz),
            size=(sx, sy, sz),
            color=main_col,
        )
    else:
        # Stub ruševine ili ostali propovi iz kategorije "props"
        draw_cube(
            center=(px, py, pz),
            size=(sx, sy, sz),
            color=main_col,
        )