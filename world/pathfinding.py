import heapq
import math


class GridPathfinder:
    """Jednostavan A* pathfinder nad XZ mrežom za zaobilaženje zgrada i prepreka."""

    def __init__(self, cell_size=0.5, bounds=(-25.0, 25.0, -25.0, 25.0)):
        self.cell_size = float(cell_size)
        self.min_x, self.max_x, self.min_z, self.max_z = bounds

    def world_to_grid(self, x: float, z: float):
        gx = int(math.floor((x - self.min_x) / self.cell_size))
        gz = int(math.floor((z - self.min_z) / self.cell_size))
        return gx, gz

    def grid_to_world(self, gx: int, gz: int):
        wx = self.min_x + (gx + 0.5) * self.cell_size
        wz = self.min_z + (gz + 0.5) * self.cell_size
        return wx, wz

    def _build_blocked_set(self, entities, mover, padding=0.45):
        """Označava ćelije koje zauzimaju zgrade (ili druge entitete) kao neprohodne."""
        blocked = set()
        if not entities:
            return blocked

        for e in entities:
            if e is mover:
                continue
            if not getattr(e, "visible", True) or not getattr(e, "is_alive", True) or getattr(e, "is_dying", False):
                continue

            # U WC3 stilu prvo zaobilazimo statične objekte (zgrade), dok se pokretne jedinice razdvajaju lokalno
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

    def _has_line_of_sight(self, p1, p2, blocked):
        """Provjerava da li je prava linija između dvije tačke u svijetu slobodna."""
        x1, z1 = p1
        x2, z2 = p2
        dist = math.hypot(x2 - x1, z2 - z1)
        steps = max(1, int(math.ceil(dist / (self.cell_size * 0.4))))

        for i in range(1, steps):
            t = i / steps
            sx = x1 + (x2 - x1) * t
            sz = z1 + (z2 - z1) * t
            if self.world_to_grid(sx, sz) in blocked:
                return False
        return True

    def _smooth_path(self, waypoints, blocked):
        """Uklanja suvišne međutačke kada postoji čista linija vidljivosti."""
        if len(waypoints) <= 2:
            return waypoints

        smoothed = [waypoints[0]]
        idx = 0
        while idx < len(waypoints) - 1:
            furthest = idx + 1
            for candidate in range(len(waypoints) - 1, idx + 1, -1):
                if self._has_line_of_sight(waypoints[idx], waypoints[candidate], blocked):
                    furthest = candidate
                    break
            smoothed.append(waypoints[furthest])
            idx = furthest
        return smoothed

    def find_path(self, start_xz, goal_xz, entities=None, mover=None):
        """Vraća listu [(x, z), ...] od start_xz do goal_xz ili [goal_xz] ako nema prepreka."""
        blocked = self._build_blocked_set(entities, mover)
        start = self.world_to_grid(start_xz[0], start_xz[1])
        goal = self.world_to_grid(goal_xz[0], goal_xz[1])

        if start == goal:
            return [(float(goal_xz[0]), float(goal_xz[1]))]

        # Ako je cilj unutar blokirane ćelije, pronađi najbližu slobodnu ćeliju oko cilja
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
                return [(float(goal_xz[0]), float(goal_xz[1]))]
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

        while open_heap:
            _, current = heapq.heappop(open_heap)
            if current in closed:
                continue
            closed.add(current)

            if current == goal:
                cells = []
                curr = current
                while curr in came_from:
                    cells.append(curr)
                    curr = came_from[curr]
                cells.reverse()

                waypoints = [self.grid_to_world(gx, gz) for gx, gz in cells]
                waypoints[-1] = (float(goal_xz[0]), float(goal_xz[1]))
                return self._smooth_path([(float(start_xz[0]), float(start_xz[1]))] + waypoints, blocked)[1:]

            cx, cz = current
            for dx, dz, move_cost in neighbors:
                nx, nz = cx + dx, cz + dz
                nxt = (nx, nz)
                if nxt in closed or nxt in blocked:
                    continue

                # Zabrani sječenje ćoškova kroz dijagonalno susjedne blokirane ćelije
                if dx != 0 and dz != 0:
                    if (cx + dx, cz) in blocked or (cx, cz + dz) in blocked:
                        continue

                tentative_g = g_score[current] + move_cost
                if tentative_g < g_score.get(nxt, float("inf")):
                    came_from[nxt] = current
                    g_score[nxt] = tentative_g
                    f_score = tentative_g + math.hypot(goal[0] - nx, goal[1] - nz)
                    heapq.heappush(open_heap, (f_score, nxt))

        # Fallback ako nema pronađene putanje
        return [(float(goal_xz[0]), float(goal_xz[1]))]