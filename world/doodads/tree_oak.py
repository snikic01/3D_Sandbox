from world.doodads.base import DoodadPart, DoodadSpec

SPEC = DoodadSpec(
    doodad_id="tree_oak",
    label="Hrast",
    category="trees",
    size=(1.4, 2.6, 1.4),
    color=(0.20, 0.52, 0.18),
    blocks_placement=True,
    parts=(
        # Korijen i glavno stablo
        DoodadPart(shape="box", offset=(0.0, 0.04, 0.0), dims=(0.30, 0.08, 0.30), color_shift=(-0.05, -0.04, -0.02), use_trunk_color=True),
        DoodadPart(shape="box", offset=(0.0, 0.21, 0.0), dims=(0.22, 0.42, 0.22), color_shift=(0.0, 0.0, 0.0), use_trunk_color=True),
        # Manje bočne grane koje nose krošnjice
        DoodadPart(shape="box", offset=(-0.11, 0.46, 0.04), dims=(0.18, 0.08, 0.08), color_shift=(0.02, 0.01, 0.0), use_trunk_color=True),
        DoodadPart(shape="box", offset=(0.11, 0.45, -0.03), dims=(0.18, 0.08, 0.08), color_shift=(0.02, 0.01, 0.0), use_trunk_color=True),
        # Više manjih zaobljenih krošnjica (umjesto jednog velikog bloka)
        DoodadPart(shape="sphere", offset=(0.0, 0.64, 0.0), dims=(0.22, 0.15, 0.22), color_shift=(0.0, 0.0, 0.0)),
        DoodadPart(shape="sphere", offset=(-0.19, 0.55, 0.06), dims=(0.16, 0.12, 0.16), color_shift=(-0.04, -0.05, -0.02)),
        DoodadPart(shape="sphere", offset=(0.19, 0.54, -0.05), dims=(0.16, 0.12, 0.16), color_shift=(0.02, 0.02, 0.01)),
        DoodadPart(shape="sphere", offset=(0.04, 0.76, 0.09), dims=(0.15, 0.11, 0.15), color_shift=(0.06, 0.08, 0.04)),
        DoodadPart(shape="sphere", offset=(-0.06, 0.73, -0.10), dims=(0.14, 0.11, 0.14), color_shift=(0.05, 0.07, 0.03)),
        DoodadPart(shape="sphere", offset=(0.12, 0.65, 0.13), dims=(0.13, 0.10, 0.13), color_shift=(0.03, 0.05, 0.02)),
    ),
)