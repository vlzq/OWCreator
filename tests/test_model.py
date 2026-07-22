from owcreator.model import (
    NPC9_ROLES, NPC12_ROLES, PaletteBank, PlayerVariant, ProjectType,
    SheetKind, SheetLayout, create_project, default_palette, quantize_gba,
)


def test_presets_match_cpp_contract() -> None:
    expected = {
        ProjectType.NPC9: (16, 32, 9, SheetLayout.HORIZONTAL),
        ProjectType.NPC12: (16, 32, 12, SheetLayout.HORIZONTAL),
        ProjectType.TRAINER_FRONT: (64, 64, 1, SheetLayout.HORIZONTAL),
        ProjectType.TRAINER_BACK: (64, 64, 4, SheetLayout.VERTICAL),
        ProjectType.POKEMON_FRONT: (64, 64, 2, SheetLayout.VERTICAL),
        ProjectType.POKEMON_BACK: (64, 64, 1, SheetLayout.HORIZONTAL),
        ProjectType.POKEMON_ICON: (32, 32, 2, SheetLayout.VERTICAL),
        ProjectType.POKEMON_OVERWORLD: (32, 32, 6, SheetLayout.HORIZONTAL),
        ProjectType.FOOTPRINT: (16, 16, 1, SheetLayout.HORIZONTAL),
        ProjectType.MAP_OBJECT: (16, 16, 1, SheetLayout.HORIZONTAL),
    }
    for project_type, contract in expected.items():
        sheet = create_project(project_type).sheet
        assert (sheet.width, sheet.height, len(sheet.frames), sheet.layout) == contract


def test_npc_roles_are_identical_to_cpp() -> None:
    assert [frame.role for frame in create_project(ProjectType.NPC9).sheet.frames] == NPC9_ROLES
    assert [frame.role for frame in create_project(ProjectType.NPC12).sheet.frames] == NPC12_ROLES


def test_player_contract() -> None:
    project = create_project(ProjectType.PLAYER_EMERALD, PlayerVariant.BRENDAN)
    assert project.player_variant == PlayerVariant.BRENDAN
    assert [len(sheet.frames) for sheet in project.sheets] == [9, 9, 9, 27, 6, 4, 5, 12, 6, 1]
    assert [sheet.kind for sheet in project.sheets] == list(SheetKind)[10:20]
    assert project.sheets[5].palette_bank == PaletteBank.UNDERWATER


def test_palette_is_gba_quantized() -> None:
    palette = default_palette()
    assert len(palette) == 16
    assert all(color == quantize_gba(color) for color in palette)
