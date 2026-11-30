import pygame
from pygame.locals import KEYDOWN, K_ESCAPE, MOUSEBUTTONDOWN, MOUSEWHEEL, QUIT

from core.picking import pick_entity_at_ground, screen_to_ground_xz


class InputHandler:
    """Centralizuje obradu tastature, točkića miša i klikova na HUD/svijet."""

    def __init__(self, camera, builder, hud, terrain=None):
        self.camera = camera
        self.builder = builder
        self.hud = hud
        self.terrain = terrain
        self.pending_world_clicks = []

    def handle_events(self, entities, width, height):
        """Obrađuje Pygame događaje i vraća False ako aplikacija treba da se zatvori."""
        selected_entity = next((e for e in entities if getattr(e, "selected", False)), None)

        for event in pygame.event.get():
            if event.type == QUIT:
                return False

            elif event.type == KEYDOWN:
                if event.key == K_ESCAPE:
                    if self.builder.is_active:
                        self.builder.cancel()
                    else:
                        return False
                else:
                    self.builder.handle_key(event.key, selected_entity)

            elif event.type == MOUSEWHEEL:
                self.camera.handle_scroll(event.y)

            elif event.type == MOUSEBUTTONDOWN and event.button in (1, 3):
                mx, my = event.pos
                if self.hud.is_point_over_hud(mx, my, width, height):
                    if event.button == 1:
                        self.builder.handle_hud_click(self.hud, mx, my, selected_entity)
                else:
                    self.pending_world_clicks.append((event.button, mx, my))

        return True

    def process_world_clicks(self, entities, height, terrain=None):
        """Izvršava klikove u 3D svijetu (prvo gradnja, zatim selekcija i kretanje)."""
        active_terrain = terrain if terrain is not None else self.terrain
        selected_entity = next((e for e in entities if getattr(e, "selected", False)), None)

        for button, click_x, click_y in self.pending_world_clicks:
            handled = False
            try:
                handled = self.builder.handle_world_click(
                    button,
                    click_x,
                    click_y,
                    height,
                    entities,
                    selected_entity=selected_entity,
                    terrain=active_terrain,
                )
            except TypeError:
                try:
                    handled = self.builder.handle_world_click(
                        button,
                        click_x,
                        click_y,
                        height,
                        entities,
                        selected_entity=selected_entity,
                    )
                except TypeError:
                    handled = self.builder.handle_world_click(button, click_x, click_y, height, entities)

            if not handled:
                self._handle_default_world_click(button, click_x, click_y, height, entities, terrain=active_terrain)

        self.pending_world_clicks.clear()

    def _handle_default_world_click(self, button, mx, my, height, entities, terrain=None):
        active_terrain = terrain if terrain is not None else self.terrain
        ground_hit = screen_to_ground_xz(mx, my, height, terrain=active_terrain)
        if ground_hit is None:
            return

        hit_x, hit_z = ground_hit

        if button == 1:
            clicked_entity = pick_entity_at_ground(entities, hit_x, hit_z)
            for entity in entities:
                entity.selected = entity is clicked_entity

        elif button == 3:
            for entity in entities:
                if getattr(entity, "selected", False) and getattr(entity, "move_speed", 0.0) > 0.0:
                    if hasattr(entity, "set_move_target"):
                        try:
                            entity.set_move_target(hit_x, hit_z, all_entities=entities, terrain=active_terrain)
                        except TypeError:
                            try:
                                entity.set_move_target(hit_x, hit_z, all_entities=entities)
                            except TypeError:
                                entity.set_move_target(hit_x, hit_z)