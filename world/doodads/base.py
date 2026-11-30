from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from world.entities import Entity


@dataclass(frozen=True)
class DoodadPart:
    """Jedan vizuelni dio prop-a (npr. stablo, grana, krošnjica) definisan u samom modulu prop-a."""
    shape: str = "sphere"  # "sphere" | "box"
    offset: tuple[float, float, float] = (0.0, 0.0, 0.0)   # relativno na (px, base_y, pz), skalirano sa (sx, sy, sz)
    dims: tuple[float, float, float] = (0.25, 0.25, 0.25)    # za "sphere": radijusi (rx, ry, rz); za "box": pune dimenzije (w, h, d)
    color_shift: tuple[float, float, float] = (0.0, 0.0, 0.0)
    use_trunk_color: bool = False


@dataclass(frozen=True)
class DoodadSpec:
    doodad_id: str
    label: str
    category: str
    size: tuple[float, float, float]
    color: tuple[float, float, float]
    blocks_placement: bool = True
    selectable: bool = False
    parts: tuple[DoodadPart, ...] = field(default_factory=tuple)


def build_doodad_entity(
    spec: DoodadSpec,
    x: float,
    z: float,
    name: str | None = None,
    yaw: float = 0.0,
    size: tuple[float, float, float] | list[float] | None = None,
    color: tuple[float, float, float] | list[float] | None = None,
) -> Entity:
    final_size = tuple(float(v) for v in size) if size is not None and len(size) == 3 else spec.size
    final_color = tuple(float(v) for v in color) if color is not None and len(color) >= 3 else spec.color
    y_center = final_size[1] * 0.5

    ent = Entity(
        name=name or spec.label,
        kind="doodad",
        pos=(float(x), y_center, float(z)),
        size=final_size,
        color=final_color,
        move_speed=0.0,
        selectable=spec.selectable,
        can_build=False,
        team=-1,
    )
    ent.doodad_id = spec.doodad_id
    ent.blocks_placement = spec.blocks_placement
    ent.yaw = float(yaw)
    return ent


def is_doodad_obj(entity: Any) -> bool:
    if entity is None:
        return False
    return getattr(entity, "kind", None) == "doodad" or hasattr(entity, "doodad_id")