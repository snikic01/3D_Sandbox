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

HUD_HEIGHT = 132


class RtsHud:
    """
    Jednostavan 2D donji HUD panel u stilu Warcraft III:
      - prikaz selektovane jedinice (ime, tip, boja/portret),
      - dugmad za gradnju kada selektovani entitet ima can_build=True.
    """

    def __init__(self):
        pygame.font.init()
        self.font_title = pygame.font.SysFont("consolas", 18, bold=True)
        self.font_text = pygame.font.SysFont("consolas", 14)
        self.font_btn = pygame.font.SysFont("consolas", 14, bold=True)

        # Svaki okvir frame-a popunjava ove pravougaonike za detekciju klika
        self.build_buttons = []  # lista tuple-ova: (pygame.Rect, building_type)

    def get_panel_rect(self, width, height):
        return pygame.Rect(0, height - HUD_HEIGHT, width, HUD_HEIGHT)

    def is_point_over_hud(self, mx, my, width, height):
        return self.get_panel_rect(width, height).collidepoint(mx, my)

    def handle_hud_click(self, mx, my):
        """
        Ako je klik pao na dugme u HUD-u, vraća building_type ('farm', 'turret').
        Inače vraća None.
        """
        for rect, btype in self.build_buttons:
            if rect.collidepoint(mx, my):
                return btype
        return None

    def draw(self, width, height, selected_entity, pending_build_type=None):
        self.build_buttons.clear()

        # Napravi providnu 2D Pygame površinu dimenzija prozora
        surface = pygame.Surface((width, height), pygame.SRCALPHA)
        panel_rect = self.get_panel_rect(width, height)

        # Pozadina i gornja ivica donjeg menija
        pygame.draw.rect(surface, (22, 25, 32, 235), panel_rect)
        pygame.draw.line(surface, (140, 115, 55, 255), (0, panel_rect.top), (width, panel_rect.top), 2)

        # 1. Levi deo: "Portret" i osnovni podaci selektovanog entiteta
        portrait_rect = pygame.Rect(18, panel_rect.top + 16, 84, 84)
        if selected_entity is not None:
            r, g, b = [int(max(0.0, min(1.0, c)) * 255) for c in selected_entity.color]
            pygame.draw.rect(surface, (r, g, b, 255), portrait_rect, border_radius=6)
            pygame.draw.rect(surface, (220, 200, 140, 255), portrait_rect, width=2, border_radius=6)

            name_surf = self.font_title.render(selected_entity.name, True, (245, 235, 200))
            kind_surf = self.font_text.render(f"Tip: {selected_entity.kind}", True, (185, 195, 210))
            speed_surf = self.font_text.render(
                f"Brzina: {selected_entity.move_speed:.1f}", True, (150, 210, 165)
            )

            info_x = portrait_rect.right + 14
            surface.blit(name_surf, (info_x, panel_rect.top + 18))
            surface.blit(kind_surf, (info_x, panel_rect.top + 44))
            surface.blit(speed_surf, (info_x, panel_rect.top + 68))
        else:
            pygame.draw.rect(surface, (36, 40, 50, 255), portrait_rect, border_radius=6)
            pygame.draw.rect(surface, (85, 92, 108, 255), portrait_rect, width=2, border_radius=6)
            no_sel = self.font_text.render("Nema selektovane jedinice", True, (165, 172, 185))
            hint = self.font_text.render("Levi klik: izbor | Desni klik: kretanje", True, (125, 132, 145))
            surface.blit(no_sel, (portrait_rect.right + 14, panel_rect.top + 28))
            surface.blit(hint, (portrait_rect.right + 14, panel_rect.top + 54))

        # 2. Desni deo: komande gradnje ako selektovani entitet može da gradi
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

        # Ako je aktivan režim gradnje, prikaži kratko uputstvo iznad panela
        if pending_build_type is not None:
            mode_msg = self.font_btn.render(
                f"Režim gradnje ({pending_build_type}): Levi klik na mapu za postavljanje, Desni klik za otkaz",
                True,
                (255, 225, 110),
            )
            surface.blit(mode_msg, (18, panel_rect.top - 26))

        # Pretvori Pygame površinu (od vrha ka dnu) u OpenGL RGBA bafer (od dna ka vrhu)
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