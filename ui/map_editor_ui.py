from __future__ import annotations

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

from world.doodads import DEFAULT_DOODAD_ID, DOODAD_IDS, get_doodad_spec
from world.factions import get_slot_spec, slot_color_255

EDITOR_TABS = (
    ("units_buildings", "Units & Buildings"),
    ("doodads", "Doodads"),
    ("terrain", "Terrain"),
)


class MapEditorUI:
    """WC3-style overlay za Map Editor: header + Menu i donja paleta podeljena na podmenije."""

    def __init__(self):
        self.menu_open: bool = False
        self.confirm_exit_unsaved: bool = False
        self.erase_mode: bool = False
        self.active_tab: str = "units_buildings"
        self.terrain_brush: str = "raise"

        self._font_title = None
        self._font_btn = None
        self._font_small = None
        self._tex_id = None

        self._top_bar_rect = pygame.Rect(0, 0, 0, 40)
        self._bottom_bar_rect = pygame.Rect(0, 0, 0, 118)
        self._buttons: list[tuple[pygame.Rect, str]] = []

    def _ensure_fonts(self):
        if self._font_btn is None:
            pygame.font.init()
            self._font_title = pygame.font.SysFont("segoeui", 16, bold=True)
            self._font_btn = pygame.font.SysFont("segoeui", 14, bold=True)
            self._font_small = pygame.font.SysFont("segoeui", 13)

    def reset_overlays(self):
        self.menu_open = False
        self.confirm_exit_unsaved = False

    def is_point_over_ui(self, pos: tuple[int, int]) -> bool:
        if self.menu_open or self.confirm_exit_unsaved:
            return True
        if self._top_bar_rect.collidepoint(pos) or self._bottom_bar_rect.collidepoint(pos):
            return True
        return False

    def _draw_btn(
        self,
        surf,
        rect,
        label,
        mouse_pos,
        active=False,
        accent=False,
        danger=False,
        text_offset_x: int = 0,
    ):
        hovered = rect.collidepoint(mouse_pos)
        if danger:
            bg = (115, 36, 36, 245) if hovered else (82, 26, 26, 235)
            border = (235, 110, 110, 255)
        elif active:
            bg = (82, 62, 24, 248)
            border = (242, 192, 68, 255)
        elif hovered:
            bg = (54, 62, 76, 245)
            border = (225, 180, 72, 255)
        elif accent:
            bg = (38, 76, 52, 240)
            border = (115, 210, 140, 255)
        else:
            bg = (28, 32, 40, 238)
            border = (108, 118, 136, 255)

        pygame.draw.rect(surf, bg, rect, border_radius=5)
        pygame.draw.rect(surf, border, rect, width=2 if (active or hovered) else 1, border_radius=5)

        txt = self._font_btn.render(label, True, (244, 238, 222))
        center = (rect.centerx + text_offset_x, rect.centery)
        surf.blit(txt, txt.get_rect(center=center))

    def _draw_tab_bar(self, surf, pal_y: int, mouse_pos: tuple[int, int]):
        x_cur = 12
        tab_y = pal_y + 8
        tab_w, tab_h = 148, 26
        for tab_key, tab_label in EDITOR_TABS:
            r = pygame.Rect(x_cur, tab_y, tab_w, tab_h)
            self._buttons.append((r, f"tab:{tab_key}"))
            self._draw_btn(surf, r, tab_label, mouse_pos, active=(self.active_tab == tab_key))
            x_cur += tab_w + 8

    def _draw_shared_modifiers(self, surf, y_pos: int, editor, mouse_pos: tuple[int, int]):
        erase_rect = pygame.Rect(12, y_pos, 112, 30)
        self._buttons.append((erase_rect, "toggle_erase"))
        self._draw_btn(surf, erase_rect, "Erase Mode", mouse_pos, active=self.erase_mode, danger=self.erase_mode)

        snap_label = f"Snap: {editor.snap_step:g}" if editor.snap_step > 0 else "Snap: OFF"
        snap_rect = pygame.Rect(132, y_pos, 110, 30)
        self._buttons.append((snap_rect, "cycle_snap"))
        self._draw_btn(surf, snap_rect, snap_label, mouse_pos)

        orient = getattr(editor, "wall_orientation", "horizontal")
        orient_label = "Dir: Vert [R]" if orient == "vertical" else "Dir: Horiz [R]"
        orient_rect = pygame.Rect(250, y_pos, 122, 30)
        self._buttons.append((orient_rect, "toggle_wall_orientation"))
        self._draw_btn(surf, orient_rect, orient_label, mouse_pos)

    def _draw_units_buildings_tab(self, surf, content_y: int, editor, mouse_pos: tuple[int, int]):
        tools = (
            ("farm", "1. Farm"),
            ("turret", "2. Turret"),
            ("creep", "3. Creep"),
            ("hero", "4. Hero"),
            ("wall", "5. Wall"),
            ("gate", "6. Gate"),
        )
        x_cur = 12
        btn_w, btn_h = 92, 30
        for tool_key, label in tools:
            r = pygame.Rect(x_cur, content_y, btn_w, btn_h)
            self._buttons.append((r, f"tool:{tool_key}"))
            is_act = (not self.erase_mode) and (editor.tool == tool_key)
            self._draw_btn(surf, r, label, mouse_pos, active=is_act)
            x_cur += btn_w + 6

        spec = get_slot_spec(getattr(editor, "slot_id", "p1"))
        slot_rect = pygame.Rect(x_cur + 4, content_y, 154, 30)
        self._buttons.append((slot_rect, "cycle_slot"))
        self._draw_btn(surf, slot_rect, f"{spec.short_label} • T{spec.default_team}", mouse_pos, text_offset_x=10)
        swatch = pygame.Rect(slot_rect.x + 8, slot_rect.y + 7, 16, 16)
        pygame.draw.rect(surf, slot_color_255(spec.slot_id), swatch, border_radius=3)
        pygame.draw.rect(surf, (235, 235, 235), swatch, width=1, border_radius=3)

        self._draw_shared_modifiers(surf, content_y + 36, editor, mouse_pos)

    def _draw_doodads_tab(self, surf, content_y: int, editor, mouse_pos: tuple[int, int]):
        cur_doodad_id = getattr(editor, "doodad_id", DEFAULT_DOODAD_ID)
        x_cur = 12
        btn_w, btn_h = 116, 30
        for d_id in DOODAD_IDS:
            d_spec = get_doodad_spec(d_id)
            r = pygame.Rect(x_cur, content_y, btn_w, btn_h)
            self._buttons.append((r, f"select_doodad:{d_id}"))
            is_act = (not self.erase_mode) and (editor.tool == "doodad") and (cur_doodad_id == d_id)
            self._draw_btn(surf, r, d_spec.label, mouse_pos, active=is_act)
            x_cur += btn_w + 6

        self._draw_shared_modifiers(surf, content_y + 36, editor, mouse_pos)
        active_spec = get_doodad_spec(cur_doodad_id)
        info_txt = self._font_small.render(
            f"Izabrano: {active_spec.label} ({active_spec.category})",
            True,
            (185, 195, 212),
        )
        surf.blit(info_txt, (382, content_y + 43))

    def _draw_terrain_tab(self, surf, content_y: int, editor, mouse_pos: tuple[int, int]):
        brushes = (
            ("raise", "Raise"),
            ("lower", "Lower"),
            ("flatten", "Flatten"),
        )
        x_cur = 12
        for b_key, b_label in brushes:
            r = pygame.Rect(x_cur, content_y, 108, 30)
            self._buttons.append((r, f"terrain_brush:{b_key}"))
            self._draw_btn(surf, r, b_label, mouse_pos, active=(self.terrain_brush == b_key))
            x_cur += 116

        info_txt = self._font_small.render(
            "Topologija terena: spremno za povezivanje sa elevacijom mape (LMB/RMB četkice)",
            True,
            (185, 195, 212),
        )
        surf.blit(info_txt, (12, content_y + 43))

    def _build_surface(self, width: int, height: int, editor, mouse_pos: tuple[int, int]):
        self._ensure_fonts()
        self._buttons = []

        surf = pygame.Surface((width, height), pygame.SRCALPHA)

        top_h = 40
        self._top_bar_rect = pygame.Rect(0, 0, width, top_h)
        pygame.draw.rect(surf, (18, 21, 28, 245), self._top_bar_rect)
        pygame.draw.line(surf, (150, 115, 45, 255), (0, top_h - 1), (width, top_h - 1), 2)

        menu_btn_rect = pygame.Rect(10, 6, 86, 28)
        self._buttons.append((menu_btn_rect, "toggle_menu"))
        self._draw_btn(surf, menu_btn_rect, "Menu", mouse_pos, active=self.menu_open)

        dirty_mark = " *" if getattr(editor, "is_dirty", False) else ""
        map_label = f"Map: {editor.map_path.name}{dirty_mark}   |   Entities: {len(editor.entities)}"
        map_surf = self._font_title.render(map_label, True, (238, 194, 78))
        surf.blit(map_surf, (112, 10))

        status_txt = getattr(editor, "status_message", "") or "LMB: Place | RMB: Erase | WASD/Arrows: Camera"
        st_surf = self._font_small.render(status_txt, True, (185, 195, 212))
        st_rect = st_surf.get_rect(midright=(width - 14, top_h // 2))
        if st_rect.left > map_surf.get_rect(topleft=(112, 10)).right + 16:
            surf.blit(st_surf, st_rect)

        pal_h = 118
        pal_y = height - pal_h
        self._bottom_bar_rect = pygame.Rect(0, pal_y, width, pal_h)
        pygame.draw.rect(surf, (18, 21, 28, 246), self._bottom_bar_rect)
        pygame.draw.line(surf, (150, 115, 45, 255), (0, pal_y), (width, pal_y), 2)

        self._draw_tab_bar(surf, pal_y, mouse_pos)

        content_y = pal_y + 42
        if self.active_tab == "doodads":
            self._draw_doodads_tab(surf, content_y, editor, mouse_pos)
        elif self.active_tab == "terrain":
            self._draw_terrain_tab(surf, content_y, editor, mouse_pos)
        else:
            self._draw_units_buildings_tab(surf, content_y, editor, mouse_pos)

        right_x = width - 252
        save_rect = pygame.Rect(right_x, pal_y + 12, 114, 34)
        play_rect = pygame.Rect(right_x + 122, pal_y + 12, 118, 34)
        self._buttons.append((save_rect, "save_map"))
        self._buttons.append((play_rect, "play_test"))
        self._draw_btn(surf, save_rect, "Save (Ctrl+S)", mouse_pos, accent=True)
        self._draw_btn(surf, play_rect, "Play Test (F9)", mouse_pos, active=True)

        hint_surf = self._font_small.render(
            "TAB: Next Tool  |  T: Slot  |  R: Dir  |  RMB / Del: Remove",
            True,
            (155, 165, 182),
        )
        surf.blit(hint_surf, (right_x, pal_y + 56))

        if self.menu_open and not self.confirm_exit_unsaved:
            drop_w, drop_h = 210, 96
            drop_rect = pygame.Rect(10, top_h + 2, drop_w, drop_h)
            pygame.draw.rect(surf, (24, 28, 36, 250), drop_rect, border_radius=6)
            pygame.draw.rect(surf, (215, 168, 62, 255), drop_rect, width=2, border_radius=6)

            save_m_rect = pygame.Rect(drop_rect.x + 12, drop_rect.y + 12, drop_w - 24, 32)
            exit_m_rect = pygame.Rect(drop_rect.x + 12, drop_rect.y + 52, drop_w - 24, 32)
            self._buttons.append((save_m_rect, "menu_save"))
            self._buttons.append((exit_m_rect, "menu_exit"))
            self._draw_btn(surf, save_m_rect, "Save", mouse_pos, accent=True)
            self._draw_btn(surf, exit_m_rect, "Exit", mouse_pos, danger=True)

        if self.confirm_exit_unsaved:
            dim = pygame.Surface((width, height), pygame.SRCALPHA)
            dim.fill((0, 0, 0, 155))
            surf.blit(dim, (0, 0))

            box_w, box_h = 410, 165
            box = pygame.Rect((width - box_w) // 2, (height - box_h) // 2, box_w, box_h)
            pygame.draw.rect(surf, (26, 30, 38, 252), box, border_radius=8)
            pygame.draw.rect(surf, (225, 175, 65, 255), box, width=2, border_radius=8)

            q_title = self._font_title.render("Unsaved Changes", True, (242, 196, 76))
            q_body = self._font_btn.render("Exit without saving?", True, (238, 235, 226))
            surf.blit(q_title, (box.x + 22, box.y + 18))
            surf.blit(q_body, (box.x + 22, box.y + 54))

            yes_rect = pygame.Rect(box.x + 22, box.bottom - 52, 168, 36)
            no_rect = pygame.Rect(box.right - 190, box.bottom - 52, 168, 36)
            self._buttons.append((yes_rect, "confirm_exit_yes"))
            self._buttons.append((no_rect, "confirm_exit_no"))
            self._draw_btn(surf, yes_rect, "Yes", mouse_pos, danger=True)
            self._draw_btn(surf, no_rect, "No", mouse_pos, accent=True)

        return surf

    def handle_event(self, event: pygame.event.Event, editor) -> dict:
        """
        Obrađuje UI događaje editora.
        Vraća dict:
          {"consumed": bool, "action": None | "save" | "play_test" | "exit_editor"}
        """
        if self.confirm_exit_unsaved:
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self.confirm_exit_unsaved = False
                    return {"consumed": True, "action": None}
                if event.key == pygame.K_RETURN:
                    self.confirm_exit_unsaved = False
                    self.menu_open = False
                    return {"consumed": True, "action": "exit_editor"}
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                for rect, act in reversed(self._buttons):
                    if rect.collidepoint(event.pos):
                        if act == "confirm_exit_yes":
                            self.confirm_exit_unsaved = False
                            self.menu_open = False
                            return {"consumed": True, "action": "exit_editor"}
                        if act == "confirm_exit_no":
                            self.confirm_exit_unsaved = False
                            return {"consumed": True, "action": None}
                return {"consumed": True, "action": None}
            if event.type == pygame.MOUSEMOTION:
                return {"consumed": False, "action": None}
            return {"consumed": True, "action": None}

        if self.menu_open:
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                self.menu_open = False
                return {"consumed": True, "action": None}
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                for rect, act in reversed(self._buttons):
                    if rect.collidepoint(event.pos):
                        if act == "toggle_menu":
                            self.menu_open = False
                            return {"consumed": True, "action": None}
                        if act == "menu_save":
                            self.menu_open = False
                            return {"consumed": True, "action": "save"}
                        if act == "menu_exit":
                            if getattr(editor, "is_dirty", False):
                                self.confirm_exit_unsaved = True
                                return {"consumed": True, "action": None}
                            self.menu_open = False
                            return {"consumed": True, "action": "exit_editor"}
                was_over_bar = self._top_bar_rect.collidepoint(event.pos)
                self.menu_open = False
                return {"consumed": was_over_bar, "action": None}

        if event.type == pygame.MOUSEBUTTONDOWN and event.button in (1, 3):
            if self._top_bar_rect.collidepoint(event.pos) or self._bottom_bar_rect.collidepoint(event.pos):
                for rect, act in reversed(self._buttons):
                    if rect.collidepoint(event.pos):
                        if act == "toggle_menu" and event.button == 1:
                            self.menu_open = not self.menu_open
                            return {"consumed": True, "action": None}
                        if act.startswith("tab:") and event.button == 1:
                            self.active_tab = act.split(":", 1)[1]
                            if self.active_tab == "doodads":
                                self.erase_mode = False
                                editor.tool = "doodad"
                                d_spec = get_doodad_spec(getattr(editor, "doodad_id", DEFAULT_DOODAD_ID))
                                editor.status_message = f"Doodads: {d_spec.label}"
                            elif self.active_tab == "units_buildings" and editor.tool == "doodad":
                                editor.tool = "farm"
                                editor.status_message = "Alat: farm"
                            return {"consumed": True, "action": None}
                        if act.startswith("tool:") and event.button == 1:
                            self.erase_mode = False
                            editor.tool = act.split(":", 1)[1]
                            editor.status_message = f"Alat: {editor.tool}"
                            return {"consumed": True, "action": None}
                        if act.startswith("select_doodad:") and event.button == 1:
                            self.erase_mode = False
                            d_id = act.split(":", 1)[1]
                            if hasattr(editor, "set_doodad"):
                                editor.set_doodad(d_id)
                            else:
                                editor.doodad_id = d_id
                                editor.tool = "doodad"
                            return {"consumed": True, "action": None}
                        if act.startswith("terrain_brush:") and event.button == 1:
                            self.terrain_brush = act.split(":", 1)[1]
                            editor.status_message = f"Terrain četkica: {self.terrain_brush}"
                            return {"consumed": True, "action": None}
                        if act.startswith("terrain_ground:") and event.button == 1:
                            g_id = act.split(":", 1)[1]
                            editor.terrain_ground_type = g_id
                            editor.terrain_brush_mode = "paint_ground"
                            self.terrain_brush = g_id
                            editor.status_message = f"Podloga: {g_id}"
                            return {"consumed": True, "action": None}
                        if act.startswith("terrain_mode:") and event.button == 1:
                            m_id = act.split(":", 1)[1]
                            editor.terrain_brush_mode = m_id
                            self.terrain_brush = m_id
                            editor.status_message = f"Režim terena: {m_id}"
                            return {"consumed": True, "action": None}
                        if act == "cycle_terrain_radius" and event.button in (1, 3):
                            step = 1 if event.button == 1 else -1
                            if hasattr(editor, "cycle_terrain_brush_radius"):
                                try:
                                    editor.cycle_terrain_brush_radius(step=step)
                                except TypeError:
                                    editor.cycle_terrain_brush_radius()
                            else:
                                radii = (0.5, 1.0, 2.0, 3.0, 5.0)
                                cur = float(getattr(editor, "terrain_brush_radius", 1.0))
                                idx = radii.index(cur) if cur in radii else 1
                                editor.terrain_brush_radius = radii[(idx + step) % len(radii)]
                                editor.status_message = f"Radijus četkice: {editor.terrain_brush_radius:g}"
                            return {"consumed": True, "action": None}
                        if act == "cycle_slot":
                            step = 1 if event.button == 1 else -1
                            if hasattr(editor, "cycle_slot"):
                                editor.cycle_slot(step=step)
                            elif hasattr(editor, "toggle_team"):
                                editor.toggle_team()
                            return {"consumed": True, "action": None}
                        if act == "toggle_wall_orientation" and event.button == 1:
                            if hasattr(editor, "toggle_wall_orientation"):
                                editor.toggle_wall_orientation()
                            return {"consumed": True, "action": None}
                        if act == "toggle_erase" and event.button == 1:
                            self.erase_mode = not self.erase_mode
                            editor.status_message = (
                                "Režim brisanja: UKLJUČEN" if self.erase_mode else f"Alat: {editor.tool}"
                            )
                            return {"consumed": True, "action": None}
                        if act == "cycle_snap" and event.button == 1:
                            steps = (1.0, 0.5, 0.0)
                            cur = getattr(editor, "snap_step", 1.0)
                            nxt = steps[(steps.index(cur) + 1) % len(steps)] if cur in steps else 1.0
                            editor.snap_step = nxt
                            editor.status_message = f"Snap: {nxt:g}" if nxt > 0 else "Snap: ISKLJUČEN"
                            return {"consumed": True, "action": None}
                        if act == "save_map" and event.button == 1:
                            return {"consumed": True, "action": "save"}
                        if act == "play_test" and event.button == 1:
                            return {"consumed": True, "action": "play_test"}
                return {"consumed": True, "action": None}

        return {"consumed": False, "action": None}
    
    def render(self, width: int, height: int, editor):
        mouse_pos = pygame.mouse.get_pos()
        surf = self._build_surface(width, height, editor, mouse_pos)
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

    def _draw_terrain_tab(self, surf, content_y: int, editor, mouse_pos: tuple[int, int]):
        grounds = (
            ("grass", "Grass"),
            ("dirt", "Dirt"),
            ("rock", "Rock"),
            ("zombie_sludge", "Sludge"),
        )
        cur_mode = getattr(editor, "terrain_brush_mode", "paint_ground")
        cur_ground = getattr(editor, "terrain_ground_type", "grass")
        cur_radius = float(getattr(editor, "terrain_brush_radius", 1.0))

        x_cur = 12
        for g_key, g_label in grounds:
            r = pygame.Rect(x_cur, content_y, 88, 30)
            self._buttons.append((r, f"terrain_ground:{g_key}"))
            is_act = (cur_mode == "paint_ground") and (cur_ground == g_key)
            self._draw_btn(surf, r, g_label, mouse_pos, active=is_act)
            x_cur += 94

        for m_key, m_label in (("raise_height", "Raise +"), ("lower_height", "Lower -")):
            r = pygame.Rect(x_cur + 4, content_y, 86, 30)
            self._buttons.append((r, f"terrain_mode:{m_key}"))
            self._draw_btn(surf, r, m_label, mouse_pos, active=(cur_mode == m_key))
            x_cur += 92

        water_add_rect = pygame.Rect(x_cur + 6, content_y, 82, 30)
        self._buttons.append((water_add_rect, "terrain_mode:paint_water"))
        self._draw_btn(surf, water_add_rect, "Water +", mouse_pos, active=(cur_mode == "paint_water"))

        water_del_rect = pygame.Rect(x_cur + 94, content_y, 82, 30)
        self._buttons.append((water_del_rect, "terrain_mode:erase_water"))
        self._draw_btn(
            surf,
            water_del_rect,
            "Water -",
            mouse_pos,
            active=(cur_mode == "erase_water"),
            danger=(cur_mode == "erase_water"),
        )

        rad_rect = pygame.Rect(12, content_y + 36, 126, 30)
        self._buttons.append((rad_rect, "cycle_terrain_radius"))
        self._draw_btn(surf, rad_rect, f"Radius: {cur_radius:g}", mouse_pos)

        info_txt = self._font_small.render(
            "LMB / Drag: Teren / Visina / Voda | RMB: Spuštanje / Brisanje vode",
            True,
            (185, 195, 212),
        )
        surf.blit(info_txt, (148, content_y + 43))
        grounds = (
            ("grass", "Grass"),
            ("dirt", "Dirt"),
            ("rock", "Rock"),
            ("zombie_sludge", "Sludge"),
        )
        cur_mode = getattr(editor, "terrain_brush_mode", "paint_ground")
        cur_ground = getattr(editor, "terrain_ground_type", "grass")
        cur_radius = getattr(editor, "terrain_brush_radius", 1)

        x_cur = 12
        for g_key, g_label in grounds:
            r = pygame.Rect(x_cur, content_y, 88, 30)
            self._buttons.append((r, f"terrain_ground:{g_key}"))
            is_act = (cur_mode == "paint_ground") and (cur_ground == g_key)
            self._draw_btn(surf, r, g_label, mouse_pos, active=is_act)
            x_cur += 94

        for m_key, m_label in (("raise_height", "Raise +"), ("lower_height", "Lower -")):
            r = pygame.Rect(x_cur + 4, content_y, 86, 30)
            self._buttons.append((r, f"terrain_mode:{m_key}"))
            self._draw_btn(surf, r, m_label, mouse_pos, active=(cur_mode == m_key))
            x_cur += 92

        water_add_rect = pygame.Rect(x_cur + 6, content_y, 82, 30)
        self._buttons.append((water_add_rect, "terrain_mode:paint_water"))
        self._draw_btn(surf, water_add_rect, "Water +", mouse_pos, active=(cur_mode == "paint_water"))

        water_del_rect = pygame.Rect(x_cur + 94, content_y, 82, 30)
        self._buttons.append((water_del_rect, "terrain_mode:erase_water"))
        self._draw_btn(
            surf,
            water_del_rect,
            "Water -",
            mouse_pos,
            active=(cur_mode == "erase_water"),
            danger=(cur_mode == "erase_water"),
        )

        rad_rect = pygame.Rect(12, content_y + 36, 126, 30)
        self._buttons.append((rad_rect, "cycle_terrain_radius"))
        self._draw_btn(surf, rad_rect, f"Radius: {cur_radius}", mouse_pos)

        info_txt = self._font_small.render(
            "LMB / Drag: Teren / Visina / Voda | RMB: Spuštanje / Brisanje vode",
            True,
            (185, 195, 212),
        )
        surf.blit(info_txt, (148, content_y + 43))