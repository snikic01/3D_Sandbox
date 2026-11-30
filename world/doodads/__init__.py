from __future__ import annotations

from world.doodads.base import DoodadSpec, build_doodad_entity, is_doodad_obj
from world.doodads.bush import SPEC as BUSH_SPEC
from world.doodads.rock_large import SPEC as ROCK_LARGE_SPEC
from world.doodads.rock_small import SPEC as ROCK_SMALL_SPEC
from world.doodads.ruin_pillar import SPEC as RUIN_PILLAR_SPEC
from world.doodads.tree_oak import SPEC as TREE_OAK_SPEC
from world.doodads.tree_pine import SPEC as TREE_PINE_SPEC

DOODAD_SPECS: dict[str, DoodadSpec] = {
    spec.doodad_id: spec
    for spec in (
        TREE_OAK_SPEC,
        TREE_PINE_SPEC,
        ROCK_SMALL_SPEC,
        ROCK_LARGE_SPEC,
        BUSH_SPEC,
        RUIN_PILLAR_SPEC,
    )
}

DOODAD_IDS: tuple[str, ...] = tuple(DOODAD_SPECS.keys())
DEFAULT_DOODAD_ID: str = "tree_oak"


def get_doodad_spec(doodad_id: str | None) -> DoodadSpec:
    if doodad_id and doodad_id in DOODAD_SPECS:
        return DOODAD_SPECS[doodad_id]
    return DOODAD_SPECS[DEFAULT_DOODAD_ID]


def create_doodad_entity(
    doodad_id: str,
    x: float,
    z: float,
    name: str | None = None,
    yaw: float = 0.0,
    size: tuple[float, float, float] | list[float] | None = None,
    color: tuple[float, float, float] | list[float] | None = None,
):
    spec = get_doodad_spec(doodad_id)
    return build_doodad_entity(spec=spec, x=x, z=z, name=name, yaw=yaw, size=size, color=color)


def is_doodad_entity(entity) -> bool:
    return is_doodad_obj(entity)


__all__ = [
    "DEFAULT_DOODAD_ID",
    "DOODAD_IDS",
    "DOODAD_SPECS",
    "DoodadSpec",
    "create_doodad_entity",
    "get_doodad_spec",
    "is_doodad_entity",
]