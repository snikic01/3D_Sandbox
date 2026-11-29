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


class TopHeader:
    """Mali header skroz u gornjem levom uglu sa dugmetom Menu."""

    def __init__(self):
        self._font = None
        self._tex_id = None
        self.menu_button_rect = None

    def _ensure_font(self):
        if self._font is None:
            pygame.font.init()
            self._font = pygame.font.SysFont("segoeui", 16, bold=True)

    def _render_surface(self, width, height, mouse_pos):
        self._ensure_font()
        surf = pygame.Surface((width, height), pygame.SRCALPHA)

        # Header skroz u gornjem levom uglu
        bar_x, bar_y = 10, 10
        btn_w, btn_h = 84, 30
        self.menu_button_rect = pygame.Rect(bar_x, bar_y, btn_w, btn_h)

        hovered = self.menu_button_rect.collidepoint(mouse_pos)
        bg = (56, 62, 74, 240) if hovered else (24, 28, 36, 225)
        border = (232, 184, 72, 255) if hovered else (130, 110, 62, 255)

        pygame.draw.rect(surf, bg, self.menu_button_rect, border_radius=5)
        pygame.draw.rect(surf, border, self.menu_button_rect, width=2, border_radius=5)

        txt = self._font.render("Menu", True, (244, 238, 222))
        surf.blit(txt, txt.get_rect(center=self.menu_button_rect.center))
        return surf

    def render(self, width, height):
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