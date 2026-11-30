from __future__ import annotations

from world.buildings import Building, _default_wall_size
from world.factions import get_slot_spec


def resolve_gate_faction_color(entity, fallback=(0.24, 0.52, 0.88)) -> tuple[float, float, float]:
    """Vraća boju slota/frakcije kojoj zid ili kapija pripada."""
    slot_id = getattr(entity, "slot_id", None)
    if isinstance(slot_id, str) and slot_id.strip():
        return tuple(float(c) for c in get_slot_spec(slot_id.strip().lower()).color_rgb[:3])

    team = getattr(entity, "team", None)
    if isinstance(team, int):
        if team == -1:
            return tuple(float(c) for c in get_slot_spec("neutral_passive").color_rgb[:3])
        if team == -2:
            return tuple(float(c) for c in get_slot_spec("neutral_hostile").color_rgb[:3])
        if 0 <= team < 24:
            return tuple(float(c) for c in get_slot_spec(f"p{team + 1}").color_rgb[:3])

    if isinstance(team, str):
        low = team.strip().lower()
        if low in ("enemy", "hostile", "neutral_hostile"):
            return tuple(float(c) for c in get_slot_spec("neutral_hostile").color_rgb[:3])
        if low in ("neutral_passive", "passive"):
            return tuple(float(c) for c in get_slot_spec("neutral_passive").color_rgb[:3])
        if low == "player":
            return tuple(float(c) for c in get_slot_spec("p1").color_rgb[:3])

    col = getattr(entity, "color", None)
    if col is not None and len(col) >= 3:
        return (float(col[0]), float(col[1]), float(col[2]))

    return (float(fallback[0]), float(fallback[1]), float(fallback[2]))


def is_gate_entity(entity) -> bool:
    return isinstance(entity, Building) and getattr(entity, "building_type", None) == "wall" and bool(
        getattr(entity, "is_gate", False)
    )


def create_gate(
    name: str = "Kapija",
    pos=(0.0, 0.725, 0.0),
    orientation: str = "horizontal",
    team="player",
    color=(0.54, 0.44, 0.30),
    is_open: bool = False,
) -> Building:
    """Kreira kapiju (zid unapređen u kapiju sa dva vrata) na zadatoj poziciji."""
    size = _default_wall_size(orientation)
    gate = Building(
        name=name,
        building_type="wall",
        pos=pos,
        size=size,
        color=color,
        team=team,
        orientation=orientation,
        is_gate=True,
        is_open=is_open,
    )
    return gate


def upgrade_to_gate(entity) -> bool:
    if isinstance(entity, Building) and getattr(entity, "building_type", None) == "wall":
        return entity.upgrade_to_gate()
    return False


def toggle_gate(entity) -> bool:
    if is_gate_entity(entity):
        return bool(entity.toggle_gate())
    return False


def set_gate_open(entity, open_state: bool) -> bool:
    if is_gate_entity(entity):
        return bool(entity.set_gate_open(open_state))
    return False


def get_door_open_progress(entity) -> float:
    return float(getattr(entity, "_gate_open_progress", 1.0 if getattr(entity, "is_open", False) else 0.0))