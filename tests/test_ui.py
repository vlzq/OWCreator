import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QEvent, QRect
from PySide6.QtGui import QColor, QImage
from PySide6.QtWidgets import QApplication

from owcreator.image_io import DetectedRegion
from owcreator.model import FrameRole, PaletteBank, ProjectType, create_project
from owcreator.ui import MainWindow, configure_application
from owcreator.widgets import PixelCanvas, RegionImportDialog


def app() -> QApplication:
    instance = QApplication.instance()
    if instance is None:
        instance = QApplication([])
        configure_application(instance)
    return instance


def test_canvas_mirror_and_move_are_pixel_exact() -> None:
    app()
    project = create_project(ProjectType.NPC12)
    project.frame.pixels[0] = 3
    canvas = PixelCanvas()
    canvas.set_project(project)
    canvas.mirror()
    assert project.frame.pixels[15] == 3
    canvas.move_content(-1, 1)
    assert project.frame.pixels[30] == 3


def test_main_window_switches_palette_banks_and_player_sheets() -> None:
    app()
    window = MainWindow()
    project = create_project(ProjectType.PLAYER_EMERALD)
    window.set_project(project, clear_history=True)
    assert window.sheet_tabs.count() == 10
    window._change_palette_bank(int(PaletteBank.REFLECTION))
    assert project.palette_bank == PaletteBank.REFLECTION
    window.change_sheet(5)
    assert project.palette_bank == PaletteBank.UNDERWATER
    window.set_language("en")
    assert window.palette_widget.title.text() == "PNG palette"
    assert not hasattr(window, "sidebar")
    assert window.sheet_tabs.isVisibleTo(window)
    reference = QImage(32, 32, QImage.Format.Format_RGBA8888)
    reference.fill(QColor(40, 80, 120, 255))
    subwindow = window._create_reference_window(reference, "test.png")
    assert subwindow.mdiArea() is window.canvas_workspace
    assert subwindow.parentWidget() is window.canvas_workspace.viewport()
    subwindow.close()
    QApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    app().processEvents()
    assert not window.reference_windows
    window.set_language("es")
    project.dirty = False
    window.close()


def test_view_menu_really_hides_and_restores_sections() -> None:
    application = app()
    window = MainWindow()
    window.set_project(create_project(ProjectType.NPC12), clear_history=True)
    window.show()
    application.processEvents()
    widgets = {
        "top_toolbar": window.topbar,
        "tools": window.tool_rail,
        "palette": window.palette_widget,
        "visualization": window.visualization_controls,
        "preview": window.preview_widget,
        "timeline": window.timeline,
        "diagnostics": window.diagnostics,
        "statusbar": window.statusBar(),
    }
    for key, widget in widgets.items():
        assert widget.isVisibleTo(window), key
        window.visibility_actions[key].trigger()
        application.processEvents()
        assert not widget.isVisibleTo(window), key
        assert not window.visibility_actions[key].isChecked()
        window.visibility_actions[key].trigger()
        application.processEvents()
        assert widget.isVisibleTo(window), key
    window.project.dirty = False
    window.close()


def test_interface_adapts_to_project_contract() -> None:
    application = app()
    window = MainWindow()
    window.show()
    application.processEvents()
    for project_type in (
        ProjectType.TRAINER_FRONT, ProjectType.POKEMON_BACK, ProjectType.FOOTPRINT,
    ):
        window.set_project(create_project(project_type), clear_history=True)
        application.processEvents()
        assert not window.timeline.isVisibleTo(window)
        assert not window.preview_widget.isVisibleTo(window)
        assert not window.palette_widget.bank_combo.isVisibleTo(window)
    window.set_project(create_project(ProjectType.NPC12), clear_history=True)
    application.processEvents()
    assert window.timeline.isVisibleTo(window)
    assert window.preview_widget.isVisibleTo(window)
    assert not window.sheet_tabs.isVisibleTo(window)
    window.set_project(create_project(ProjectType.PLAYER_EMERALD), clear_history=True)
    application.processEvents()
    assert window.sheet_tabs.isVisibleTo(window)
    assert window.palette_widget.bank_combo.isVisibleTo(window)
    assert window.variant_label.text() == "Jugador: Brendan"
    window.project.dirty = False
    window.close()


def test_every_project_type_gets_the_correct_editor_sections() -> None:
    application = app()
    window = MainWindow()
    window.show()
    contracts = {
        ProjectType.CUSTOM: (True, False, False, False),
        ProjectType.NPC9: (True, True, False, False),
        ProjectType.NPC12: (True, True, False, False),
        ProjectType.TRAINER_FRONT: (False, False, False, False),
        ProjectType.TRAINER_BACK: (True, True, False, False),
        ProjectType.POKEMON_FRONT: (True, True, False, False),
        ProjectType.POKEMON_BACK: (False, False, False, False),
        ProjectType.POKEMON_ICON: (True, True, False, False),
        ProjectType.POKEMON_OVERWORLD: (True, True, False, False),
        ProjectType.FOOTPRINT: (False, False, False, False),
        ProjectType.MAP_OBJECT: (True, False, False, False),
        ProjectType.PLAYER_EMERALD: (True, True, True, True),
    }
    for project_type, (timeline, preview, player_tabs, palette_banks) in contracts.items():
        window.set_project(create_project(project_type), clear_history=True)
        application.processEvents()
        assert window.timeline.isVisibleTo(window) is timeline, project_type
        assert window.preview_widget.isVisibleTo(window) is preview, project_type
        assert window.sheet_tabs.isVisibleTo(window) is player_tabs, project_type
        assert window.palette_widget.bank_combo.isVisibleTo(window) is palette_banks, project_type
        assert window.actions["add_frame"].isEnabled() is (not window.project.sheet.fixed_frame_count)
    window.project.dirty = False
    window.close()


def test_player_static_sheet_keeps_tabs_but_hides_animation_panels() -> None:
    application = app()
    window = MainWindow()
    window.set_project(create_project(ProjectType.PLAYER_EMERALD), clear_history=True)
    window.show()
    window.change_sheet(9)
    application.processEvents()
    assert window.sheet_tabs.isVisibleTo(window)
    assert window.palette_widget.bank_combo.isVisibleTo(window)
    assert not window.timeline.isVisibleTo(window)
    assert not window.preview_widget.isVisibleTo(window)
    assert not window.actions["view_play"].isEnabled()
    window.project.dirty = False
    window.close()


def test_view_controls_and_special_player_previews() -> None:
    app()
    window = MainWindow()
    window.set_project(create_project(ProjectType.PLAYER_EMERALD), clear_history=True)
    window.actions["view_grid"].trigger()
    assert not window.canvas.show_grid
    window.actions["view_onion"].trigger()
    assert window.canvas.onion_skin
    window.actions["view_transparency"].trigger()
    assert window.project.show_index_zero_as_transparency
    window.actions["view_play"].trigger()
    assert window.playing
    first = window.project.sheet.current_frame
    window._advance_animation()
    assert window.project.sheet.current_frame == (first + 1) % len(window.project.sheet.frames)
    window.set_playing(False)
    window.change_sheet(3)
    assert len(window.preview_widget._mode_names()) == 6
    window.preview_widget.change_mode(5)
    assert len(window.preview_widget._sequences()) == 4
    window.change_sheet(7)
    assert len(window.preview_widget._mode_names()) == 3
    window.project.dirty = False
    window.close()


def test_public_product_name_has_no_beta() -> None:
    app()
    window = MainWindow()
    assert window.windowTitle().endswith("— OWCreator")
    assert "Beta" not in window.windowTitle()
    window.close()


def test_player_tabs_view_action_and_reset_layout_are_functional() -> None:
    application = app()
    window = MainWindow()
    window.set_project(create_project(ProjectType.PLAYER_EMERALD), clear_history=True)
    window.show()
    application.processEvents()
    window.visibility_actions["player_tabs"].trigger()
    application.processEvents()
    assert not window.sheet_tabs.isVisibleTo(window)
    window.reset_layout()
    application.processEvents()
    assert window.sheet_tabs.isVisibleTo(window)
    assert all(window.section_preferences.values())
    window.project.dirty = False
    window.close()


def test_anchor_commands_match_the_cpp_behavior() -> None:
    app()
    project = create_project(ProjectType.CUSTOM)
    sheet = project.sheet
    sheet.frames.append(sheet.frames[0].copy())
    sheet.frames[0].anchor_x, sheet.frames[0].anchor_y = 7, 12
    sheet.frames[0].pixels[12 * sheet.width + 7] = 1
    sheet.frames[1].anchor_x, sheet.frames[1].anchor_y = 2, 5
    sheet.frames[1].pixels[:] = bytes(len(sheet.frames[1].pixels))
    sheet.frames[1].pixels[5 * sheet.width + 2] = 2
    canvas = PixelCanvas()
    canvas.set_project(project)
    canvas.align_all_to_current_anchor()
    assert (sheet.frames[1].anchor_x, sheet.frames[1].anchor_y) == (7, 12)
    assert sheet.frames[1].pixels[12 * sheet.width + 7] == 2
    sheet.frames[0].anchor_x, sheet.frames[0].anchor_y = 4, 14
    canvas.copy_anchor_to_all()
    assert all((frame.anchor_x, frame.anchor_y) == (4, 14) for frame in sheet.frames)


def test_region_import_dialog_keeps_the_assigned_frame_role() -> None:
    app()
    image = QImage(32, 32, QImage.Format.Format_RGBA8888)
    image.fill(QColor(0, 0, 0, 0))
    regions = [DetectedRegion(QRect(0, 0, 16, 32)), DetectedRegion(QRect(16, 0, 16, 32))]
    dialog = RegionImportDialog(
        image, regions, suggested_roles=[FrameRole.DOWN_IDLE, FrameRole.UP_IDLE],
        target_labels=["Abajo quieto", "Arriba quieto", "Derecha quieto"],
    )
    dialog.list.setCurrentRow(1)
    dialog.role_combo.setCurrentIndex(dialog.role_combo.findData(int(FrameRole.RIGHT_IDLE)))
    dialog.target_combo.setCurrentIndex(dialog.target_combo.findData(2))
    assert dialog.selected_region_specs[1][1] == FrameRole.RIGHT_IDLE
    assert dialog.selected_region_specs[1][2] == 2
    dialog.preview.selection = QRect(4, 4, 12, 20)
    dialog._add_manual_region()
    assert dialog.regions[-1].rect == QRect(4, 4, 12, 20)
    dialog.close()


def test_region_import_can_target_a_specific_fixed_frame() -> None:
    app()
    window = MainWindow()
    window.set_project(create_project(ProjectType.NPC12), clear_history=True)
    image = QImage(16, 32, QImage.Format.Format_RGBA8888)
    image.fill(QColor(0, 0, 0, 0))
    image.setPixelColor(8, 20, QColor(240, 80, 64, 255))
    window._import_regions(
        image, [(image.rect(), FrameRole.RIGHT_IDLE, 3)], False,
        rebuild_palette=True,
    )
    assert window.project.sheet.current_frame == 3
    assert window.project.sheet.frames[3].role == FrameRole.RIGHT_IDLE
    assert any(window.project.sheet.frames[3].pixels)
    assert not any(window.project.sheet.frames[0].pixels)
    window.project.dirty = False
    window.close()


def test_original_menu_groups_are_present() -> None:
    app()
    window = MainWindow()
    window.set_language("es")
    names = {action.text().replace("&", "") for action in window.menuBar().actions()}
    assert names == {"Archivo", "Editar", "Frames", "Selección", "Anclas", "Ver", "Idioma", "Ayuda"}
    assert {"view_grid", "view_onion", "view_play", "view_transparency"} <= set(window.actions)
    window.project.dirty = False
    window.close()
