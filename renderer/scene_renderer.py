from renderer.context import clear_frame
from renderer.doodad_renderer import draw_doodad
from renderer.farm_renderer import draw_portable_farm
from renderer.primitives import draw_cube, draw_grid, draw_selection_ring
from renderer.turret_renderer import draw_portable_turret
from renderer.unit_renderer import draw_portable_creep, draw_portable_hero
from renderer.wall_renderer import draw_portable_wall
from world.doodads import is_doodad_entity
from world.factions import get_slot_spec
from world.placement import has_build_obstruction
from renderer.ghoul_renderer import draw_portable_ghoul


def _resolve_entity_color(entity):
    """Vraća (r, g, b) boju entiteta: prvo entity.color, a ako nedostaje, boju iz world.factions."""
    col = getattr(entity, "color", None)
    if col is not None and len(col) >= 3:
        return (float(col[0]), float(col[1]), float(col[2]))

    slot_id = getattr(entity, "slot_id", None)
    if slot_id:
        return get_slot_spec(slot_id).color_rgb

    team = getattr(entity, "team", None)
    if isinstance(team, int):
        if team == -1:
            return get_slot_spec("neutral_passive").color_rgb
        if team == -2:
            return get_slot_spec("neutral_hostile").color_rgb
        if 0 <= team < 24:
            return get_slot_spec(f"p{team + 1}").color_rgb

    return get_slot_spec("p1").color_rgb


def _draw_projectiles(projectiles):
    """Iscrtava sve aktivne projektile (metke) u 3D prostoru."""
    if not projectiles:
        return

    for proj in projectiles:
        if getattr(proj, "active", False):
            draw_cube(
                center=tuple(proj.pos),
                size=tuple(proj.size),
                color=proj.color,
            )


def _draw_entity_shape(entity, resolved_color=None, alpha=1.0, tint=(1.0, 1.0, 1.0), tint_strength=0.0):
    if resolved_color is None:
        resolved_color = _resolve_entity_color(entity)

    entity_kind = getattr(
        entity,
        "kind",
        getattr(entity, "building_type", getattr(entity, "type", "")),
    )

    if entity_kind == "turret" or hasattr(entity, "aim_yaw"):
        draw_portable_turret(entity, alpha=alpha, tint=tint, tint_strength=tint_strength)
    elif entity_kind == "farm":
        draw_portable_farm(entity, alpha=alpha, tint=tint, tint_strength=tint_strength)
    elif entity_kind == "wall":
        draw_portable_wall(entity, alpha=alpha, tint=tint, tint_strength=tint_strength)
    elif entity_kind == "hero":
        draw_portable_hero(entity)
    elif entity_kind == "creep":
        draw_portable_creep(entity)
    elif entity_kind == "ghoul":
        draw_portable_ghoul(entity, alpha=alpha, tint=tint, tint_strength=tint_strength)
    elif entity_kind == "doodad" or is_doodad_entity(entity):
        draw_doodad(entity)
    else:
        draw_cube(
            center=tuple(entity.pos),
            size=tuple(entity.size),
            color=resolved_color,
        )


def _draw_build_preview(preview, entities):
    """Iscrtava providni ghost entitet za bilo koji objekat (zgrade, jedinice, zid/kapija, doodad)."""
    if not preview:
        return

    if isinstance(preview, dict):
        ghost = preview.get("entity")
        custom_tint = preview.get("color")
        custom_alpha = preview.get("alpha")
        custom_strength = preview.get("tint_strength")
    else:
        ghost = getattr(preview, "entity", preview)
        custom_tint = None
        custom_alpha = None
        custom_strength = None

    if ghost is None:
        return

    if custom_tint is not None:
        tint = tuple(float(c) for c in custom_tint[:3])
        alpha = float(custom_alpha) if custom_alpha is not None else 0.48
        tint_strength = float(custom_strength) if custom_strength is not None else 0.45
    else:
        obstructed = has_build_obstruction(ghost.pos, ghost.size, entities, ignore_entities=[ghost])
        tint = (0.95, 0.16, 0.14) if obstructed else (0.22, 0.85, 0.45)
        alpha = float(custom_alpha) if custom_alpha is not None else (0.45 if obstructed else 0.50)
        tint_strength = float(custom_strength) if custom_strength is not None else (0.78 if obstructed else 0.35)

    _draw_entity_shape(ghost, alpha=alpha, tint=tint, tint_strength=tint_strength)


def render_scene(
    camera,
    entities,
    width,
    height,
    projectiles=None,
    build_preview=None,
    terrain=None,
    terrain_brush_preview=None,
):
    """Čisti ekran, primjenjuje kameru i iscrtava teren/mrežu, entitete, prstenove i metke."""
    clear_frame()
    camera.apply_view(width, height)
    if terrain is not None:
        terrain.render()
    else:
        draw_grid(size=20, step=1.0)

    for entity in entities:
        if not getattr(entity, "visible", True):
            continue

        resolved_color = _resolve_entity_color(entity)
        if getattr(entity, "color", None) is None:
            try:
                entity.color = resolved_color
            except Exception:
                pass

        if getattr(entity, "selected", False):
            ex, ez = entity.pos[0], entity.pos[2]
            radius = max(float(entity.size[0]), float(entity.size[2])) * 0.85
            draw_selection_ring(
                ex,
                ez,
                radius=radius,
                color=resolved_color,
            )

            attack_range = getattr(entity, "attack_range", None)
            if attack_range:
                draw_selection_ring(
                    ex,
                    ez,
                    radius=float(attack_range),
                    y=0.01,
                    segments=48,
                    color=(0.95, 0.35, 0.25),
                )

        _draw_entity_shape(entity, resolved_color=resolved_color)

    _draw_projectiles(projectiles)
    _draw_build_preview(build_preview, entities)

    if terrain is not None and terrain_brush_preview:
        terrain.draw_brush_preview(
            world_x=terrain_brush_preview.get("x", 0.0),
            world_z=terrain_brush_preview.get("z", 0.0),
            radius_tiles=terrain_brush_preview.get("radius_tiles", 1),
            mode=terrain_brush_preview.get("mode", "paint_ground"),
            ground_type=terrain_brush_preview.get("ground_type", "grass"),
        )