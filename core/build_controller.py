from pygame.locals import K_f, K_t
from core.picking import screen_to_ground_xz
from renderer.primitives import draw_ghost_building
from world.buildings import Building


class BuildController:
    """Upravlja režimom gradnje, preview-om zgrade na podlozi i kreiranjem novih zgrada."""

    def __init__(self):
        self.pending_build_type = None
        self.building_counter = 1

    @property
    def is_active(self):
        return self.pending_build_type is not None

    def cancel(self):
        self.pending_build_type = None

    def toggle_build_type(self, btype):
        self.pending_build_type = None if self.pending_build_type == btype else btype

    def can_entity_build(self, entity):
        return entity is not None and getattr(entity, "can_build", False)

    def handle_key(self, key, selected_entity):
        """Vraća True ako je taster iskorišćen za akciju gradnje."""
        if not self.can_entity_build(selected_entity):
            return False

        if key == K_f:
            self.toggle_build_type("farm")
            return True
        if key == K_t:
            self.toggle_build_type("turret")
            return True
        return False

    def handle_hud_click(self, hud, mx, my, selected_entity):
        """Vraća True ako je klik pao na dugme za gradnju u HUD-u."""
        if not self.can_entity_build(selected_entity):
            return False

        chosen = hud.handle_hud_click(mx, my)
        if chosen is not None:
            self.toggle_build_type(chosen)
            return True
        return False

    def get_specs(self, btype):
        if btype == "turret":
            return {
                "size": (2.0, 2.0, 2.0),
                "ghost_color": (0.90, 0.45, 0.25),
                "name": f"Turret {self.building_counter}",
            }
        return {
            "size": (1.5, 1.5, 1.5),
            "ghost_color": (0.30, 0.80, 0.50),
            "name": f"Farma {self.building_counter}",
        }

    def draw_preview(self, mx, my, width, height, hud):
        if not self.is_active:
            return
        if hud.is_point_over_hud(mx, my, width, height):
            return

        ground_hit = screen_to_ground_xz(mx, my, height)
        if ground_hit is None:
            return

        gx, gz = ground_hit
        specs = self.get_specs(self.pending_build_type)
        draw_ghost_building(gx, gz, size=specs["size"], color=specs["ghost_color"])

    def handle_world_click(self, button, mx, my, height, entities):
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
                specs = self.get_specs(self.pending_build_type)
                self.building_counter += 1

                new_building = Building(
                    name=specs["name"],
                    building_type=self.pending_build_type,
                    pos=(hx, specs["size"][1] * 0.5, hz),
                    size=specs["size"],
                )
                entities.append(new_building)
                self.cancel()
            return True

        return False