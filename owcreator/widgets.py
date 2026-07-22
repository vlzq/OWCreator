from __future__ import annotations

from collections import deque
from enum import Enum

from PySide6.QtCore import QEvent, QPoint, QRect, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QIcon, QImage, QKeySequence, QMouseEvent, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (
    QAbstractItemView, QCheckBox, QColorDialog, QComboBox, QDialog,
    QDialogButtonBox, QFrame, QGridLayout, QHBoxLayout, QLabel, QListWidget,
    QListWidgetItem, QPushButton, QScrollArea, QSpinBox, QVBoxLayout, QWidget,
)

from .image_io import DetectedRegion, frame_to_image, qcolor_from_colorref
from .model import FrameRole, Project, SheetKind, frame_label, role_label


class Tool(Enum):
    PENCIL = "pencil"
    ERASER = "eraser"
    FILL = "fill"
    EYEDROPPER = "eyedropper"
    WAND = "wand"
    ANCHOR = "anchor"


class Card(QFrame):
    def __init__(self, title: str = "", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("Card")
        self.layout_box = QVBoxLayout(self)
        self.layout_box.setContentsMargins(12, 10, 12, 12)
        self.layout_box.setSpacing(8)
        self.title = QLabel(title)
        self.title.setObjectName("CardTitle")
        if title:
            self.layout_box.addWidget(self.title)

    def set_title(self, title: str) -> None:
        self.title.setText(title)


class PixelCanvas(QWidget):
    editStarted = Signal()
    edited = Signal()
    colorPicked = Signal(int)
    positionChanged = Signal(int, int)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.project: Project | None = None
        self.tool = Tool.PENCIL
        self.color_index = 1
        self.zoom = 14
        self.show_grid = True
        self.onion_skin = False
        self.selection: set[int] = set()
        self._drawing = False
        self._last_pixel: QPoint | None = None
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setMinimumSize(360, 320)
        self.setMouseTracking(True)
        self.setObjectName("PixelCanvas")

    def set_project(self, project: Project) -> None:
        self.project = project
        self.selection.clear()
        self.update()

    def set_zoom(self, value: int) -> None:
        self.zoom = max(1, min(48, value))
        self.update()

    def _geometry(self) -> tuple[QRect, int]:
        if not self.project:
            return QRect(), self.zoom
        sheet = self.project.sheet
        scale = min(self.zoom, max(1, (self.width() - 32) // sheet.width), max(1, (self.height() - 32) // sheet.height))
        width, height = sheet.width * scale, sheet.height * scale
        return QRect((self.width() - width) // 2, (self.height() - height) // 2, width, height), scale

    def _pixel_at(self, position: QPoint) -> QPoint | None:
        if not self.project:
            return None
        rect, scale = self._geometry()
        if not rect.contains(position):
            return None
        return QPoint((position.x() - rect.x()) // scale, (position.y() - rect.y()) // scale)

    def paintEvent(self, _event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, False)
        painter.fillRect(self.rect(), QColor("#07111b"))
        if not self.project:
            painter.setPen(QColor("#7890a4"))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "OWCreator")
            return
        sheet = self.project.sheet
        rect, scale = self._geometry()
        cell_a, cell_b = QColor("#172634"), QColor("#12202d")
        tile = max(4, scale)
        for y in range(rect.top(), rect.bottom() + 1, tile):
            for x in range(rect.left(), rect.right() + 1, tile):
                painter.fillRect(QRect(x, y, tile, tile), cell_a if ((x - rect.left()) // tile + (y - rect.top()) // tile) & 1 else cell_b)

        if self.onion_skin and sheet.current_frame > 0:
            onion = frame_to_image(
                sheet.frames[sheet.current_frame - 1], sheet.width, sheet.height,
                self.project.palette, transparent_zero=self.project.show_index_zero_as_transparency,
            )
            painter.setOpacity(0.22)
            painter.drawImage(rect, onion)
            painter.setOpacity(1.0)
        image = frame_to_image(
            self.project.frame, sheet.width, sheet.height, self.project.palette,
            transparent_zero=self.project.show_index_zero_as_transparency,
        )
        painter.drawImage(rect, image)

        if self.show_grid and scale >= 6:
            painter.setPen(QPen(QColor(60, 93, 116, 105), 1))
            for x in range(sheet.width + 1):
                painter.drawLine(rect.left() + x * scale, rect.top(), rect.left() + x * scale, rect.bottom())
            for y in range(sheet.height + 1):
                painter.drawLine(rect.left(), rect.top() + y * scale, rect.right(), rect.top() + y * scale)
        if self.selection:
            painter.setPen(QPen(QColor("#f5d04c"), 2))
            for offset in self.selection:
                x, y = offset % sheet.width, offset // sheet.width
                painter.drawRect(QRect(rect.left() + x * scale, rect.top() + y * scale, scale, scale).adjusted(1, 1, -1, -1))
        anchor = self.project.frame
        if anchor.anchor_x >= 0 and anchor.anchor_y >= 0:
            cx = rect.left() + anchor.anchor_x * scale + scale // 2
            cy = rect.top() + anchor.anchor_y * scale + scale // 2
            painter.setPen(QPen(QColor("#ff5b78"), 2))
            painter.drawLine(cx - 5, cy, cx + 5, cy)
            painter.drawLine(cx, cy - 5, cx, cy + 5)
        painter.setPen(QPen(QColor("#3a6076"), 2))
        painter.drawRect(rect.adjusted(-1, -1, 1, 1))

    def _draw_pixel(self, point: QPoint, index: int) -> bool:
        if not self.project:
            return False
        sheet = self.project.sheet
        offset = point.y() * sheet.width + point.x()
        if offset < 0 or offset >= len(self.project.frame.pixels):
            return False
        if self.project.frame.pixels[offset] == index:
            return False
        self.project.frame.pixels[offset] = index
        self.project.dirty = True
        return True

    def _draw_line(self, start: QPoint, end: QPoint, index: int) -> bool:
        dx, dy = end.x() - start.x(), end.y() - start.y()
        steps = max(abs(dx), abs(dy), 1)
        changed = False
        for step in range(steps + 1):
            point = QPoint(round(start.x() + dx * step / steps), round(start.y() + dy * step / steps))
            changed |= self._draw_pixel(point, index)
        return changed

    def _flood(
        self,
        point: QPoint,
        replacement: int,
        select_only: bool = False,
        modifiers: Qt.KeyboardModifier = Qt.KeyboardModifier.NoModifier,
    ) -> None:
        if not self.project:
            return
        sheet, frame = self.project.sheet, self.project.frame
        start = point.y() * sheet.width + point.x()
        target = frame.pixels[start]
        if not select_only and target == replacement:
            return
        queue = deque([start])
        found = {start}
        while queue:
            offset = queue.popleft()
            x, y = offset % sheet.width, offset // sheet.width
            for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                neighbor = ny * sheet.width + nx
                if 0 <= nx < sheet.width and 0 <= ny < sheet.height and neighbor not in found and frame.pixels[neighbor] == target:
                    found.add(neighbor)
                    queue.append(neighbor)
        if select_only:
            if modifiers & Qt.KeyboardModifier.ShiftModifier:
                self.selection |= found
            elif modifiers & Qt.KeyboardModifier.ControlModifier:
                self.selection -= found
            else:
                self.selection = found
        else:
            for offset in found:
                frame.pixels[offset] = replacement
            self.project.dirty = True

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        point = self._pixel_at(event.position().toPoint())
        if point is None or not self.project:
            return
        self.setFocus()
        self.positionChanged.emit(point.x(), point.y())
        if event.button() == Qt.MouseButton.RightButton or self.tool == Tool.EYEDROPPER:
            index = self.project.frame.pixels[point.y() * self.project.sheet.width + point.x()]
            self.colorPicked.emit(index)
            return
        if event.button() != Qt.MouseButton.LeftButton:
            return
        if self.tool == Tool.WAND:
            self._flood(point, 0, True, event.modifiers())
            self.update()
            return
        self.editStarted.emit()
        if self.tool == Tool.FILL:
            self._flood(point, self.color_index)
            self.edited.emit()
        elif self.tool == Tool.ANCHOR:
            if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
                for frame in self.project.sheet.frames:
                    frame.anchor_x, frame.anchor_y = point.x(), point.y()
            else:
                self.project.frame.anchor_x, self.project.frame.anchor_y = point.x(), point.y()
            self.project.dirty = True
            self.edited.emit()
        else:
            index = 0 if self.tool == Tool.ERASER else self.color_index
            if self._draw_pixel(point, index):
                self.edited.emit()
            self._drawing = True
            self._last_pixel = point
        self.update()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        point = self._pixel_at(event.position().toPoint())
        if point is not None:
            self.positionChanged.emit(point.x(), point.y())
        if not self._drawing or point is None or self._last_pixel is None:
            return
        index = 0 if self.tool == Tool.ERASER else self.color_index
        if self._draw_line(self._last_pixel, point, index):
            self.edited.emit()
            self.update()
        self._last_pixel = point

    def mouseReleaseEvent(self, _event: QMouseEvent) -> None:  # noqa: N802
        self._drawing = False
        self._last_pixel = None

    def keyPressEvent(self, event) -> None:  # noqa: N802
        if event.matches(QKeySequence.StandardKey.SelectAll):
            self.select_content()
            return
        if event.key() == Qt.Key.Key_Escape:
            self.selection.clear()
            self.update()
            return
        if event.key() == Qt.Key.Key_Delete and self.selection:
            self.editStarted.emit()
            self.clear_selected()
            self.edited.emit()
            return
        movement = {
            Qt.Key.Key_Left: (-1, 0), Qt.Key.Key_Right: (1, 0),
            Qt.Key.Key_Up: (0, -1), Qt.Key.Key_Down: (0, 1),
        }.get(event.key())
        if movement:
            self.editStarted.emit()
            factor = 8 if event.modifiers() & Qt.KeyboardModifier.ShiftModifier else 1
            self.move_content(movement[0] * factor, movement[1] * factor)
            self.edited.emit()
            return
        super().keyPressEvent(event)

    def select_content(self) -> None:
        if self.project:
            self.selection = {index for index, value in enumerate(self.project.frame.pixels) if value}
            self.update()

    def clear_selected(self) -> None:
        if not self.project or not self.selection:
            return
        for offset in self.selection:
            self.project.frame.pixels[offset] = 0
        self.selection.clear()
        self.project.dirty = True
        self.update()

    def move_content(self, dx: int, dy: int, *, move_anchor: bool | None = None) -> None:
        if not self.project:
            return
        sheet, frame = self.project.sheet, self.project.frame
        source = bytearray(frame.pixels)
        targets = self.selection or {index for index, value in enumerate(source) if value}
        if move_anchor is None:
            anchor_offset = frame.anchor_y * sheet.width + frame.anchor_x
            move_anchor = not self.selection or anchor_offset in targets
        output = bytearray(source)
        for offset in targets:
            output[offset] = 0
        moved: set[int] = set()
        for offset in targets:
            x, y = offset % sheet.width, offset // sheet.width
            nx, ny = x + dx, y + dy
            if 0 <= nx < sheet.width and 0 <= ny < sheet.height:
                target = ny * sheet.width + nx
                output[target] = source[offset]
                moved.add(target)
        frame.pixels[:] = output
        if self.selection:
            self.selection = moved
        if move_anchor:
            frame.anchor_x = max(0, min(sheet.width - 1, frame.anchor_x + dx))
            frame.anchor_y = max(0, min(sheet.height - 1, frame.anchor_y + dy))
        self.project.dirty = True
        self.update()

    def mirror(self) -> None:
        if not self.project:
            return
        sheet, frame = self.project.sheet, self.project.frame
        for y in range(sheet.height):
            row = frame.pixels[y * sheet.width:(y + 1) * sheet.width]
            row.reverse()
            frame.pixels[y * sheet.width:(y + 1) * sheet.width] = row
        frame.anchor_x = sheet.width - 1 - frame.anchor_x
        self.selection = {offset // sheet.width * sheet.width + (sheet.width - 1 - offset % sheet.width) for offset in self.selection}
        self.project.dirty = True
        self.update()

    def center_content(self, horizontal: bool, vertical: bool) -> None:
        if not self.project:
            return
        sheet, frame = self.project.sheet, self.project.frame
        occupied = list(self.selection) if self.selection else [index for index, value in enumerate(frame.pixels) if value]
        if not occupied:
            return
        xs, ys = [value % sheet.width for value in occupied], [value // sheet.width for value in occupied]
        dx = ((sheet.width - (max(xs) - min(xs) + 1)) // 2 - min(xs)) if horizontal else 0
        dy = ((sheet.height - (max(ys) - min(ys) + 1)) // 2 - min(ys)) if vertical else 0
        self.move_content(dx, dy)

    def alignment_clipped_pixels(self) -> int:
        if not self.project:
            return 0
        sheet = self.project.sheet
        reference_x, reference_y = self.project.frame.anchor_x, self.project.frame.anchor_y
        clipped = 0
        for frame in sheet.frames:
            dx, dy = reference_x - frame.anchor_x, reference_y - frame.anchor_y
            for offset, value in enumerate(frame.pixels):
                if not value:
                    continue
                x, y = offset % sheet.width, offset // sheet.width
                if not (0 <= x + dx < sheet.width and 0 <= y + dy < sheet.height):
                    clipped += 1
        return clipped

    def copy_anchor_to_all(self) -> None:
        if not self.project:
            return
        anchor_x, anchor_y = self.project.frame.anchor_x, self.project.frame.anchor_y
        for frame in self.project.sheet.frames:
            frame.anchor_x, frame.anchor_y = anchor_x, anchor_y
        self.project.dirty = True
        self.update()

    def align_all_to_current_anchor(self) -> None:
        if not self.project:
            return
        sheet = self.project.sheet
        current = sheet.current_frame
        reference_x, reference_y = self.project.frame.anchor_x, self.project.frame.anchor_y
        for index, frame in enumerate(sheet.frames):
            dx, dy = reference_x - frame.anchor_x, reference_y - frame.anchor_y
            source = bytearray(frame.pixels)
            output = bytearray(len(source))
            for offset, value in enumerate(source):
                if not value:
                    continue
                x, y = offset % sheet.width, offset // sheet.width
                nx, ny = x + dx, y + dy
                if 0 <= nx < sheet.width and 0 <= ny < sheet.height:
                    output[ny * sheet.width + nx] = value
            frame.pixels[:] = output
            frame.anchor_x, frame.anchor_y = reference_x, reference_y
            if index == current and self.selection:
                self.selection = {
                    (offset // sheet.width + dy) * sheet.width + offset % sheet.width + dx
                    for offset in self.selection
                    if 0 <= offset // sheet.width + dy < sheet.height
                    and 0 <= offset % sheet.width + dx < sheet.width
                }
        self.project.dirty = True
        self.update()


class PaletteWidget(Card):
    colorSelected = Signal(int)
    colorEdited = Signal(int, QColor)
    transparencyChanged = Signal(bool)
    bankChanged = Signal(int)

    def __init__(self, title: str, parent: QWidget | None = None) -> None:
        super().__init__(title, parent)
        self.project: Project | None = None
        self.selected = 1
        self.bank_row = QHBoxLayout()
        self.bank_label = QLabel("Banco")
        self.bank_combo = QComboBox()
        self.bank_combo.addItem("Normal", 0)
        self.bank_combo.addItem("Reflejo", 2)
        self.bank_combo.addItem("Agua", 1)
        self.bank_combo.currentIndexChanged.connect(
            lambda index: self.bankChanged.emit(int(self.bank_combo.itemData(index))) if index >= 0 else None
        )
        self.bank_row.addWidget(self.bank_label)
        self.bank_row.addWidget(self.bank_combo, 1)
        self.layout_box.addLayout(self.bank_row)
        grid = QGridLayout()
        grid.setSpacing(5)
        self.buttons: list[QPushButton] = []
        for index in range(16):
            button = QPushButton(str(index))
            button.setFixedSize(42, 34)
            button.clicked.connect(lambda _checked=False, value=index: self.select(value))
            button.installEventFilter(self)
            button.setProperty("palette_index", index)
            self.buttons.append(button)
            grid.addWidget(button, index // 4, index % 4)
        self.layout_box.addLayout(grid)
        self.transparency = QCheckBox("Mostrar color 0 como transparencia")
        self.transparency.toggled.connect(self.transparencyChanged)
        self.layout_box.addWidget(self.transparency)

    def set_project(self, project: Project) -> None:
        self.project = project
        player = project.project_type.value == 11
        self.bank_label.setVisible(player)
        self.bank_combo.setVisible(player)
        self.refresh()

    def translate(self, bank: str, normal: str, reflection: str, water: str, transparency: str) -> None:
        self.bank_label.setText(bank)
        self.bank_combo.setItemText(self.bank_combo.findData(0), normal)
        self.bank_combo.setItemText(self.bank_combo.findData(2), reflection)
        self.bank_combo.setItemText(self.bank_combo.findData(1), water)
        self.transparency.setText(transparency)

    def select(self, index: int) -> None:
        self.selected = index
        self.refresh()
        self.colorSelected.emit(index)

    def eventFilter(self, watched, event) -> bool:  # noqa: N802
        if event.type() == QEvent.Type.MouseButtonDblClick and hasattr(watched, "property"):
            index = watched.property("palette_index")
            if index is not None and self.project:
                current = qcolor_from_colorref(self.project.palette[int(index)])
                chosen = QColorDialog.getColor(current, self, f"Color {index}")
                if chosen.isValid():
                    self.colorEdited.emit(int(index), chosen)
                return True
        return super().eventFilter(watched, event)

    def refresh(self) -> None:
        if not self.project:
            return
        for index, button in enumerate(self.buttons):
            color = qcolor_from_colorref(self.project.palette[index])
            lightness = color.lightness()
            border = "#fff36b" if index == self.selected else "#385064"
            text = "#07111b" if lightness > 145 else "#ffffff"
            button.setStyleSheet(
                f"background: rgb({color.red()},{color.green()},{color.blue()}); "
                f"color:{text}; border:2px solid {border}; border-radius:5px;"
            )
            button.setEnabled(index < self.project.palette_count)
        self.transparency.blockSignals(True)
        self.transparency.setChecked(self.project.show_index_zero_as_transparency)
        self.transparency.blockSignals(False)
        self.bank_combo.blockSignals(True)
        self.bank_combo.setCurrentIndex(self.bank_combo.findData(int(self.project.palette_bank)))
        self.bank_combo.blockSignals(False)


class TimelineWidget(Card):
    currentFrameChanged = Signal(int)
    playRequested = Signal()
    addRequested = Signal()
    deleteRequested = Signal()
    duplicateRequested = Signal()
    roleChanged = Signal(int)

    def __init__(self, title: str, parent: QWidget | None = None) -> None:
        super().__init__(title, parent)
        controls = QHBoxLayout()
        self.play_button = QPushButton(chr(0xE13C))
        self.add_button = QPushButton(chr(0xE13D))
        self.delete_button = QPushButton(chr(0xE11C))
        self.duplicate_button = QPushButton(chr(0xE09E))
        for button in (self.play_button, self.add_button, self.delete_button, self.duplicate_button):
            button.setObjectName("ToolButton")
            button.setFixedSize(34, 32)
        self.play_button.clicked.connect(self.playRequested)
        self.add_button.clicked.connect(self.addRequested)
        self.delete_button.clicked.connect(self.deleteRequested)
        self.duplicate_button.clicked.connect(self.duplicateRequested)
        controls.addWidget(self.play_button)
        controls.addWidget(self.add_button)
        controls.addWidget(self.duplicate_button)
        controls.addWidget(self.delete_button)
        controls.addSpacing(12)
        self.role_label = QLabel("Movimiento")
        self.role_combo = QComboBox()
        for role in list(FrameRole)[:-1]:
            self.role_combo.addItem(role_label(role), int(role))
        self.role_combo.currentIndexChanged.connect(self._emit_role)
        controls.addWidget(self.role_label)
        controls.addWidget(self.role_combo)
        controls.addStretch()
        self.layout_box.addLayout(controls)
        self.list = QListWidget()
        self.list.setFlow(QListWidget.Flow.LeftToRight)
        self.list.setWrapping(False)
        self.list.setViewMode(QListWidget.ViewMode.IconMode)
        self.list.setResizeMode(QListWidget.ResizeMode.Adjust)
        self.list.setMovement(QListWidget.Movement.Snap)
        self.list.setIconSize(QSize(54, 64))
        self.list.setMinimumHeight(125)
        self.list.setHorizontalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.list.currentRowChanged.connect(self.currentFrameChanged)
        self.layout_box.addWidget(self.list)

    def refresh(self, project: Project) -> None:
        sheet = project.sheet
        current = sheet.current_frame
        self.list.blockSignals(True)
        self.list.clear()
        for index, frame in enumerate(sheet.frames):
            image = frame_to_image(
                frame, sheet.width, sheet.height, project.palette,
                transparent_zero=project.show_index_zero_as_transparency,
            )
            pixmap = QPixmap.fromImage(image).scaled(48, 56, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.FastTransformation)
            item = QListWidgetItem(QIcon(pixmap), frame_label(sheet, index))
            item.setTextAlignment(Qt.AlignmentFlag.AlignHCenter)
            item.setSizeHint(QSize(112, 94))
            self.list.addItem(item)
        self.list.setCurrentRow(current)
        self.list.blockSignals(False)
        self.add_button.setEnabled(not sheet.fixed_frame_count)
        self.delete_button.setEnabled(not sheet.fixed_frame_count and len(sheet.frames) > 1)
        is_npc = sheet.kind == SheetKind.NPC
        self.role_label.setVisible(is_npc)
        self.role_combo.setVisible(is_npc)
        if is_npc:
            self.role_combo.blockSignals(True)
            role_index = self.role_combo.findData(int(sheet.frames[current].role))
            self.role_combo.setCurrentIndex(max(0, role_index))
            self.role_combo.blockSignals(False)

    def _emit_role(self, index: int) -> None:
        if index >= 0:
            self.roleChanged.emit(int(self.role_combo.itemData(index)))

    def translate(self, movement: str) -> None:
        self.role_label.setText(movement)

    def set_playing(self, playing: bool) -> None:
        self.play_button.setText(chr(0xE12E) if playing else chr(0xE13C))
        self.play_button.setToolTip("Pausar" if playing else "Reproducir")


class PreviewWidget(Card):
    def __init__(self, title: str, parent: QWidget | None = None) -> None:
        super().__init__(title, parent)
        self.project: Project | None = None
        self.language = "es"
        self.tick = 0
        self.playing = True
        self.mode = 0
        controls = QHBoxLayout()
        self.play_button = QPushButton(chr(0xE12E))
        self.play_button.setObjectName("ToolButton")
        self.play_button.setFixedSize(34, 32)
        self.fps = QSpinBox()
        self.fps.setRange(1, 12)
        self.fps.setValue(6)
        self.play_button.clicked.connect(self.toggle)
        self.fps.valueChanged.connect(self._restart)
        controls.addWidget(self.play_button)
        controls.addWidget(QLabel("FPS"))
        controls.addWidget(self.fps)
        controls.addStretch()
        self.mode_label = QLabel()
        self.previous_mode = QPushButton("‹")
        self.next_mode = QPushButton("›")
        self.previous_mode.setFixedSize(28, 28)
        self.next_mode.setFixedSize(28, 28)
        self.previous_mode.clicked.connect(lambda: self.change_mode(-1))
        self.next_mode.clicked.connect(lambda: self.change_mode(1))
        controls.addWidget(self.mode_label)
        controls.addWidget(self.previous_mode)
        controls.addWidget(self.next_mode)
        self.layout_box.addLayout(controls)
        self.viewport = QWidget()
        self.viewport.setMinimumHeight(170)
        self.viewport.paintEvent = self._paint_preview  # type: ignore[method-assign]
        self.layout_box.addWidget(self.viewport)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.advance)
        self._restart()

    def set_project(self, project: Project) -> None:
        previous_kind = self.project.sheet.kind if self.project else None
        self.project = project
        if previous_kind != project.sheet.kind:
            self.mode = 0
        self.tick = 0
        self._refresh_mode_controls()
        self.viewport.update()

    def _mode_names(self) -> list[str]:
        if not self.project:
            return []
        if self.project.sheet.kind == SheetKind.PLAYER_ACRO_BIKE:
            return {
                "es": ["Movimiento normal", "Caballito atrás", "Caballito frente", "Salto atrás", "Salto frontal", "Caballito en movimiento"],
                "en": ["Normal movement", "Rear wheelie", "Front wheelie", "Rear jump", "Front jump", "Moving wheelie"],
                "pt": ["Movimento normal", "Empinar atrás", "Empinar frente", "Salto atrás", "Salto frontal", "Empinar em movimento"],
                "it": ["Movimento normale", "Impennata dietro", "Impennata davanti", "Salto dietro", "Salto frontale", "Impennata in movimento"],
            }.get(self.language, ["Movimiento normal"])
        if self.project.sheet.kind == SheetKind.PLAYER_FISHING:
            return {
                "es": ["Sacar caña", "Esperar / enganchado", "Guardar caña"],
                "en": ["Cast rod", "Wait / hooked", "Put rod away"],
                "pt": ["Lançar vara", "Esperar / fisgado", "Guardar vara"],
                "it": ["Lancia canna", "Attesa / abboccata", "Riponi canna"],
            }.get(self.language, ["Sacar caña"])
        return []

    def _refresh_mode_controls(self) -> None:
        names = self._mode_names()
        visible = len(names) > 1
        self.mode_label.setVisible(visible)
        self.previous_mode.setVisible(visible)
        self.next_mode.setVisible(visible)
        if names:
            self.mode %= len(names)
            self.mode_label.setText(names[self.mode])

    def change_mode(self, delta: int) -> None:
        names = self._mode_names()
        if not names:
            return
        self.mode = (self.mode + delta) % len(names)
        self.tick = 0
        self._refresh_mode_controls()
        self.viewport.update()

    def toggle(self) -> None:
        self.playing = not self.playing
        self.play_button.setText(chr(0xE12E) if self.playing else chr(0xE13C))
        if self.playing:
            self._restart()
        else:
            self.timer.stop()

    def _restart(self) -> None:
        self.timer.start(max(60, 1000 // self.fps.value()))

    def advance(self) -> None:
        if self.playing:
            self.tick += 1
            self.viewport.update()

    def _sequences(self) -> list[tuple[str, list[int]]]:
        if not self.project:
            return []
        sheet = self.project.sheet
        frames = sheet.frames
        by_role = {frame.role: index for index, frame in enumerate(frames)}
        names = {
            "es": ("Abajo", "Arriba", "Izquierda", "Derecha", "Animación", "Derecha (espejo)"),
            "en": ("Down", "Up", "Left", "Right", "Animation", "Right (mirrored)"),
            "pt": ("Baixo", "Cima", "Esquerda", "Direita", "Animação", "Direita (espelho)"),
            "it": ("Giù", "Su", "Sinistra", "Destra", "Animazione", "Destra (riflessa)"),
        }.get(self.language, ("Abajo", "Arriba", "Izquierda", "Derecha", "Animación", "Derecha (espejo)"))
        definitions = [
            (names[0], [FrameRole.DOWN_IDLE, FrameRole.DOWN_STEP_A, FrameRole.DOWN_IDLE, FrameRole.DOWN_STEP_B]),
            (names[1], [FrameRole.UP_IDLE, FrameRole.UP_STEP_A, FrameRole.UP_IDLE, FrameRole.UP_STEP_B]),
            (names[2], [FrameRole.LEFT_IDLE, FrameRole.LEFT_STEP_A, FrameRole.LEFT_IDLE, FrameRole.LEFT_STEP_B]),
            (names[3], [FrameRole.RIGHT_IDLE, FrameRole.RIGHT_STEP_A, FrameRole.RIGHT_IDLE, FrameRole.RIGHT_STEP_B]),
        ]
        if sheet.kind in (SheetKind.PLAYER_WALKING, SheetKind.PLAYER_RUNNING, SheetKind.PLAYER_MACH_BIKE):
            sequences = [
                (names[0], [0, 3, 0, 4]), (names[1], [1, 5, 1, 6]),
                (names[2], [2, 7, 2, 8]), (names[5], [2, 7, 2, 8]),
            ]
            return sequences
        if sheet.kind == SheetKind.PLAYER_ACRO_BIKE:
            if self.mode == 0:
                return [
                    (names[0], [0, 3, 0, 4]), (names[1], [1, 5, 1, 6]),
                    (names[2], [2, 7, 2, 8]), (names[5], [2, 7, 2, 8]),
                ]
            idle = [0, 1, 2, 2]
            back, front = [9, 13, 17, 17], [11, 15, 19, 19]
            labels = [names[0], names[1], names[2], names[5]]
            if self.mode in (1, 2):
                bases = back if self.mode == 1 else front
                return [(labels[i], [bases[i], idle[i], bases[i], idle[i]]) for i in range(4)]
            if self.mode in (3, 4):
                bases = back if self.mode == 3 else front
                return [(labels[i], [bases[i], bases[i] + 1, bases[i], bases[i] + 1]) for i in range(4)]
            moving = [[21, 10, 22, 10], [23, 14, 24, 14], [25, 18, 26, 18], [25, 18, 26, 18]]
            return [(labels[i], moving[i]) for i in range(4)]
        if sheet.kind == SheetKind.PLAYER_FISHING:
            bases = [8, 4, 0, 0]
            labels = [names[0], names[1], names[2], names[5]]
            offsets = [0, 1, 2, 3] if self.mode == 0 else [2, 3, 2, 3] if self.mode == 1 else [3, 2, 1, 0]
            return [(labels[i], [bases[i] + offset for offset in offsets]) for i in range(4)]
        if sheet.kind in (SheetKind.POKEMON_OVERWORLD, SheetKind.PLAYER_SURFING, SheetKind.PLAYER_WATERING):
            return [
                (names[0], [0, 1]), (names[1], [2, 3]),
                (names[2], [4, 5]), (names[5], [4, 5]),
            ]
        if sheet.kind == SheetKind.PLAYER_UNDERWATER:
            return [(names[0], [0]), (names[1], [1]), (names[2], [2]), (names[3], [3])]
        sequences = [(name, [by_role[role] for role in roles if role in by_role]) for name, roles in definitions]
        if sum(bool(sequence) for _, sequence in sequences) < 2:
            all_frames = list(range(len(frames)))
            return [(names[4], all_frames)]
        if not sequences[3][1] and sequences[2][1]:
            sequences[3] = (names[5], sequences[2][1])
        return [(name, sequence) for name, sequence in sequences if sequence]

    def _paint_preview(self, _event) -> None:
        painter = QPainter(self.viewport)
        painter.fillRect(self.viewport.rect(), QColor("#0a1722"))
        if not self.project:
            return
        sequences = self._sequences()
        if not sequences:
            return
        columns = 2 if len(sequences) > 1 else 1
        rows = (len(sequences) + columns - 1) // columns
        cell_width = self.viewport.width() // columns
        cell_height = self.viewport.height() // rows
        sheet = self.project.sheet
        for slot, (name, sequence) in enumerate(sequences):
            row, column = slot // columns, slot % columns
            cell = QRect(column * cell_width, row * cell_height, cell_width, cell_height)
            index = sequence[self.tick % len(sequence)]
            image = frame_to_image(
                sheet.frames[index], sheet.width, sheet.height, self.project.palette,
                transparent_zero=self.project.show_index_zero_as_transparency,
            )
            if any(word in name.lower() for word in ("espejo", "mirror", "espelho", "rifless")):
                image = image.flipped(Qt.Orientation.Horizontal)
            target_height = max(24, cell.height() - 30)
            pixmap = QPixmap.fromImage(image).scaled(cell.width() - 12, target_height, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.FastTransformation)
            x = cell.center().x() - pixmap.width() // 2
            y = cell.top() + 4
            painter.drawPixmap(x, y, pixmap)
            painter.setPen(QColor("#8ca4b8"))
            painter.drawText(QRect(cell.left(), cell.bottom() - 24, cell.width(), 22), Qt.AlignmentFlag.AlignCenter, name)


class CropCanvas(QWidget):
    selectionChanged = Signal(QRect)

    def __init__(self, image: QImage, regions: list[DetectedRegion] | None = None, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.image = image
        self.regions = regions or []
        self.selection = QRect(0, 0, image.width(), image.height())
        self._drag_start: QPoint | None = None
        self.setMinimumSize(520, 360)
        self.setMouseTracking(True)

    def _image_rect(self) -> QRect:
        scale = min((self.width() - 20) / self.image.width(), (self.height() - 20) / self.image.height())
        width, height = int(self.image.width() * scale), int(self.image.height() * scale)
        return QRect((self.width() - width) // 2, (self.height() - height) // 2, width, height)

    def _to_image(self, point: QPoint) -> QPoint:
        rect = self._image_rect()
        x = round((point.x() - rect.left()) * self.image.width() / max(1, rect.width()))
        y = round((point.y() - rect.top()) * self.image.height() / max(1, rect.height()))
        return QPoint(max(0, min(self.image.width() - 1, x)), max(0, min(self.image.height() - 1, y)))

    def _to_view(self, rect: QRect) -> QRect:
        target = self._image_rect()
        return QRect(
            target.left() + round(rect.left() * target.width() / self.image.width()),
            target.top() + round(rect.top() * target.height() / self.image.height()),
            max(1, round(rect.width() * target.width() / self.image.width())),
            max(1, round(rect.height() * target.height() / self.image.height())),
        )

    def paintEvent(self, _event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor("#07111b"))
        target = self._image_rect()
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, False)
        painter.drawImage(target, self.image)
        painter.fillRect(target, QColor(2, 8, 14, 135))
        selected = self._to_view(self.selection)
        painter.setClipRect(selected)
        painter.drawImage(target, self.image)
        painter.setClipping(False)
        painter.setPen(QPen(QColor("#4ef0dc"), 4))
        painter.drawRect(selected.adjusted(1, 1, -1, -1))
        painter.setPen(QPen(QColor("#ffffff"), 1, Qt.PenStyle.DashLine))
        painter.drawRect(selected.adjusted(5, 5, -5, -5))

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton and self._image_rect().contains(event.position().toPoint()):
            self._drag_start = self._to_image(event.position().toPoint())
            self.selection = QRect(self._drag_start, QSize(1, 1))
            self.update()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if self._drag_start is not None:
            end = self._to_image(event.position().toPoint())
            self.selection = QRect(self._drag_start, end).normalized().adjusted(0, 0, 1, 1).intersected(self.image.rect())
            self.selectionChanged.emit(self.selection)
            self.update()

    def mouseReleaseEvent(self, _event: QMouseEvent) -> None:  # noqa: N802
        self._drag_start = None

    def choose_region(self, index: int) -> None:
        if index == 0:
            self.selection = self.image.rect()
        elif 0 < index <= len(self.regions):
            self.selection = self.regions[index - 1].rect
        self.selectionChanged.emit(self.selection)
        self.update()


class CropDialog(QDialog):
    def __init__(self, image: QImage, regions: list[DetectedRegion], title: str, help_text: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(title)
        self.resize(760, 590)
        layout = QVBoxLayout(self)
        help_label = QLabel(help_text)
        help_label.setWordWrap(True)
        layout.addWidget(help_label)
        self.canvas = CropCanvas(image, regions)
        layout.addWidget(self.canvas, 1)
        row = QHBoxLayout()
        self.regions = QComboBox()
        self.regions.addItem("Imagen completa")
        for index, region in enumerate(regions):
            rect = region.rect
            self.regions.addItem(f"Región {index + 1} · {rect.width()}×{rect.height()} en {rect.x()},{rect.y()}")
        self.regions.currentIndexChanged.connect(self.canvas.choose_region)
        self.size_label = QLabel()
        self.canvas.selectionChanged.connect(self._selection_changed)
        row.addWidget(self.regions, 1)
        row.addWidget(self.size_label)
        layout.addLayout(row)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self._selection_changed(self.canvas.selection)

    def _selection_changed(self, rect: QRect) -> None:
        self.size_label.setText(f"{rect.width()} × {rect.height()} px")

    @property
    def selection(self) -> QRect:
        return self.canvas.selection


class RegionImportDialog(QDialog):
    def __init__(
        self, image: QImage, regions: list[DetectedRegion], parent: QWidget | None = None,
        suggested_roles: list[FrameRole] | None = None,
        target_labels: list[str] | None = None, start_frame: int = 0,
        allow_append: bool = True,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Elegir regiones como frames")
        self.resize(830, 620)
        self.image = image
        self.regions = regions
        self.target_labels = target_labels or []
        self.targets = [
            start_frame + index if start_frame + index < len(self.target_labels) else -1
            for index in range(len(regions))
        ]
        if suggested_roles:
            for index, region in enumerate(self.regions):
                if index < len(suggested_roles):
                    region.role = suggested_roles[index]
        layout = QVBoxLayout(self)
        help_label = QLabel(
            "Marca los objetos que quieres importar. Puedes dibujar otra selección sobre la imagen, "
            "asignarla a un frame concreto y elegir su dirección o movimiento."
        )
        help_label.setWordWrap(True)
        layout.addWidget(help_label)
        body = QHBoxLayout()
        self.list = QListWidget()
        self.list.setIconSize(QSize(72, 72))
        for index, region in enumerate(regions):
            self.list.addItem(self._make_item(index, region))
        body.addWidget(self.list, 1)
        self.preview = CropCanvas(image, regions)
        self.preview.regions = self.regions
        self.preview.setMinimumSize(470, 390)
        body.addWidget(self.preview, 2)
        self.list.currentRowChanged.connect(self._change_region)
        layout.addLayout(body, 1)

        manual = QHBoxLayout()
        add_region = QPushButton("Añadir selección manual")
        replace_region = QPushButton("Reemplazar región seleccionada")
        remove_region = QPushButton("Eliminar región")
        add_region.clicked.connect(self._add_manual_region)
        replace_region.clicked.connect(self._replace_current_region)
        remove_region.clicked.connect(self._remove_current_region)
        manual.addWidget(add_region)
        manual.addWidget(replace_region)
        manual.addWidget(remove_region)
        manual.addStretch()
        layout.addLayout(manual)

        destination_options = QHBoxLayout()
        self.mode = QComboBox()
        self.mode.addItem("Reemplazar frames asignados")
        if allow_append:
            self.mode.addItem("Añadir como frames")
        self.role_combo = QComboBox()
        for role in list(FrameRole)[:-1]:
            self.role_combo.addItem(role_label(role), int(role))
        self.role_combo.addItem("Sin asignar", int(FrameRole.CUSTOM))
        self.role_combo.currentIndexChanged.connect(self._change_role)
        self.target_combo = QComboBox()
        self.target_combo.addItem("Secuencial / automático", -1)
        for index, label in enumerate(self.target_labels):
            self.target_combo.addItem(f"{index + 1} · {label}", index)
        self.target_combo.currentIndexChanged.connect(self._change_target)
        self.target_label = QLabel("Frame de destino")
        self.target_label.setVisible(bool(self.target_labels))
        self.target_combo.setVisible(bool(self.target_labels))
        self.mode.currentIndexChanged.connect(
            lambda index: self.target_combo.setEnabled(index == 0)
        )
        all_button = QPushButton("Seleccionar todo")
        all_button.clicked.connect(lambda: self._check_all(True))
        destination_options.addWidget(self.mode)
        destination_options.addWidget(self.target_label)
        destination_options.addWidget(self.target_combo, 1)
        layout.addLayout(destination_options)
        role_options = QHBoxLayout()
        role_options.addWidget(QLabel("Dirección / movimiento"))
        role_options.addWidget(self.role_combo, 1)
        role_options.addStretch()
        role_options.addWidget(all_button)
        layout.addLayout(role_options)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        if regions:
            self.list.setCurrentRow(0)

    def _make_item(self, index: int, region: DetectedRegion) -> QListWidgetItem:
        crop = self.image.copy(region.rect)
        icon = QIcon(QPixmap.fromImage(crop).scaled(
            72, 72, Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.FastTransformation,
        ))
        item = QListWidgetItem(icon, f"Región {index + 1} · {region.rect.width()}×{region.rect.height()}")
        item.setCheckState(Qt.CheckState.Checked)
        item.setData(Qt.ItemDataRole.UserRole, index)
        return item

    def _refresh_item(self, row: int) -> None:
        if not 0 <= row < len(self.regions):
            return
        checked = self.list.item(row).checkState()
        replacement = self._make_item(row, self.regions[row])
        replacement.setCheckState(checked)
        self.list.takeItem(row)
        self.list.insertItem(row, replacement)
        self.list.setCurrentRow(row)

    def _change_region(self, row: int) -> None:
        if row < 0 or row >= len(self.regions):
            return
        self.preview.choose_region(row + 1)
        role_index = self.role_combo.findData(int(self.regions[row].role))
        self.role_combo.blockSignals(True)
        self.role_combo.setCurrentIndex(max(0, role_index))
        self.role_combo.blockSignals(False)
        target_index = self.target_combo.findData(self.targets[row])
        self.target_combo.blockSignals(True)
        self.target_combo.setCurrentIndex(max(0, target_index))
        self.target_combo.blockSignals(False)

    def _change_role(self, index: int) -> None:
        row = self.list.currentRow()
        if row < 0 or row >= len(self.regions) or index < 0:
            return
        self.regions[row].role = FrameRole(int(self.role_combo.itemData(index)))

    def _change_target(self, index: int) -> None:
        row = self.list.currentRow()
        if row < 0 or row >= len(self.targets) or index < 0:
            return
        self.targets[row] = int(self.target_combo.itemData(index))

    def _add_manual_region(self) -> None:
        rect = QRect(self.preview.selection).intersected(self.image.rect())
        if rect.isEmpty():
            return
        self.regions.append(DetectedRegion(rect, role=FrameRole.CUSTOM))
        self.targets.append(-1)
        self.list.addItem(self._make_item(len(self.regions) - 1, self.regions[-1]))
        self.list.setCurrentRow(self.list.count() - 1)

    def _replace_current_region(self) -> None:
        row = self.list.currentRow()
        if row < 0 or row >= len(self.regions):
            return
        rect = QRect(self.preview.selection).intersected(self.image.rect())
        if rect.isEmpty():
            return
        self.regions[row].rect = rect
        self._refresh_item(row)

    def _remove_current_region(self) -> None:
        row = self.list.currentRow()
        if row < 0 or row >= len(self.regions):
            return
        self.list.takeItem(row)
        self.regions.pop(row)
        self.targets.pop(row)
        for index in range(self.list.count()):
            item = self.list.item(index)
            item.setData(Qt.ItemDataRole.UserRole, index)
            item.setText(f"Región {index + 1} · {self.regions[index].rect.width()}×{self.regions[index].rect.height()}")
        if self.list.count():
            self.list.setCurrentRow(min(row, self.list.count() - 1))

    def _check_all(self, checked: bool) -> None:
        for index in range(self.list.count()):
            self.list.item(index).setCheckState(Qt.CheckState.Checked if checked else Qt.CheckState.Unchecked)

    @property
    def selected_regions(self) -> list[QRect]:
        selected: list[QRect] = []
        for row in range(self.list.count()):
            item = self.list.item(row)
            if item.checkState() == Qt.CheckState.Checked:
                selected.append(self.regions[int(item.data(Qt.ItemDataRole.UserRole))].rect)
        return selected

    @property
    def selected_region_specs(self) -> list[tuple[QRect, FrameRole, int | None]]:
        selected: list[tuple[QRect, FrameRole, int | None]] = []
        for row in range(self.list.count()):
            item = self.list.item(row)
            if item.checkState() == Qt.CheckState.Checked:
                index = int(item.data(Qt.ItemDataRole.UserRole))
                region = self.regions[index]
                target = self.targets[index]
                selected.append((region.rect, region.role, target if target >= 0 else None))
        return selected

    @property
    def append_mode(self) -> bool:
        return self.mode.currentIndex() == 1
