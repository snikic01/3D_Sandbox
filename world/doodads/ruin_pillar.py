from world.doodads.base import DoodadPart, DoodadSpec

SPEC = DoodadSpec(
    doodad_id="ruin_pillar",
    label="Stub ruševine",
    category="props",
    size=(1.1, 2.0, 1.1),
    color=(0.68, 0.65, 0.58),
    blocks_placement=True,
    parts=(
        # Postolje / baza stuba
        DoodadPart(shape="box", offset=(0.0, 0.06, 0.0), dims=(0.62, 0.12, 0.62), color_shift=(-0.05, -0.05, -0.05)),
        DoodadPart(shape="box", offset=(0.0, 0.14, 0.0), dims=(0.50, 0.06, 0.50), color_shift=(-0.02, -0.02, -0.02)),
        # Glavno telo stuba
        DoodadPart(shape="box", offset=(0.0, 0.46, 0.0), dims=(0.40, 0.58, 0.40), color_shift=(0.0, 0.0, 0.0)),
        # Blago oštećen/nagnut gornji segment i kruna
        DoodadPart(shape="box", offset=(0.03, 0.80, -0.02), dims=(0.36, 0.14, 0.36), color_shift=(0.03, 0.03, 0.02)),
        DoodadPart(shape="box", offset=(0.05, 0.90, -0.03), dims=(0.24, 0.07, 0.24), color_shift=(-0.04, -0.04, -0.04)),
        # Mali odlomljeni komad pored baze
        DoodadPart(shape="box", offset=(0.34, 0.07, 0.22), dims=(0.16, 0.14, 0.16), color_shift=(-0.06, -0.06, -0.06)),
    ),
)