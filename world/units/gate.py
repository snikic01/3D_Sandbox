from __future__ import annotations

from world.buildings import Building, _default_wall_size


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