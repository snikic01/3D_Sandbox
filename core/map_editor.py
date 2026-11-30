from __future__ import annotations

from pathlib import Path
from typing import Any

from core.picking import screen_to_ground_xz as _pick_ground_xz
from world.buildings import Building, _default_wall_size
from world.doodads import DEFAULT_DOODAD_ID, DOODAD_IDS, create_doodad_entity, get_doodad_spec
from world.factions import SLOT_IDS, get_slot_spec
from world.map_io import default_map_data, load_map, save_map
from world.spawner import (
    DEFAULT_BUILDING_SIZES,
    DEFAULT_ENTITY_Y,
    entities_to_map_records,
    spawn_entities_from_map,
)
from world.terrain import TerrainSystem
from world.units import Creep, Hero, create_gate

EDITOR_TOOLS = ("farm", "turret", "wall", "gate", "creep", "hero")


class MapEditorSession:
    """Drži stanje i osnovne operacije za Map Editor režim."""

    def __init__(self, maps_dir: str | Path = "maps"):
        self.maps_dir = Path(maps_dir)
        self.tool: str = "farm"
        self.doodad_id: str = DEFAULT_DOODAD_ID
        self.wall_orientation: str = "horizontal"
        self.slot_id: str = "p1"
        self.team: int = get_slot_spec(self.slot_id).default_team
        self.snap_step: float = 1.0
        self.map_path: Path = self.maps_dir / "custom_map.rtsmap"
        self.map_data: dict[str, Any] = default_map_data(name="Custom Map", author="editor")
        self.entities: list[Any] = []
        self.status_message: str = ""
        self.is_dirty: bool = False
        self._counters = {"farm": 0, "turret": 0, "wall": 0, "gate": 0, "creep": 0, "hero": 0}
        self.terrain = TerrainSystem()
        self.terrain.from_map_terrain(self.map_data.get("terrain"))
        self.terrain_brush_mode: str = "paint_ground"
        self.terrain_ground_type: str = "grass"
        self.terrain_brush_radius: int = 1

    def _sync_slot_state(self):
        spec = get_slot_spec(self.slot_id)
        self.slot_id = spec.slot_id
        self.team = spec.default_team

    def set_slot(self, slot_id: str):
        if slot_id in SLOT_IDS:
            self.slot_id = slot_id
            self._sync_slot_state()
            spec = get_slot_spec(self.slot_id)
            self.status_message = f"Slot: {spec.label} (Team {spec.default_team})"

    def cycle_slot(self, step: int = 1):
        if not SLOT_IDS:
            return
        cur_idx = SLOT_IDS.index(self.slot_id) if self.slot_id in SLOT_IDS else 0
        nxt_idx = (cur_idx + step) % len(SLOT_IDS)
        self.slot_id = SLOT_IDS[nxt_idx]
        self._sync_slot_state()
        spec = get_slot_spec(self.slot_id)
        self.status_message = f"Slot: {spec.label} (Team {spec.default_team})"

    def toggle_team(self):
        self.cycle_slot(step=1)

    def toggle_wall_orientation(self) -> str:
        self.wall_orientation = "vertical" if self.wall_orientation == "horizontal" else "horizontal"
        self.status_message = f"Orijentacija zida/kapije: {self.wall_orientation}"
        return self.wall_orientation

    def _entity_base_y(self, ent) -> float:
        if hasattr(ent, "base_y_offset") and ent.base_y_offset is not None:
            return float(ent.base_y_offset)
        size = getattr(ent, "size", None)
        if isinstance(size, (list, tuple)) and len(size) >= 2:
            return float(size[1]) * 0.5
        return 0.5

    def _sync_entities_to_terrain(self):
        """Usklađuje visinu postojećih entiteta/zgrada sa trenutnim terenom da ih uzvišenja ne zatrpaju."""
        if not hasattr(self, "terrain") or self.terrain is None or not hasattr(self.terrain, "get_height_at_world"):
            return
        for ent in self.entities:
            pos = getattr(ent, "pos", None)
            if pos is None or len(pos) < 3:
                continue
            x, z = float(pos[0]), float(pos[2])
            gy = float(self.terrain.get_height_at_world(x, z))
            target_y = gy + self._entity_base_y(ent)
            if isinstance(ent.pos, list):
                ent.pos[1] = target_y
            elif isinstance(ent.pos, tuple):
                ent.pos = (float(ent.pos[0]), target_y, float(ent.pos[2]))

    def new_map(self, name: str = "Custom Map", filename: str = "custom_map.rtsmap"):
        """Resetuje editor na novu mapu sa podrazumevanim entitetima."""
        self.map_data = default_map_data(name=name, author="editor")
        self.terrain.from_map_terrain(self.map_data.get("terrain"))
        self.map_path = self.maps_dir / filename
        self.entities = spawn_entities_from_map(self.map_data, terrain=self.terrain)
        self._sync_entities_to_terrain()
        self._recount_names()
        self.is_dirty = False
        self.status_message = f"Nova mapa: {name}"

    def load_from_file(self, path: str | Path):
        """Učitava postojeći .rtsmap fajl u editor."""
        p = Path(path)
        self.map_data = load_map(p)
        self.terrain.from_map_terrain(self.map_data.get("terrain"))
        self.map_path = p
        self.entities = spawn_entities_from_map(self.map_data, terrain=self.terrain)
        self._sync_entities_to_terrain()
        self._recount_names()
        self.is_dirty = False
        self.status_message = f"Učitano: {p.name}"

    def _recount_names(self):
        counts = {"farm": 0, "turret": 0, "wall": 0, "gate": 0, "creep": 0, "hero": 0}
        for ent in self.entities:
            if isinstance(ent, Building):
                b_type = getattr(ent, "building_type", "farm")
                if b_type == "wall":
                    if getattr(ent, "is_gate", False):
                        counts["gate"] += 1
                    else:
                        counts["wall"] += 1
                elif b_type in counts:
                    counts[b_type] += 1
            elif isinstance(ent, Hero):
                counts["hero"] += 1
            elif isinstance(ent, Creep):
                counts["creep"] += 1
        self._counters = counts

    def cycle_tool(self):
        if self.tool in EDITOR_TOOLS:
            idx = EDITOR_TOOLS.index(self.tool)
            self.tool = EDITOR_TOOLS[(idx + 1) % len(EDITOR_TOOLS)]
        else:
            self.tool = EDITOR_TOOLS[0]
        self.status_message = f"Alat: {self.tool}"

    def snap_value(self, val: float) -> float:
        if self.snap_step <= 0.0:
            return round(float(val), 2)
        return round(round(float(val) / self.snap_step) * self.snap_step, 2)

    def _build_entity_instance(self, tool_name: str, x: float, z: float, num: int = 0, preview: bool = False):
        self._sync_slot_state()
        spec = get_slot_spec(self.slot_id)
        ground_y = self.terrain.get_height_at_world(x, z) if hasattr(self, "terrain") and self.terrain else 0.0
        base_y = DEFAULT_ENTITY_Y.get(tool_name, 0.5)
        y = ground_y + base_y
        label_num = num if num > 0 else ""

        if tool_name == "farm":
            size = DEFAULT_BUILDING_SIZES["farm"]
            ent = Building(
                name=f"Farma {label_num}".strip(),
                building_type="farm",
                pos=(x, y, z),
                size=size,
                color=spec.color_rgb,
                team=spec.default_team,
            )
            ent.base_y_offset = base_y
        elif tool_name == "turret":
            size = DEFAULT_BUILDING_SIZES["turret"]
            ent = Building(
                name=f"Turret {label_num}".strip(),
                building_type="turret",
                pos=(x, y, z),
                size=size,
                color=spec.color_rgb,
                team=spec.default_team,
            )
            ent.base_y_offset = base_y
        elif tool_name == "wall":
            size = _default_wall_size(self.wall_orientation)
            wall_base_y = size[1] * 0.5
            wall_y = ground_y + wall_base_y
            ent = Building(
                name=f"Zid {label_num}".strip(),
                building_type="wall",
                pos=(x, wall_y, z),
                size=size,
                color=(0.31, 0.32, 0.35),
                team=spec.default_team,
                orientation=self.wall_orientation,
                is_gate=False,
                is_open=False,
            )
            ent.base_y_offset = wall_base_y
        elif tool_name == "gate":
            size = _default_wall_size(self.wall_orientation)
            gate_base_y = size[1] * 0.5
            gate_y = ground_y + gate_base_y
            ent = create_gate(
                name=f"Kapija {label_num}".strip(),
                pos=(x, gate_y, z),
                orientation=self.wall_orientation,
                team=spec.default_team,
                color=(0.29, 0.30, 0.33),
                is_open=False,
            )
            ent.base_y_offset = gate_base_y
        elif tool_name == "hero":
            ent = Hero(name=f"Heroj {label_num}".strip(), pos=(x, y, z))
            ent.team = spec.default_team
            ent.base_y_offset = base_y
            if hasattr(ent, "color"):
                ent.color = spec.color_rgb
        elif tool_name == "doodad":
            d_spec = get_doodad_spec(self.doodad_id)
            ent = create_doodad_entity(
                doodad_id=d_spec.doodad_id,
                x=x,
                z=z,
                name=f"{d_spec.label} {label_num}".strip(),
            )
            pos = getattr(ent, "pos", None)
            local_y = float(pos[1]) if isinstance(pos, (list, tuple)) and len(pos) >= 3 else 0.0
            ent.base_y_offset = local_y
            if isinstance(pos, (list, tuple)) and len(pos) >= 3:
                ent.pos = (float(pos[0]), local_y + ground_y, float(pos[2]))
            ent.slot_id = "neutral_passive"
            ent.team = -1
            if preview:
                ent.selectable = False
            return ent
        else:  # "creep"
            ent = Creep(name=f"Creep {label_num}".strip(), pos=(x, y, z))
            ent.team = spec.default_team
            ent.base_y_offset = base_y
            if hasattr(ent, "color"):
                ent.color = spec.color_rgb

        ent.slot_id = spec.slot_id
        if preview:
            ent.selectable = False
        return ent

    def build_ghost_preview(self, world_x: float, world_z: float, erase_mode: bool = False) -> dict[str, Any] | None:
        """Kreira privremeni ghost entitet za prikaz na podlozi u Map Editoru."""
        x = self.snap_value(world_x)
        z = self.snap_value(world_z)
        spec = get_slot_spec(self.slot_id)
        ghost = self._build_entity_instance(self.tool, x, z, num=0, preview=True)
        return {
            "entity": ghost,
            "color": (0.95, 0.22, 0.20) if erase_mode else spec.color_rgb,
            "alpha": 0.48,
            "tint_strength": 0.65 if erase_mode else 0.28,
        }

    def place_entity_at(self, world_x: float, world_z: float):
        """Postavlja izabrani tip entiteta na (world_x, world_z) podlogu za aktuelni slot/tim."""
        x = self.snap_value(world_x)
        z = self.snap_value(world_z)

        self._counters[self.tool] = self._counters.get(self.tool, 0) + 1
        num = self._counters[self.tool]
        ent = self._build_entity_instance(self.tool, x, z, num=num, preview=False)

        spec = get_slot_spec(self.slot_id)
        self.entities.append(ent)
        self.is_dirty = True
        self.status_message = f"Dodato: {ent.name} [{spec.short_label}] ({x}, {z})"
        return ent

    def remove_nearest_entity(self, world_x: float, world_z: float, max_radius: float = 1.6):
        """Briše najbliži entitet u krugu max_radius oko (world_x, world_z)."""
        best_idx = None
        best_dist = max_radius

        for idx, ent in enumerate(self.entities):
            pos = getattr(ent, "pos", None)
            if pos is None or len(pos) < 3:
                continue
            dx = float(pos[0]) - float(world_x)
            dz = float(pos[2]) - float(world_z)
            dist = (dx * dx + dz * dz) ** 0.5
            if dist <= best_dist:
                best_dist = dist
                best_idx = idx

        if best_idx is not None:
            removed = self.entities.pop(best_idx)
            self.is_dirty = True
            self.status_message = f"Obrisano: {getattr(removed, 'name', 'entitet')}"
            return removed

        self.status_message = "Nema entiteta u blizini za brisanje."
        return None

    def save_to_file(self, path: str | Path | None = None) -> Path:
        """Pakuje trenutne entitete i teren iz editora i čuva mapu u .rtsmap fajl."""
        target = Path(path) if path is not None else self.map_path
        if "terrain" not in self.map_data or not isinstance(self.map_data["terrain"], dict):
            self.map_data["terrain"] = {}
        self.map_data["terrain"].update(self.terrain.to_map_terrain_fields())
        self.map_data["entities"] = entities_to_map_records(self.entities)
        saved_path = save_map(target, self.map_data)
        self.map_path = saved_path
        self.is_dirty = False
        self.status_message = f"Sačuvano: {saved_path.name} ({len(self.entities)} ent.)"
        return saved_path

    def screen_to_ground_xz(self, mouse_x: int, mouse_y: int, viewport_height: int) -> tuple[float, float] | None:
        """Pretvara koordinate miša na ekranu u 3D tačku (x, z) na površini terena."""
        return _pick_ground_xz(mouse_x, mouse_y, viewport_height, terrain=self.terrain)

    def set_doodad(self, doodad_id: str):
        if doodad_id in DOODAD_IDS:
            self.doodad_id = doodad_id
            self.tool = "doodad"
            spec = get_doodad_spec(self.doodad_id)
            self.status_message = f"Doodad: {spec.label} ({spec.category})"

    def cycle_doodad(self, step: int = 1):
        if not DOODAD_IDS:
            return
        cur_idx = DOODAD_IDS.index(self.doodad_id) if self.doodad_id in DOODAD_IDS else 0
        nxt_idx = (cur_idx + step) % len(DOODAD_IDS)
        self.doodad_id = DOODAD_IDS[nxt_idx]
        self.tool = "doodad"
        spec = get_doodad_spec(self.doodad_id)
        self.status_message = f"Doodad: {spec.label} ({spec.category})"

    def cycle_terrain_brush_radius(self):
        radii = (0.5, 1, 2, 3, 5)
        idx = radii.index(self.terrain_brush_radius) if self.terrain_brush_radius in radii else 0
        self.terrain_brush_radius = radii[(idx + 1) % len(radii)]
        self.status_message = f"Radijus četkice: {self.terrain_brush_radius}"

    def paint_terrain_at(self, world_x: float, world_z: float) -> bool:
        changed = self.terrain.apply_brush(
            world_x=world_x,
            world_z=world_z,
            mode=self.terrain_brush_mode,
            ground_type=self.terrain_ground_type,
            radius_tiles=self.terrain_brush_radius,
        )
        if changed:
            self._sync_entities_to_terrain()
            self.is_dirty = True
        return changed

    def build_terrain_brush_preview(self, world_x: float, world_z: float) -> dict[str, Any]:
        return {
            "x": float(world_x),
            "z": float(world_z),
            "radius_tiles": self.terrain_brush_radius,
            "mode": self.terrain_brush_mode,
            "ground_type": self.terrain_ground_type,
        }