import json
from pathlib import Path
import pygame
from OpenGL.GL import (
    GL_BLEND,
    GL_DEPTH_TEST,
    GL_MODELVIEW,
    GL_ONE_MINUS_SRC_ALPHA,
    GL_PROJECTION,
    GL_QUADS,
    GL_SRC_ALPHA,
    GL_TEXTURE_2D,
    GL_UNSIGNED_BYTE,
    glBegin,
    glBindTexture,
    glBlendFunc,
    glColor4f,
    glDeleteTextures,
    glDisable,
    glEnable,
    glEnd,
    glGenTextures,
    glLoadIdentity,
    glMatrixMode,
    glOrtho,
    glPopMatrix,
    glPushMatrix,
    glTexCoord2f,
    glTexImage2D,
    glTexParameteri,
    glVertex2f,
    GL_LINEAR,
    GL_RGBA,
    GL_TEXTURE_MAG_FILTER,
    GL_TEXTURE_MIN_FILTER,
)


def _discover_maps(maps_dir="maps"):
    """Učitava dostupne .rtsmap (i .json) mape iz maps/ foldera ili vraća podrazumevanu sandbox mapu."""
    entries = [
        {
            "id": "default_sandbox",
            "name": "Default Sandbox",
            "path": None,
            "description": "Početna sandbox mapa sa herojem, creep-ovima, farmom i turret-om.",
        }
    ]
    base = Path(maps_dir)
    if base.exists() and base.is_dir():
        files = sorted(list(base.glob("*.rtsmap")) + list(base.glob("*.json")))
        for file in files:
            title = file.stem.replace("_", " ").title()
            desc = f"Korisnička mapa ({file.name})"
            try:
                data = json.loads(file.read_text(encoding="utf-8"))
                if isinstance(data, dict):
                    meta = data.get("meta") if isinstance(data.get("meta"), dict) else {}
                    title = str(meta.get("name") or data.get("name") or title)
                    desc = str(meta.get("description") or data.get("description") or desc)
            except Exception:
                pass
            entries.append(
                {
                    "id": file.stem,
                    "name": title,
                    "path": str(file),
                    "description": desc,
                }
            )
    return entries


class StartMenu:
    """Početni ekran u WC3 stilu: Single Player (sa izborom mape), Multiplayer, Map Editor, Settings."""

    def __init__(self, maps_dir="maps", settings=None):
        self.maps_dir = maps_dir
        self.settings = settings
        self.screen = "main"  # "main" | "map_select" | "settings" | "multiplayer" | "editor_info"
        self.maps = _discover_maps(self.maps_dir)
        self.selected_map_idx = 0
        self.status_message = ""

        self._font_title = None
        self._font_btn = None
        self._font_body = None
        self._font_small = None
        self._tex_id = None
        self._tex_size = (0, 0)
        self._buttons = []  # lista (rect, action_key)

    def _ensure_fonts(self):
        if self._font_title is None:
            pygame.font.init()
            self._font_title = pygame.font.SysFont("segoeui", 44, bold=True)
            self._font_btn = pygame.font.SysFont("segoeui", 22, bold=True)
            self._font_body = pygame.font.SysFont("segoeui", 18)
            self._font_small = pygame.font.SysFont("segoeui", 15)

    def refresh_maps(self):
        self.maps = _discover_maps(self.maps_dir)
        if self.selected_map_idx >= len(self.maps):
            self.selected_map_idx = max(0, len(self.maps) - 1)

    def _draw_button(self, surf, rect, label, mouse_pos, active=False, accent=False):
        hovered = rect.collidepoint(mouse_pos)
        if active:
            bg = (72, 56, 24, 245)
            border = (235, 185, 65, 255)
        elif hovered:
            bg = (54, 60, 70, 245)
            border = (220, 175, 70, 255)
        elif accent:
            bg = (42, 74, 54, 235)
            border = (110, 205, 135, 255)
        else:
            bg = (30, 34, 42, 230)
            border = (110, 120, 138, 255)

        pygame.draw.rect(surf, bg, rect, border_radius=6)
        pygame.draw.rect(surf, border, rect, width=2, border_radius=6)

        txt = self._font_btn.render(label, True, (242, 236, 220))
        surf.blit(txt, txt.get_rect(center=rect.center))

    def _render_surface(self, width, height, mouse_pos):
        self._ensure_fonts()
        self._buttons = []

        surf = pygame.Surface((width, height), pygame.SRCALPHA)
        surf.fill((14, 17, 23, 248))

        header_rect = pygame.Rect(40, 28, width - 80, 92)
        pygame.draw.rect(surf, (24, 28, 36, 240), header_rect, border_radius=8)
        pygame.draw.rect(surf, (155, 120, 48, 255), header_rect, width=2, border_radius=8)

        title_surf = self._font_title.render("3D RTS SANDBOX", True, (238, 192, 78))
        sub_surf = self._font_small.render(
            "Single Player • Multiplayer • Map Editor • Settings", True, (175, 184, 198)
        )
        surf.blit(title_surf, (64, 36))
        surf.blit(sub_surf, (66, 88))

        if self.screen == "main":
            self._build_main_screen(surf, width, height, mouse_pos)
        elif self.screen == "map_select":
            self._build_map_select_screen(surf, width, height, mouse_pos)
        elif self.screen == "settings":
            self._build_settings_screen(surf, width, height, mouse_pos)
        elif self.screen == "multiplayer":
            self._build_info_screen(
                surf,
                width,
                height,
                mouse_pos,
                heading="MULTIPLAYER",
                lines=[
                    "Mrežni režim je u pripremi i biće povezan sa network modulom.",
                    "Prvo završavamo Single Player tok i Map Editor.",
                ],
            )
        elif self.screen == "editor_info":
            self._build_info_screen(
                surf,
                width,
                height,
                mouse_pos,
                heading="MAP EDITOR",
                lines=[
                    "Postavljaj i briši zgrade i jedinice u 3D sceni i čuvaj .rtsmap fajlove.",
                    "Mape sačuvane u maps/ folderu automatski će se pojaviti pri izboru mape.",
                ],
                primary_action=("Open Map Editor", "open_editor"),
            )

        if self.status_message:
            st = self._font_small.render(self.status_message, True, (235, 195, 95))
            surf.blit(st, (64, height - 42))

        return surf

    def _build_main_screen(self, surf, width, height, mouse_pos):
        btn_w, btn_h = 280, 52
        x = 70
        start_y = 165
        gap = 14

        items = [
            ("Single Player", "go_map_select", True),
            ("Multiplayer", "go_multiplayer", False),
            ("Map Editor", "go_editor", False),
            ("Settings", "go_settings", False),
            ("Exit", "exit_game", False),
        ]

        for idx, (label, action, is_accent) in enumerate(items):
            r = pygame.Rect(x, start_y + idx * (btn_h + gap), btn_w, btn_h)
            self._buttons.append((r, action))
            self._draw_button(surf, r, label, mouse_pos, accent=is_accent)

        panel = pygame.Rect(x + btn_w + 36, start_y, max(260, width - (x + btn_w + 106)), 316)
        pygame.draw.rect(surf, (22, 26, 34, 235), panel, border_radius=8)
        pygame.draw.rect(surf, (78, 86, 102, 255), panel, width=1, border_radius=8)

        h_txt = self._font_btn.render("Režim rada", True, (235, 225, 195))
        surf.blit(h_txt, (panel.x + 22, panel.y + 18))

        info_lines = [
            "• Single Player: biraš mapu i ulaziš u 3D RTS scenu.",
            "• Multiplayer: mrežna igra (sledeća faza).",
            "• Map Editor: pravljenje i čuvanje .rtsmap mapa.",
            "• Settings: osnovna podešavanja kontrole i prikaza.",
        ]
        for i, line in enumerate(info_lines):
            ls = self._font_body.render(line, True, (192, 200, 214))
            surf.blit(ls, (panel.x + 22, panel.y + 62 + i * 38))

    def _build_map_select_screen(self, surf, width, height, mouse_pos):
        self.refresh_maps()
        left_x = 70
        top_y = 155
        list_w = max(290, int(width * 0.42))
        list_h = max(240, height - top_y - 125)

        list_panel = pygame.Rect(left_x, top_y, list_w, list_h)
        pygame.draw.rect(surf, (22, 26, 34, 240), list_panel, border_radius=8)
        pygame.draw.rect(surf, (95, 105, 124, 255), list_panel, width=1, border_radius=8)

        lbl = self._font_btn.render("Dostupne mape", True, (238, 192, 78))
        surf.blit(lbl, (list_panel.x + 18, list_panel.y + 14))

        row_h = 44
        for idx, m in enumerate(self.maps):
            ry = list_panel.y + 56 + idx * (row_h + 8)
            if ry + row_h > list_panel.bottom - 12:
                break
            r = pygame.Rect(list_panel.x + 14, ry, list_panel.width - 28, row_h)
            self._buttons.append((r, f"select_map:{idx}"))
            self._draw_button(
                surf,
                r,
                m["name"],
                mouse_pos,
                active=(idx == self.selected_map_idx),
            )

        detail_x = list_panel.right + 28
        detail_w = max(240, width - detail_x - 70)
        detail_panel = pygame.Rect(detail_x, top_y, detail_w, list_h)
        pygame.draw.rect(surf, (22, 26, 34, 240), detail_panel, border_radius=8)
        pygame.draw.rect(surf, (95, 105, 124, 255), detail_panel, width=1, border_radius=8)

        selected = self.maps[self.selected_map_idx]
        m_title = self._font_btn.render(selected["name"], True, (245, 240, 225))
        surf.blit(m_title, (detail_panel.x + 20, detail_panel.y + 18))

        src_text = f"Izvor: {selected['path']}" if selected["path"] else "Izvor: Ugrađeni sandbox svet"
        src_surf = self._font_small.render(src_text, True, (150, 162, 180))
        surf.blit(src_surf, (detail_panel.x + 20, detail_panel.y + 54))

        desc_surf = self._font_body.render(selected["description"], True, (205, 212, 224))
        surf.blit(desc_surf, (detail_panel.x + 20, detail_panel.y + 92))

        btn_y = height - 96
        start_rect = pygame.Rect(left_x, btn_y, 220, 48)
        back_rect = pygame.Rect(left_x + 240, btn_y, 160, 48)
        self._buttons.append((start_rect, "start_singleplayer"))
        self._buttons.append((back_rect, "back_main"))

        self._draw_button(surf, start_rect, "Start Game", mouse_pos, accent=True)
        self._draw_button(surf, back_rect, "Back", mouse_pos)

    def _build_settings_screen(self, surf, width, height, mouse_pos):
        panel = pygame.Rect(70, 155, min(680, width - 140), max(240, height - 265))
        pygame.draw.rect(surf, (22, 26, 34, 240), panel, border_radius=8)
        pygame.draw.rect(surf, (95, 105, 124, 255), panel, width=1, border_radius=8)

        h = self._font_btn.render("Settings", True, (238, 192, 78))
        surf.blit(h, (panel.x + 22, panel.y + 18))

        if self.settings is None:
            info = self._font_body.render(
                "Podešavanja su spremna za povezivanje na tvoj settings modul.",
                True,
                (205, 212, 224),
            )
            surf.blit(info, (panel.x + 22, panel.y + 68))
        else:
            row_y = panel.y + 70
            for key, val in list(vars(self.settings).items())[:5]:
                line = self._font_body.render(f"{key}: {val}", True, (205, 212, 224))
                surf.blit(line, (panel.x + 22, row_y))
                row_y += 32

        back_rect = pygame.Rect(70, height - 96, 160, 48)
        self._buttons.append((back_rect, "back_main"))
        self._draw_button(surf, back_rect, "Back", mouse_pos)

    def _build_info_screen(self, surf, width, height, mouse_pos, heading, lines, primary_action=None):
        panel = pygame.Rect(70, 155, min(680, width - 140), max(220, height - 265))
        pygame.draw.rect(surf, (22, 26, 34, 240), panel, border_radius=8)
        pygame.draw.rect(surf, (95, 105, 124, 255), panel, width=1, border_radius=8)

        h = self._font_btn.render(heading, True, (238, 192, 78))
        surf.blit(h, (panel.x + 22, panel.y + 18))

        for i, line in enumerate(lines):
            ls = self._font_body.render(line, True, (205, 212, 224))
            surf.blit(ls, (panel.x + 22, panel.y + 68 + i * 34))

        btn_y = height - 96
        x_cursor = 70
        if primary_action is not None:
            label, act = primary_action
            act_rect = pygame.Rect(x_cursor, btn_y, 240, 48)
            self._buttons.append((act_rect, act))
            self._draw_button(surf, act_rect, label, mouse_pos, accent=True)
            x_cursor += 260

        back_rect = pygame.Rect(x_cursor, btn_y, 160, 48)
        self._buttons.append((back_rect, "back_main"))
        self._draw_button(surf, back_rect, "Back", mouse_pos)

    def handle_event(self, event):
        """Obrađuje klik na dugmad i tastere; vraća akciju ('start_singleplayer', 'open_editor', 'exit', None)."""
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                if self.screen != "main":
                    self.screen = "main"
                    self.status_message = ""
                    return None
                return {"action": "exit"}

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            pos = event.pos
            for rect, action in reversed(self._buttons):
                if rect.collidepoint(pos):
                    if action == "go_map_select":
                        self.screen = "map_select"
                        self.status_message = ""
                    elif action == "go_multiplayer":
                        self.screen = "multiplayer"
                        self.status_message = ""
                    elif action == "go_editor":
                        self.screen = "editor_info"
                        self.status_message = ""
                    elif action == "open_editor":
                        chosen_map = self.maps[self.selected_map_idx] if self.maps else None
                        return {"action": "open_editor", "map": chosen_map}
                    elif action == "go_settings":
                        self.screen = "settings"
                        self.status_message = ""
                    elif action == "back_main":
                        self.screen = "main"
                        self.status_message = ""
                    elif action == "exit_game":
                        return {"action": "exit"}
                    elif action.startswith("select_map:"):
                        idx = int(action.split(":", 1)[1])
                        if 0 <= idx < len(self.maps):
                            self.selected_map_idx = idx
                    elif action == "start_singleplayer":
                        chosen_map = self.maps[self.selected_map_idx] if self.maps else None
                        return {"action": "start_singleplayer", "map": chosen_map}
                    break
        return None

    def render(self, width, height):
        """Iscrtava početni meni preko OpenGL viewport-a."""
        mouse_pos = pygame.mouse.get_pos()
        surf = self._render_surface(width, height, mouse_pos)
        rgba_bytes = pygame.image.tostring(surf, "RGBA", True)

        if self._tex_id is None:
            self._tex_id = glGenTextures(1)

        glBindTexture(GL_TEXTURE_2D, self._tex_id)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
        glTexImage2D(
            GL_TEXTURE_2D,
            0,
            GL_RGBA,
            width,
            height,
            0,
            GL_RGBA,
            GL_UNSIGNED_BYTE,
            rgba_bytes,
        )

        glDisable(GL_DEPTH_TEST)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glEnable(GL_TEXTURE_2D)

        glMatrixMode(GL_PROJECTION)
        glPushMatrix()
        glLoadIdentity()
        glOrtho(0, width, 0, height, -1, 1)

        glMatrixMode(GL_MODELVIEW)
        glPushMatrix()
        glLoadIdentity()

        glColor4f(1.0, 1.0, 1.0, 1.0)
        glBegin(GL_QUADS)
        glTexCoord2f(0.0, 0.0)
        glVertex2f(0.0, 0.0)
        glTexCoord2f(1.0, 0.0)
        glVertex2f(width, 0.0)
        glTexCoord2f(1.0, 1.0)
        glVertex2f(width, height)
        glTexCoord2f(0.0, 1.0)
        glVertex2f(0.0, height)
        glEnd()

        glPopMatrix()
        glMatrixMode(GL_PROJECTION)
        glPopMatrix()
        glMatrixMode(GL_MODELVIEW)

        glDisable(GL_TEXTURE_2D)
        glDisable(GL_BLEND)
        glEnable(GL_DEPTH_TEST)

    def dispose(self):
        if self._tex_id is not None:
            glDeleteTextures([self._tex_id])
            self._tex_id = None