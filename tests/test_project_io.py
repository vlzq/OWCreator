from pathlib import Path

import pytest

from owcreator.model import PlayerVariant, ProjectType, create_project, quantize_gba, colorref
from owcreator.project_io import ProjectFormatError, dumps, load, loads


def test_v6_roundtrip_keeps_every_sheet_and_palette(tmp_path: Path) -> None:
    project = create_project(ProjectType.PLAYER_EMERALD, PlayerVariant.BRENDAN)
    project.sheets[0].frames[0].pixels[0] = 1
    project.sheets[0].frames[0].anchor_x = 7
    project.primary_palette[1] = quantize_gba(colorref(248, 64, 40))
    project.reflection_palette[1] = quantize_gba(colorref(80, 176, 216))
    project.underwater_palette[1] = quantize_gba(colorref(40, 104, 248))
    restored = loads(dumps(project))
    assert restored.project_type == ProjectType.PLAYER_EMERALD
    assert restored.player_variant == PlayerVariant.BRENDAN
    assert len(restored.sheets) == 10
    assert restored.sheets[0].frames[0].pixels[0] == 1
    assert restored.sheets[0].frames[0].anchor_x == 7
    assert restored.reflection_palette[1] == project.reflection_palette[1]
    assert restored.underwater_palette[1] == project.underwater_palette[1]


def test_reads_cpp_generated_v6_fixture() -> None:
    fixture = Path("build/self-test-release-0.12.0/player_pack.owc")
    if not fixture.exists():
        pytest.skip("Fixture C++ no disponible")
    project = load(fixture)
    assert project.project_type == ProjectType.PLAYER_EMERALD
    assert project.player_variant == PlayerVariant.BRENDAN
    assert [len(sheet.frames) for sheet in project.sheets] == [9, 9, 9, 27, 6, 4, 5, 12, 6, 1]


def test_rejects_invalid_project() -> None:
    with pytest.raises(ProjectFormatError):
        loads(b"not an owc")
