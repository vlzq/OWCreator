from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import QByteArray, QEvent, QPoint, QSettings, QSize, Qt, QTimer, QUrl
from PySide6.QtGui import QAction, QActionGroup, QColor, QDesktopServices, QFont, QIcon, QKeySequence, QPainter, QPixmap, QShortcut
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QDialog, QDialogButtonBox,
    QFileDialog, QFormLayout, QFrame, QHBoxLayout, QLabel, QMainWindow,
    QMessageBox, QMdiArea, QMdiSubWindow, QPushButton, QScrollArea, QSizeGrip, QSpinBox, QSplitter,
    QStackedWidget, QTabBar, QToolButton, QVBoxLayout, QWidget,
)

from . import APP_NAME, ORGANIZATION_NAME, REPOSITORY_URL, __version__
from .image_io import (
    apply_palette, colorref_from_qcolor, detect_regions, export_4bpp,
    export_complete_package, export_frame, export_frames, export_palette,
    export_sheet, grid_regions, import_exact_sheet, import_region_into_frame, load_image,
    palette_from_image, read_palette,
)
from .model import (
    Frame, FrameRole, PaletteBank, PlayerVariant, Project, ProjectType,
    SHEET_LABELS, SheetLayout, colorref_channels, create_custom_project, create_project,
    frame_label, make_frame, quantize_gba,
)
from .project_io import ProjectFormatError, dump as save_project_file, load as load_project_file
from .translations import LANGUAGES, tr
from .validation import Severity, format_report, validate_project
from .widgets import (
    Card, CropDialog, PaletteWidget, PixelCanvas, PreviewWidget,
    RegionImportDialog, TimelineWidget, Tool,
)


PROJECT_NAMES = {
    ProjectType.NPC9: "NPC simétrico · 9 frames",
    ProjectType.NPC12: "NPC asimétrico · 12 frames",
    ProjectType.TRAINER_FRONT: "Entrenador frontal · 64×64",
    ProjectType.TRAINER_BACK: "Entrenador espalda animado",
    ProjectType.POKEMON_FRONT: "Pokémon frontal · 2 poses",
    ProjectType.POKEMON_BACK: "Pokémon espalda · 64×64",
    ProjectType.POKEMON_ICON: "Icono Pokémon · 2 poses",
    ProjectType.POKEMON_OVERWORLD: "Pokémon overworld · 6 frames",
    ProjectType.FOOTPRINT: "Huella Pokémon · 16×16",
    ProjectType.MAP_OBJECT: "Objeto de mapa",
    ProjectType.PLAYER_EMERALD: "Jugador Emerald completo · 10 hojas",
    ProjectType.CUSTOM: "Formato personalizado",
}


TOOL_ICONS = {
    Tool.PENCIL: 0xE1F9,
    Tool.ERASER: 0xE28F,
    Tool.FILL: 0xE2E6,
    Tool.EYEDROPPER: 0xE13B,
    Tool.WAND: 0xE357,
    Tool.ANCHOR: 0xE03F,
}


TOOL_KEYS = {
    Tool.PENCIL: "pencil", Tool.ERASER: "eraser", Tool.FILL: "fill",
    Tool.EYEDROPPER: "eyedropper", Tool.WAND: "wand", Tool.ANCHOR: "anchor_tool",
}


STYLE = """
QWidget { color: #d9e6ef; font-family: "Segoe UI"; font-size: 11px; }
QMainWindow, QDialog { background: #07111b; }
QMenuBar { background:#091722; border-bottom:1px solid #1d3444; padding:3px; }
QMenuBar::item { padding:6px 10px; background:transparent; border-radius:5px; }
QMenuBar::item:selected { background:#163044; color:#65ead9; }
QMenu { background:#0e1c28; border:1px solid #294457; border-radius:8px; padding:5px; }
QMenu::item { padding:7px 28px 7px 24px; border-radius:5px; margin:1px 3px; }
QMenu::item:selected { background:#174052; color:#69f0dd; }
QFrame#TopBar { background:#0b1925; border-bottom:1px solid #1b3546; }
QFrame#ToolRail { background:#0a1722; border-right:1px solid #193244; }
QFrame#Card { background:#0d1b27; border:1px solid #1d3749; border-radius:9px; }
QFrame#TimelineCard { background:#0d1b27; border:1px solid #1d3749; border-radius:0px; }
QWidget#CanvasPanel { background:#0a1722; border:1px solid #1d3749; border-radius:0px; }
QScrollArea#RightScroll, QWidget#RightPanel { background:#07111b; border:none; }
QLabel#CardTitle { color:#eef8ff; font-size:12px; font-weight:600; padding-bottom:2px; }
QLabel#Brand { color:#f1fbff; font-size:15px; font-weight:700; }
QLabel#Accent { color:#61e9d7; }
QLabel#Muted { color:#7890a4; }
QPushButton, QToolButton, QComboBox, QSpinBox, QLineEdit {
    background:#132433; border:1px solid #284254; border-radius:6px; padding:6px 9px;
}
QPushButton:hover, QToolButton:hover, QComboBox:hover, QSpinBox:hover, QLineEdit:hover {
    border-color:#4b8aa1; background:#183044;
}
QPushButton:focus, QToolButton:focus, QComboBox:focus, QSpinBox:focus, QLineEdit:focus { border-color:#43cdbb; }
QPushButton:pressed, QToolButton:pressed { background:#1a5860; }
QPushButton:disabled, QToolButton:disabled { color:#526777; background:#0d1923; }
QPushButton#Primary { background:#145442; color:#eafff8; border-color:#287c66; font-weight:600; border-radius:7px; }
QPushButton#Violet { background:#372758; border-color:#5b4386; border-radius:7px; }
QPushButton#Blue { background:#173760; border-color:#2b5d99; border-radius:7px; }
QPushButton#Teal { background:#104a4b; border-color:#247576; border-radius:7px; }
QToolButton#ToolButton { min-width:38px; min-height:38px; padding:3px; border-radius:7px; font-family:"lucide"; font-size:19px; }
QToolButton#ToolButton:checked { background:#134f55; border:2px solid #58e3d1; color:#70f1df; }
QListWidget { background:#091722; border:1px solid #1b3445; border-radius:8px; outline:none; padding:3px; }
QListWidget::item { border:1px solid transparent; border-radius:6px; padding:5px; margin:2px; }
QListWidget::item:selected { background:#123b47; border-color:#3fcaba; color:#f1ffff; }
QCheckBox { spacing:7px; color:#aec0cd; }
QCheckBox::indicator { width:15px; height:15px; }
QCheckBox::indicator:unchecked { background:#0a1722; border:1px solid #3b5668; border-radius:4px; }
QCheckBox::indicator:checked { background:#3ed8c1; border:1px solid #73f2e0; border-radius:4px; }
QTabBar { background:#07111b; }
QTabBar::tab { background:#0d1c29; border:1px solid #1c3748; border-radius:6px; padding:7px 12px; margin-right:3px; }
QTabBar::tab:hover { background:#163044; border-color:#365c70; }
QTabBar::tab:selected { color:#6bead9; background:#133543; border-color:#43bbaa; }
QScrollArea { background:transparent; border:none; }
QScrollBar { background:transparent; width:10px; height:10px; margin:1px; }
QScrollBar::handle { background:#294657; border-radius:4px; min-width:25px; min-height:25px; }
QScrollBar::handle:hover { background:#3c667a; }
QScrollBar::add-line, QScrollBar::sub-line { width:0px; height:0px; }
QStatusBar { background:#08151f; border-top:1px solid #1b3445; color:#8ba1b1; }
QMdiArea { background:#07131d; border:1px solid #244052; border-radius:0px; }
QMdiSubWindow#ReferenceWindow { background:transparent; border:none; }
QFrame#ReferenceCard { background:#0d1b27; border:1px solid #31566a; border-radius:9px; }
QFrame#ReferenceHeader { background:#123243; border:none; border-top-left-radius:8px; border-top-right-radius:8px; }
QLabel#ReferenceTitle { color:#eaf8ff; font-weight:600; }
QToolButton#ReferenceClose { background:transparent; border:none; border-radius:5px; color:#9cb5c5; padding:1px; font-size:16px; }
QToolButton#ReferenceClose:hover { background:#84384b; color:#ffffff; }
QScrollArea#ReferenceScroll { background:#091722; border:none; border-bottom-left-radius:8px; border-bottom-right-radius:8px; }
QSplitter::handle { background:#102634; width:3px; height:3px; }
QToolTip { background:#102332; color:#f0f8fc; border:1px solid #3b6074; border-radius:5px; padding:4px 6px; }
"""


def lucide_icon(glyph: int, color: str = "#dceaf2", size: int = 20) -> QIcon:
    pixmap = QPixmap(size + 8, size + 8)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setPen(QColor(color))
    painter.setFont(QFont("lucide", size))
    painter.drawText(pixmap.rect(), Qt.AlignmentFlag.AlignCenter, chr(glyph))
    painter.end()
    return QIcon(pixmap)


class CanvasWorkspace(QMdiArea):
    """Lienzo editable con referencias flotantes confinadas a su superficie."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setViewMode(QMdiArea.ViewMode.SubWindowView)
        self.setOption(QMdiArea.AreaOption.DontMaximizeSubWindowOnActivation, True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.canvas = PixelCanvas(self.viewport())
        self.canvas.show()

    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        self.canvas.setGeometry(self.viewport().rect())
        self.canvas.lower()

    def add_reference(self, window: QMdiSubWindow) -> QMdiSubWindow:
        self.addSubWindow(window)
        self.canvas.lower()
        window.raise_()
        return window


class ReferenceWindow(QMdiSubWindow):
    """Referencia con cabecera propia, arrastre y redimensionado integrados."""

    def __init__(self, image, title: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.header: QFrame | None = None
        self.setObjectName("ReferenceWindow")
        self.setWindowFlags(Qt.WindowType.SubWindow | Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self._drag_start_global: QPoint | None = None
        self._drag_start_position = QPoint()

        card = QFrame()
        card.setObjectName("ReferenceCard")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(1, 1, 1, 1)
        layout.setSpacing(0)

        self.header = QFrame()
        self.header.setObjectName("ReferenceHeader")
        self.header.setCursor(Qt.CursorShape.SizeAllCursor)
        self.header.installEventFilter(self)
        header_layout = QHBoxLayout(self.header)
        header_layout.setContentsMargins(9, 5, 5, 5)
        header_layout.setSpacing(6)
        title_label = QLabel(title)
        title_label.setObjectName("ReferenceTitle")
        close_button = QToolButton()
        close_button.setObjectName("ReferenceClose")
        close_button.setText("×")
        close_button.setToolTip("Cerrar referencia")
        close_button.setFixedSize(24, 24)
        close_button.clicked.connect(self.close)
        header_layout.addWidget(title_label, 1)
        header_layout.addWidget(close_button)
        layout.addWidget(self.header)

        scroll = QScrollArea()
        scroll.setObjectName("ReferenceScroll")
        scroll.setWidgetResizable(True)
        label = QLabel()
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        label.setMinimumSize(170, 130)
        label.setPixmap(QPixmap.fromImage(image))
        label.setScaledContents(False)
        scroll.setWidget(label)
        layout.addWidget(scroll, 1)

        grip_row = QHBoxLayout()
        grip_row.setContentsMargins(0, 0, 3, 3)
        grip_row.addStretch()
        grip_row.addWidget(QSizeGrip(card))
        layout.addLayout(grip_row)
        self.setWidget(card)

    def eventFilter(self, watched, event) -> bool:  # noqa: N802
        if self.header is not None and watched is self.header:
            if event.type() == QEvent.Type.MouseButtonPress and event.button() == Qt.MouseButton.LeftButton:
                self._drag_start_global = event.globalPosition().toPoint()
                self._drag_start_position = self.pos()
                return True
            if event.type() == QEvent.Type.MouseMove and self._drag_start_global is not None:
                target = self._drag_start_position + event.globalPosition().toPoint() - self._drag_start_global
                parent = self.parentWidget()
                if parent is not None:
                    target.setX(max(0, min(target.x(), max(0, parent.width() - self.width()))))
                    target.setY(max(0, min(target.y(), max(0, parent.height() - self.height()))))
                self.move(target)
                return True
            if event.type() == QEvent.Type.MouseButtonRelease:
                self._drag_start_global = None
                return True
        return super().eventFilter(watched, event)


class NewProjectDialog(QDialog):
    def __init__(self, language: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.language = language
        self.setWindowTitle(tr(language, "new_title"))
        self.setMinimumWidth(470)
        layout = QVBoxLayout(self)
        heading = QLabel("Nuevo lienzo para gráficos Pokémon GBA")
        heading.setObjectName("CardTitle")
        layout.addWidget(heading)
        form = QFormLayout()
        self.project_type = QComboBox()
        for project_type, label in PROJECT_NAMES.items():
            self.project_type.addItem(label, project_type)
        self.width = QSpinBox()
        self.width.setRange(8, 256)
        self.width.setSingleStep(8)
        self.width.setValue(16)
        self.height = QSpinBox()
        self.height.setRange(8, 256)
        self.height.setSingleStep(8)
        self.height.setValue(32)
        form.addRow(tr(language, "type"), self.project_type)
        form.addRow(tr(language, "width"), self.width)
        form.addRow(tr(language, "height"), self.height)
        layout.addLayout(form)
        note = QLabel("Los presets crean automáticamente las dimensiones, los frames, sus nombres y las animaciones correctas.")
        note.setWordWrap(True)
        note.setObjectName("Muted")
        layout.addWidget(note)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self.project_type.currentIndexChanged.connect(self._update_fields)
        self._update_fields()

    def _update_fields(self) -> None:
        project_type = self.project_type.currentData()
        custom = project_type == ProjectType.CUSTOM
        self.width.setEnabled(custom)
        self.height.setEnabled(custom)

    def create(self) -> Project:
        project_type = self.project_type.currentData()
        if project_type == ProjectType.CUSTOM:
            return create_custom_project(self.width.value(), self.height.value())
        return create_project(project_type, PlayerVariant.BRENDAN)


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.settings = QSettings(ORGANIZATION_NAME, APP_NAME)
        if not self.settings.allKeys():
            legacy_settings = QSettings(ORGANIZATION_NAME, "OW Creator Beta")
            for key in legacy_settings.allKeys():
                self.settings.setValue(key, legacy_settings.value(key))
        self.language = self.settings.value("language", "es", str)
        if self.language not in LANGUAGES:
            self.language = "es"
        self.project = create_project(ProjectType.NPC9)
        self.undo_stack: list[Project] = []
        self.redo_stack: list[Project] = []
        self.clipboard_frame: Frame | None = None
        self.reference_windows: list[QMdiSubWindow] = []
        self._edit_snapshot_pending = False
        self.playing = False
        self.animation_timer = QTimer(self)
        self.section_preferences = {
            "top_toolbar": True, "tools": True, "palette": True,
            "visualization": True, "preview": True, "timeline": True,
            "player_tabs": True, "diagnostics": True, "statusbar": True,
        }
        self.setWindowTitle(APP_NAME)
        self.setMinimumSize(1120, 720)
        self.resize(1540, 920)
        icon_path = Path(__file__).resolve().parent.parent / "icon.ico"
        if icon_path.exists():
            self.setWindowIcon(QIcon(str(icon_path)))
        self._build_actions()
        self._build_ui()
        self._build_menus()
        self._connect()
        self._build_shortcuts()
        self._restore_settings()
        self.set_project(self.project, clear_history=True)
        self.setAcceptDrops(True)

    def t(self, key: str) -> str:
        return tr(self.language, key)

    def _action(self, key: str, slot, shortcut: str | QKeySequence | None = None, checkable: bool = False) -> QAction:
        action = QAction(self.t(key), self)
        action.setProperty("translation_key", key)
        action.setCheckable(checkable)
        if checkable:
            action.triggered.connect(lambda checked=False, callback=slot: callback(bool(checked)))
        else:
            action.triggered.connect(slot)
        if shortcut:
            action.setShortcut(shortcut)
        return action

    def _build_actions(self) -> None:
        self.actions: dict[str, QAction] = {}
        specs = {
            "new": (self.new_project, QKeySequence.StandardKey.New),
            "open": (self.open_project, QKeySequence.StandardKey.Open),
            "save": (self.save_project, QKeySequence.StandardKey.Save),
            "save_as": (self.save_project_as, QKeySequence.StandardKey.SaveAs),
            "exit": (self.close, QKeySequence.StandardKey.Quit),
            "undo": (self.undo, QKeySequence.StandardKey.Undo),
            "redo": (self.redo, QKeySequence.StandardKey.Redo),
            "copy_frame": (self.copy_frame, "Ctrl+Shift+C"),
            "paste_frame": (self.paste_frame, "Ctrl+Shift+V"),
            # Delete queda reservado a borrar la selección, como en la versión C++.
            "clear": (self.clear_frame, None),
            "import_image": (self.import_image, "Ctrl+Shift+I"),
            "import_frame": (self.import_frame, "Ctrl+I"),
            "import_palette": (self.import_palette, None),
            "reference": (self.add_reference, "Ctrl+R"),
            "export_frame": (self.export_current_frame, "Ctrl+E"),
            "export_sheet": (self.export_current_sheet, None),
            "export_frames": (self.export_individual_frames, None),
            "export_4bpp": (self.export_binary, None),
            "export_palette": (self.export_current_palette, None),
            "export_package": (self.export_package, None),
            "validate": (self.show_validation, "F7"),
            "mirror": (self.mirror, "H"),
            "center_h": (lambda: self.center(True, False), "Shift+H"),
            "center_v": (lambda: self.center(False, True), "Shift+V"),
            "align_feet": (self.align_feet, "L"),
            "copy_anchor_all": (self.copy_anchor_all, None),
            "select_all": (self.select_visible_content, QKeySequence.StandardKey.SelectAll),
            "clear_selection": (self.clear_selection, "Esc"),
            "add_frame": (self.add_frame, None),
            "duplicate_frame": (self.duplicate_frame, None),
            "delete_frame": (self.delete_frame, None),
            "reset_layout": (self.reset_layout, None),
            "open_guide": (self.open_guide, "F1"),
            "about": (self.about, None),
        }
        for key, (slot, shortcut) in specs.items():
            self.actions[key] = self._action(key, slot, shortcut)
        self.actions["view_grid"] = self._action("grid", self._set_grid, "G", True)
        self.actions["view_onion"] = self._action("onion", self._set_onion, "O", True)
        self.actions["view_play"] = self._action("play_animation", self.set_playing, "Space", True)
        self.actions["view_transparency"] = self._action(
            "index_transparency", self._set_transparency_from_view, None, True,
        )

    def _build_ui(self) -> None:
        central = QWidget()
        outer = QVBoxLayout(central)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        self.topbar = QFrame()
        self.topbar.setObjectName("TopBar")
        top = QHBoxLayout(self.topbar)
        top.setContentsMargins(14, 8, 14, 8)
        brand = QLabel(APP_NAME)
        brand.setObjectName("Brand")
        top.addWidget(brand)
        top.addSpacing(12)
        self.project_label = QLabel()
        self.project_label.setObjectName("Muted")
        top.addWidget(self.project_label)
        top.addStretch()
        for key, object_name, glyph in (
            ("import_image", "Primary", 0xE53C),
            ("export_sheet", "Violet", 0xE14D),
            ("validate", "Blue", 0xE06C),
            ("reference", "Teal", 0xE5C4),
        ):
            button = QPushButton(self.actions[key].text())
            button.setIcon(lucide_icon(glyph))
            button.setIconSize(QSize(18, 18))
            button.setObjectName(object_name)
            button.setProperty("action_key", key)
            button.clicked.connect(self.actions[key].trigger)
            top.addWidget(button)
        outer.addWidget(self.topbar)

        self.body_splitter = QSplitter(Qt.Orientation.Horizontal)
        self.body_splitter.setChildrenCollapsible(False)
        outer.addWidget(self.body_splitter, 1)

        self.tool_rail = QFrame()
        self.tool_rail.setObjectName("ToolRail")
        self.tool_rail.setFixedWidth(64)
        rail = QVBoxLayout(self.tool_rail)
        rail.setContentsMargins(8, 12, 8, 8)
        rail.setSpacing(7)
        self.tool_heading = self._section_label(chr(0xE12A))
        self.tool_heading.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.tool_heading.setFont(QFont("lucide", 17))
        self.tool_heading.setToolTip(self.t("tools"))
        rail.addWidget(self.tool_heading)
        self.tool_buttons: dict[Tool, QToolButton] = {}
        for tool in Tool:
            button = QToolButton()
            button.setObjectName("ToolButton")
            button.setText(chr(TOOL_ICONS[tool]))
            button.setCheckable(True)
            button.setToolTip(self.t(TOOL_KEYS[tool]))
            button.clicked.connect(lambda _checked=False, value=tool: self.select_tool(value))
            rail.addWidget(button)
            self.tool_buttons[tool] = button
        self.tool_buttons[Tool.PENCIL].setChecked(True)
        rail.addSpacing(6)
        for key, glyph in (("mirror", 0xE35E), ("center_h", 0xE26C), ("center_v", 0xE26D), ("align_feet", 0xE278)):
            button = QToolButton()
            button.setObjectName("ToolButton")
            button.setText(chr(glyph))
            button.setToolTip(self.actions[key].text())
            button.clicked.connect(self.actions[key].trigger)
            button.setProperty("action_key", key)
            rail.addWidget(button)
        rail.addStretch()
        self.body_splitter.addWidget(self.tool_rail)

        center = QWidget()
        center.setObjectName("CanvasPanel")
        center_layout = QVBoxLayout(center)
        center_layout.setContentsMargins(10, 10, 10, 8)
        center_layout.setSpacing(8)
        canvas_header = QHBoxLayout()
        self.canvas_title = QLabel()
        self.canvas_title.setObjectName("CardTitle")
        canvas_header.addWidget(self.canvas_title)
        canvas_header.addStretch()
        self.visualization_controls = QWidget()
        visualization_layout = QHBoxLayout(self.visualization_controls)
        visualization_layout.setContentsMargins(0, 0, 0, 0)
        visualization_layout.setSpacing(8)
        self.onion_check = QCheckBox(self.t("onion"))
        self.grid_check = QCheckBox(self.t("grid"))
        self.grid_check.setChecked(True)
        self.zoom_spin = QSpinBox()
        self.zoom_spin.setRange(1, 48)
        self.zoom_spin.setValue(14)
        self.zoom_spin.setSuffix("×")
        self.zoom_label = QLabel(self.t("zoom"))
        visualization_layout.addWidget(self.onion_check)
        visualization_layout.addWidget(self.grid_check)
        visualization_layout.addWidget(self.zoom_label)
        visualization_layout.addWidget(self.zoom_spin)
        canvas_header.addWidget(self.visualization_controls)
        center_layout.addLayout(canvas_header)

        sheet_bar = QHBoxLayout()
        self.sheet_tabs = QTabBar()
        self.sheet_tabs.setShape(QTabBar.Shape.RoundedNorth)
        self.sheet_tabs.setExpanding(False)
        self.sheet_tabs.currentChanged.connect(self.change_sheet)
        self.variant_label = QLabel()
        self.variant_label.setObjectName("Muted")
        sheet_bar.addWidget(self.sheet_tabs, 1)
        sheet_bar.addWidget(self.variant_label)
        center_layout.addLayout(sheet_bar)

        self.canvas_workspace = CanvasWorkspace()
        self.canvas = self.canvas_workspace.canvas
        center_layout.addWidget(self.canvas_workspace, 1)
        self.body_splitter.addWidget(center)

        self.right_scroll = QScrollArea()
        self.right_scroll.setObjectName("RightScroll")
        self.right_scroll.setWidgetResizable(True)
        self.right_scroll.setMinimumWidth(292)
        self.right_scroll.setMaximumWidth(360)
        right = QWidget()
        right.setObjectName("RightPanel")
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(5, 10, 10, 8)
        right_layout.setSpacing(8)
        self.palette_widget = PaletteWidget(self.t("palette"))
        self.preview_widget = PreviewWidget(self.t("preview"))
        self.diagnostics = Card(self.t("diagnostics"))
        self.diagnostics_label = QLabel()
        self.diagnostics_label.setWordWrap(True)
        self.diagnostics.layout_box.addWidget(self.diagnostics_label)
        validate_button = QPushButton(self.t("validate"))
        validate_button.clicked.connect(self.show_validation)
        self.diagnostics.layout_box.addWidget(validate_button)
        right_layout.addWidget(self.palette_widget)
        right_layout.addWidget(self.preview_widget)
        right_layout.addWidget(self.diagnostics)
        right_layout.addStretch()
        self.right_scroll.setWidget(right)
        self.body_splitter.addWidget(self.right_scroll)
        self.body_splitter.setSizes([64, 1080, 320])

        self.timeline = TimelineWidget(self.t("timeline"))
        self.timeline.setObjectName("TimelineCard")
        self.timeline.setMaximumHeight(180)
        outer.addWidget(self.timeline)
        self.setCentralWidget(central)

        self.status_message = QLabel(self.t("ready"))
        self.status_position = QLabel("x: —  y: —")
        self.status_project = QLabel("GBA · 4bpp · 16 colores")
        self.statusBar().addWidget(self.status_message, 1)
        self.statusBar().addPermanentWidget(self.status_position)
        self.statusBar().addPermanentWidget(self.status_project)
        self.palette_widget.translate(
            self.t("palette_bank"), self.t("normal"), self.t("reflection"),
            self.t("water"), self.t("transparency"),
        )
        self.timeline.translate(self.t("movement"))
        self.preview_widget.language = self.language

    def _section_label(self, text: str) -> QLabel:
        label = QLabel(text)
        label.setObjectName("Accent")
        return label

    def _build_menus(self) -> None:
        self.menuBar().clear()
        file_menu = self.menuBar().addMenu(self.t("file"))
        for key in ("new", "open", "save", "save_as"):
            file_menu.addAction(self.actions[key])
        file_menu.addSeparator()
        import_menu = file_menu.addMenu(self.t("import"))
        for key in ("import_image", "import_frame", "import_palette", "reference"):
            import_menu.addAction(self.actions[key])
        file_menu.addSeparator()
        file_menu.addAction(self.actions["validate"])
        file_menu.addSeparator()
        export_menu = file_menu.addMenu(self.t("export"))
        for key in ("export_frame", "export_sheet", "export_frames", "export_4bpp", "export_palette", "export_package"):
            export_menu.addAction(self.actions[key])
        file_menu.addSeparator()
        file_menu.addAction(self.actions["exit"])

        edit_menu = self.menuBar().addMenu(self.t("edit"))
        for key in ("undo", "redo", "copy_frame", "paste_frame", "clear"):
            edit_menu.addAction(self.actions[key])

        frames_menu = self.menuBar().addMenu(self.t("frames"))
        for key in ("add_frame", "duplicate_frame", "delete_frame"):
            frames_menu.addAction(self.actions[key])

        selection_menu = self.menuBar().addMenu(self.t("selection"))
        for key in ("select_all", "center_h", "center_v", "clear_selection"):
            selection_menu.addAction(self.actions[key])

        anchors_menu = self.menuBar().addMenu(self.t("anchors"))
        anchors_menu.addAction(self.actions["copy_anchor_all"])
        anchors_menu.addAction(self.actions["align_feet"])

        view_menu = self.menuBar().addMenu(self.t("view"))
        self.visibility_actions: dict[str, QAction] = {}
        for key in (
            "top_toolbar", "tools", "palette", "visualization", "preview",
            "timeline", "player_tabs", "diagnostics", "statusbar",
        ):
            action = self._action(
                key, lambda checked, section=key: self._set_section_visible(section, checked), checkable=True,
            )
            action.setChecked(self.section_preferences[key])
            view_menu.addAction(action)
            self.visibility_actions[key] = action
        view_menu.addSeparator()
        for key in ("view_grid", "view_onion", "view_play", "view_transparency"):
            view_menu.addAction(self.actions[key])
        view_menu.addSeparator()
        view_menu.addAction(self.actions["reset_layout"])

        language_menu = self.menuBar().addMenu(self.t("language"))
        group = QActionGroup(self)
        group.setExclusive(True)
        for code, name in LANGUAGES.items():
            action = QAction(name, self, checkable=True)
            action.setChecked(code == self.language)
            action.triggered.connect(lambda _checked=False, value=code: self.set_language(value))
            language_menu.addAction(action)
            group.addAction(action)

        help_menu = self.menuBar().addMenu(self.t("help"))
        help_menu.addAction(self.actions["open_guide"])
        help_menu.addAction(self.actions["about"])
        self._sync_view_actions()

    def _connect(self) -> None:
        self.canvas.editStarted.connect(self.begin_edit)
        self.canvas.edited.connect(self.finish_edit)
        self.canvas.colorPicked.connect(self.palette_widget.select)
        self.canvas.positionChanged.connect(lambda x, y: self.status_position.setText(f"x: {x}  y: {y}"))
        self.palette_widget.colorSelected.connect(self._select_color)
        self.palette_widget.colorEdited.connect(self._edit_color)
        self.palette_widget.transparencyChanged.connect(self._set_transparency)
        self.palette_widget.bankChanged.connect(self._change_palette_bank)
        self.timeline.currentFrameChanged.connect(self.change_frame)
        self.timeline.playRequested.connect(lambda: self.set_playing(not self.playing))
        self.timeline.addRequested.connect(self.add_frame)
        self.timeline.deleteRequested.connect(self.delete_frame)
        self.timeline.duplicateRequested.connect(self.duplicate_frame)
        self.timeline.roleChanged.connect(self.change_frame_role)
        self.onion_check.toggled.connect(self._set_onion)
        self.grid_check.toggled.connect(self._set_grid)
        self.zoom_spin.valueChanged.connect(self.canvas.set_zoom)
        self.animation_timer.setInterval(220)
        self.animation_timer.timeout.connect(self._advance_animation)

    def _build_shortcuts(self) -> None:
        self.shortcuts: list[QShortcut] = []
        bindings = {
            "B": lambda: self.select_tool(Tool.PENCIL),
            "E": lambda: self.select_tool(Tool.ERASER),
            "F": lambda: self.select_tool(Tool.FILL),
            "I": lambda: self.select_tool(Tool.EYEDROPPER),
            "W": lambda: self.select_tool(Tool.WAND),
            "A": lambda: self.select_tool(Tool.ANCHOR),
            "+": lambda: self.zoom_spin.setValue(self.zoom_spin.value() + 1),
            "-": lambda: self.zoom_spin.setValue(self.zoom_spin.value() - 1),
        }
        for sequence, slot in bindings.items():
            shortcut = QShortcut(QKeySequence(sequence), self)
            shortcut.setContext(Qt.ShortcutContext.ApplicationShortcut)
            shortcut.activated.connect(slot)
            self.shortcuts.append(shortcut)

    def _restore_settings(self) -> None:
        geometry = self.settings.value("geometry", QByteArray())
        state = self.settings.value("windowState", QByteArray())
        if geometry:
            self.restoreGeometry(geometry)
        if state:
            self.restoreState(state)

    def closeEvent(self, event) -> None:  # noqa: N802
        if not self.confirm_discard():
            event.ignore()
            return
        self.settings.setValue("geometry", self.saveGeometry())
        self.settings.setValue("windowState", self.saveState())
        self.settings.setValue("language", self.language)
        event.accept()

    def dragEnterEvent(self, event) -> None:  # noqa: N802
        urls = event.mimeData().urls() if event.mimeData().hasUrls() else []
        if urls and Path(urls[0].toLocalFile()).suffix.lower() in {".owc", ".png", ".bmp", ".gif", ".jpg", ".jpeg"}:
            event.acceptProposedAction()

    def dropEvent(self, event) -> None:  # noqa: N802
        urls = event.mimeData().urls() if event.mimeData().hasUrls() else []
        if not urls:
            return
        path = Path(urls[0].toLocalFile())
        if path.suffix.lower() == ".owc":
            if self.confirm_discard():
                try:
                    self.set_project(load_project_file(path), clear_history=True)
                except (OSError, ValueError, ProjectFormatError) as error:
                    self.show_error(str(error))
        else:
            try:
                image = load_image(path)
                regions = detect_regions(image)
                dialog = CropDialog(image, regions, self.t("crop_title"), self.t("crop_help"), self)
                if dialog.exec() == QDialog.DialogCode.Accepted:
                    self._import_regions(image, [dialog.selection], False)
            except (OSError, ValueError) as error:
                self.show_error(str(error))
        event.acceptProposedAction()

    def confirm_discard(self) -> bool:
        if not self.project.dirty:
            return True
        answer = QMessageBox.question(
            self, self.t("confirm"), f"{self.t('unsaved')}\n{self.t('discard_question')}",
            QMessageBox.StandardButton.Discard | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Cancel,
        )
        return answer == QMessageBox.StandardButton.Discard

    def _set_section_visible(self, section: str, visible: bool) -> None:
        self.section_preferences[section] = visible
        self._apply_interface_state()

    def _sync_view_actions(self) -> None:
        if hasattr(self, "visibility_actions"):
            for key, action in self.visibility_actions.items():
                action.blockSignals(True)
                action.setChecked(self.section_preferences[key])
                action.blockSignals(False)
        if not hasattr(self, "actions"):
            return
        states = {
            "view_grid": self.canvas.show_grid if hasattr(self, "canvas") else True,
            "view_onion": self.canvas.onion_skin if hasattr(self, "canvas") else False,
            "view_play": self.playing,
            "view_transparency": self.project.show_index_zero_as_transparency,
        }
        for key, checked in states.items():
            action = self.actions.get(key)
            if action:
                action.blockSignals(True)
                action.setChecked(checked)
                action.blockSignals(False)

    def _apply_interface_state(self) -> None:
        if not hasattr(self, "timeline"):
            return
        player = self.project.project_type == ProjectType.PLAYER_EMERALD
        animated = len(self.project.sheet.frames) > 1
        timeline_allowed = not self.project.sheet.fixed_frame_count or animated

        self.topbar.setVisible(self.section_preferences["top_toolbar"])
        self.tool_rail.setVisible(self.section_preferences["tools"])
        self.visualization_controls.setVisible(self.section_preferences["visualization"])
        palette_visible = self.section_preferences["palette"]
        preview_visible = self.section_preferences["preview"] and animated
        timeline_visible = self.section_preferences["timeline"] and timeline_allowed
        diagnostics_visible = self.section_preferences["diagnostics"]
        self.palette_widget.setVisible(palette_visible)
        self.preview_widget.setVisible(preview_visible)
        self.timeline.setVisible(timeline_visible)
        tabs_visible = self.section_preferences["player_tabs"] and player
        self.sheet_tabs.setVisible(tabs_visible)
        self.variant_label.setVisible(tabs_visible)
        self.diagnostics.setVisible(diagnostics_visible)
        self.statusBar().setVisible(self.section_preferences["statusbar"])
        self.right_scroll.setVisible(palette_visible or preview_visible or diagnostics_visible)

        self.onion_check.setEnabled(animated)
        self.timeline.play_button.setEnabled(animated)
        if not animated and self.playing:
            self.set_playing(False)
        fixed = self.project.sheet.fixed_frame_count
        self.actions["add_frame"].setEnabled(not fixed)
        self.actions["duplicate_frame"].setEnabled(not fixed)
        self.actions["delete_frame"].setEnabled(not fixed and len(self.project.sheet.frames) > 1)
        self.actions["view_onion"].setEnabled(animated)
        self.actions["view_play"].setEnabled(animated)
        if hasattr(self, "visibility_actions"):
            self.visibility_actions["preview"].setEnabled(animated)
            self.visibility_actions["timeline"].setEnabled(timeline_allowed)
            self.visibility_actions["player_tabs"].setEnabled(player)
        self._sync_view_actions()

    def set_project(self, project: Project, clear_history: bool = False) -> None:
        self.set_playing(False)
        if project.project_type == ProjectType.PLAYER_EMERALD:
            project.player_variant = PlayerVariant.BRENDAN
        self.project = project
        if clear_history:
            self.undo_stack.clear()
            self.redo_stack.clear()
        self.canvas.set_project(project)
        self.palette_widget.set_project(project)
        self._sync_selected_color()
        self.preview_widget.set_project(project)
        self._refresh_sheets()
        self._apply_interface_state()
        self.refresh()

    def refresh(self) -> None:
        self.canvas.update()
        self.palette_widget.refresh()
        self.timeline.refresh(self.project)
        self.preview_widget.set_project(self.project)
        self.canvas_title.setText(f"{SHEET_LABELS[self.project.sheet.kind]}  ·  {self.project.sheet.width}×{self.project.sheet.height}")
        path = self.project.file_path.name if self.project.file_path else "Sin título.owc"
        self.project_label.setText(f"Proyecto:  {path}")
        self.setWindowTitle(f"{'*' if self.project.dirty else ''}{path} — {APP_NAME}")
        self.status_message.setText(self.t("dirty") if self.project.dirty else self.t("ready"))
        self.status_project.setText(f"{PROJECT_NAMES.get(self.project.project_type, 'Personalizado')} · {len(self.project.sheet.frames)} frames")
        self.actions["undo"].setEnabled(bool(self.undo_stack))
        self.actions["redo"].setEnabled(bool(self.redo_stack))
        self._refresh_diagnostics()
        self._sync_view_actions()

    def _refresh_sheets(self) -> None:
        self.sheet_tabs.blockSignals(True)
        while self.sheet_tabs.count():
            self.sheet_tabs.removeTab(0)
        for sheet in self.project.sheets:
            label = SHEET_LABELS[sheet.kind]
            self.sheet_tabs.addTab(label)
        self.sheet_tabs.setCurrentIndex(self.project.current_sheet)
        self.variant_label.setText(
            "Jugador: Brendan"
            if self.project.project_type == ProjectType.PLAYER_EMERALD else ""
        )
        self.sheet_tabs.blockSignals(False)

    def _refresh_diagnostics(self) -> None:
        report = validate_project(self.project)
        if report.errors:
            color, heading = "#ff6681", self.t("validation_errors")
        elif report.warnings:
            color, heading = "#f3c94d", f"{len(report.warnings)} avisos"
        else:
            color, heading = "#51d58a", self.t("validation_ok")
        details = "\n".join(f"• {issue.message}" for issue in report.issues[:4])
        self.diagnostics_label.setText(f"<span style='color:{color};font-weight:600'>{heading}</span><br>{details}")

    def begin_edit(self) -> None:
        if self._edit_snapshot_pending:
            return
        self.undo_stack.append(self.project.snapshot())
        if len(self.undo_stack) > 100:
            self.undo_stack.pop(0)
        self.redo_stack.clear()
        self._edit_snapshot_pending = True

    def finish_edit(self) -> None:
        self._edit_snapshot_pending = False
        self.project.dirty = True
        self.refresh()

    def _mutate(self, operation) -> None:
        self.begin_edit()
        operation()
        self.finish_edit()

    def undo(self) -> None:
        if not self.undo_stack:
            return
        self.redo_stack.append(self.project.snapshot())
        previous = self.undo_stack.pop()
        self.set_project(previous)

    def redo(self) -> None:
        if not self.redo_stack:
            return
        self.undo_stack.append(self.project.snapshot())
        following = self.redo_stack.pop()
        self.set_project(following)

    def new_project(self) -> None:
        if not self.confirm_discard():
            return
        dialog = NewProjectDialog(self.language, self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.set_project(dialog.create(), clear_history=True)

    def open_project(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, self.t("open"), "",
            "Proyectos e imágenes (*.owc *.png *.bmp *.gif *.jpg *.jpeg);;OWCreator (*.owc);;Imágenes (*.png *.bmp *.gif *.jpg *.jpeg);;Todos (*.*)",
        )
        if not path:
            return
        if Path(path).suffix.lower() != ".owc":
            self.open_external_path(path)
            return
        if not self.confirm_discard():
            return
        try:
            self.set_project(load_project_file(path), clear_history=True)
        except (OSError, ValueError, ProjectFormatError) as error:
            self.show_error(str(error))

    def open_external_path(self, path: str | Path) -> None:
        path = Path(path)
        if path.suffix.lower() == ".owc":
            if not self.confirm_discard():
                return
            try:
                self.set_project(load_project_file(path), clear_history=True)
            except (OSError, ValueError, ProjectFormatError) as error:
                self.show_error(str(error))
            return
        try:
            image = load_image(path)
            regions = detect_regions(image)
            dialog = CropDialog(image, regions, self.t("crop_title"), self.t("crop_help"), self)
            if dialog.exec() == QDialog.DialogCode.Accepted:
                self._import_regions(image, [dialog.selection], False)
        except (OSError, ValueError) as error:
            self.show_error(str(error))

    def save_project(self) -> bool:
        if not self.project.file_path:
            return self.save_project_as()
        try:
            save_project_file(self.project, self.project.file_path)
            self.status_message.setText(self.t("saved"))
            self.refresh()
            return True
        except (OSError, ValueError) as error:
            self.show_error(str(error))
            return False

    def save_project_as(self) -> bool:
        path, _ = QFileDialog.getSaveFileName(self, self.t("save_as"), "proyecto.owc", "OWCreator (*.owc)")
        if not path:
            return False
        if not path.lower().endswith(".owc"):
            path += ".owc"
        self.project.file_path = Path(path)
        return self.save_project()

    def select_tool(self, tool: Tool) -> None:
        self.canvas.tool = tool
        for current, button in self.tool_buttons.items():
            button.setChecked(current == tool)
        self.status_message.setText(self.t(TOOL_KEYS[tool]))

    def _select_color(self, index: int) -> None:
        self.canvas.color_index = index
        red, green, blue = colorref_channels(self.project.palette[index])
        self.status_message.setText(f"{self.t('color')} {index} · RGB {red}, {green}, {blue}")

    def _sync_selected_color(self) -> None:
        maximum = max(0, self.project.palette_count - 1)
        self.palette_widget.selected = min(self.palette_widget.selected, maximum)
        self.canvas.color_index = min(self.canvas.color_index, maximum)

    def _edit_color(self, index: int, color: QColor) -> None:
        def edit() -> None:
            self.project.palette[index] = quantize_gba(colorref_from_qcolor(color))
            self.project.dirty = True
        self._mutate(edit)

    def _set_transparency(self, value: bool) -> None:
        if self.project.show_index_zero_as_transparency != value:
            self._mutate(lambda: setattr(self.project, "show_index_zero_as_transparency", value))
        self._sync_view_actions()

    def _set_transparency_from_view(self, value: bool) -> None:
        if self.palette_widget.transparency.isChecked() != value:
            self.palette_widget.transparency.setChecked(value)
        else:
            self._set_transparency(value)

    def _change_palette_bank(self, index: int) -> None:
        if self.project.project_type != ProjectType.PLAYER_EMERALD:
            return
        self.project.selected_palette_bank = PaletteBank(index)
        self._sync_selected_color()
        self.palette_widget.refresh()
        self.canvas.update()
        self.timeline.refresh(self.project)
        self.preview_widget.set_project(self.project)

    def _set_onion(self, value: bool) -> None:
        if self.onion_check.isChecked() != value:
            self.onion_check.blockSignals(True)
            self.onion_check.setChecked(value)
            self.onion_check.blockSignals(False)
        self.canvas.onion_skin = value
        self.canvas.update()
        self._sync_view_actions()

    def _set_grid(self, value: bool) -> None:
        if self.grid_check.isChecked() != value:
            self.grid_check.blockSignals(True)
            self.grid_check.setChecked(value)
            self.grid_check.blockSignals(False)
        self.canvas.show_grid = value
        self.canvas.update()
        self._sync_view_actions()

    def set_playing(self, playing: bool) -> None:
        playing = bool(playing and len(self.project.sheet.frames) > 1)
        self.playing = playing
        if playing:
            self.animation_timer.start()
        else:
            self.animation_timer.stop()
        self.timeline.set_playing(playing)
        self._sync_view_actions()

    def _advance_animation(self) -> None:
        sheet = self.project.sheet
        if not self.playing or len(sheet.frames) <= 1:
            self.set_playing(False)
            return
        sheet.current_frame = (sheet.current_frame + 1) % len(sheet.frames)
        self.canvas.selection.clear()
        self.canvas.update()
        self.timeline.refresh(self.project)
        self.canvas_title.setText(f"{SHEET_LABELS[sheet.kind]}  ·  {frame_label(sheet, sheet.current_frame)}")

    def change_sheet(self, index: int) -> None:
        if index < 0 or index >= len(self.project.sheets) or index == self.project.current_sheet:
            return
        self.set_playing(False)
        self.project.current_sheet = index
        self.project.selected_palette_bank = self.project.sheet.palette_bank
        self.sheet_tabs.blockSignals(True)
        self.sheet_tabs.setCurrentIndex(index)
        self.sheet_tabs.blockSignals(False)
        self.canvas.selection.clear()
        self.canvas.set_project(self.project)
        self.palette_widget.set_project(self.project)
        self._apply_interface_state()
        self.refresh()

    def change_frame(self, index: int) -> None:
        if 0 <= index < len(self.project.sheet.frames):
            if self.playing:
                self.set_playing(False)
            self.project.sheet.current_frame = index
            self.canvas.selection.clear()
            self.canvas.update()
            self.preview_widget.set_project(self.project)
            self.canvas_title.setText(f"{SHEET_LABELS[self.project.sheet.kind]}  ·  {frame_label(self.project.sheet, index)}")
            role_index = self.timeline.role_combo.findData(int(self.project.frame.role))
            self.timeline.role_combo.blockSignals(True)
            self.timeline.role_combo.setCurrentIndex(max(0, role_index))
            self.timeline.role_combo.blockSignals(False)

    def change_frame_role(self, raw_role: int) -> None:
        role = FrameRole(raw_role)
        if self.project.frame.role != role:
            self._mutate(lambda: setattr(self.project.frame, "role", role))

    def add_frame(self) -> None:
        if self.project.sheet.fixed_frame_count:
            return
        def add() -> None:
            sheet = self.project.sheet
            sheet.frames.insert(sheet.current_frame + 1, make_frame(sheet.width, sheet.height))
            sheet.current_frame += 1
        self._mutate(add)

    def duplicate_frame(self) -> None:
        if self.project.sheet.fixed_frame_count:
            return
        def duplicate() -> None:
            sheet = self.project.sheet
            sheet.frames.insert(sheet.current_frame + 1, self.project.frame.copy())
            sheet.current_frame += 1
        self._mutate(duplicate)

    def delete_frame(self) -> None:
        if self.project.sheet.fixed_frame_count or len(self.project.sheet.frames) <= 1:
            return
        def delete() -> None:
            sheet = self.project.sheet
            sheet.frames.pop(sheet.current_frame)
            sheet.current_frame = min(sheet.current_frame, len(sheet.frames) - 1)
        self._mutate(delete)

    def copy_frame(self) -> None:
        self.clipboard_frame = self.project.frame.copy()
        self.status_message.setText(self.t("copy_frame"))

    def paste_frame(self) -> None:
        if not self.clipboard_frame or len(self.clipboard_frame.pixels) != len(self.project.frame.pixels):
            return
        self._mutate(lambda: self.project.frame.pixels.__setitem__(slice(None), self.clipboard_frame.pixels))

    def clear_frame(self) -> None:
        if self.canvas.selection:
            self._mutate(self.canvas.clear_selected)
        else:
            self._mutate(lambda: self.project.frame.pixels.__setitem__(slice(None), bytes(len(self.project.frame.pixels))))

    def select_visible_content(self) -> None:
        self.canvas.select_content()

    def clear_selection(self) -> None:
        self.canvas.selection.clear()
        self.canvas.update()

    def copy_anchor_all(self) -> None:
        self._mutate(self.canvas.copy_anchor_to_all)

    def mirror(self) -> None:
        self._mutate(self.canvas.mirror)

    def center(self, horizontal: bool, vertical: bool) -> None:
        self._mutate(lambda: self.canvas.center_content(horizontal, vertical))

    def align_feet(self) -> None:
        clipped = self.canvas.alignment_clipped_pixels()
        if clipped:
            answer = QMessageBox.warning(
                self, self.t("warning"),
                f"La alineación recortará {clipped} píxeles fuera del lienzo. ¿Continuar?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if answer != QMessageBox.StandardButton.Yes:
                return
        self._mutate(self.canvas.align_all_to_current_anchor)

    def _choose_image(self, title: str) -> tuple[str, object] | tuple[None, None]:
        path, _ = QFileDialog.getOpenFileName(self, title, "", "Imágenes (*.png *.bmp *.gif *.jpg *.jpeg);;Todos (*.*)")
        if not path:
            return None, None
        try:
            return path, load_image(path)
        except (OSError, ValueError) as error:
            self.show_error(str(error))
            return None, None

    def import_image(self) -> None:
        path, image = self._choose_image(self.t("import_image"))
        if not path or image is None:
            return
        sheet = self.project.sheet
        vertical = sheet.layout == SheetLayout.VERTICAL
        expected_width = sheet.width if vertical else sheet.width * len(sheet.frames)
        expected_height = sheet.height * len(sheet.frames) if vertical else sheet.height
        if image.width() == expected_width and image.height() == expected_height:
            self.begin_edit()
            imported_palette, imported_count = palette_from_image(image, self.project.palette[0])
            apply_palette(self.project, imported_palette, imported_count)
            import_exact_sheet(self.project, image)
            self.finish_edit()
            self._sync_selected_color()
            return
        regions = detect_regions(image)
        try:
            grid = grid_regions(image, sheet.width, sheet.height)
            if len(grid) > 1:
                regions = grid
        except ValueError:
            pass
        if len(regions) > 1:
            dialog = RegionImportDialog(
                image, regions, self,
                suggested_roles=[frame.role for frame in sheet.frames],
                target_labels=[frame_label(sheet, index) for index in range(len(sheet.frames))],
                start_frame=sheet.current_frame,
                allow_append=not sheet.fixed_frame_count,
            )
            if dialog.exec() != QDialog.DialogCode.Accepted:
                return
            selected = dialog.selected_region_specs
            if not selected:
                return
            self._import_regions(image, selected, dialog.append_mode)
        else:
            dialog = CropDialog(image, regions, self.t("crop_title"), self.t("crop_help"), self)
            if dialog.exec() == QDialog.DialogCode.Accepted:
                self._import_regions(image, [dialog.selection], False)

    def import_frame(self) -> None:
        path, image = self._choose_image(self.t("import_frame"))
        if not path or image is None:
            return
        regions = detect_regions(image)
        dialog = CropDialog(image, regions, self.t("crop_title"), self.t("crop_help"), self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            current = self.project.sheet.current_frame
            other_frames_have_content = any(
                any(frame.pixels) for index, frame in enumerate(self.project.sheet.frames) if index != current
            )
            self._import_regions(
                image, [dialog.selection], False,
                rebuild_palette=not other_frames_have_content,
            )

    def _import_regions(self, image, regions, append: bool, *, rebuild_palette: bool = True) -> None:
        specs: list[tuple[object, FrameRole | None, int | None]] = []
        for item in regions:
            if isinstance(item, tuple) and len(item) == 3:
                specs.append((item[0], item[1], item[2]))
            elif isinstance(item, tuple):
                specs.append((item[0], item[1], None))
            else:
                specs.append((item, None, None))
        rectangles = [rect for rect, _role, _target in specs]

        def operation() -> None:
            if rebuild_palette:
                imported_palette, imported_count = palette_from_image(image, self.project.palette[0], rectangles)
                apply_palette(self.project, imported_palette, imported_count)
            sheet = self.project.sheet
            if append and not sheet.fixed_frame_count:
                start = len(sheet.frames)
                for _ in specs:
                    sheet.frames.append(make_frame(sheet.width, sheet.height))
            else:
                start = sheet.current_frame
            imported_indices: list[int] = []
            for offset, (region, role, target) in enumerate(specs):
                index = start + offset if append or target is None else target
                if index >= len(sheet.frames):
                    if sheet.fixed_frame_count:
                        break
                    sheet.frames.append(make_frame(sheet.width, sheet.height))
                import_region_into_frame(self.project, image, region, index)
                if role is not None:
                    sheet.frames[index].role = role
                imported_indices.append(index)
            if imported_indices:
                sheet.current_frame = min(imported_indices[0], len(sheet.frames) - 1)
        self._mutate(operation)
        self._sync_selected_color()
        self.palette_widget.refresh()

    def import_palette(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, self.t("import_palette"), "", "Paletas (*.pal *.ase *.aseprite *.png);;Todos (*.*)")
        if not path:
            return
        try:
            palette, count = read_palette(path)
            self._mutate(lambda: apply_palette(self.project, palette, count))
            self._sync_selected_color()
            self.palette_widget.refresh()
        except (OSError, ValueError) as error:
            self.show_error(str(error))

    def export_current_frame(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, self.t("export_frame"), "frame.png", "PNG (*.png)")
        if path:
            self._export(lambda: export_frame(self.project, path))

    def export_current_sheet(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, self.t("export_sheet"), "spritesheet.png", "PNG (*.png)")
        if path:
            self._export(lambda: export_sheet(self.project, path))

    def export_individual_frames(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, self.t("export_frames"))
        if folder:
            self._export(lambda: export_frames(self.project, folder))

    def export_binary(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, self.t("export_4bpp"), "graphics.4bpp", "GBA 4bpp (*.4bpp *.bin)")
        if path:
            self._export(lambda: export_4bpp(self.project, path))

    def export_current_palette(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, self.t("export_palette"), "palette.pal", "Paleta GBA (*.pal)")
        if path:
            self._export(lambda: export_palette(self.project.palette, path))

    def export_package(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, self.t("export_package"))
        if folder:
            self._export(lambda: export_complete_package(self.project, folder))

    def _export(self, operation) -> None:
        report = validate_project(self.project)
        if report.errors:
            QMessageBox.critical(self, self.t("error"), format_report(report))
            return
        if report.warnings:
            answer = QMessageBox.warning(
                self, self.t("warning"), format_report(report) + "\n\n¿Exportar pese a las advertencias?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if answer != QMessageBox.StandardButton.Yes:
                return
        try:
            result = operation()
            count = len(result) if isinstance(result, list) else 1
            self.status_message.setText(f"Exportación completada · {count} archivo(s)")
        except (OSError, ValueError) as error:
            self.show_error(str(error))

    def add_reference(self) -> None:
        path, image = self._choose_image(self.t("reference"))
        if not path or image is None:
            return
        regions = detect_regions(image)
        dialog = CropDialog(image, regions, self.t("crop_title"), self.t("crop_help"), self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        crop = image.copy(dialog.selection)
        self._create_reference_window(crop, Path(path).name)

    def _create_reference_window(self, image, name: str) -> QMdiSubWindow:
        window = ReferenceWindow(image, f"Referencia · {name}")
        window.setMinimumSize(190, 170)
        window.resize(300, 280)
        self.canvas_workspace.add_reference(window)
        offset = 22 * (len(self.reference_windows) % 7)
        window.move(12 + offset, 12 + offset)
        self.reference_windows.append(window)
        window.destroyed.connect(lambda _object=None, item=window: self._reference_closed(item))
        window.show()
        window.raise_()
        return window

    def _reference_closed(self, window: QMdiSubWindow) -> None:
        self.reference_windows = [item for item in self.reference_windows if item is not window]

    def show_validation(self) -> None:
        report = validate_project(self.project)
        icon = QMessageBox.Icon.Critical if report.errors else QMessageBox.Icon.Warning if report.warnings else QMessageBox.Icon.Information
        box = QMessageBox(icon, self.t("diagnostics"), format_report(report), QMessageBox.StandardButton.Ok, self)
        box.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        box.exec()

    def reset_layout(self) -> None:
        for key in self.section_preferences:
            self.section_preferences[key] = True
        self.body_splitter.setSizes([64, 1080, 320])
        self._apply_interface_state()
        if self.reference_windows:
            self.canvas_workspace.cascadeSubWindows()

    def set_language(self, language: str) -> None:
        self.language = language
        for action in self.actions.values():
            key = action.property("translation_key")
            if key:
                action.setText(self.t(key))
        self.palette_widget.set_title(self.t("palette"))
        self.preview_widget.set_title(self.t("preview"))
        self.diagnostics.set_title(self.t("diagnostics"))
        self.timeline.set_title(self.t("timeline"))
        self.tool_heading.setToolTip(self.t("tools"))
        self.onion_check.setText(self.t("onion"))
        self.grid_check.setText(self.t("grid"))
        self.zoom_label.setText(self.t("zoom"))
        self.palette_widget.translate(
            self.t("palette_bank"), self.t("normal"), self.t("reflection"),
            self.t("water"), self.t("transparency"),
        )
        self.timeline.translate(self.t("movement"))
        self.preview_widget.language = language
        self.preview_widget._refresh_mode_controls()
        for tool, button in self.tool_buttons.items():
            button.setToolTip(self.t(TOOL_KEYS[tool]))
        for button in self.tool_rail.findChildren(QToolButton):
            key = button.property("action_key")
            if key:
                button.setToolTip(self.actions[key].text())
        for button in self.topbar.findChildren(QPushButton):
            key = button.property("action_key")
            if key:
                button.setText(self.actions[key].text())
        self._build_menus()
        self._apply_interface_state()
        self.refresh()

    def open_guide(self) -> None:
        candidates = [
            Path(sys.executable).resolve().parent / "guia" / "index.html",
            Path(__file__).resolve().parent.parent / "dist" / "guia" / "index.html",
            Path(__file__).resolve().parent.parent / "guia" / "index.html",
        ]
        guide = next((path for path in candidates if path.exists()), None)
        if guide:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(guide)))
        else:
            QMessageBox.information(self, self.t("help"), "La guía se incluirá en la carpeta final de la aplicación.")

    def about(self) -> None:
        QMessageBox.about(
            self, self.t("about"),
            f"<h3>{APP_NAME} {__version__}</h3>"
            "<p>Editor especializado en gráficos Pokémon para Game Boy Advance.</p>"
            "<p>Interfaz: PySide6 / Qt 6<br>Iconos: Lucide, licencia ISC/MIT.</p>"
            "<p>Proyecto independiente de pokeemerald-expansion; sus exportaciones están preparadas para integrarse en ese flujo.</p>"
            f"<p>Software gratuito. Código propio bajo WTFPL v2.<br>"
            f"<a href='{REPOSITORY_URL}'>Código fuente, licencias y documentación</a>.</p>",
        )

    def show_error(self, message: str) -> None:
        QMessageBox.critical(self, self.t("error"), message)


def configure_application(application: QApplication) -> None:
    application.setApplicationName(APP_NAME)
    application.setApplicationVersion(__version__)
    application.setOrganizationName(ORGANIZATION_NAME)
    application.setStyle("Fusion")
    application.setStyleSheet(STYLE)
    font = application.font()
    font.setFamily("Segoe UI")
    font.setPointSize(9)
    application.setFont(font)
