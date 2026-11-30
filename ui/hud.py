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
- dugmad za gradnju kada selektovani entitet ima can_build=True.
    """

    def __init__(self):
        pygame.font.init()
        self.font_title = pygame.font.SysFont("consolas", 17, bold=True)
        self.font_text = pygame.font.SysFont("consolas", 13)
        self.font_small = pygame.font.SysFont("consolas", 12, bold=True)
        self.font_btn = pygame.font.SysFont("consolas", 14, bold=True)

        self.build_buttons = []

    def get_panel_rect(self, width, height):
        return pygame.Rect(0, height - HUD_HEIGHT, width, HUD_HEIGHT)

    def is_point_over_hud(self, mx, my, width, height):
        return self.get_panel_rect(width, height).collidepoint(mx, my)

    def handle_hud_click(self, mx, my):
        for rect, btype in self.build_buttons:
            if rect.collidepoint(mx, my):
                return btype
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
            txt = self.font_small.render(label, True, (245, 245, 245))
            surface.blit(txt, txt.get_rect(center=rect.center))

    def _draw_center_stats(self, surface, entity, panel_top, center_x):
        y = panel_top + 14
        line_h = 20

        # WC3 atributi ako jedinica ima STR / AGI / INT
        if hasattr(entity, "strength") and hasattr(entity, "agility") and hasattr(entity, "intelligence"):
            primary = getattr(entity, "primary_attr", "")
            str_lbl = f"{'▶' if primary == 'str' else ' '}STR: {entity.strength}"
            agi_lbl = f"{'▶' if primary == 'agi' else ' '}AGI: {entity.agility}"
            int_lbl = f"{'▶' if primary == 'int' else ' '}INT: {entity.intelligence}"

            surface.blit(
                self.font_small.render(str_lbl, True, (245, 110, 95) if primary == "str" else (210, 140, 130)),
                (center_x, y),
            )
            surface.blit(
                self.font_small.render(agi_lbl, True, (110, 230, 145) if primary == "agi" else (140, 200, 155)),
                (center_x + 86, y),
            )
            surface.blit(
                self.font_small.render(int_lbl, True, (115, 185, 255) if primary == "int" else (145, 185, 225)),
                (center_x + 172, y),
            )
            y += line_h + 2

        # Napad (ako postoji attack_damage)
        if hasattr(entity, "attack_damage"):
            dmg_text = f"ATK: {entity.attack_damage:.0f}"
            surface.blit(self.font_text.render(dmg_text, True, (245, 205, 115)), (center_x, y))
            y += line_h

        # Armor + redukcija štete
        if hasattr(entity, "armor"):
            armor_val = float(entity.armor)
            if calculate_armor_reduction is not None:
                red_pct = calculate_armor_reduction(armor_val) * 100.0
                armor_text = f"ARM: {armor_val:.1f} ({red_pct:+.0f}% dmg)"
            else:
                armor_text = f"ARM: {armor_val:.1f}"
            surface.blit(self.font_text.render(armor_text, True, (185, 205, 235)), (center_x, y))
            y += line_h

        # Dodatni podaci za zgrade ili brzina kretanja za jedinice
        kind = getattr(entity, "kind", "")
        if kind == "turret":
            rng = getattr(entity, "attack_range", None)
            tdmg = getattr(entity, "attack_damage", None)
            extra = f"DMG: {tdmg:.0f} | RNG: {rng:.1f}" if rng is not None and tdmg is not None else "Turret"
            surface.blit(self.font_text.render(extra, True, (235, 155, 110)), (center_x, y))
        elif kind == "farm":
            inc = getattr(entity, "income_amount", 10)
            interval = getattr(entity, "income_interval", 5.0)
            surface.blit(self.font_text.render(f"Prihod: +{inc} / {interval:.0f}s", True, (135, 225, 155)), (center_x, y))
        else:
            spd = getattr(entity, "move_speed", 0.0)
            surface.blit(self.font_text.render(f"Brzina: {spd:.1f}", True, (150, 210, 165)), (center_x, y))

    def draw(self, width, height, selected_entity, pending_build_type=None):
        self.build_buttons.clear()

        surface = pygame.Surface((width, height), pygame.SRCALPHA)
        panel_rect = self.get_panel_rect(width, height)

        pygame.draw.rect(surface, (22, 25, 32, 235), panel_rect)
        pygame.draw.line(surface, (140, 115, 55, 255), (0, panel_rect.top), (width, panel_rect.top), 2)

        # 1. Levi deo: Portret, naziv, tip, slot/tim i HP / Mana trake
        portrait_rect = pygame.Rect(18, panel_rect.top + 14, 78, 78)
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
            name_surf = self.font_title.render(selected_entity.name, True, (245, 235, 200))
            kind_surf = self.font_text.render(
                f"Tip: {selected_entity.kind} | {slot_spec.short_label} (T{team_val})",
                True,
                (185, 195, 210),
            )
            surface.blit(name_surf, (info_x, panel_rect.top + 12))
            surface.blit(kind_surf, (info_x, panel_rect.top + 34))

            bar_w = 175
            if hasattr(selected_entity, "hp") and hasattr(selected_entity, "max_hp"):
                hp_rect = pygame.Rect(info_x, panel_rect.top + 56, bar_w, 18)
                hp_label = f"HP: {selected_entity.hp:.0f} / {selected_entity.max_hp:.0f}"
                self._draw_bar(surface, hp_rect, selected_entity.hp, selected_entity.max_hp, (45, 175, 85), label=hp_label)

            if hasattr(selected_entity, "mana") and hasattr(selected_entity, "max_mana"):
                mana_rect = pygame.Rect(info_x, panel_rect.top + 78, bar_w, 16)
                mana_label = f"MP: {selected_entity.mana:.0f} / {selected_entity.max_mana:.0f}"
                self._draw_bar(surface, mana_rect, selected_entity.mana, selected_entity.max_mana, (55, 125, 225), label=mana_label)

            # 2. Sredina: WC3 statistike (STR/AGI/INT, ATK, ARM, brzina / zgrada)
            center_x = info_x + bar_w + 26
            if center_x + 250 < width - 260:
                self._draw_center_stats(surface, selected_entity, panel_rect.top, center_x)
        else:
            pygame.draw.rect(surface, (36, 40, 50, 255), portrait_rect, border_radius=6)
            pygame.draw.rect(surface, (85, 92, 108, 255), portrait_rect, width=2, border_radius=6)
            no_sel = self.font_text.render("Nema selektovane jedinice", True, (165, 172, 185))
            hint = self.font_text.render("Levi klik: izbor | Desni klik: kretanje", True, (125, 132, 145))
            surface.blit(no_sel, (portrait_rect.right + 14, panel_rect.top + 28))
            surface.blit(hint, (portrait_rect.right + 14, panel_rect.top + 54))

        # 3. Desni deo: dugmad za gradnju
        if selected_entity is not None and getattr(selected_entity, "can_build", False):
            cmd_label = self.font_text.render("Gradnja:", True, (235, 205, 120))
            surface.blit(cmd_label, (width - 250, panel_rect.top + 14))

            options = [
                ("farm", "Farma [F]", (55, 145, 95)),
                ("turret", "Turret [T]", (175, 90, 55)),
            ]

            btn_w, btn_h = 112, 64
            start_x = width - 250
            btn_y = panel_rect.top + 38

            for idx, (btype, label, fill_rgb) in enumerate(options):
                rect = pygame.Rect(start_x + idx * (btn_w + 12), btn_y, btn_w, btn_h)
                self.build_buttons.append((rect, btype))

                is_active = pending_build_type == btype
                bg = (
                    min(255, fill_rgb[0] + 45),
                    min(255, fill_rgb[1] + 45),
                    min(255, fill_rgb[2] + 45),
                    255,
                ) if is_active else (*fill_rgb, 230)

                border_col = (255, 235, 120, 255) if is_active else (200, 205, 215, 255)
                pygame.draw.rect(surface, bg, rect, border_radius=6)
                pygame.draw.rect(surface, border_col, rect, width=2 if not is_active else 3, border_radius=6)

                txt = self.font_btn.render(label, True, (255, 255, 255))
                txt_rect = txt.get_rect(center=rect.center)
                surface.blit(txt, txt_rect)

        if pending_build_type is not None:
            mode_msg = self.font_btn.render(
                f"Režim gradnje ({pending_build_type}): Levi klik na mapu za postavljanje, Desni klik za otkaz",
                True,
                (255, 225, 110),
            )
            surface.blit(mode_msg, (18, panel_rect.top - 26))

        rgba_data = pygame.image.tostring(surface, "RGBA", True)

        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()
        glOrtho(0, width, 0, height, -1, 1)

        glMatrixMode(GL_MODELVIEW)
        glLoadIdentity()

        glDisable(GL_DEPTH_TEST)
        glDisable(GL_TEXTURE_2D)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)

        glRasterPos2i(0, 0)
        glDrawPixels(width, height, GL_RGBA, GL_UNSIGNED_BYTE, rgba_data)

        glDisable(GL_BLEND)
        glEnable(GL_DEPTH_TEST)