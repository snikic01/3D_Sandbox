import pygame
from OpenGL.GL import (
    GL_BLEND,
    GL_DEPTH_TEST,
    GL_MODELVIEW,
    GL_ONE_MINUS_SRC_ALPHA,
    GL_PROJECTION,
    GL_RGBA,
    GL_SRC_ALPHA,
    GL_TEXTURE_2D,
    GL_UNSIGNED_BYTE,
    glBlendFunc,
    glDisable,
    glDrawPixels,
    glEnable,
    glLoadIdentity,
    glMatrixMode,
    glOrtho,
    glRasterPos2i,
)

from world.factions import get_slot_spec

try:
    from world.stats import calculate_armor_reduction
except ImportError:
    calculate_armor_reduction = None

HUD_HEIGHT = 136


class RtsHud:
    """
    Donji 2D HUD panel u stilu Warcraft III:
- portret, HP i Mana barovi,
- STR / AGI / INT, napad, armor i brzina (ili podaci zgrade),
- dugmad za gradnju i akcije zida/kapije.
    """

    def __init__(self):
        pygame.font.init()
        self.font_title = pygame.font.SysFont("consolas", 17, bold=True)
        self.font_text = pygame.font.SysFont("consolas", 13)
        self.font_small = pygame.font.SysFont("consolas", 12, bold=True)
        self.font_btn = pygame.font.SysFont("consolas", 13, bold=True)

        self.build_buttons = []
        self._panel_surface = None
        self._panel_size = (0, 0)
        self._text_cache: dict[tuple, pygame.Surface] = {}

    def _render_cached(self, font: pygame.font.Font, text: str, color: tuple[int, int, int]) -> pygame.Surface:
        key = (id(font), text, color)
        surf = self._text_cache.get(key)
        if surf is None:
            if len(self._text_cache) > 512:
                self._text_cache.clear()
            surf = font.render(text, True, color)
            self._text_cache[key] = surf
        return surf

    def _get_panel_surface(self, width: int) -> pygame.Surface:
        if self._panel_surface is None or self._panel_size != (width, HUD_HEIGHT):
            self._panel_surface = pygame.Surface((width, HUD_HEIGHT), pygame.SRCALPHA)
            self._panel_size = (width, HUD_HEIGHT)
        else:
            self._panel_surface.fill((0, 0, 0, 0))
        return self._panel_surface

    def get_panel_rect(self, width, height):
        return pygame.Rect(0, height - HUD_HEIGHT, width, HUD_HEIGHT)

    def is_point_over_hud(self, mx, my, width, height):
        return self.get_panel_rect(width, height).collidepoint(mx, my)

    def handle_hud_click(self, mx, my):
        for rect, action_id in self.build_buttons:
            if rect.collidepoint(mx, my):
                return action_id
        return None

    def _draw_bar(self, surface, rect, current, max_val, fill_color, bg_color=(42, 46, 56, 255), label=""):
        pygame.draw.rect(surface, bg_color, rect, border_radius=4)
        if max_val and max_val > 0:
            ratio = max(0.0, min(1.0, float(current) / float(max_val)))
            fill_w = int(rect.width * ratio)
            if fill_w > 0:
                pygame.draw.rect(
                    surface,
                    (*fill_color, 255),
                    pygame.Rect(rect.left, rect.top, fill_w, rect.height),
                    border_radius=4,
                )
        pygame.draw.rect(surface, (180, 185, 198, 255), rect, width=1, border_radius=4)
        if label:
            txt = self._render_cached(self.font_small, label, (245, 245, 245))
            surface.blit(txt, txt.get_rect(center=rect.center))

    def _draw_center_stats(self, surface, entity, local_top, center_x):
        y = local_top + 14
        line_h = 20

        if hasattr(entity, "strength") and hasattr(entity, "agility") and hasattr(entity, "intelligence"):
            primary = getattr(entity, "primary_attr", "")
            str_lbl = f"{'▶' if primary == 'str' else ' '}STR: {entity.strength}"
            agi_lbl = f"{'▶' if primary == 'agi' else ' '}AGI: {entity.agility}"
            int_lbl = f"{'▶' if primary == 'int' else ' '}INT: {entity.intelligence}"

            surface.blit(
                self._render_cached(self.font_small, str_lbl, (245, 110, 95) if primary == "str" else (210, 140, 130)),
                (center_x, y),
            )
            surface.blit(
                self._render_cached(self.font_small, agi_lbl, (110, 230, 145) if primary == "agi" else (140, 200, 155)),
                (center_x + 86, y),
            )
            surface.blit(
                self._render_cached(self.font_small, int_lbl, (115, 185, 255) if primary == "int" else (145, 185, 225)),
                (center_x + 172, y),
            )
            y += line_h + 2

        if hasattr(entity, "attack_damage"):
            dmg_text = f"ATK: {entity.attack_damage:.0f}"
            surface.blit(self._render_cached(self.font_text, dmg_text, (245, 205, 115)), (center_x, y))
            y += line_h

        if hasattr(entity, "armor"):
            armor_val = float(entity.armor)
            if calculate_armor_reduction is not None:
                red_pct = calculate_armor_reduction(armor_val) * 100.0
                armor_text = f"ARM: {armor_val:.1f} ({red_pct:+.0f}% dmg)"
            else:
                armor_text = f"ARM: {armor_val:.1f}"
            surface.blit(self._render_cached(self.font_text, armor_text, (185, 205, 235)), (center_x, y))
            y += line_h

        kind = getattr(entity, "kind", "")
        if kind == "turret":
            rng = getattr(entity, "attack_range", None)
            tdmg = getattr(entity, "attack_damage", None)
            extra = f"DMG: {tdmg:.0f} | RNG: {rng:.1f}" if rng is not None and tdmg is not None else "Turret"
            surface.blit(self._render_cached(self.font_text, extra, (235, 155, 110)), (center_x, y))
        elif kind == "farm":
            inc = getattr(entity, "income_amount", 10)
            interval = getattr(entity, "income_interval", 5.0)
            surface.blit(self._render_cached(self.font_text, f"Prihod: +{inc} / {interval:.0f}s", (135, 225, 155)), (center_x, y))
        elif kind == "wall":
            orient = "Horiz." if getattr(entity, "orientation", "horizontal") == "horizontal" else "Vert."
            if getattr(entity, "is_gate", False):
                state_txt = "OTVORENA" if getattr(entity, "is_open", False) else "ZATVORENA"
                extra = f"Kapija ({orient}) | {state_txt}"
            else:
                extra = f"Zid ({orient}) | Može u kapiju"
            surface.blit(self._render_cached(self.font_text, extra, (225, 200, 130)), (center_x, y))
        else:
            spd = getattr(entity, "move_speed", 0.0)
            surface.blit(self._render_cached(self.font_text, f"Brzina: {spd:.1f}", (150, 210, 165)), (center_x, y))

    def _draw_button(self, surface, rect, label, fill_rgb, is_active=False):
        bg = (
            min(255, fill_rgb[0] + 45),
            min(255, fill_rgb[1] + 45),
            min(255, fill_rgb[2] + 45),
            255,
        ) if is_active else (*fill_rgb, 230)
        border_col = (255, 235, 120, 255) if is_active else (200, 205, 215, 255)
        pygame.draw.rect(surface, bg, rect, border_radius=6)
        pygame.draw.rect(surface, border_col, rect, width=2 if not is_active else 3, border_radius=6)

        txt = self._render_cached(self.font_btn, label, (255, 255, 255))
        surface.blit(txt, txt.get_rect(center=rect.center))

    def draw(self, width, height, selected_entity, pending_build_type=None):
        self.build_buttons.clear()

        screen_panel_rect = self.get_panel_rect(width, height)
        surface = self._get_panel_surface(width)
        local_rect = pygame.Rect(0, 0, width, HUD_HEIGHT)

        pygame.draw.rect(surface, (22, 25, 32, 235), local_rect)
        pygame.draw.line(surface, (140, 115, 55, 255), (0, 0), (width, 0), 2)

        portrait_rect = pygame.Rect(18, 14, 78, 78)
        if selected_entity is not None:
            col = getattr(selected_entity, "color", None)
            if col is None or len(col) < 3:
                col = get_slot_spec(getattr(selected_entity, "slot_id", "p1")).color_rgb
            r, g, b = [int(max(0.0, min(1.0, c)) * 255) for c in col[:3]]
            pygame.draw.rect(surface, (r, g, b, 255), portrait_rect, border_radius=6)
            pygame.draw.rect(surface, (220, 200, 140, 255), portrait_rect, width=2, border_radius=6)

            slot_spec = get_slot_spec(getattr(selected_entity, "slot_id", "p1"))
            team_val = getattr(selected_entity, "team", slot_spec.default_team)

            info_x = portrait_rect.right + 12
            name_surf = self._render_cached(self.font_title, str(selected_entity.name), (245, 235, 200))
            kind_surf = self._render_cached(
                self.font_text,
                f"Tip: {selected_entity.kind} | {slot_spec.short_label} (T{team_val})",
                (185, 195, 210),
            )
            surface.blit(name_surf, (info_x, 12))
            surface.blit(kind_surf, (info_x, 34))

            bar_w = 175
            if hasattr(selected_entity, "hp") and hasattr(selected_entity, "max_hp"):
                hp_rect = pygame.Rect(info_x, 56, bar_w, 18)
                hp_label = f"HP: {selected_entity.hp:.0f} / {selected_entity.max_hp:.0f}"
                self._draw_bar(surface, hp_rect, selected_entity.hp, selected_entity.max_hp, (45, 175, 85), label=hp_label)

            if hasattr(selected_entity, "mana") and hasattr(selected_entity, "max_mana"):
                mana_rect = pygame.Rect(info_x, 78, bar_w, 16)
                mana_label = f"MP: {selected_entity.mana:.0f} / {selected_entity.max_mana:.0f}"
                self._draw_bar(surface, mana_rect, selected_entity.mana, selected_entity.max_mana, (55, 125, 225), label=mana_label)

            center_x = info_x + bar_w + 26
            if center_x + 250 < width - 360:
                self._draw_center_stats(surface, selected_entity, 0, center_x)
        else:
            pygame.draw.rect(surface, (36, 40, 50, 255), portrait_rect, border_radius=6)
            pygame.draw.rect(surface, (85, 92, 108, 255), portrait_rect, width=2, border_radius=6)
            no_sel = self._render_cached(self.font_text, "Nema selektovane jedinice", (165, 172, 185))
            hint = self._render_cached(self.font_text, "Levi klik: izbor | Desni klik: kretanje", (125, 132, 145))
            surface.blit(no_sel, (portrait_rect.right + 14, 28))
            surface.blit(hint, (portrait_rect.right + 14, 54))

        if selected_entity is not None and getattr(selected_entity, "can_build", False):
            cmd_label = self._render_cached(self.font_text, "Gradnja:", (235, 205, 120))
            surface.blit(cmd_label, (width - 365, 14))

            options = [
                ("farm", "Farma [F]", (55, 145, 95)),
                ("turret", "Turret [T]", (175, 90, 55)),
                ("wall", "Zid [W]", (95, 105, 120)),
            ]

            btn_w, btn_h = 108, 64
            start_x = width - 365
            btn_y = 38

            for idx, (btype, label, fill_rgb) in enumerate(options):
                local_rect_btn = pygame.Rect(start_x + idx * (btn_w + 10), btn_y, btn_w, btn_h)
                screen_rect_btn = local_rect_btn.move(0, screen_panel_rect.top)
                self.build_buttons.append((screen_rect_btn, btype))
                self._draw_button(surface, local_rect_btn, label, fill_rgb, is_active=(pending_build_type == btype))

        elif selected_entity is not None and getattr(selected_entity, "kind", "") == "wall":
            cmd_label = self._render_cached(self.font_text, "Zid / Kapija:", (235, 205, 120))
            surface.blit(cmd_label, (width - 250, 14))

            btn_w, btn_h = 128, 64
            start_x = width - 250
            btn_y = 38

            if not getattr(selected_entity, "is_gate", False):
                local_rect_btn = pygame.Rect(start_x, btn_y, btn_w, btn_h)
                self.build_buttons.append((local_rect_btn.move(0, screen_panel_rect.top), "upgrade_gate"))
                self._draw_button(surface, local_rect_btn, "Kapija [U]", (135, 105, 65), is_active=False)
            else:
                is_open = bool(getattr(selected_entity, "is_open", False))
                lbl = "Zatvori [G]" if is_open else "Otvori [G]"
                col_rgb = (155, 105, 50) if is_open else (55, 125, 155)
                local_rect_btn = pygame.Rect(start_x, btn_y, btn_w, btn_h)
                self.build_buttons.append((local_rect_btn.move(0, screen_panel_rect.top), "toggle_gate"))
                self._draw_button(surface, local_rect_btn, lbl, col_rgb, is_active=is_open)

        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()
        glOrtho(0, width, 0, height, -1, 1)

        glMatrixMode(GL_MODELVIEW)
        glLoadIdentity()

        glDisable(GL_DEPTH_TEST)
        glDisable(GL_TEXTURE_2D)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)

        # U OpenGL ortho koordinatama (0 na dnu, height na vrhu) dno panela je na y = 0
        pixel_buf = pygame.image.tobytes(surface, "RGBA", True)
        glRasterPos2i(0, 0)
        glDrawPixels(width, HUD_HEIGHT, GL_RGBA, GL_UNSIGNED_BYTE, pixel_buf)

        if pending_build_type is not None:
            extra_hint = " | R/V: okreni zid" if pending_build_type == "wall" else ""
            mode_msg = self._render_cached(
                self.font_btn,
                f"Režim gradnje ({pending_build_type}){extra_hint}: Levi klik za postavljanje, Desni klik za otkaz",
                (255, 225, 110),
            )
            msg_h = mode_msg.get_height()
            msg_w = mode_msg.get_width()
            msg_surf = pygame.Surface((msg_w, msg_h), pygame.SRCALPHA)
            msg_surf.blit(mode_msg, (0, 0))
            msg_buf = pygame.image.tobytes(msg_surf, "RGBA", True)
            # Iznad panela (HUD_HEIGHT + 8 piksela od dna)
            glRasterPos2i(18, HUD_HEIGHT + 8)
            glDrawPixels(msg_w, msg_h, GL_RGBA, GL_UNSIGNED_BYTE, msg_buf)

        glDisable(GL_BLEND)
        glEnable(GL_DEPTH_TEST)