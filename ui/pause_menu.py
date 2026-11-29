import pygame
from OpenGL.GL import (
    GL_BLEND,
    GL_DEPTH_TEST,
    GL_LINEAR,
    GL_MODELVIEW,
    GL_ONE_MINUS_SRC_ALPHA,
    GL_PROJECTION,
    GL_QUADS,
    GL_RGBA,
    GL_SRC_ALPHA,
    GL_TEXTURE_2D,
    GL_TEXTURE_MAG_FILTER,
    GL_TEXTURE_MIN_FILTER,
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
)


class PauseMenu:
    """In-game meni: My Menu, Restart, Settings, Back to My Menu, Exit Program (Yes/No), Cancel."""

    def __init__(self, settings=None):
        self.settings = settings
        self.is_open = False
        self.view = "root"  # "root" | "my_menu" | "settings" | "confirm"
        self.confirm_target = None  # "restart" | "exit"

        self._font_title = None
        self._font_btn = None
        self._font_body = None
        self._font_small = None
        self._tex_id = None
        self._buttons = []  # lista (rect, action_key)

    def _ensure_fonts(self):
        if self._font_title is None:
            pygame.font.init()
            self._font_title = pygame.font.SysFont("segoeui", 30, bold=True)
            self._font_btn = pygame.font.SysFont("segoeui", 20, bold=True)
            self._font_body = pygame.font.SysFont("segoeui", 17)
            self._font_small = pygame.font.SysFont("segoeui", 14)

    def open(self):
        self.is_open = True
        self.view = "root"
        self.confirm_target = None

    def close(self):
        self.is_open = False
        self.view = "root"
        self.confirm_target = None

    def _draw_button(self, surf, rect, label, mouse_pos, danger=False, accent=False):
        hovered = rect.collidepoint(mouse_pos)
        if danger:
            bg = (118, 34, 34, 245) if hovered else (86, 26, 26, 235)
            border = (235, 95, 95, 255) if hovered else (180, 68, 68, 255)
        elif accent:
            bg = (46, 84, 58, 245) if hovered else (34, 66, 46, 235)
            border = (125, 220, 145, 255) if hovered else (92, 175, 112, 255)
        else:
            bg = (54, 60, 72, 245) if hovered else (32, 36, 45, 235)
            border = (225, 180, 72, 255) if hovered else (112, 122, 140, 255)

        pygame.draw.rect(surf, bg, rect, border_radius=6)
        pygame.draw.rect(surf, border, rect, width=2, border_radius=6)

        txt = self._font_btn.render(label, True, (244, 238, 222))
        surf.blit(txt, txt.get_rect(center=rect.center))

    def _render_surface(self, width, height, mouse_pos):
        self._ensure_fonts()
        self._buttons = []

        surf = pygame.Surface((width, height), pygame.SRCALPHA)
        surf.fill((8, 10, 14, 165))

        box_w = min(440, max(320, width - 120))
        box_h = 425 if self.view == "root" else 270
        box = pygame.Rect((width - box_w) // 2, (height - box_h) // 2, box_w, box_h)

        pygame.draw.rect(surf, (22, 26, 34, 248), box, border_radius=8)
        pygame.draw.rect(surf, (165, 128, 52, 255), box, width=2, border_radius=8)

        if self.view == "root":
            title = self._font_title.render("GAME MENU", True, (238, 192, 78))
            surf.blit(title, title.get_rect(centerx=box.centerx, top=box.y + 18))

            btn_w = box.width - 64
            btn_h = 40
            gap = 8
            start_y = box.y + 64

            items = [
                ("My Menu", "open_my_menu", False, False),
                ("Restart", "ask_restart", False, False),
                ("Settings", "open_settings", False, False),
                ("Back to My Menu", "back_to_start_menu", False, False),
                ("Exit Program", "ask_exit", True, False),
                ("Cancel", "cancel_game", False, True),
            ]
            for idx, (label, action, is_danger, is_accent) in enumerate(items):
                r = pygame.Rect(box.x + 32, start_y + idx * (btn_h + gap), btn_w, btn_h)
                self._buttons.append((r, action))
                self._draw_button(surf, r, label, mouse_pos, danger=is_danger, accent=is_accent)

        elif self.view == "my_menu":
            title = self._font_title.render("MY MENU", True, (238, 192, 78))
            surf.blit(title, title.get_rect(centerx=box.centerx, top=box.y + 18))

            lines = [
                "Aktivna sesija je pauzirana.",
                "Izaberi Restart, Settings, povratak na glavni meni ili Cancel.",
            ]
            for i, line in enumerate(lines):
                ls = self._font_body.render(line, True, (205, 212, 224))
                surf.blit(ls, ls.get_rect(centerx=box.centerx, top=box.y + 76 + i * 28))

            back_r = pygame.Rect(box.centerx - 95, box.bottom - 68, 190, 44)
            self._buttons.append((back_r, "back_root"))
            self._draw_button(surf, back_r, "Back", mouse_pos)

        elif self.view == "settings":
            title = self._font_title.render("SETTINGS", True, (238, 192, 78))
            surf.blit(title, title.get_rect(centerx=box.centerx, top=box.y + 18))

            if self.settings is None:
                info = self._font_body.render(
                    "Podešavanja kamere i prikaza spremna za povezivanje.",
                    True,
                    (205, 212, 224),
                )
                surf.blit(info, info.get_rect(centerx=box.centerx, top=box.y + 84))
            else:
                y_pos = box.y + 74
                for k, v in list(vars(self.settings).items())[:4]:
                    ls = self._font_body.render(f"{k}: {v}", True, (205, 212, 224))
                    surf.blit(ls, (box.x + 28, y_pos))
                    y_pos += 28

            back_r = pygame.Rect(box.centerx - 95, box.bottom - 68, 190, 44)
            self._buttons.append((back_r, "back_root"))
            self._draw_button(surf, back_r, "Back", mouse_pos)

        elif self.view == "confirm":
            title = self._font_title.render("ARE YOU SURE?", True, (245, 115, 105))
            surf.blit(title, title.get_rect(centerx=box.centerx, top=box.y + 24))

            if self.confirm_target == "restart":
                msg = "Da li želiš da restartuješ trenutnu partiju?"
            else:
                msg = "Da li želiš da izađeš iz programa?"

            sub = self._font_body.render(msg, True, (215, 220, 230))
            surf.blit(sub, sub.get_rect(centerx=box.centerx, top=box.y + 78))

            btn_w = 130
            btn_h = 46
            yes_r = pygame.Rect(box.centerx - btn_w - 14, box.bottom - 76, btn_w, btn_h)
            no_r = pygame.Rect(box.centerx + 14, box.bottom - 76, btn_w, btn_h)

            self._buttons.append((yes_r, "confirm_yes"))
            self._buttons.append((no_r, "confirm_no"))

            self._draw_button(surf, yes_r, "Yes", mouse_pos, danger=True)
            self._draw_button(surf, no_r, "No", mouse_pos, accent=True)

        return surf

    def handle_event(self, event):
        """Vraća 'resume', 'restart_game', 'back_to_start_menu', 'exit_program' ili None."""
        if not self.is_open:
            return None

        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            if self.view == "root":
                self.close()
                return "resume"
            self.confirm_target = None
            self.view = "root"
            return None

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            pos = event.pos
            for rect, action in reversed(self._buttons):
                if rect.collidepoint(pos):
                    if action == "open_my_menu":
                        self.view = "my_menu"
                        return None
                    elif action == "ask_restart":
                        self.confirm_target = "restart"
                        self.view = "confirm"
                        return None
                    elif action == "open_settings":
                        self.view = "settings"
                        return None
                    elif action == "back_root":
                        self.view = "root"
                        return None
                    elif action == "back_to_start_menu":
                        self.close()
                        return "back_to_start_menu"
                    elif action == "ask_exit":
                        self.confirm_target = "exit"
                        self.view = "confirm"
                        return None
                    elif action == "confirm_yes":
                        target = self.confirm_target
                        self.confirm_target = None
                        if target == "restart":
                            self.close()
                            return "restart_game"
                        if target == "exit":
                            return "exit_program"
                        return None
                    elif action == "confirm_no":
                        self.confirm_target = None
                        self.view = "root"
                        return None
                    elif action == "cancel_game":
                        self.close()
                        return "resume"
            return None

        return None

    def render(self, width, height):
        if not self.is_open:
            return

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