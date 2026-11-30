from renderer.context import clear_frame
from renderer.farm_renderer import draw_portable_farm
from renderer.primitives import draw_cube, draw_grid, draw_selection_ring
from renderer.turret_renderer import draw_portable_turret
from renderer.unit_renderer import draw_portable_creep, draw_portable_hero
from world.factions import get_slot_spec
from world.placement import has_build_obstruction
from renderer.doodad_renderer import draw_doodad
from world.doodads import is_doodad_entity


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
        if not getattr(proj, "active", False):
            continue
        draw_cube(
            center=tuple(proj.pos),
            size=tuple(proj.size),
            color=proj.color,
        )


def _draw_build_preview(preview, entities):
    """Iscrtava providni ghost entitet: crven ako postoji kolizija, zelenkast ako je slobodno."""
    if not preview:
        return

    ghost = preview.get("entity") if isinstance(preview, dict) else getattr(preview, "entity", preview)
    if ghost is None:
        return

    obstructed = has_build_obstruction(ghost.pos, ghost.size, entities, ignore_entities=[ghost])
    tint = (0.95, 0.16, 0.14) if obstructed else (0.22, 0.85, 0.45)
    alpha = 0.45 if obstructed else 0.50
    tint_strength = 0.78 if obstructed else 0.35

    ghost_kind = getattr(ghost, "kind", getattr(ghost, "building_type", ""))
    if ghost_kind == "farm":
        draw_portable_farm(ghost, alpha=alpha, tint=tint, tint_strength=tint_strength)
    else:
        draw_portable_turret(ghost, alpha=alpha, tint=tint, tint_strength=tint_strength)


def render_scene(camera, entities, width, height, projectiles=None, build_preview=None):
    """Čisti ekran, primjenjuje kameru i iscrtava mrežu, entitete, prstenove i metke."""
    clear_frame()
    camera.apply_view(width, height)
    draw_grid(size=20, step=1.0)

    for entity in entities:
        # Preskoči potpuno nestale entitete
        if not getattr(entity, "visible", True):
            continue

        resolved_color = _resolve_entity_color(entity)
        if getattr(entity, "color", None) is None:
            try:
                entity.color = resolved_color
            except Exception:
                pass

        # Prsten selekcije i (ako postoji) crveni prsten dometa napada za selektovani objekat
        if getattr(entity, "selected", False):
            radius = max(float(entity.size[0]), float(entity.size[2])) * 0.85
            draw_selection_ring(
                entity.pos[0],
                entity.pos[2],
                radius=radius,
                color=resolved_color,
            )

            attack_range = getattr(entity, "attack_range", None)
            if attack_range:
                draw_selection_ring(
                    entity.pos[0],
                    entity.pos[2],
                    radius=float(attack_range),
                    y=0.01,
                    segments=48,
                    color=(0.95, 0.35, 0.25),
                )

        # Glavni 3D oblik entiteta: turret, farma, heroj, creep ili običan kvadar
        entity_kind = getattr(
            entity,
            "kind",
            getattr(entity, "building_type", getattr(entity, "type", "")),
        )
        if entity_kind == "turret" or hasattr(entity, "aim_yaw"):
            draw_portable_turret(entity)
        elif entity_kind == "farm":
            draw_portable_farm(entity)
        elif entity_kind == "hero":
            draw_portable_hero(entity)
        elif entity_kind == "creep":
            draw_portable_creep(entity)
        elif is_doodad_entity(entity) or entity_kind == "doodad":
            draw_doodad(entity)
        else:
            draw_cube(
                center=tuple(entity.pos),
                size=tuple(entity.size),
                color=resolved_color,
            )

    # Iscrtaj metke koji trenutno lete ka svojim metama
    _draw_projectiles(projectiles)

    # Iscrtaj opcioni eksterni preview ako je prosleđen
    _draw_build_preview(build_preview, entities)