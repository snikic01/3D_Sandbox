from world.units.base import Unit


class Ghoul(Unit):
    """Brza melee jedinica za borbu na mapi."""

    def __init__(
        self,
        name="Ghoul",
        pos=(-2.0, 0.4, 2.0),
        strength=14,
        agility=15,
        intelligence=6,
        primary_attr="agi",
        team="neutral",
    ):
        super().__init__(
            name=name,
            kind="ghoul",
            pos=pos,
            size=(0.8, 0.8, 0.8),
            color=(0.55, 0.65, 0.55),
            move_speed=4.2,
            selectable=True,
            can_build=False,
            team=team,
            strength=strength,
            agility=agility,
            intelligence=intelligence,
            primary_attr=primary_attr,
            base_hp=120.0,
            base_damage=16.0,
            base_armor=1.0,
        )