from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SlotSpec:
    slot_id: str          # npr. "p1".."p24", "neutral_passive", "neutral_hostile"
    label: str            # npr. "Player 1", "Neutral Passive", "Neutral Hostile"
    short_label: str      # npr. "P1", "NP", "NH"
    color_rgb: tuple[float, float, float]
    default_team: int     # 0..23 za igrače, -1 za neutral passive, -2 za neutral hostile
    is_neutral: bool = False
    hostile_to_players: bool = False


# 24 prepoznatljive boje (0.0..1.0) za Player 1 .. Player 24
_PLAYER_COLORS_24: list[tuple[float, float, float]] = [
    (0.88, 0.16, 0.16),  # 1. Red
    (0.16, 0.42, 0.92),  # 2. Blue
    (0.10, 0.78, 0.68),  # 3. Teal
    (0.56, 0.18, 0.82),  # 4. Purple
    (0.95, 0.86, 0.14),  # 5. Yellow
    (0.94, 0.52, 0.12),  # 6. Orange
    (0.18, 0.76, 0.26),  # 7. Green
    (0.92, 0.42, 0.68),  # 8. Pink
    (0.42, 0.46, 0.52),  # 9. Dark Gray (slot)
    (0.45, 0.74, 0.96),  # 10. Light Blue
    (0.08, 0.46, 0.28),  # 11. Dark Green
    (0.44, 0.24, 0.12),  # 12. Brown
    (0.55, 0.08, 0.12),  # 13. Maroon
    (0.12, 0.18, 0.52),  # 14. Navy
    (0.62, 0.78, 0.16),  # 15. Lime / Chartreuse
    (0.96, 0.68, 0.42),  # 16. Peach
    (0.28, 0.86, 0.88),  # 17. Cyan / Aqua
    (0.76, 0.20, 0.56),  # 18. Magenta / Violet
    (0.68, 0.62, 0.36),  # 19. Khaki / Olive
    (0.25, 0.62, 0.56),  # 20. Emerald / Jade
    (0.86, 0.32, 0.32),  # 21. Coral
    (0.36, 0.28, 0.72),  # 22. Indigo
    (0.82, 0.72, 0.28),  # 23. Gold / Sand
    (0.52, 0.84, 0.44),  # 24. Mint
]

SLOT_SPECS: list[SlotSpec] = [
    SlotSpec(
        slot_id=f"p{i + 1}",
        label=f"Player {i + 1}",
        short_label=f"P{i + 1}",
        color_rgb=_PLAYER_COLORS_24[i],
        default_team=i,
        is_neutral=False,
        hostile_to_players=False,
    )
    for i in range(24)
] + [
    SlotSpec(
        slot_id="neutral_passive",
        label="Neutral Passive",
        short_label="NP",
        color_rgb=(0.24, 0.26, 0.29),  # Tamno siva
        default_team=-1,
        is_neutral=True,
        hostile_to_players=False,
    ),
    SlotSpec(
        slot_id="neutral_hostile",
        label="Neutral Hostile",
        short_label="NH",
        color_rgb=(0.74, 0.76, 0.80),  # Svetlo siva
        default_team=-2,
        is_neutral=True,
        hostile_to_players=True,
    ),
]

SLOT_BY_ID: dict[str, SlotSpec] = {s.slot_id: s for s in SLOT_SPECS}
SLOT_IDS: tuple[str, ...] = tuple(s.slot_id for s in SLOT_SPECS)


def get_slot_spec(slot_id: str | None) -> SlotSpec:
    if slot_id and slot_id in SLOT_BY_ID:
        return SLOT_BY_ID[slot_id]
    return SLOT_BY_ID["p1"]


def slot_color_255(slot_id: str | None) -> tuple[int, int, int]:
    r, g, b = get_slot_spec(slot_id).color_rgb
    return (int(round(r * 255)), int(round(g * 255)), int(round(b * 255)))

def is_neutral_passive(entity) -> bool:
    if entity is None:
        return False
    slot_id = getattr(entity, "slot_id", None)
    if slot_id == "neutral_passive":
        return True
    return getattr(entity, "team", None) == -1


def are_entities_hostile(attacker, target) -> bool:
    if attacker is None or target is None or attacker is target:
        return False

    # Neutral Passive niko ne napada automatski i on nikoga ne napada automatski
    if is_neutral_passive(attacker) or is_neutral_passive(target):
        return False

    atk_team = getattr(attacker, "team", None)
    tgt_team = getattr(target, "team", None)
    if atk_team is None or tgt_team is None:
        return False

    return atk_team != tgt_team