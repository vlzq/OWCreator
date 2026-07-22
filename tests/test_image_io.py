from pathlib import Path

import pytest
from PySide6.QtGui import QColor, QImage

from owcreator.image_io import (
    export_complete_package, frame_to_4bpp, frame_to_image, gba_palette_bytes, grid_regions,
    import_exact_sheet, import_region_into_frame, palette_from_image, read_aseprite_palette, read_gba_palette,
)
from owcreator.model import PlayerVariant, ProjectType, colorref, create_project


def test_palette_binary_is_exactly_32_bytes(tmp_path: Path) -> None:
    project = create_project(ProjectType.NPC12)
    data = gba_palette_bytes(project.palette)
    assert len(data) == 32
    path = tmp_path / "palette.pal"
    path.write_bytes(data)
    restored, count = read_gba_palette(path)
    assert count == 16
    assert restored == project.palette


def test_4bpp_packs_two_pixels_and_tiles() -> None:
    project = create_project(ProjectType.NPC12)
    frame = project.frame
    frame.pixels[0:4] = bytes([1, 2, 3, 4])
    data = frame_to_4bpp(frame, 16, 32)
    assert len(data) == 256
    assert data[0:2] == bytes([0x21, 0x43])


def test_png_render_uses_alpha_for_index_zero() -> None:
    project = create_project(ProjectType.NPC12)
    project.frame.pixels[0] = 1
    image = frame_to_image(project.frame, 16, 32, project.palette)
    assert image.pixelColor(0, 0).alpha() == 255
    assert image.pixelColor(1, 0).alpha() == 0
    editing = frame_to_image(project.frame, 16, 32, project.palette, transparent_zero=False)
    assert editing.pixelColor(1, 0).alpha() == 255


def test_exact_sheet_import_splits_frames() -> None:
    project = create_project(ProjectType.NPC12)
    image = QImage(16 * 12, 32, QImage.Format.Format_RGBA8888)
    image.fill(QColor(0, 0, 0, 0))
    for frame in range(12):
        image.setPixelColor(frame * 16, 0, QColor(20 * frame, 255 - 10 * frame, 40, 255))
    assert import_exact_sheet(project, image)
    assert all(any(frame.pixels) for frame in project.sheet.frames)


def test_grid_regions_rejects_non_divisible_image() -> None:
    image = QImage(17, 32, QImage.Format.Format_RGBA8888)
    with pytest.raises(ValueError):
        grid_regions(image, 16, 32)


def test_import_palette_uses_only_image_colors_and_keeps_user_index_zero() -> None:
    image = QImage(8, 8, QImage.Format.Format_RGBA8888)
    image.fill(QColor(0, 0, 0, 0))
    image.setPixelColor(2, 2, QColor(255, 0, 0, 255))
    index_zero = colorref(0, 255, 0)
    palette, count = palette_from_image(image, index_zero)
    assert count == 2
    assert palette[0] == index_zero
    assert palette[1] != index_zero


def test_reads_cpp_aseprite_fixtures() -> None:
    folder = Path("build/self-test-release-0.12.0")
    fixtures = [folder / "palette_modern.aseprite", folder / "palette_legacy.ase"]
    if not all(path.exists() for path in fixtures):
        pytest.skip("Fixtures C++ de Aseprite no disponibles")
    for path in fixtures:
        palette, count = read_aseprite_palette(path)
        assert 1 <= count <= 16
        assert len(palette) == 16


def test_player_package_is_always_brendan(tmp_path: Path) -> None:
    project = create_project(ProjectType.PLAYER_EMERALD, PlayerVariant.BRENDAN)
    outputs = export_complete_package(project, tmp_path)
    assert outputs
    assert any("brendan" in str(path).lower() for path in outputs)


def test_frame_by_frame_import_preserves_shared_colors() -> None:
    project = create_project(ProjectType.NPC12)
    project.primary_palette_count = 2
    project.primary_palette[1] = colorref(255, 0, 0)
    red = QImage(2, 2, QImage.Format.Format_RGBA8888)
    red.fill(QColor(0, 0, 0, 0))
    red.setPixelColor(0, 0, QColor(255, 0, 0, 255))
    import_region_into_frame(project, red, red.rect(), 0)
    first_index = project.sheet.frames[0].pixels[15 * 16 + 7]
    first_color = project.palette[first_index]

    yellow = QImage(2, 2, QImage.Format.Format_RGBA8888)
    yellow.fill(QColor(0, 0, 0, 0))
    yellow.setPixelColor(1, 1, QColor(255, 220, 0, 255))
    import_region_into_frame(project, yellow, yellow.rect(), 1)

    assert project.palette[first_index] == first_color
    assert project.palette_count == 3
    assert any(project.sheet.frames[1].pixels)
