from world.buildings import Building
from world.factions import get_slot_spec
from world.units import Creep, Ghoul, Hero
from world.doodads import create_doodad_entity, get_doodad_spec, is_doodad_entity

DEFAULT_BUILDING_SIZES = {
    "farm": (4.0, 1.5, 4.0),
    "turret": (1.5, 1.5, 1.5),
    "wall": (3.4, 2.0, 0.8),
}

DEFAULT_ENTITY_Y = {
    "hero": 0.5,
    "creep": 0.4,
    "ghoul": 0.4,
    "farm": 0.75,
    "turret": 0.75,
    "wall": 1.0,
}


def _resolve_slot_spec(item: dict):
    raw_slot = item.get("slot") or item.get("slot_id")
    if isinstance(raw_slot, str) and raw_slot.strip():
        return get_slot_spec(raw_slot.strip().lower())

    # Kompatibilnost sa starim stringovima "player" / "enemy" ili numeričkim timovima
    raw_team = item.get("team")
    if isinstance(raw_team, str):
        low = raw_team.strip().lower()
        if low in ("enemy", "hostile", "neutral_hostile"):
            return get_slot_spec("neutral_hostile")
        if low in ("neutral_passive", "passive"):
            return get_slot_spec("neutral_passive")
        return get_slot_spec("p1")
    if isinstance(raw_team, int):
        if raw_team == -1:
            return get_slot_spec("neutral_passive")
        if raw_team == -2:
            return get_slot_spec("neutral_hostile")
        if 0 <= raw_team < 24:
            return get_slot_spec(f"p{raw_team + 1}")
    return get_slot_spec("p1")


def create_initial_entities():
    """Kreira početne jedinice i građevine na mapi bez kružnih uvoza."""
    p1 = get_slot_spec("p1")
    nh = get_slot_spec("neutral_hostile")

    hero = Hero(name="Heroj 1", pos=(0.0, 0.5, 0.0))
    hero.slot_id = p1.slot_id
    hero.team = p1.default_team

    c1 = Creep(name="Creep 1", pos=(-2.0, 0.4, 2.0))
    c1.slot_id = nh.slot_id
    c1.team = nh.default_team

    c2 = Creep(name="Creep 2", pos=(-3.0, 0.5, 3.0))
    c2.slot_id = nh.slot_id
    c2.team = nh.default_team

    farm = Building(
        name="Farma 1",
        building_type="farm",
        pos=(-3.0, 0.75, -2.0),
        size=(4.0, 1.5, 4.0),
        color=p1.color_rgb,
        team=p1.default_team,
    )
    farm.slot_id = p1.slot_id

    turret = Building(
        name="Turret 1",
        building_type="turret",
        pos=(3.0, 0.75, -3.0),
        size=(1.5, 1.5, 1.5),
        color=p1.color_rgb,
        team=p1.default_team,
    )
    turret.slot_id = p1.slot_id

    return [hero, c1, c2, farm, turret]

def spawn_entities_from_map(map_data: dict):
    """Kreira entitete iz učitanog .rtsmap rečnika; vraća početne ako nema zapisa."""
    raw_entities = (map_data or {}).get("entities") or []
    if not raw_entities:
        return create_initial_entities()

    spawned = []
    hero_count = 0
    ghoul_count = 0
    creep_count = 0
    building_count = 0

    for item in raw_entities:
        if not isinstance(item, dict):
            continue

        kind = str(item.get("kind", "")).lower()
        ent_type = str(item.get("type", "")).lower()
        x = float(item.get("x", 0.0))
        z = float(item.get("z", 0.0))
        spec = _resolve_slot_spec(item)
        team_val = item.get("team", spec.default_team)
        try:
            team = int(team_val)
        except (TypeError, ValueError):
            team = spec.default_team

        raw_color = item.get("color")
        if isinstance(raw_color, (list, tuple)) and len(raw_color) >= 3:
            color = (float(raw_color[0]), float(raw_color[1]), float(raw_color[2]))
        else:
            color = spec.color_rgb

        if kind == "building" or ent_type in DEFAULT_BUILDING_SIZES:
            building_count += 1
            b_type = ent_type if ent_type in DEFAULT_BUILDING_SIZES else "farm"
            default_size = DEFAULT_BUILDING_SIZES[b_type]
            raw_size = item.get("size")
            if isinstance(raw_size, (list, tuple)) and len(raw_size) == 3:
                size = (float(raw_size[0]), float(raw_size[1]), float(raw_size[2]))
            else:
                size = default_size

            y = float(item.get("y", DEFAULT_ENTITY_Y.get(b_type, size[1] / 2.0)))
            orientation = str(item.get("orientation", "horizontal")).lower()
            is_gate = bool(item.get("is_gate", False))
            is_open = bool(item.get("is_open", False)) if is_gate else False

            if b_type == "wall":
                default_name = "Kapija" if is_gate else "Zid"
            elif b_type == "farm":
                default_name = "Farma"
            else:
                default_name = "Turret"

            name = str(item.get("name") or f"{default_name} {building_count}")
            b = Building(
                name=name,
                building_type=b_type,
                pos=(x, y, z),
                size=size,
                color=color,
                team=team,
                orientation=orientation,
                is_gate=is_gate,
                is_open=is_open,
            )
            b.slot_id = spec.slot_id
            spawned.append(b)

        elif ent_type == "hero" or (kind == "unit" and ent_type == "hero"):
            hero_count += 1
            y = float(item.get("y", DEFAULT_ENTITY_Y["hero"]))
            name = str(item.get("name") or f"Heroj {hero_count}")
            h = Hero(name=name, pos=(x, y, z))
            h.team = team
            h.slot_id = spec.slot_id
            if hasattr(h, "color"):
                h.color = color
            spawned.append(h)

        elif ent_type == "ghoul" or (kind == "unit" and ent_type == "ghoul"):
            ghoul_count += 1
            y = float(item.get("y", DEFAULT_ENTITY_Y["ghoul"]))
            name = str(item.get("name") or f"Ghoul {ghoul_count}")
            g = Ghoul(name=name, pos=(x, y, z))
            g.team = team
            g.slot_id = spec.slot_id
            if hasattr(g, "color"):
                g.color = color
            spawned.append(g)

        elif kind == "unit" or ent_type == "creep":
            creep_count += 1
            y = float(item.get("y", DEFAULT_ENTITY_Y["creep"]))
            name = str(item.get("name") or f"Creep {creep_count}")
            c = Creep(name=name, pos=(x, y, z))
            c.team = team
            c.slot_id = spec.slot_id
            if hasattr(c, "color"):
                c.color = color
            spawned.append(c)

        elif kind == "doodad":
            doodad_id = str(item.get("doodad_id") or ent_type or "tree_oak")
            d_spec = get_doodad_spec(doodad_id)
            raw_size = item.get("size")
            if isinstance(raw_size, (list, tuple)) and len(raw_size) == 3:
                size = (float(raw_size[0]), float(raw_size[1]), float(raw_size[2]))
            else:
                size = d_spec.size

            d_color = color if "color" in item and isinstance(raw_color, (list, tuple)) and len(raw_color) >= 3 else d_spec.color
            name = str(item.get("name") or d_spec.label)
            yaw = float(item.get("yaw", 0.0))

            d = create_doodad_entity(
                doodad_id=doodad_id,
                x=x,
                z=z,
                name=name,
                yaw=yaw,
                size=size,
                color=d_color,
            )
            if "y" in item and item["y"] is not None:
                d.pos[1] = float(item["y"])
            d.slot_id = spec.slot_id
            d.team = team
            spawned.append(d)

    return spawned if spawned else create_initial_entities()

def entities_to_map_records(entities) -> list[dict]:
    """Pretvara aktivne entitete iz sveta u serijalizovane zapise za .rtsmap."""
    records = []
    for idx, ent in enumerate(entities):
        pos = getattr(ent, "pos", None)
        if pos is None or len(pos) < 3:
            x, y, z = 0.0, 0.0, 0.0
        else:
            x, y, z = float(pos[0]), float(pos[1]), float(pos[2])

        name = str(getattr(ent, "name", f"Entity {idx + 1}"))
        slot_id = str(getattr(ent, "slot_id", "p1"))
        spec = get_slot_spec(slot_id)
        team = getattr(ent, "team", spec.default_team)
        color = getattr(ent, "color", spec.color_rgb)
        color_list = [float(color[0]), float(color[1]), float(color[2])] if len(color) >= 3 else list(spec.color_rgb)

        if isinstance(ent, Building):
            b_type = str(getattr(ent, "building_type", "farm"))
            size = getattr(ent, "size", DEFAULT_BUILDING_SIZES.get(b_type, (2.0, 1.5, 2.0)))
            rec = {
                "id": f"b_{idx + 1}",
                "kind": "building",
                "type": b_type,
                "name": name,
                "slot": spec.slot_id,
                "team": team,
                "color": color_list,
                "x": x,
                "y": y,
                "z": z,
                "size": [float(size[0]), float(size[1]), float(size[2])],
                "yaw": 0.0,
            }
            if b_type == "wall":
                rec["orientation"] = str(getattr(ent, "orientation", "horizontal"))
                rec["is_gate"] = bool(getattr(ent, "is_gate", False))
                rec["is_open"] = bool(getattr(ent, "is_open", False)) if rec["is_gate"] else False
            records.append(rec)
        elif isinstance(ent, Hero):
            records.append(
                {
                    "id": f"u_{idx + 1}",
                    "kind": "unit",
                    "type": "hero",
                    "name": name,
                    "slot": spec.slot_id,
                    "team": team,
                    "color": color_list,
                    "x": x,
                    "y": y,
                    "z": z,
                    "yaw": 0.0,
                }
            )
        elif isinstance(ent, Creep):
            records.append(
                {
                    "id": f"u_{idx + 1}",
                    "kind": "unit",
                    "type": "creep",
                    "name": name,
                    "slot": spec.slot_id,
                    "team": team,
                    "color": color_list,
                    "x": x,
                    "y": y,
                    "z": z,
                    "yaw": 0.0,
                }
            )

        elif is_doodad_entity(ent):
            doodad_id = str(getattr(ent, "doodad_id", "tree_oak"))
            d_spec = get_doodad_spec(doodad_id)
            ent_slot_id = str(getattr(ent, "slot_id", "neutral_passive"))
            slot_spec = get_slot_spec(ent_slot_id)
            size = getattr(ent, "size", d_spec.size)
            yaw = float(getattr(ent, "yaw", 0.0))
            records.append(
                {
                    "id": f"d_{idx + 1}",
                    "kind": "doodad",
                    "type": doodad_id,
                    "doodad_id": doodad_id,
                    "name": name,
                    "slot": slot_spec.slot_id,
                    "team": -1,
                    "color": color_list,
                    "x": x,
                    "y": y,
                    "z": z,
                    "size": [float(size[0]), float(size[1]), float(size[2])],
                    "yaw": yaw,
                }
            )
        elif isinstance(ent, Ghoul):
            records.append(
                {
                    "id": f"u_{idx + 1}",
                    "kind": "unit",
                    "type": "ghoul",
                    "name": name,
                    "slot": spec.slot_id,
                    "team": team,
                    "color": color_list,
                    "x": x,
                    "y": y,
                    "z": z,
                    "yaw": float(getattr(ent, "yaw", 0.0)),
                }
            )
    return records

def _ground_y(terrain, x: float, z: float) -> float:
    if terrain is not None and hasattr(terrain, "get_height_at_world"):
        return float(terrain.get_height_at_world(x, z))
    return 0.0

def spawn_entities_from_map(map_data: dict, terrain=None):
    """Kreira entitete iz učitanog .rtsmap rečnika; vraća početne ako nema zapisa."""
    raw_entities = (map_data or {}).get("entities") or []
    if not raw_entities:
        return create_initial_entities()

    spawned = []
    hero_count = 0
    ghoul_count = 0
    creep_count = 0
    building_count = 0

    for item in raw_entities:
        if not isinstance(item, dict):
            continue

        kind = str(item.get("kind", "")).lower()
        ent_type = str(item.get("type", "")).lower()
        x = float(item.get("x", 0.0))
        z = float(item.get("z", 0.0))
        gy = _ground_y(terrain, x, z)
        spec = _resolve_slot_spec(item)
        team_val = item.get("team", spec.default_team)
        try:
            team = int(team_val)
        except (TypeError, ValueError):
            team = spec.default_team

        raw_color = item.get("color")
        if isinstance(raw_color, (list, tuple)) and len(raw_color) >= 3:
            color = (float(raw_color[0]), float(raw_color[1]), float(raw_color[2]))
        else:
            color = spec.color_rgb

        if kind == "building" or ent_type in DEFAULT_BUILDING_SIZES:
            building_count += 1
            b_type = ent_type if ent_type in DEFAULT_BUILDING_SIZES else "farm"
            default_size = DEFAULT_BUILDING_SIZES[b_type]
            raw_size = item.get("size")
            if isinstance(raw_size, (list, tuple)) and len(raw_size) == 3:
                size = (float(raw_size[0]), float(raw_size[1]), float(raw_size[2]))
            else:
                size = default_size

            base_y = float(item.get("y", DEFAULT_ENTITY_Y.get(b_type, size[1] / 2.0)))
            y = gy + base_y
            orientation = str(item.get("orientation", "horizontal")).lower()
            is_gate = bool(item.get("is_gate", False))
            is_open = bool(item.get("is_open", False)) if is_gate else False

            if b_type == "wall":
                default_name = "Kapija" if is_gate else "Zid"
            elif b_type == "farm":
                default_name = "Farma"
            else:
                default_name = "Turret"

            name = str(item.get("name") or f"{default_name} {building_count}")
            b = Building(
                name=name,
                building_type=b_type,
                pos=(x, y, z),
                size=size,
                color=color,
                team=team,
                orientation=orientation,
                is_gate=is_gate,
                is_open=is_open,
            )
            b.slot_id = spec.slot_id
            b.terrain = terrain
            b.base_y_offset = base_y
            spawned.append(b)

        elif ent_type == "hero" or (kind == "unit" and ent_type == "hero"):
            hero_count += 1
            base_y = float(item.get("y", DEFAULT_ENTITY_Y["hero"]))
            y = gy + base_y
            name = str(item.get("name") or f"Heroj {hero_count}")
            h = Hero(name=name, pos=(x, y, z))
            h.team = team
            h.slot_id = spec.slot_id
            h.terrain = terrain
            h.base_y_offset = base_y
            if hasattr(h, "color"):
                h.color = color
            spawned.append(h)

        elif ent_type == "ghoul" or (kind == "unit" and ent_type == "ghoul"):
            ghoul_count += 1
            base_y = float(item.get("y", DEFAULT_ENTITY_Y["ghoul"]))
            y = gy + base_y
            name = str(item.get("name") or f"Ghoul {ghoul_count}")
            g = Ghoul(name=name, pos=(x, y, z))
            g.team = team
            g.slot_id = spec.slot_id
            g.terrain = terrain
            g.base_y_offset = base_y
            if hasattr(g, "color"):
                g.color = color
            spawned.append(g)

        elif kind == "unit" or ent_type == "creep":
            creep_count += 1
            base_y = float(item.get("y", DEFAULT_ENTITY_Y["creep"]))
            y = gy + base_y
            name = str(item.get("name") or f"Creep {creep_count}")
            c = Creep(name=name, pos=(x, y, z))
            c.team = team
            c.slot_id = spec.slot_id
            c.terrain = terrain
            c.base_y_offset = base_y
            if hasattr(c, "color"):
                c.color = color
            spawned.append(c)

        elif kind == "doodad":
            doodad_id = str(item.get("doodad_id") or ent_type or "tree_oak")
            d_spec = get_doodad_spec(doodad_id)
            raw_size = item.get("size")
            if isinstance(raw_size, (list, tuple)) and len(raw_size) == 3:
                size = (float(raw_size[0]), float(raw_size[1]), float(raw_size[2]))
            else:
                size = d_spec.size

            d_color = color if "color" in item and isinstance(raw_color, (list, tuple)) and len(raw_color) >= 3 else d_spec.color
            name = str(item.get("name") or d_spec.label)
            yaw = float(item.get("yaw", 0.0))

            d = create_doodad_entity(
                doodad_id=doodad_id,
                x=x,
                z=z,
                name=name,
                yaw=yaw,
                size=size,
                color=d_color,
            )
            base_y = float(item["y"]) if ("y" in item and item["y"] is not None) else float(d.pos[1])
            d.pos[1] = gy + base_y
            d.slot_id = spec.slot_id
            d.team = team
            d.terrain = terrain
            d.base_y_offset = base_y
            spawned.append(d)

    return spawned if spawned else create_initial_entities()