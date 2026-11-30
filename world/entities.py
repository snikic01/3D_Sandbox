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
        # Osnovni identitet, 3D transformacija i vizuelne karakteristike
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

        # Selekcija, gradnja i ciljevi kretanja (target_pos = trenutni cilj, manual_target_pos = ručna komanda)
        self.selectable = selectable
        self.can_build = can_build
        self.selected = False
        self.target_pos = None
        self.manual_target_pos = None
        self.path = []

        # Praćenje zastoja uz ivicu prepreke da bi jedinica mogla da preskoči zaglavljeni waypoint
        self._stuck_timer = 0.0
        self._last_stuck_pos = (float(self.pos[0]), float(self.pos[2]))

        # Stanje animacije umiranja i nestajanja nakon pada HP-a na 0
        self.is_dying = False
        self.death_timer = 0.0
        self.death_duration = float(death_duration)
        self.visible = True

        # Inicijalizacija HP-a i armora preko StatsMixin-a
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

        # Lagano tonjenje i smanjivanje dimenzija tokom faze nestajanja
        self.pos[1] -= 0.8 * dt
        shrink = max(0.0, 1.0 - 1.2 * dt)
        self.size[0] = max(0.02, self.size[0] * shrink)
        self.size[1] = max(0.02, self.size[1] * shrink)
        self.size[2] = max(0.02, self.size[2] * shrink)

        if progress >= 1.0:
            self.visible = False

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
        self.target_pos = np.array([wx, float(self.pos[1]), wz], dtype=np.float32)
        self._stuck_timer = 0.0
        self._last_stuck_pos = (float(self.pos[0]), float(self.pos[2]))

        if manual:
            end_x, end_z = self.path[-1]
            self.manual_target_pos = np.array([end_x, float(self.pos[1]), end_z], dtype=np.float32)

    def set_move_target(self, x, z, all_entities=None, terrain=None, max_step_height=None):
        """Postavlja ciljnu (x, z) tačku i računa A* putanju oko prepreka i naglih visina."""
        if not self.is_alive or self.is_dying or self.move_speed <= 0.0:
            return

        t = terrain if terrain is not None else self.terrain
        step_limit = self.max_step_height if max_step_height is None else float(max_step_height)

        goal_x, goal_z = float(x), float(z)
        goal_y = float(t.get_height_at_world(goal_x, goal_z)) + self.base_y_offset if (t is not None and hasattr(t, "get_height_at_world")) else float(self.pos[1])
        goal = np.array([goal_x, goal_y, goal_z], dtype=np.float32)
        self.manual_target_pos = goal.copy()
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
            self.target_pos = goal

    def update(self, dt, all_entities=None, terrain=None):
        """Ažurira nestajanje ako je objekat mrtav, inače pomjera entitet ka trenutnom waypoint-u/cilju."""
        t = terrain if terrain is not None else self.terrain

        if not self.is_alive:
            self.start_dying()
            self.update_dying(dt)
            return

        if t is not None and hasattr(t, "get_height_at_world"):
            self.pos[1] = float(t.get_height_at_world(float(self.pos[0]), float(self.pos[2]))) + self.base_y_offset

        if self.path:
            wx, wz = self.path[0]
            wy = float(t.get_height_at_world(wx, wz)) + self.base_y_offset if (t is not None and hasattr(t, "get_height_at_world")) else float(self.pos[1])
            self.target_pos = np.array([wx, wy, wz], dtype=np.float32)

        if self.target_pos is None or self.move_speed <= 0.0:
            self._stuck_timer = 0.0
            return

        dx = float(self.target_pos[0] - self.pos[0])
        dz = float(self.target_pos[2] - self.pos[2])
        dist = math.hypot(dx, dz)
        step = self.move_speed * dt

        if dist <= step or dist < 1e-4:
            cand_x, cand_z = float(self.target_pos[0]), float(self.target_pos[2])
            if t is not None and hasattr(t, "get_height_at_world"):
                cur_h = float(t.get_height_at_world(float(self.pos[0]), float(self.pos[2])))
                nxt_h = float(t.get_height_at_world(cand_x, cand_z))
                if abs(nxt_h - cur_h) > self.max_step_height:
                    self.path = []
                    self.target_pos = None
                    self.manual_target_pos = None
                    return
                self.pos[1] = nxt_h + self.base_y_offset

            self.pos[0] = cand_x
            self.pos[2] = cand_z
            self._stuck_timer = 0.0
            self._last_stuck_pos = (float(self.pos[0]), float(self.pos[2]))

            if self.path:
                self.path.pop(0)
                if self.path:
                    nx, nz = self.path[0]
                    ny = float(t.get_height_at_world(nx, nz)) + self.base_y_offset if (t is not None and hasattr(t, "get_height_at_world")) else float(self.pos[1])
                    self.target_pos = np.array([nx, ny, nz], dtype=np.float32)
                    return

            self.target_pos = None
            self.manual_target_pos = None
            return

        moved_since_check = math.hypot(
            float(self.pos[0]) - self._last_stuck_pos[0],
            float(self.pos[2]) - self._last_stuck_pos[1],
        )
        if moved_since_check > 0.05:
            self._stuck_timer = 0.0
            self._last_stuck_pos = (float(self.pos[0]), float(self.pos[2]))
        else:
            self._stuck_timer += dt
            if self._stuck_timer >= 0.35 and len(self.path) > 1:
                self._stuck_timer = 0.0
                self._last_stuck_pos = (float(self.pos[0]), float(self.pos[2]))
                self.path.pop(0)
                nx, nz = self.path[0]
                ny = float(t.get_height_at_world(nx, nz)) + self.base_y_offset if (t is not None and hasattr(t, "get_height_at_world")) else float(self.pos[1])
                self.target_pos = np.array([nx, ny, nz], dtype=np.float32)
                return

        dir_x, dir_z = self._compute_steering_direction(dx, dz, dist, all_entities)
        next_x = float(self.pos[0]) + dir_x * step
        next_z = float(self.pos[2]) + dir_z * step

        if t is not None and hasattr(t, "get_height_at_world"):
            cur_h = float(t.get_height_at_world(float(self.pos[0]), float(self.pos[2])))
            nxt_h = float(t.get_height_at_world(next_x, next_z))
            if abs(nxt_h - cur_h) > self.max_step_height:
                if len(self.path) > 1:
                    self.path.pop(0)
                    nx, nz = self.path[0]
                    ny = float(t.get_height_at_world(nx, nz)) + self.base_y_offset
                    self.target_pos = np.array([nx, ny, nz], dtype=np.float32)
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
        goal_x = dx / dist_to_goal
        goal_z = dz / dist_to_goal

        if not all_entities:
            return goal_x, goal_z

        ux = float(self.pos[0])
        uz = float(self.pos[2])
        my_rad = 0.5 * math.hypot(float(self.size[0]), float(self.size[2])) * 0.82
        lookahead = min(dist_to_goal, max(1.4, my_rad * 2.2 + 0.6))

        avoid_x = 0.0
        avoid_z = 0.0
        has_obstacle = False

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

            # Projekcija prepreke na pravac ka trenutnom waypoint-u / cilju
            proj = to_ox * goal_x + to_oz * goal_z
            if proj <= 0.0 or proj > lookahead:
                continue

            perp_dist = abs(-goal_z * to_ox + goal_x * to_oz)
            other_rad = 0.5 * math.hypot(float(other.size[0]), float(other.size[2])) * 0.82
            clearance = my_rad + other_rad + 0.25

            if perp_dist < clearance:
                has_obstacle = True
                weight = ((lookahead - proj) / lookahead) * ((clearance - perp_dist) / clearance)

                left_x, left_z = -goal_z, goal_x
                right_x, right_z = goal_z, -goal_x

                to_goal_x = float(self.target_pos[0]) - ox
                to_goal_z = float(self.target_pos[2]) - oz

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

        return steer_x / steer_len, steer_z / steer_len