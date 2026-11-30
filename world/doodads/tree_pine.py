from world.doodads.base import DoodadPart, DoodadSpec

SPEC = DoodadSpec(
    doodad_id="tree_pine",
    label="Bor",
    category="trees",
    size=(1.3, 3.0, 1.3),
    color=(0.12, 0.38, 0.16),
    blocks_placement=True,
    parts=(
        # Baza i vitko stablo koje se provlači kroz spratove
        DoodadPart(shape="box", offset=(0.0, 0.03, 0.0), dims=(0.24, 0.06, 0.24), color_shift=(-0.05, -0.04, -0.02), use_trunk_color=True),
        DoodadPart(shape="box", offset=(0.0, 0.36, 0.0), dims=(0.16, 0.72, 0.16), color_shift=(0.0, 0.0, 0.0), use_trunk_color=True),
        # Donji sprat krošnjica (nešto širi, razbijen na glavnu i bočne sferice)
        DoodadPart(shape="sphere", offset=(0.0, 0.46, 0.0), dims=(0.29, 0.12, 0.29), color_shift=(-0.04, -0.05, -0.02)),
        DoodadPart(shape="sphere", offset=(-0.14, 0.44, 0.08), dims=(0.15, 0.09, 0.15), color_shift=(-0.03, -0.04, -0.02)),
        DoodadPart(shape="sphere", offset=(0.14, 0.45, -0.08), dims=(0.15, 0.09, 0.15), color_shift=(-0.03, -0.04, -0.02)),
        # Srednji sprat
        DoodadPart(shape="sphere", offset=(0.0, 0.62, 0.0), dims=(0.23, 0.11, 0.23), color_shift=(0.0, 0.0, 0.0)),
        DoodadPart(shape="sphere", offset=(0.10, 0.60, 0.10), dims=(0.12, 0.08, 0.12), color_shift=(0.02, 0.03, 0.01)),
        # Gornji sprat i vrh
        DoodadPart(shape="sphere", offset=(0.0, 0.76, 0.0), dims=(0.17, 0.10, 0.17), color_shift=(0.05, 0.07, 0.03)),
        DoodadPart(shape="sphere", offset=(0.0, 0.88, 0.0), dims=(0.11, 0.09, 0.11), color_shift=(0.08, 0.10, 0.05)),
    ),
)