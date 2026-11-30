from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

MAP_EXTENSION = ".rtsmap"
CURRENT_MAP_VERSION = 1


def default_map_data(name: str = "New Map", author: str = "player") -> dict[str, Any]:
    """Vraća podrazumevanu praznu/osnovnu strukturu mape."""
    return {
        "format": "3d_rts_map",
        "version": CURRENT_MAP_VERSION,
        "meta": {
            "name": name,
            "author": author,
            "max_players": 24,
        },
        "terrain": {
            "width": 64,
            "depth": 64,
            "tile_size": 2.0,
            "default_ground": "grass",
            "water_level": 0.04,
            "ground_types": [],
            "water": [],
            "elevation": [],
        },
        "entities": [],
    }


def validate_and_normalize_map(raw: Any) -> dict[str, Any]:
    """Proverava strukturu mape i popunjava podrazumevane vrednosti bez brisanja slot/team/color/size/name."""
    if not isinstance(raw, dict):
        raise ValueError("Podaci mape moraju biti JSON objekat (dict).")

    data = default_map_data()
    data["format"] = str(raw.get("format", data["format"]))
    data["version"] = int(raw.get("version", CURRENT_MAP_VERSION))

    raw_meta = raw.get("meta") if isinstance(raw.get("meta"), dict) else {}
    data["meta"]["name"] = str(raw_meta.get("name", "Untitled Map"))
    data["meta"]["author"] = str(raw_meta.get("author", "unknown"))
    data["meta"]["max_players"] = max(1, int(raw_meta.get("max_players", 24)))

    raw_terrain = raw.get("terrain") if isinstance(raw.get("terrain"), dict) else {}
    width = max(8, int(raw_terrain.get("width", 64)))
    depth = max(8, int(raw_terrain.get("depth", 64)))
    tile_size = float(raw_terrain.get("tile_size", 2.0))
    if tile_size <= 0:
        raise ValueError("tile_size mora biti veći od 0.")

    data["terrain"]["width"] = width
    data["terrain"]["depth"] = depth
    data["terrain"]["tile_size"] = tile_size
    data["terrain"]["default_ground"] = str(raw_terrain.get("default_ground", "grass"))

    total_tiles = width * depth
    data["terrain"]["water_level"] = float(raw_terrain.get("water_level", 0.04))

    total_vertices = (width + 1) * (depth + 1)
    raw_heights = raw_terrain.get("heights")
    if isinstance(raw_heights, list):
        norm_heights = [float(h) for h in raw_heights[:total_vertices]]
        if len(norm_heights) < total_vertices:
            norm_heights.extend([0.0] * (total_vertices - len(norm_heights)))
        data["terrain"]["heights"] = norm_heights
    else:
        data["terrain"]["heights"] = [0.0] * total_vertices

    raw_grounds = raw_terrain.get("ground_types")
    if isinstance(raw_grounds, list):
        norm_grounds = [str(g) for g in raw_grounds[:total_tiles]]
        if len(norm_grounds) < total_tiles:
            norm_grounds.extend([data["terrain"]["default_ground"]] * (total_tiles - len(norm_grounds)))
        data["terrain"]["ground_types"] = norm_grounds
    else:
        data["terrain"]["ground_types"] = [data["terrain"]["default_ground"]] * total_tiles

    raw_water = raw_terrain.get("water")
    if isinstance(raw_water, list):
        norm_water = [1 if int(bool(w)) else 0 for w in raw_water[:total_tiles]]
        if len(norm_water) < total_tiles:
            norm_water.extend([0] * (total_tiles - len(norm_water)))
        data["terrain"]["water"] = norm_water
    else:
        data["terrain"]["water"] = [0] * total_tiles

    elevation = raw_terrain.get("elevation", [])
    if elevation is not None and not isinstance(elevation, list):
        raise ValueError("terrain.elevation mora biti lista ili None.")
    data["terrain"]["elevation"] = elevation if elevation is not None else []

    raw_entities = raw.get("entities", [])
    if not isinstance(raw_entities, list):
        raise ValueError("entities mora biti lista.")

    normalized_entities: list[dict[str, Any]] = []
    for idx, ent in enumerate(raw_entities):
        if not isinstance(ent, dict):
            continue
        kind = str(ent.get("kind", "unit"))
        ent_type = str(ent.get("type", "creep"))
        if kind not in ("unit", "building", "resource", "spawn", "doodad"):
            raise ValueError(f"Nepoznat tip entiteta kind='{kind}' na indeksu {idx}.")

        rec: dict[str, Any] = {
            "id": str(ent.get("id", f"ent_{idx + 1}")),
            "kind": kind,
            "type": ent_type,
            "owner": int(ent.get("owner", 0)),
            "x": float(ent.get("x", 0.0)),
            "y": float(ent.get("y", 0.0)),
            "z": float(ent.get("z", 0.0)),
            "yaw": float(ent.get("yaw", 0.0)),
        }

        if "name" in ent and ent["name"] is not None:
            rec["name"] = str(ent["name"])
        if "slot" in ent and ent["slot"] is not None:
            rec["slot"] = str(ent["slot"])
        elif "slot_id" in ent and ent["slot_id"] is not None:
            rec["slot"] = str(ent["slot_id"])
        if "team" in ent and ent["team"] is not None:
            rec["team"] = int(ent["team"])
        if "doodad_id" in ent and ent["doodad_id"] is not None:
            rec["doodad_id"] = str(ent["doodad_id"])

        raw_color = ent.get("color")
        if isinstance(raw_color, (list, tuple)) and len(raw_color) >= 3:
            rec["color"] = [float(raw_color[0]), float(raw_color[1]), float(raw_color[2])]

        raw_size = ent.get("size")
        if isinstance(raw_size, (list, tuple)) and len(raw_size) == 3:
            rec["size"] = [float(raw_size[0]), float(raw_size[1]), float(raw_size[2])]

        normalized_entities.append(rec)

    data["entities"] = normalized_entities
    return data


def compute_map_sha256(path: str | Path) -> str:
    """Računa SHA-256 heš fajla mape (korisno za bazu i multiplayer sinhronizaciju)."""
    p = Path(path)
    return hashlib.sha256(p.read_bytes()).hexdigest()


def load_map(path: str | Path) -> dict[str, Any]:
    """Učitava i validira .rtsmap fajl sa diska."""
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"Mapa nije pronađena: {p}")
    content = p.read_text(encoding="utf-8")
    parsed = json.loads(content)
    return validate_and_normalize_map(parsed)


def save_map(path: str | Path, map_data: dict[str, Any]) -> Path:
    """Validira i čuva mapu u .rtsmap (UTF-8 JSON) fajl."""
    p = Path(path)
    if p.suffix.lower() != MAP_EXTENSION:
        p = p.with_suffix(MAP_EXTENSION)
    p.parent.mkdir(parents=True, exist_ok=True)

    normalized = validate_and_normalize_map(map_data)
    p.write_text(
        json.dumps(normalized, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    return p


def list_maps(maps_dir: str | Path = "maps") -> list[Path]:
    """Vraća sortirani spisak svih .rtsmap fajlova u folderu."""
    d = Path(maps_dir)
    if not d.exists():
        return []
    return sorted(d.glob(f"*{MAP_EXTENSION}"))