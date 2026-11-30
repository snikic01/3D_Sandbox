import math
import numpy as np
from world.stats import StatsMixin


class Entity(StatsMixin):
    """Osnovni objekat u svijetu sa zajedničkim poljima za renderer, kretanje i životni ciklus."""

    def __init__(
        self,
        name="Entity",
        kind="object",
        pos=(0.0, 0.5, 0.0),
        size=(1.0, 1.0, 1.0),
        color=(0.6, 0.6, 0.6),
        move_speed=0.0,
        selectable=False,
        can_build=False,
        team="player",
        max_hp=100.0,
        armor=0.0,
        death_duration=1.2,
    ):
        self.name = name
        self.kind = kind
        self.pos = np.array(pos, dtype=np.float32)
        self.terrain = None
        self.max_step_height = 0.6
        self.base_y_offset = float(self.pos[1])
        self.size = np.array(size, dtype=np.float32)
        self.color = color
        self.move_speed = float(move_speed)
        self.team = team

        self.selectable = selectable
        self.can_build = can_build
        self.selected = False
        self.target_pos = None
        self.manual_target_pos = None
        self.path = []

        self._stuck_timer = 0.0
        self._last_stuck_pos = (float(self.pos[0]), float(self.pos[2]))

        self.is_dying = False
        self.death_timer = 0.0
        self.death_duration = float(death_duration)
        self.visible = True

        self.init_stats(max_hp=max_hp, armor=armor)

    @property
    def is_selectable(self) -> bool:
        """Entitet može biti selektovan samo dok je živ, nije u fazi nestajanja i vidljiv je."""
        return self.selectable and self.is_alive and not self.is_dying and self.visible

    @property
    def is_finished(self) -> bool:
        """Označava da je animacija nestajanja završena i da se entitet može ukloniti iz svijeta."""
        return (not self.is_alive) and (not self.visible)

    def start_dying(self):
        """Pokreće fazu umiranja: uklanja selekciju i zaustavlja dalje kretanje."""
        if self.is_dying:
            return
        self.is_dying = True
        self.death_timer = 0.0
        self.selected = False
        self.target_pos = None
        self.manual_target_pos = None
        self.path = []
        self._stuck_timer = 0.0

    def update_dying(self, dt: float):
        """Postepeno spušta entitet u podlogu i smanjuje ga dok potpuno ne nestane."""
        if not self.visible:
            return

        self.death_timer += dt
        progress = min(1.0, self.death_timer / max(0.01, self.death_duration))

        self.pos[1] -= 0.8 * dt
        shrink = max(0.0, 1.0 - 1.2 * dt)
        self.size[0] = max(0.02, self.size[0] * shrink)
        self.size[1] = max(0.02, self.size[1] * shrink)
        self.size[2] = max(0.02, self.size[2] * shrink)

        if progress >= 1.0:
            self.visible = False

    def _height_at(self, terrain, x: float, z: float, fallback_y: float) -> float:
        if terrain is not None and hasattr(terrain, "get_height_at_world"):
            return float(terrain.get_height_at_world(x, z)) + self.base_y_offset
        return fallback_y

    def _set_waypoint_target(self, wx: float, wz: float, terrain, fallback_y: float):
        wy = self._height_at(terrain, wx, wz, fallback_y)
        self.target_pos = (wx, wy, wz)

    def set_path(self, waypoints, manual: bool = False):
        """Postavlja listu (x, z) waypoint tačaka koje entitet prati redom."""
        if not self.is_alive or self.is_dying or self.move_speed <= 0.0:
            return

        pts = [(float(x), float(z)) for x, z in (waypoints or [])]
        if not pts:
            self.path = []
            self.target_pos = None
            if manual:
                self.manual_target_pos = None
            return

        self.path = pts
        wx, wz = self.path[0]
        cur_y = float(self.pos[1])
        self._set_waypoint_target(wx, wz, self.terrain, cur_y)
        self._stuck_timer = 0.0
        self._last_stuck_pos = (float(self.pos[0]), float(self.pos[2]))

        if manual:
            end_x, end_z = self.path[-1]
            end_y = self._height_at(self.terrain, end_x, end_z, cur_y)
            self.manual_target_pos = (end_x, end_y, end_z)

    def set_move_target(self, x, z, all_entities=None, terrain=None, max_step_height=None):
        """Postavlja ciljnu (x, z) tačku i računa A* putanju oko prepreka i naglih visina."""
        if not self.is_alive or self.is_dying or self.move_speed <= 0.0:
            return

        t = terrain if terrain is not None else self.terrain
        step_limit = self.max_step_height if max_step_height is None else float(max_step_height)

        goal_x, goal_z = float(x), float(z)
        goal_y = self._height_at(t, goal_x, goal_z, float(self.pos[1]))
        self.manual_target_pos = (goal_x, goal_y, goal_z)
        self._stuck_timer = 0.0
        self._last_stuck_pos = (float(self.pos[0]), float(self.pos[2]))

        if all_entities:
            from world.pathfinding import GridPathfinder

            pf = GridPathfinder(cell_size=0.5, terrain=t, max_step_height=step_limit)
            waypoints = pf.find_path(
                (float(self.pos[0]), float(self.pos[2])),
                (goal_x, goal_z),
                entities=all_entities,
                mover=self,
                terrain=t,
                max_step_height=step_limit,
            )
            self.set_path(waypoints, manual=True)
        else:
            self.path = []
            self.target_pos = (goal_x, goal_y, goal_z)

    def update(self, dt, all_entities=None, terrain=None):
        """Ažurira nestajanje ako je objekat mrtav, inače pomjera entitet ka trenutnom waypoint-u/cilju."""
        t = terrain if terrain is not None else self.terrain

        if not self.is_alive:
            self.start_dying()
            self.update_dying(dt)
            return

        ux = float(self.pos[0])
        uz = float(self.pos[2])
        has_terrain = t is not None and hasattr(t, "get_height_at_world")

        cur_ground_h = float(t.get_height_at_world(ux, uz)) if has_terrain else float(self.pos[1]) - self.base_y_offset
        if has_terrain:
            self.pos[1] = cur_ground_h + self.base_y_offset

        if self.path:
            wx, wz = self.path[0]
            wy = float(t.get_height_at_world(wx, wz)) + self.base_y_offset if has_terrain else float(self.pos[1])
            self.target_pos = (wx, wy, wz)

        if self.target_pos is None or self.move_speed <= 0.0:
            self._stuck_timer = 0.0
            return

        tx = float(self.target_pos[0])
        tz = float(self.target_pos[2])
        dx = tx - ux
        dz = tz - uz
        dist = math.hypot(dx, dz)
        step = self.move_speed * dt

        if dist <= step or dist < 1e-4:
            if has_terrain:
                nxt_h = float(t.get_height_at_world(tx, tz))
                if abs(nxt_h - cur_ground_h) > self.max_step_height:
                    self.path = []
                    self.target_pos = None
                    self.manual_target_pos = None
                    return
                self.pos[1] = nxt_h + self.base_y_offset

            self.pos[0] = tx
            self.pos[2] = tz
            self._stuck_timer = 0.0
            self._last_stuck_pos = (tx, tz)

            if self.path:
                self.path.pop(0)
                if self.path:
                    nx, nz = self.path[0]
                    ny = float(t.get_height_at_world(nx, nz)) + self.base_y_offset if has_terrain else float(self.pos[1])
                    self.target_pos = (nx, ny, nz)
                    return

            self.target_pos = None
            self.manual_target_pos = None
            return

        moved_since_check = math.hypot(ux - self._last_stuck_pos[0], uz - self._last_stuck_pos[1])
        if moved_since_check > 0.05:
            self._stuck_timer = 0.0
            self._last_stuck_pos = (ux, uz)
        else:
            self._stuck_timer += dt
            if self._stuck_timer >= 0.35 and len(self.path) > 1:
                self._stuck_timer = 0.0
                self._last_stuck_pos = (ux, uz)
                self.path.pop(0)
                nx, nz = self.path[0]
                ny = float(t.get_height_at_world(nx, nz)) + self.base_y_offset if has_terrain else float(self.pos[1])
                self.target_pos = (nx, ny, nz)
                return

        dir_x, dir_z = self._compute_steering_direction(dx, dz, dist, all_entities)
        next_x = ux + dir_x * step
        next_z = uz + dir_z * step

        if has_terrain:
            nxt_h = float(t.get_height_at_world(next_x, next_z))
            if abs(nxt_h - cur_ground_h) > self.max_step_height:
                if len(self.path) > 1:
                    self.path.pop(0)
                    nx, nz = self.path[0]
                    ny = float(t.get_height_at_world(nx, nz)) + self.base_y_offset
                    self.target_pos = (nx, ny, nz)
                else:
                    self.path = []
                    self.target_pos = None
                    self.manual_target_pos = None
                return
            self.pos[1] = nxt_h + self.base_y_offset

        self.pos[0] = next_x
        self.pos[2] = next_z

    def _compute_steering_direction(self, dx: float, dz: float, dist_to_goal: float, all_entities):
        """Vraća normalizovani (dir_x, dir_z) ka cilju uz blagu lokalnu korekciju oko prepreka."""
        inv_dist = 1.0 / dist_to_goal
        goal_x = dx * inv_dist
        goal_z = dz * inv_dist

        if not all_entities:
            return goal_x, goal_z

        ux = float(self.pos[0])
        uz = float(self.pos[2])
        my_rad = 0.5 * math.hypot(float(self.size[0]), float(self.size[2])) * 0.82
        lookahead = min(dist_to_goal, max(1.4, my_rad * 2.2 + 0.6))
        lookahead_sq = lookahead * lookahead

        avoid_x = 0.0
        avoid_z = 0.0
        has_obstacle = False

        t_x = float(self.target_pos[0]) if self.target_pos is not None else ux + dx
        t_z = float(self.target_pos[2]) if self.target_pos is not None else uz + dz

        left_x, left_z = -goal_z, goal_x
        right_x, right_z = goal_z, -goal_x

        for other in all_entities:
            if other is self:
                continue
            if not getattr(other, "visible", True):
                continue
            if not getattr(other, "is_alive", True) or getattr(other, "is_dying", False):
                continue

            ox = float(other.pos[0])
            oz = float(other.pos[2])
            to_ox = ox - ux
            to_oz = oz - uz

            if to_ox * to_ox + to_oz * to_oz > lookahead_sq:
                continue

            proj = to_ox * goal_x + to_oz * goal_z
            if proj <= 0.0 or proj > lookahead:
                continue

            perp_dist = abs(-goal_z * to_ox + goal_x * to_oz)
            other_rad = 0.5 * math.hypot(float(other.size[0]), float(other.size[2])) * 0.82
            clearance = my_rad + other_rad + 0.25

            if perp_dist < clearance:
                has_obstacle = True
                weight = ((lookahead - proj) / lookahead) * ((clearance - perp_dist) / clearance)

                to_goal_x = t_x - ox
                to_goal_z = t_z - oz

                left_score = left_x * to_goal_x + left_z * to_goal_z
                right_score = right_x * to_goal_x + right_z * to_goal_z

                if left_score >= right_score:
                    avoid_x += left_x * weight * 1.4
                    avoid_z += left_z * weight * 1.4
                else:
                    avoid_x += right_x * weight * 1.4
                    avoid_z += right_z * weight * 1.4

        if not has_obstacle:
            return goal_x, goal_z

        steer_x = goal_x + avoid_x
        steer_z = goal_z + avoid_z
        steer_len = math.hypot(steer_x, steer_z)
        if steer_len < 1e-5:
            return -goal_z, goal_x

        inv_steer = 1.0 / steer_len
        return steer_x * inv_steer, steer_z * inv_steer