import heapq
import math


class GridPathfinder:
    """A* pathfinder nad XZ mrežom za zaobilaženje prepreka, litica i nepristupačnih visoravni."""

    def __init__(
        self,
        cell_size=0.5,
        bounds=(-25.0, 25.0, -25.0, 25.0),
        max_expansions=4000,
        terrain=None,
        max_step_height=0.25,
    ):
        self.cell_size = float(cell_size)
        self.min_x, self.max_x, self.min_z, self.max_z = bounds
        self.max_expansions = int(max_expansions)
        self.terrain = terrain
        self.max_step_height = float(max_step_height)

    def world_to_grid(self, x: float, z: float):
        gx = int(math.floor((x - self.min_x) / self.cell_size))
        gz = int(math.floor((z - self.min_z) / self.cell_size))
        return gx, gz

    def grid_to_world(self, gx: int, gz: int):
        wx = self.min_x + (gx + 0.5) * self.cell_size
        wz = self.min_z + (gz + 0.5) * self.cell_size
        return wx, wz

    def _is_step_allowed(self, p1_xz, p2_xz, terrain=None, max_step_height=None) -> bool:
        """Vraća False ako je razlika visine ili dubine između dve tačke veća od dozvoljenog praga."""
        t = terrain if terrain is not None else self.terrain
        if t is None or not hasattr(t, "get_height_at_world"):
            return True
        limit = self.max_step_height if max_step_height is None else float(max_step_height)
        h1 = float(t.get_height_at_world(p1_xz[0], p1_xz[1]))
        h2 = float(t.get_height_at_world(p2_xz[0], p2_xz[1]))
        return abs(h2 - h1) <= limit

    def _build_blocked_set(self, entities, mover, padding=0.45):
        """Označava ćelije koje zauzimaju neprohodne statične zgrade/zidove kao blokirane."""
        blocked = set()
        if not entities:
            return blocked

        for e in entities:
            if e is mover:
                continue
            if not getattr(e, "visible", True) or not getattr(e, "is_alive", True) or getattr(e, "is_dying", False):
                continue
            if getattr(e, "is_passable", False):
                continue

            is_static = float(getattr(e, "move_speed", 0.0)) <= 0.0
            if not is_static:
                continue

            ex, ez = float(e.pos[0]), float(e.pos[2])
            hx = float(e.size[0]) * 0.5 + padding
            hz = float(e.size[2]) * 0.5 + padding

            min_gx, min_gz = self.world_to_grid(ex - hx, ez - hz)
            max_gx, max_gz = self.world_to_grid(ex + hx, ez + hz)

            for gx in range(min_gx, max_gx + 1):
                for gz in range(min_gz, max_gz + 1):
                    blocked.add((gx, gz))

        return blocked

    def _has_line_of_sight(self, p1, p2, blocked, terrain=None, max_step_height=None):
        """Proverava da li je prava linija između dve tačke slobodna od blokada i naglih skokova visine."""
        x1, z1 = p1
        x2, z2 = p2
        dist = math.hypot(x2 - x1, z2 - z1)
        steps = max(1, int(math.ceil(dist / (self.cell_size * 0.5))))

        prev_x, prev_z = x1, z1
        for i in range(1, steps + 1):
            t = i / steps
            sx = x1 + (x2 - x1) * t
            sz = z1 + (z2 - z1) * t
            if i < steps and self.world_to_grid(sx, sz) in blocked:
                return False
            if not self._is_step_allowed((prev_x, prev_z), (sx, sz), terrain, max_step_height):
                return False
            prev_x, prev_z = sx, sz
        return True

    def _smooth_path(self, waypoints, blocked, terrain=None, max_step_height=None):
        """Uklanja suvišne međutačke kada postoji čista i prohodna linija vidljivosti."""
        if len(waypoints) <= 2:
            return waypoints

        smoothed = [waypoints[0]]
        idx = 0
        while idx < len(waypoints) - 1:
            furthest = idx + 1
            for candidate in range(len(waypoints) - 1, idx + 1, -1):
                if self._has_line_of_sight(waypoints[idx], waypoints[candidate], blocked, terrain, max_step_height):
                    furthest = candidate
                    break
            smoothed.append(waypoints[furthest])
            idx = furthest
        return smoothed

    def _reconstruct_waypoints(self, came_from, start, target_cell, final_world_point, blocked, terrain, max_step_height):
        cells = []
        curr = target_cell
        while curr != start and curr in came_from:
            cells.append(curr)
            curr = came_from[curr]
        cells.reverse()

        if not cells:
            return [final_world_point]

        waypoints = [self.grid_to_world(gx, gz) for gx, gz in cells]
        waypoints[-1] = final_world_point
        start_wx, start_wz = self.grid_to_world(start[0], start[1])
        return self._smooth_path([(start_wx, start_wz)] + waypoints, blocked, terrain, max_step_height)[1:]

    def find_path(self, start_xz, goal_xz, entities=None, mover=None, terrain=None, max_step_height=None):
        """Vraća listu [(x, z), ...] do cilja ili do najbliže dostupne tačke ako je cilj nedostupan."""
        t = terrain if terrain is not None else self.terrain
        limit = self.max_step_height if max_step_height is None else float(max_step_height)

        blocked = self._build_blocked_set(entities, mover)
        start = self.world_to_grid(start_xz[0], start_xz[1])
        goal = self.world_to_grid(goal_xz[0], goal_xz[1])

        if start == goal:
            return [(float(goal_xz[0]), float(goal_xz[1]))]

        if goal in blocked:
            found_free = None
            for radius in range(1, 6):
                for dx in range(-radius, radius + 1):
                    for dz in range(-radius, radius + 1):
                        cand = (goal[0] + dx, goal[1] + dz)
                        if cand not in blocked:
                            found_free = cand
                            break
                    if found_free:
                        break
                if found_free:
                    break
            if found_free is None:
                return []
            goal = found_free

        neighbors = [
            (1, 0, 1.0), (-1, 0, 1.0), (0, 1, 1.0), (0, -1, 1.0),
            (1, 1, math.sqrt(2.0)), (1, -1, math.sqrt(2.0)),
            (-1, 1, math.sqrt(2.0)), (-1, -1, math.sqrt(2.0)),
        ]

        open_heap = [(0.0, start)]
        came_from = {}
        g_score = {start: 0.0}
        closed = set()
        expansions = 0

        best_cell = start
        best_dist = math.hypot(goal[0] - start[0], goal[1] - start[1])

        while open_heap and expansions < self.max_expansions:
            _, current = heapq.heappop(open_heap)
            if current in closed:
                continue
            closed.add(current)
            expansions += 1

            d_to_goal = math.hypot(goal[0] - current[0], goal[1] - current[1])
            if d_to_goal < best_dist:
                best_dist = d_to_goal
                best_cell = current

            if current == goal:
                return self._reconstruct_waypoints(
                    came_from,
                    start,
                    goal,
                    (float(goal_xz[0]), float(goal_xz[1])),
                    blocked,
                    t,
                    limit,
                )

            cx, cz = current
            cur_wx, cur_wz = self.grid_to_world(cx, cz)

            for dx, dz, move_cost in neighbors:
                nx, nz = cx + dx, cz + dz
                nxt = (nx, nz)
                if nxt in closed or nxt in blocked:
                    continue

                if dx != 0 and dz != 0:
                    side_a = (cx + dx, cz)
                    side_b = (cx, cz + dz)
                    if side_a in blocked or side_b in blocked:
                        continue
                    sa_wx, sa_wz = self.grid_to_world(side_a[0], side_a[1])
                    sb_wx, sb_wz = self.grid_to_world(side_b[0], side_b[1])
                    if not self._is_step_allowed((cur_wx, cur_wz), (sa_wx, sa_wz), t, limit):
                        continue
                    if not self._is_step_allowed((cur_wx, cur_wz), (sb_wx, sb_wz), t, limit):
                        continue

                nxt_wx, nxt_wz = self.grid_to_world(nx, nz)
                if not self._is_step_allowed((cur_wx, cur_wz), (nxt_wx, nxt_wz), t, limit):
                    continue

                tentative_g = g_score[current] + move_cost
                if tentative_g < g_score.get(nxt, float("inf")):
                    came_from[nxt] = current
                    g_score[nxt] = tentative_g
                    f_score = tentative_g + math.hypot(goal[0] - nx, goal[1] - nz)
                    heapq.heappush(open_heap, (f_score, nxt))

        if best_cell != start:
            best_wx, best_wz = self.grid_to_world(best_cell[0], best_cell[1])
            return self._reconstruct_waypoints(came_from, start, best_cell, (best_wx, best_wz), blocked, t, limit)

        return []