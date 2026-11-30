from types import SimpleNamespace
from pygame.locals import K_f, K_g, K_r, K_t, K_u, K_v, K_w

from core.picking import screen_to_ground_xz
from renderer.farm_renderer import draw_portable_farm
from renderer.primitives import draw_ghost_building
from renderer.turret_renderer import draw_portable_turret
from world.buildings import Building, _default_wall_size
from world.factions import get_slot_spec
from world.placement import has_build_obstruction
from world.units.gate import toggle_gate, upgrade_to_gate


def _entity_faction_color(entity, fallback):
    col = getattr(entity, "color", None)
    if col is not None and len(col) >= 3:
        return (float(col[0]), float(col[1]), float(col[2]))
    slot_id = getattr(entity, "slot_id", None)
    if slot_id:
        return get_slot_spec(slot_id).color_rgb
    return fallback


class BuildController:
    """Upravlja režimom gradnje, preview-om zgrade na podlozi, kreiranjem zgrada i akcijama zida/kapije."""

    def __init__(self, terrain=None):
        self.pending_build_type = None
        self.pending_wall_orientation = "horizontal"
        self.building_counter = 1
        self.terrain = terrain

    def _ground_y(self, x: float, z: float, terrain=None) -> float:
        t = terrain if terrain is not None else self.terrain
        if t is not None and hasattr(t, "get_height_at_world"):
            return float(t.get_height_at_world(float(x), float(z)))
        return 0.0

    @property
    def is_active(self):
        return self.pending_build_type is not None

    def cancel(self):
        self.pending_build_type = None

    def toggle_build_type(self, btype):
        self.pending_build_type = None if self.pending_build_type == btype else btype

    def toggle_wall_orientation(self):
        self.pending_wall_orientation = (
            "vertical" if self.pending_wall_orientation == "horizontal" else "horizontal"
        )
        return self.pending_wall_orientation

    def can_entity_build(self, entity):
        return entity is not None and getattr(entity, "can_build", False)

    def _is_selected_wall(self, entity):
        return isinstance(entity, Building) and getattr(entity, "building_type", None) == "wall"

    def _apply_wall_action(self, wall_entity, action_id):
        if not self._is_selected_wall(wall_entity):
            return False
        if action_id == "upgrade_gate":
            return upgrade_to_gate(wall_entity)
        if action_id == "toggle_gate":
            return toggle_gate(wall_entity)
        return False

    def handle_key(self, key, selected_entity):
        """Vraća True ako je taster iskorišćen za akciju gradnje ili zida/kapije."""
        if self.is_active and self.pending_build_type == "wall" and key in (K_r, K_v):
            self.toggle_wall_orientation()
            return True

        if self._is_selected_wall(selected_entity):
            if key == K_u:
                return self._apply_wall_action(selected_entity, "upgrade_gate")
            if key == K_g:
                return self._apply_wall_action(selected_entity, "toggle_gate")

        if not self.can_entity_build(selected_entity):
            return False

        if key == K_f:
            self.toggle_build_type("farm")
            return True
        if key == K_t:
            self.toggle_build_type("turret")
            return True
        if key == K_w:
            self.toggle_build_type("wall")
            return True
        return False

    def handle_hud_click(self, hud, mx, my, selected_entity):
        """Vraća True ako je klik pao na dugme u HUD-u."""
        chosen = hud.handle_hud_click(mx, my)
        if chosen is None:
            return False

        if chosen in ("upgrade_gate", "toggle_gate"):
            if self._is_selected_wall(selected_entity):
                return self._apply_wall_action(selected_entity, chosen)
            return False

        if self.can_entity_build(selected_entity):
            self.toggle_build_type(chosen)
            return True
        return False

    def get_specs(self, btype, builder=None):
        default_col = (0.88, 0.44, 0.24) if btype == "turret" else (0.42, 0.31, 0.20)
        col = _entity_faction_color(builder, default_col)
        if btype == "turret":
            return {
                "size": (1.2, 1.2, 1.2),
                "ghost_color": col,
                "name": f"Turret {self.building_counter}",
            }
        if btype == "wall":
            return {
                "size": _default_wall_size(self.pending_wall_orientation),
                "ghost_color": (0.46, 0.50, 0.56),
                "name": f"Zid {self.building_counter}",
            }
        return {
            "size": (4.0, 1.5, 4.0),
            "ghost_color": col,
            "name": f"Farma {self.building_counter}",
        }

    def _is_obstructed(self, pos, size, entities, terrain=None):
        t = terrain if terrain is not None else self.terrain
        return has_build_obstruction(pos, size, entities or (), terrain=t)

    def _draw_ghost_for_type(self, btype, pos, size, color, obstructed):
        ghost_entity = SimpleNamespace(
            pos=pos,
            size=size,
            color=color,
            aim_yaw=0.0,
            recoil=0.0,
            muzzle_flash=False,
        )

        if obstructed:
            alpha = 0.45
            tint = (0.95, 0.16, 0.14)
            tint_strength = 0.78
        else:
            alpha = 0.50
            tint = (0.22, 0.85, 0.45)
            tint_strength = 0.20

        if btype == "turret":
            draw_portable_turret(
                ghost_entity,
                alpha=alpha,
                tint=tint,
                tint_strength=tint_strength,
            )
        elif btype == "farm":
            draw_portable_farm(
                ghost_entity,
                alpha=alpha,
                tint=tint,
                tint_strength=tint_strength,
            )
        else:
            gx, _, gz = pos
            preview_color = (0.95, 0.18, 0.15) if obstructed else color
            draw_ghost_building(gx, gz, size=size, color=preview_color)

    def draw_preview(self, mx, my, width, height, hud, entities=None, selected_entity=None, terrain=None):
        if not self.is_active:
            return
        if hud.is_point_over_hud(mx, my, width, height):
            return

        ground_hit = screen_to_ground_xz(mx, my, height)
        if ground_hit is None:
            return

        gx, gz = ground_hit
        gy = self._ground_y(gx, gz, terrain=terrain)
        specs = self.get_specs(self.pending_build_type, builder=selected_entity)
        size = specs["size"]
        pos = (gx, gy + size[1] * 0.5, gz)
        obstructed = self._is_obstructed(pos, size, entities, terrain=terrain)

        self._draw_ghost_for_type(
            self.pending_build_type,
            pos=pos,
            size=size,
            color=specs["ghost_color"],
            obstructed=obstructed,
        )

    def handle_world_click(self, button, mx, my, height, entities, selected_entity=None, terrain=None):
        """
        Obrađuje klik na 3D svijet dok je režim gradnje aktivan.
        Vraća True ako je događaj obrađen u okviru gradnje (da ga običan klik ne bi ponovio).
        """
        if not self.is_active:
            return False

        if button == 3:
            self.cancel()
            return True

        if button == 1:
            ground_hit = screen_to_ground_xz(mx, my, height)
            if ground_hit is not None:
                hx, hz = ground_hit
                hy = self._ground_y(hx, hz, terrain=terrain)
                specs = self.get_specs(self.pending_build_type, builder=selected_entity)
                size = specs["size"]
                pos = (hx, hy + size[1] * 0.5, hz)

                if self._is_obstructed(pos, size, entities, terrain=terrain):
                    return True

                slot_id = getattr(selected_entity, "slot_id", "p1") if selected_entity else "p1"
                spec = get_slot_spec(slot_id)
                team = getattr(selected_entity, "team", spec.default_team) if selected_entity else spec.default_team
                color = (
                    (0.46, 0.50, 0.56)
                    if self.pending_build_type == "wall"
                    else _entity_faction_color(selected_entity, spec.color_rgb)
                )

                self.building_counter += 1
                wall_orient = self.pending_wall_orientation if self.pending_build_type == "wall" else "horizontal"
                new_building = Building(
                    name=specs["name"],
                    building_type=self.pending_build_type,
                    pos=pos,
                    size=size,
                    color=color,
                    team=team,
                    orientation=wall_orient,
                )
                new_building.slot_id = spec.slot_id
                t = terrain if terrain is not None else self.terrain
                new_building.terrain = t
                new_building.base_y_offset = size[1] * 0.5
                entities.append(new_building)
                self.cancel()
            return True

        return False