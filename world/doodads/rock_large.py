from world.doodads.base import DoodadPart, DoodadSpec

SPEC = DoodadSpec(
    doodad_id="rock_large",
    label="Velika stena",
    category="rocks",
    size=(2.0, 1.4, 1.8),
    color=(0.42, 0.44, 0.48),
    blocks_placement=True,
    parts=(
        # Masivna osnova i bočni kameni blokovi
        DoodadPart(shape="box", offset=(0.0, 0.25, 0.0), dims=(0.76, 0.50, 0.72), color_shift=(0.0, 0.0, 0.0)),
        DoodadPart(shape="box", offset=(-0.22, 0.18, 0.14), dims=(0.42, 0.36, 0.40), color_shift=(-0.05, -0.05, -0.05)),
        DoodadPart(shape="box", offset=(0.23, 0.20, -0.12), dims=(0.40, 0.40, 0.44), color_shift=(-0.03, -0.03, -0.03)),
        # Srednji i gornji kameni slojevi za prirodniju siluetu
        DoodadPart(shape="box", offset=(-0.04, 0.54, -0.04), dims=(0.54, 0.36, 0.50), color_shift=(0.04, 0.04, 0.04)),
        DoodadPart(shape="box", offset=(0.11, 0.48, 0.12), dims=(0.34, 0.28, 0.32), color_shift=(0.02, 0.02, 0.02)),
        DoodadPart(shape="box", offset=(-0.02, 0.76, -0.02), dims=(0.32, 0.20, 0.30), color_shift=(0.08, 0.08, 0.08)),
        DoodadPart(shape="sphere", offset=(0.07, 0.78, 0.05), dims=(0.15, 0.12, 0.15), color_shift=(0.06, 0.06, 0.06)),
    ),
)