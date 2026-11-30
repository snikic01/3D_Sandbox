from world.units.base import Unit


class Creep(Unit):
    """Neutralna ili neprijateljska jedinica za borbu na mapi."""

    def __init__(
        self,
        name="Creep",
        pos=(-2.0, 0.4, 2.0),
        strength=12,
        agility=10,
        intelligence=6,
        primary_attr="str",
        team="neutral",
    ):
        super().__init__(
            name=name,
            kind="creep",
            pos=pos,
            size=(0.8, 0.8, 0.8),
            color=(0.85, 0.25, 0.35),
            move_speed=3.5,
            selectable=True,
            can_build=False,
            team=team,
            strength=strength,
            agility=agility,
            intelligence=intelligence,
            primary_attr=primary_attr,
            base_hp=100.0,
            base_damage=12.0,
            base_armor=0.0,
        )