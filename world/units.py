import math
import numpy as np
from world.entities import Entity
from world.factions import are_entities_hostile
from world.stats import compute_unit_derived_stats


class Unit(Entity):
    """Jedinica sa WC3 atributima (STR, AGI, INT), regeneracijom i auto-combat AI-jem."""

    def __init__(
        self,
        name="Unit",
        kind="unit",
        pos=(0.0, 0.5, 0.0),
        size=(1.0, 1.0, 1.0),
        color=(0.8, 0.8, 0.8),
        move_speed=4.0,
        selectable=True,
        can_build=False,
        team="player",
        strength=15,
        agility=15,
        intelligence=15,
        primary_attr="str",
        base_hp=150.0,
        base_damage=15.0,
        base_armor=0.0,
        aggro_range=8.0,
        attack_range=1.6,
        attack_cooldown=1.2,
    ):
        # Bazni atributi i početne vrijednosti jedinice
        self.strength = int(strength)
        self.agility = int(agility)
        self.intelligence = int(intelligence)
        self.primary_attr = primary_attr
        self.base_hp = float(base_hp)
        self.base_damage = float(base_damage)
        self.base_armor = float(base_armor)

        # Parametri automatske borbe (koriste se tek kada nema ručne komande kretanja)
        self.aggro_range = float(aggro_range)
        self.attack_range = float(attack_range)
        self.attack_cooldown = float(attack_cooldown)
        self._attack_timer = 0.0
        self.current_target = None

        stats = compute_unit_derived_stats(
            self.strength, self.agility, self.intelligence,
            self.primary_attr, self.base_hp, self.base_damage, self.base_armor
        )
        super().__init__(
            name=name, kind=kind, pos=pos, size=size, color=color,
            move_speed=move_speed, selectable=selectable, can_build=can_build,
            team=team, max_hp=stats["max_hp"], armor=stats["armor"],
        )
        self.recalculate_stats(full_restore=True)

    def recalculate_stats(self, full_restore: bool = False):
        """Preračunava izvedene statistike i po potrebi čuva relativni procenat HP-a."""
        prev_max_hp = getattr(self, "max_hp", self.base_hp)
        stats = compute_unit_derived_stats(
            self.strength, self.agility, self.intelligence,
            self.primary_attr, self.base_hp, self.base_damage, self.base_armor
        )
        self.max_hp = stats["max_hp"]
        self.hp_regen = stats["hp_regen"]
        self.armor = stats["armor"]
        self.max_mana = stats["max_mana"]
        self.mana_regen = stats["mana_regen"]
        self.attack_damage = stats["attack_damage"]

        if full_restore or not hasattr(self, "hp"):
            self.hp = self.max_hp
            self.mana = self.max_mana
        else:
            ratio = (self.hp / prev_max_hp) if prev_max_hp > 0.0 else 1.0
            self.hp = min(self.max_hp, self.max_hp * ratio)
            self.mana = min(self.max_mana, self.mana)

    def _entity_xz_radius(self, entity) -> float:
        """Procjenjuje radijus entiteta u XZ ravni."""
        size = getattr(entity, "size", None)
        if size is None or len(size) < 3:
            return 0.0
        sx = float(size[0])
        sz = float(size[2])
        return 0.5 * math.hypot(sx, sz) * 0.82

    def _distance_to_target(self, target) -> float:
        """Vraća udaljenost u XZ ravni od ivice ove jedinice do ivice mete."""
        ux = float(self.pos[0])
        uz = float(self.pos[2])
        tx = float(target.pos[0])
        tz = float(target.pos[2])
        u_rad = self._entity_xz_radius(self)

        size = getattr(target, "size", None)
        if size is not None and len(size) >= 3 and float(getattr(target, "move_speed", 0.0)) <= 0.0:
            # Najkraće rastojanje od centra jedinice do XZ pravougaonika zgrade, umanjeno za radijus jedinice
            half_w = float(size[0]) * 0.5
            half_d = float(size[2]) * 0.5
            dx = max(abs(ux - tx) - half_w, 0.0)
            dz = max(abs(uz - tz) - half_d, 0.0)
            center_to_box = math.hypot(dx, dz)
            return max(0.0, center_to_box - u_rad)

        center_dist = math.hypot(tx - ux, tz - uz)
        return max(0.0, center_dist - u_rad - self._entity_xz_radius(target))

    def _is_targeting_self(self, other) -> bool:
        """Vraća True ako `other` trenutno cilja/napada ovu jedinicu (`self`)."""
        for attr in ("current_target", "target_entity", "attack_target"):
            if getattr(other, attr, None) is self:
                return True
        return False

    def _find_nearest_enemy(self, all_entities):
        """
        Pronalazi najbolju metu u okviru `aggro_range`:
        1. Prvo bira najbližeg neprijatelja koji već napada ovu jedinicu (`self`).
        2. Ako takvih nema, bira najbližeg živog neprijatelja (`are_entities_hostile`).
        """
        if not all_entities:
            return None, float("inf")

        best_attacker = None
        best_attacker_dist = self.aggro_range

        best_enemy = None
        best_enemy_dist = self.aggro_range

        for other in all_entities:
            if other is self:
                continue
            if not getattr(other, "is_alive", False) or getattr(other, "is_dying", False):
                continue
            if not are_entities_hostile(self, other):
                continue

            dist = self._distance_to_target(other)
            if dist > self.aggro_range:
                continue

            if self._is_targeting_self(other):
                if dist <= best_attacker_dist:
                    best_attacker_dist = dist
                    best_attacker = other

            if dist <= best_enemy_dist:
                best_enemy_dist = dist
                best_enemy = other

        if best_attacker is not None:
            return best_attacker, best_attacker_dist

        if best_enemy is None:
            return None, float("inf")
        return best_enemy, best_enemy_dist

    def _update_auto_combat(self, dt, all_entities):
        """Prilazi i napada najbližeg neprijatelja samo kada jedinica nema ručnu komandu."""
        self._attack_timer = max(0.0, self._attack_timer - dt)

        # Ručna komanda kretanja uvijek ima prednost dok jedinica ne stigne na zadatu tačku
        if self.manual_target_pos is not None:
            return

        enemy, dist = self._find_nearest_enemy(all_entities)
        if enemy is None:
            self.current_target = None
            return

        self.current_target = enemy

        # Okreni jedinicu ka meti čim ima aktivnog neprijatelja
        dx = float(enemy.pos[0] - self.pos[0])
        dz = float(enemy.pos[2] - self.pos[2])
        if math.hypot(dx, dz) > 1e-4:
            self.yaw = math.atan2(dx, dz)

        is_static_building = float(getattr(enemy, "move_speed", 0.0)) <= 0.0
        effective_range = min(self.attack_range, 0.35) if is_static_building else self.attack_range

        if dist > effective_range:
            # Očisti eventualni zaostali path i priđi meti dok ne dođe uz ivicu
            self.path = []
            self.target_pos = np.array(
                [float(enemy.pos[0]), float(self.pos[1]), float(enemy.pos[2])],
                dtype=np.float32,
            )
        else:
            # Stani na ivici mete i zadaj udarac čim istekne cooldown
            self.path = []
            self.target_pos = None
            if self._attack_timer <= 0.0:
                if hasattr(enemy, "take_damage"):
                    enemy.take_damage(self.attack_damage)
                self._attack_timer = self.attack_cooldown

    def update(self, dt, all_entities=None):
        """Ažurira regeneraciju, borbeni AI (kada nema ručne komande) i kretanje/nestajanje."""
        if not self.is_alive:
            self.current_target = None
            self.start_dying()
            self.update_dying(dt)
            return

        # Pasivna regeneracija HP-a i mane ograničena na maksimum
        self.hp = min(self.max_hp, self.hp + self.hp_regen * dt)
        self.mana = min(self.max_mana, self.mana + self.mana_regen * dt)

        # Auto-combat AI radi tek nakon što se ispoštuje ručna komanda
        self._update_auto_combat(dt, all_entities)
        super().update(dt, all_entities=all_entities)


class Hero(Unit):
    """Heroj jedinica sa jačim atributima i mogućnošću gradnje."""

    def __init__(self, name="Heroj", pos=(0.0, 0.5, 0.0), strength=22, agility=16, intelligence=16, primary_attr="str", team="player"):
        super().__init__(
            name=name, kind="hero", pos=pos, size=(1.0, 1.0, 1.0), color=(0.95, 0.75, 0.15),
            move_speed=5.5, selectable=True, can_build=True, team=team,
            strength=strength, agility=agility, intelligence=intelligence,
            primary_attr=primary_attr, base_hp=200.0, base_damage=22.0, base_armor=1.0,
        )


class Creep(Unit):
    """Neutralna ili neprijateljska jedinica za borbu na mapi."""

    def __init__(self, name="Creep", pos=(-2.0, 0.4, 2.0), strength=12, agility=10, intelligence=6, primary_attr="str", team="neutral"):
        super().__init__(
            name=name, kind="creep", pos=pos, size=(0.8, 0.8, 0.8), color=(0.85, 0.25, 0.35),
            move_speed=3.5, selectable=True, can_build=False, team=team,
            strength=strength, agility=agility, intelligence=intelligence,
            primary_attr=primary_attr, base_hp=100.0, base_damage=12.0, base_armor=0.0,
        )