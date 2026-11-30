from __future__ import annotations

import math
import time
from typing import Any

import numpy as np
import pygame
from OpenGL.GL import (
    GL_BLEND,
    GL_COMPILE,
    GL_LINE_LOOP,
    GL_LINEAR,
    GL_MODULATE,
    GL_ONE_MINUS_SRC_ALPHA,
    GL_QUADS,
    GL_REPEAT,
    GL_RGBA,
    GL_SRC_ALPHA,
    GL_TEXTURE_2D,
    GL_TEXTURE_ENV,
    GL_TEXTURE_ENV_MODE,
    GL_TEXTURE_MAG_FILTER,
    GL_TEXTURE_MIN_FILTER,
    GL_TEXTURE_WRAP_S,
    GL_TEXTURE_WRAP_T,
    GL_UNSIGNED_BYTE,
    glBegin,
    glBindTexture,
    glBlendFunc,
    glCallList,
    glColor3f,
    glColor4f,
    glDeleteLists,
    glDeleteTextures,
    glDisable,
    glEnable,
    glEnd,
    glEndList,
    glGenLists,
    glGenTextures,
    glLineWidth,
    glNewList,
    glNormal3f,
    glTexCoord2f,
    glTexEnvi,
    glTexImage2D,
    glTexParameteri,
    glVertex3f,
)

GROUND_TYPES: tuple[str, ...] = ("grass", "dirt", "rock", "zombie_sludge")
GROUND_LABELS: dict[str, str] = {
    "grass": "Grass",
    "dirt": "Dirt",
    "rock": "Rock",
    "zombie_sludge": "Zombie Sludge",
}

_GROUND_BASE_RGB: dict[str, tuple[int, int, int]] = {
    "grass": (72, 138, 62),
    "dirt": (138, 102, 66),
    "rock": (112, 116, 124),
    "zombie_sludge": (78, 118, 48),
}


def _tileable_value_noise(size: int, period: int, rng: np.random.Generator) -> np.ndarray:
    """Pravi glatku, periodičnu (tileable) 2D vrednosnu mapu šuma u opsegu [0, 1]."""
    grid = rng.random((period, period), dtype=np.float32)
    coords = np.linspace(0.0, float(period), size, endpoint=False, dtype=np.float32)
    x0 = np.floor(coords).astype(np.int32) % period
    y0 = np.floor(coords).astype(np.int32) % period
    x1 = (x0 + 1) % period
    y1 = (y0 + 1) % period

    fx = coords - np.floor(coords)
    fy = coords - np.floor(coords)
    # Smoothstep interpolacija
    sx = fx * fx * (3.0 - 2.0 * fx)
    sy = fy * fy * (3.0 - 2.0 * fy)

    sx_2d = sx[None, :]
    sy_2d = sy[:, None]

    n00 = grid[np.ix_(y0, x0)]
    n10 = grid[np.ix_(y0, x1)]
    n01 = grid[np.ix_(y1, x0)]
    n11 = grid[np.ix_(y1, x1)]

    top = n00 * (1.0 - sx_2d) + n10 * sx_2d
    bot = n01 * (1.0 - sx_2d) + n11 * sx_2d
    return top * (1.0 - sy_2d) + bot * sy_2d


def _make_procedural_texture(ground_type: str, size: int = 256) -> pygame.Surface:
    """Pravi detaljnu, tileable teksturu za podlogu u numpy-ju."""
    seed = sum((idx + 1) * ord(ch) for idx, ch in enumerate(ground_type)) + 1337
    rng = np.random.default_rng(seed)

    # Višeslojni šum (različite frekvencije za prirodan reljef teksture)
    n_coarse = _tileable_value_noise(size, 8, rng)
    n_medium = _tileable_value_noise(size, 24, rng)
    n_fine = _tileable_value_noise(size, 64, rng)
    n_grain = rng.random((size, size), dtype=np.float32)

    fbm = 0.50 * n_coarse + 0.30 * n_medium + 0.14 * n_fine + 0.06 * n_grain
    centered = (fbm - 0.5) * 2.0  # [-1, 1]

    base_r, base_g, base_b = _GROUND_BASE_RGB.get(ground_type, (90, 120, 80))
    r = base_r + centered * 34.0
    g = base_g + centered * 34.0
    b = base_b + centered * 34.0

    if ground_type == "grass":
        # Suptilne vlati i mrlje različitih nijansi trave
        patches = (_tileable_value_noise(size, 12, rng) - 0.5) * 28.0
        r += patches * 0.55 - centered * 6.0
        g += patches * 1.15 + centered * 10.0
        b += patches * 0.40 - centered * 5.0
    elif ground_type == "dirt":
        # Zemlja sa kamenčićima i toplijom teksturom
        pebbles = np.clip((n_fine - 0.68) * 3.2, 0.0, 1.0)
        r += centered * 12.0 + pebbles * 26.0
        g += centered * 8.0 + pebbles * 18.0
        b += centered * 4.0 + pebbles * 10.0
    elif ground_type == "rock":
        # Izraženi stenski slojevi i pukotine
        strata = np.sin((np.arange(size)[:, None] / float(size)) * math.pi * 10.0 + n_medium * 4.5)
        cracks = np.clip(1.0 - np.abs(n_medium - 0.5) * 18.0, 0.0, 1.0)
        shade_delta = centered * 28.0 + strata * 14.0 - cracks * 38.0
        r += shade_delta
        g += shade_delta + 2.0
        b += shade_delta + 5.0
    else:  # zombie_sludge
        # Toksični mulj sa svetlijim/tamnijim "mehurićima" i prstenovima
        bubbles = np.clip((n_medium - 0.62) * 2.8, 0.0, 1.0)
        rings = np.sin(bubbles * math.pi * 2.0) * 18.0
        r += centered * 14.0 - bubbles * 14.0 + rings * 0.4
        g += centered * 24.0 + bubbles * 28.0 + rings
        b += centered * 8.0 - bubbles * 10.0

    rgba = np.empty((size, size, 4), dtype=np.uint8)
    rgba[..., 0] = np.clip(r, 0, 255).astype(np.uint8)
    rgba[..., 1] = np.clip(g, 0, 255).astype(np.uint8)
    rgba[..., 2] = np.clip(b, 0, 255).astype(np.uint8)
    rgba[..., 3] = 255

    surf = pygame.image.frombuffer(rgba.tobytes(), (size, size), "RGBA").copy()

    # Dodatni sitni potezi za još oštriji karakter podloge
    for i in range(260):
        h1 = ((seed * 1103515245 + i * 12345) >> 16) & 0xFFFF
        h2 = ((seed * 214013 + i * 2531011) >> 16) & 0xFFFF
        px = h1 % size
        py = h2 % size
        delta = ((h1 ^ h2) % 25) - 12

        if ground_type == "grass":
            pygame.draw.line(
                surf,
                (
                    max(0, min(255, base_r + delta // 2)),
                    max(0, min(255, base_g + delta + 6)),
                    max(0, min(255, base_b + delta // 3)),
                ),
                (px, py),
                (px + (delta % 3) - 1, py - 4),
                1,
            )
        elif ground_type == "rock":
            s = max(0, min(255, base_r + delta * 2))
            pygame.draw.line(surf, (s, s + 2, min(255, s + 5)), (px, py), (px + 4, py + 2), 1)
        elif ground_type == "zombie_sludge":
            pygame.draw.circle(
                surf,
                (
                    max(0, min(255, base_r + delta // 2)),
                    max(0, min(255, base_g + delta + 12)),
                    max(0, min(255, max(0, base_b - 8 + delta // 3))),
                ),
                (px, py),
                1 + (i % 2),
            )

    return surf


class TerrainSystem:
    """Drži podatke podloge i vode, grupisanje po tipu podloge (Varijanta B) i OpenGL render."""

    def __init__(
        self,
        width: int = 64,
        depth: int = 64,
        tile_size: float = 2.0,
        default_ground: str = "grass",
        water_level: float = 0.04,
        min_height_shade: float = 0.68,
        max_height_shade: float = 1.26,
    ):
        self.width = max(8, int(width))
        self.depth = max(8, int(depth))
        self.tile_size = float(tile_size) if tile_size > 0 else 2.0
        self.default_ground = default_ground if default_ground in GROUND_TYPES else "grass"
        self.water_level = float(water_level)
        self.min_height_shade = float(min_height_shade)
        self.max_height_shade = float(max_height_shade)
        self.vertex_w = self.width + 1
        self.vertex_d = self.depth + 1
        self.heights: list[float] = [0.0] * (self.vertex_w * self.vertex_d)
        self.height_step: float = 0.35

        total = self.width * self.depth
        self.ground_types: list[str] = [self.default_ground] * total
        self.water: list[int] = [0] * total  # 0 = nema vode, 1 = voda

        self._textures: dict[str, int] = {}
        self._batch_lists: dict[str, int] = {}
        self._water_list: int | None = None
        self._dirty_batches: bool = True
        self._dirty_water: bool = True

    @property
    def origin_x(self) -> float:
        return -(self.width * self.tile_size) * 0.5

    @property
    def origin_z(self) -> float:
        return -(self.depth * self.tile_size) * 0.5

    def from_map_terrain(self, terrain_dict: dict[str, Any] | None):
        """Učitava ground_types, water i heights iz normalizovanog terrain rečnika."""
        t = terrain_dict or {}
        self.width = max(8, int(t.get("width", 64)))
        self.depth = max(8, int(t.get("depth", 64)))
        ts = float(t.get("tile_size", 2.0))
        self.tile_size = ts if ts > 0 else 2.0

        self.vertex_w = self.width + 1
        self.vertex_d = self.depth + 1
        v_total = self.vertex_w * self.vertex_d
        raw_heights = t.get("heights")

        if isinstance(raw_heights, list) and len(raw_heights) == v_total:
            self.heights = [float(h) for h in raw_heights]
        else:
            self.heights = [0.0] * v_total

        dg = str(t.get("default_ground", "grass"))
        self.default_ground = dg if dg in GROUND_TYPES else "grass"
        self.water_level = float(t.get("water_level", 0.04))

        total = self.width * self.depth
        raw_grounds = t.get("ground_types")
        if isinstance(raw_grounds, list) and len(raw_grounds) == total:
            self.ground_types = [g if g in GROUND_TYPES else self.default_ground for g in raw_grounds]
        else:
            self.ground_types = [self.default_ground] * total

        raw_water = t.get("water")
        if isinstance(raw_water, list) and len(raw_water) == total:
            self.water = [1 if int(bool(w)) else 0 for w in raw_water]
        else:
            self.water = [0] * total

        self.mark_all_dirty()

    def to_map_terrain_fields(self) -> dict[str, Any]:
        """Vraća polja koja idu u map_data['terrain']."""
        return {
            "width": self.width,
            "depth": self.depth,
            "tile_size": self.tile_size,
            "default_ground": self.default_ground,
            "water_level": self.water_level,
            "ground_types": list(self.ground_types),
            "water": list(self.water),
            "heights": list(self.heights),
        }

    def mark_all_dirty(self):
        self._dirty_batches = True
        self._dirty_water = True

    def world_to_tile(self, world_x: float, world_z: float) -> tuple[int, int] | None:
        tx = int((float(world_x) - self.origin_x) // self.tile_size)
        tz = int((float(world_z) - self.origin_z) // self.tile_size)
        if 0 <= tx < self.width and 0 <= tz < self.depth:
            return (tx, tz)
        return None

    def get_ground_at_world(self, world_x: float, world_z: float) -> str:
        tile = self.world_to_tile(world_x, world_z)
        if tile is None:
            return self.default_ground
        tx, tz = tile
        return self.ground_types[tz * self.width + tx]

    def has_water_at_world(self, world_x: float, world_z: float) -> bool:
        tile = self.world_to_tile(world_x, world_z)
        if tile is None:
            return False
        tx, tz = tile
        return self.water[tz * self.width + tx] == 1

    def _height_shade_multiplier(self, h: float, min_h: float, max_h: float) -> float:
        """Vraća faktor osvetljenja: tamnije niže, svetlije ka vrhu."""
        span = max_h - min_h
        if span <= 1e-5:
            return 1.0
        t = (float(h) - min_h) / span
        t = max(0.0, min(1.0, t))
        # Blaga kriva da i niži brežuljci i vrhovi budu jasno čitljivi
        curved = t * t * (3.0 - 2.0 * t)
        return self.min_height_shade + curved * (self.max_height_shade - self.min_height_shade)

    def apply_brush(
        self,
        world_x: float,
        world_z: float,
        mode: str,  # "paint_ground" | "paint_water" | "erase_water" | "raise_height" | "lower_height"
        ground_type: str = "grass",
        radius_tiles: int = 1,
    ) -> bool:
        """Primeni četkicu po pločicama ili čvorovima visine u radijusu radius_tiles."""
        center = self.world_to_tile(world_x, world_z)
        if center is None:
            return False

        cx, cz = center
        r = max(0, int(radius_tiles))
        r_sq = r * r
        changed = False

        min_x = max(0, cx - r)
        max_x = min(self.width - 1, cx + r)
        min_z = max(0, cz - r)
        max_z = min(self.depth - 1, cz + r)

        g_val = ground_type if ground_type in GROUND_TYPES else self.default_ground

        if mode in ("raise_height", "lower_height"):
            sign = 1.0 if mode == "raise_height" else -1.0
            vx_c = int(round((float(world_x) - self.origin_x) / self.tile_size))
            vz_c = int(round((float(world_z) - self.origin_z) / self.tile_size))
            min_vx = max(0, vx_c - r)
            max_vx = min(self.vertex_w - 1, vx_c + r)
            min_vz = max(0, vz_c - r)
            max_vz = min(self.vertex_d - 1, vz_c + r)

            for vz in range(min_vz, max_vz + 1):
                dz = vz - vz_c
                for vx in range(min_vx, max_vx + 1):
                    dx = vx - vx_c
                    dist_sq = dx * dx + dz * dz
                    if dist_sq > r_sq:
                        continue
                    falloff = 1.0 - (dist_sq / max(1.0, float(r_sq + 1))) * 0.5
                    v_idx = vz * self.vertex_w + vx
                    self.heights[v_idx] = round(self.heights[v_idx] + sign * self.height_step * falloff, 3)
                    changed = True

            if changed:
                self._dirty_batches = True
                self._dirty_water = True
            return changed

        for tz in range(min_z, max_z + 1):
            dz = tz - cz
            for tx in range(min_x, max_x + 1):
                dx = tx - cx
                if dx * dx + dz * dz > r_sq:
                    continue
                idx = tz * self.width + tx
                if mode == "paint_ground":
                    if self.ground_types[idx] != g_val:
                        self.ground_types[idx] = g_val
                        changed = True
                        self._dirty_batches = True
                elif mode == "paint_water":
                    if self.water[idx] != 1:
                        self.water[idx] = 1
                        changed = True
                        self._dirty_water = True
                elif mode == "erase_water":
                    if self.water[idx] != 0:
                        self.water[idx] = 0
                        changed = True
                        self._dirty_water = True

        return changed

    def _ensure_textures(self):
        if self._textures:
            return
        tex_size = 256
        for g_type in GROUND_TYPES:
            surf = _make_procedural_texture(g_type, size=tex_size)
            rgba = pygame.image.tostring(surf, "RGBA", True)
            tex_id = glGenTextures(1)
            glBindTexture(GL_TEXTURE_2D, tex_id)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_REPEAT)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_REPEAT)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
            glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, tex_size, tex_size, 0, GL_RGBA, GL_UNSIGNED_BYTE, rgba)
            self._textures[g_type] = tex_id

    def _rebuild_ground_batches(self):
        """Varijanta B: grupisanje pločica po tipu podloge u display liste sa gradijentom visine."""
        for dl in self._batch_lists.values():
            if dl:
                glDeleteLists(dl, 1)
        self._batch_lists.clear()

        grouped_indices: dict[str, list[int]] = {g: [] for g in GROUND_TYPES}
        for idx, g_type in enumerate(self.ground_types):
            grouped_indices.setdefault(g_type, []).append(idx)

        ts = self.tile_size
        ox = self.origin_x
        oz = self.origin_z
        vw = self.vertex_w
        uv_scale = 0.5  # Svaka pločica pokriva pola ponavljanja teksture za gušće detalje

        min_h = min(self.heights) if self.heights else 0.0
        max_h = max(self.heights) if self.heights else 0.0

        for g_type, indices in grouped_indices.items():
            if not indices:
                continue
            dl = glGenLists(1)
            glNewList(dl, GL_COMPILE)
            glBegin(GL_QUADS)
            glNormal3f(0.0, 1.0, 0.0)
            for idx in indices:
                tx = idx % self.width
                tz = idx // self.width
                x0 = ox + tx * ts
                x1 = x0 + ts
                z0 = oz + tz * ts
                z1 = z0 + ts

                h00 = self.heights[tz * vw + tx]
                h10 = self.heights[tz * vw + (tx + 1)]
                h11 = self.heights[(tz + 1) * vw + (tx + 1)]
                h01 = self.heights[(tz + 1) * vw + tx]

                u0, u1 = tx * uv_scale, (tx + 1) * uv_scale
                v0, v1 = tz * uv_scale, (tz + 1) * uv_scale

                s01 = self._height_shade_multiplier(h01, min_h, max_h)
                s11 = self._height_shade_multiplier(h11, min_h, max_h)
                s10 = self._height_shade_multiplier(h10, min_h, max_h)
                s00 = self._height_shade_multiplier(h00, min_h, max_h)

                glColor3f(s01, s01, s01)
                glTexCoord2f(u0, v1)
                glVertex3f(x0, h01, z1)

                glColor3f(s11, s11, s11)
                glTexCoord2f(u1, v1)
                glVertex3f(x1, h11, z1)

                glColor3f(s10, s10, s10)
                glTexCoord2f(u1, v0)
                glVertex3f(x1, h10, z0)

                glColor3f(s00, s00, s00)
                glTexCoord2f(u0, v0)
                glVertex3f(x0, h00, z0)
            glEnd()
            glEndList()
            self._batch_lists[g_type] = dl

        self._dirty_batches = False

    def _rebuild_water_batch(self):
        if self._water_list:
            glDeleteLists(self._water_list, 1)
            self._water_list = None

        water_indices = [idx for idx, w in enumerate(self.water) if w == 1]
        if water_indices:
            ts = self.tile_size
            ox = self.origin_x
            oz = self.origin_z
            wy = self.water_level

            dl = glGenLists(1)
            glNewList(dl, GL_COMPILE)
            glBegin(GL_QUADS)
            glNormal3f(0.0, 1.0, 0.0)
            for idx in water_indices:
                tx = idx % self.width
                tz = idx // self.width
                x0 = ox + tx * ts
                x1 = x0 + ts
                z0 = oz + tz * ts
                z1 = z0 + ts

                glTexCoord2f(0.0, 0.0)
                glVertex3f(x0, wy, z1)
                glTexCoord2f(1.0, 0.0)
                glVertex3f(x1, wy, z1)
                glTexCoord2f(1.0, 1.0)
                glVertex3f(x1, wy, z0)
                glTexCoord2f(0.0, 1.0)
                glVertex3f(x0, wy, z0)
            glEnd()
            glEndList()
            self._water_list = dl

        self._dirty_water = False

    def render(self):
        """Iscrtava teksturisane grupe podloge (B varijanta), a zatim sloj vode."""
        self._ensure_textures()
        if self._dirty_batches:
            self._rebuild_ground_batches()
        if self._dirty_water:
            self._rebuild_water_batch()

        glEnable(GL_TEXTURE_2D)
        glTexEnvi(GL_TEXTURE_ENV, GL_TEXTURE_ENV_MODE, GL_MODULATE)
        glColor3f(1.0, 1.0, 1.0)

        for g_type, dl in self._batch_lists.items():
            tex_id = self._textures.get(g_type)
            if tex_id:
                glBindTexture(GL_TEXTURE_2D, tex_id)
            glCallList(dl)

        glDisable(GL_TEXTURE_2D)

        # Sloj vode sa providnošću
        if self._water_list:
            glEnable(GL_BLEND)
            glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
            pulse = 0.04 * math.sin(time.monotonic() * 2.4)
            glColor4f(0.14, 0.46, 0.78, 0.56 + pulse)
            glCallList(self._water_list)
            glDisable(GL_BLEND)

    def draw_brush_preview(
        self,
        world_x: float,
        world_z: float,
        radius_tiles: int = 1,
        mode: str = "paint_ground",
        ground_type: str = "grass",
    ):
        """Crtanje prstena četkice oko pozicije na mapi prilagođenog visini terena."""
        r_world = max(0.5, (radius_tiles + 0.5) * self.tile_size)
        if mode == "paint_water":
            color = (0.25, 0.72, 1.0)
        elif mode == "erase_water":
            color = (0.95, 0.35, 0.35)
        elif mode == "raise_height":
            color = (0.95, 0.85, 0.25)
        elif mode == "lower_height":
            color = (0.35, 0.75, 0.95)
        else:
            rgb = _GROUND_BASE_RGB.get(ground_type, (230, 200, 90))
            color = (
                min(1.0, rgb[0] / 255.0 + 0.25),
                min(1.0, rgb[1] / 255.0 + 0.25),
                min(1.0, rgb[2] / 255.0 + 0.25),
            )

        glDisable(GL_TEXTURE_2D)
        glLineWidth(2.5)
        glColor3f(*color)
        segments = 36
        glBegin(GL_LINE_LOOP)
        for i in range(segments):
            ang = (2.0 * math.pi * i) / segments
            px = float(world_x) + math.cos(ang) * r_world
            pz = float(world_z) + math.sin(ang) * r_world
            py = self.get_height_at_world(px, pz) + 0.06
            glVertex3f(px, py, pz)
        glEnd()
        glLineWidth(1.0)

    def dispose(self):
        for dl in self._batch_lists.values():
            if dl:
                glDeleteLists(dl, 1)
        self._batch_lists.clear()

        if self._water_list:
            glDeleteLists(self._water_list, 1)
            self._water_list = None

        if self._textures:
            glDeleteTextures(list(self._textures.values()))
            self._textures.clear()

    def get_height_at_world(self, world_x: float, world_z: float) -> float:
        fx = (float(world_x) - self.origin_x) / self.tile_size
        fz = (float(world_z) - self.origin_z) / self.tile_size
        x0 = max(0, min(self.width - 1, int(fx)))
        z0 = max(0, min(self.depth - 1, int(fz)))
        tx = max(0.0, min(1.0, fx - x0))
        tz = max(0.0, min(1.0, fz - z0))

        vw = self.vertex_w
        h00 = self.heights[z0 * vw + x0]
        h10 = self.heights[z0 * vw + (x0 + 1)]
        h01 = self.heights[(z0 + 1) * vw + x0]
        h11 = self.heights[(z0 + 1) * vw + (x0 + 1)]

        h0 = h00 * (1.0 - tx) + h10 * tx
        h1 = h01 * (1.0 - tx) + h11 * tx
        return float(h0 * (1.0 - tz) + h1 * tz)