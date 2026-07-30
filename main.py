#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Desktop Monkey Pet - 3 characters crawling on desktop, auto avoid windows
"""

import sys
import os
import random
import math
from PyQt5.QtWidgets import QApplication, QWidget, QSystemTrayIcon, QMenu, QAction, QDialog
from PyQt5.QtGui import QPainter, QPixmap, QTransform, QIcon, QCursor, QPolygon, QColor
from PyQt5.QtCore import Qt, QTimer, QRect, QPoint

from config_wizard import ConfigWizard, load_config, save_config, get_data_dir

# Windows API
try:
    import win32gui
    import win32con
    HAS_WIN32 = True
except ImportError:
    HAS_WIN32 = False



class WindowManager:
    """Manage desktop windows enumeration"""

    EXCLUDED_TITLES = [
        'Program Manager', 'Windows Input Experience',
        'Settings', 'Start', 'Microsoft Text Input Application',
    ]
    EXCLUDED_CLASSES = [
        'Shell_TrayWnd', 'Shell_SecondaryTrayWnd',
        'Progman', 'WorkerW',
        'Windows.UI.Core.CoreWindow',
        'ApplicationFrameWindow',
        'TaskListThumbnailWnd',
        'SysListView32',
        'tooltips_class32',
        'Dv2ControlHost',
    ]

    def __init__(self, screen_width=1920, screen_height=1080):
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.windows = []

    def enum_windows_callback(self, hwnd, windows):
        if not win32gui.IsWindowVisible(hwnd):
            return
        title = win32gui.GetWindowText(hwnd)

        class_name = win32gui.GetClassName(hwnd)
        if class_name in self.EXCLUDED_CLASSES:
            return

        if title and title in self.EXCLUDED_TITLES:
            return

        rect = win32gui.GetWindowRect(hwnd)
        w = rect[2] - rect[0]
        h = rect[3] - rect[1]
        if w < 100 or h < 100:
            return

        screen_w = self.screen_width
        screen_h = self.screen_height

        if w >= screen_w * 0.95 or h >= screen_h * 0.95:
            return

        windows.append((hwnd, title, rect))
    
    def update_windows(self):
        """Update window list"""
        if not HAS_WIN32:
            return []
        self.windows = []
        win32gui.EnumWindows(self.enum_windows_callback, self.windows)
        return self.windows
    
    def check_collision(self, x, y, width, height):
        """Check if area collides with any window"""
        pet_rect = QRect(x, y, width, height)
        for hwnd, title, rect in self.windows:
            win_rect = QRect(rect[0], rect[1], rect[2] - rect[0], rect[3] - rect[1])
            if pet_rect.intersects(win_rect):
                return True, win_rect
        return False, None


class PetSprite:
    """Pet sprite class"""
    
    def __init__(self, image_paths, screen_width, screen_height, window_manager, name=None):
        # Load animation frames
        self.size = 120
        self.frames = []
        self.flipped_frames = []
        for path in image_paths:
            pixmap = QPixmap(path).scaled(
                self.size, self.size,
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation
            )
            self.frames.append(pixmap)
            self.flipped_frames.append(pixmap.transformed(QTransform().scale(-1, 1)))
        self.pixmap = self.frames[0]
        self.name = name
        
        # Screen dimensions
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.window_manager = window_manager
        
        # Random starting position
        self.x = random.randint(0, screen_width - self.size)
        self.y = random.randint(0, screen_height - self.size)
        
        # Movement
        self.speed = random.uniform(1.5, 3.0)
        self.direction = random.uniform(0, 2 * math.pi)
        self.direction_change_timer = 0
        self.direction_change_interval = random.randint(120, 360)
        
        # Animation
        self.anim_frame = 0
        self.anim_timer = 0
        self.anim_interval = 8
        self.bob_offset = 0
        
        # Facing direction
        self.facing_right = True
        self.facing_cooldown = 0
        
        # State
        self.state = "crawling"
        self.state_timer = 0

        # Speech bubble
        self.bubble_text = None
        self.bubble_timer = 0
        self.bubble_duration = 120  # ~4 seconds at 30fps

        # Dragging
        self.dragging = False
        self.slow_timer = 0

    def contains_point(self, px, py):
        w = self.pixmap.width()
        h = self.pixmap.height()
        return self.x <= px <= self.x + w and self.y <= py <= self.y + h

    def show_bubble(self, text):
        self.bubble_text = text
        self.bubble_timer = self.bubble_duration
    
    def update(self):
        """Update one frame"""
        # Bubble timer (always tick even when dragging)
        if self.bubble_timer > 0:
            self.bubble_timer -= 1
            if self.bubble_timer <= 0:
                self.bubble_text = None

        if self.dragging:
            return

        # Animation update
        self.anim_timer += 1
        if self.anim_timer >= self.anim_interval:
            self.anim_timer = 0
            self.anim_frame = (self.anim_frame + 1) % len(self.frames)
            self.bob_offset = math.sin(self.anim_frame * math.pi / 2) * 3
        
        # State update
        self.state_timer += 1
        if self.state_timer > random.randint(600, 1200):
            self.state_timer = 0
            if random.random() < 0.15:
                self.state = "idle" if self.state == "crawling" else "crawling"
        
        if self.state == "idle":
            return
        
        # Random direction change
        self.direction_change_timer += 1
        if self.direction_change_timer >= self.direction_change_interval:
            self.direction_change_timer = 0
            self.direction_change_interval = random.randint(120, 360)
            self.direction += random.uniform(-math.pi / 7, math.pi / 7)
        
        # Slow mode after being dragged
        if self.slow_timer > 0:
            self.slow_timer -= 1

        # Calculate new position
        effective_speed = self.speed * 0.3 if self.slow_timer > 0 else self.speed
        dx = math.cos(self.direction) * effective_speed
        dy = math.sin(self.direction) * effective_speed * 0.6
        
        new_x = self.x + dx
        new_y = self.y + dy
        
        # Boundary detection
        if new_x < 0 or new_x > self.screen_width - self.size:
            self.direction = math.pi - self.direction
            new_x = max(0, min(new_x, self.screen_width - self.size))
        if new_y < 0 or new_y > self.screen_height - self.size:
            self.direction = -self.direction
            new_y = max(0, min(new_y, self.screen_height - self.size))
        
        # Window collision detection
        collision, win_rect = self.window_manager.check_collision(
            int(new_x), int(new_y), self.size, self.size
        )
        if collision:
            self.direction += math.pi + random.uniform(-0.5, 0.5)
            new_x = self.x
            new_y = self.y
        
        self.x = max(0, min(new_x, self.screen_width - self.size))
        self.y = max(0, min(new_y, self.screen_height - self.size))
        
        # Update facing (debounced: minimum 1.5s between flips, large dead zone)
        if self.facing_cooldown > 0:
            self.facing_cooldown -= 1
        elif dx > 3.0:
            self.facing_right = True
            self.facing_cooldown = 45
        elif dx < -3.0:
            self.facing_right = False
            self.facing_cooldown = 45
    
    def draw(self, painter):
        """Draw sprite"""
        draw_y = self.y + self.bob_offset
        pet_cx = self.x + self.pixmap.width() / 2

        if self.facing_right:
            painter.drawPixmap(int(self.x), int(draw_y), self.frames[self.anim_frame])
        else:
            painter.drawPixmap(int(self.x), int(draw_y), self.flipped_frames[self.anim_frame])

        # Name label
        if self.name:
            painter.save()
            font = painter.font()
            font.setPointSize(10)
            font.setBold(True)
            painter.setFont(font)
            fm = painter.fontMetrics()
            text_rect = fm.boundingRect(self.name)
            text_w = text_rect.width() + 12
            text_h = text_rect.height() + 6
            name_x = int(pet_cx - text_w / 2)
            name_y = int(draw_y + self.pixmap.height() + 3)
            painter.setBrush(QColor(0, 0, 0, 160))
            painter.setPen(Qt.NoPen)
            painter.drawRoundedRect(name_x, name_y, text_w, text_h, 5, 5)
            painter.setPen(Qt.white)
            painter.drawText(QRect(name_x, name_y, text_w, text_h), Qt.AlignCenter, self.name)
            painter.restore()

        if self.bubble_text and self.bubble_timer > 0:
            self._draw_bubble(painter, pet_cx, draw_y)

    def _draw_bubble(self, painter, cx, top_y):
        painter.save()
        text = self.bubble_text
        font = painter.font()
        font.setPointSize(14)
        font.setBold(True)
        painter.setFont(font)
        fm = painter.fontMetrics()
        text_rect = fm.boundingRect(text)
        text_w = text_rect.width() + 20
        text_h = text_rect.height() + 12
        bubble_x = int(cx - text_w / 2)
        bubble_y = int(top_y - text_h - 14)

        bubble_rect = QRect(bubble_x, bubble_y, text_w, text_h)

        painter.setBrush(Qt.white)
        painter.setPen(Qt.black)
        painter.drawRoundedRect(bubble_rect, 10, 10)

        tri = QPolygon([QPoint(int(cx), bubble_y + text_h),
                        QPoint(int(cx) - 8, bubble_y + text_h + 10),
                        QPoint(int(cx) + 8, bubble_y + text_h + 10)])
        painter.drawPolygon(tri)

        painter.setPen(Qt.black)
        painter.drawText(bubble_rect, Qt.AlignCenter, text)
        painter.restore()


class DesktopPetWindow(QWidget):
    """Main desktop pet window (fullscreen transparent)"""
    
    def __init__(self, config=None):
        super().__init__()
        
        # Window properties
        self.setWindowFlags(
            Qt.FramelessWindowHint | 
            Qt.WindowStaysOnTopHint | 
            Qt.Tool
        )
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        
        # Get screen size
        screen = QApplication.primaryScreen()
        self.screen_width = screen.size().width()
        self.screen_height = screen.size().height()
        
        self.setGeometry(0, 0, self.screen_width, self.screen_height)
        
        # Window manager
        self.window_manager = WindowManager(self.screen_width, self.screen_height)
        self.window_manager.update_windows()
        self.window_update_counter = 0
        
        # Create pet sprites from config
        self.pets = []
        self.config = config
        self._load_pets_from_config()
        
        # Animation timer
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_frame)
        self.timer.start(33)  # ~30 FPS

        # System tray icon for reliable exit
        self._setup_tray()

        # Drag state
        self.drag_pet = None
        self.drag_offset_x = 0
        self.drag_offset_y = 0
        self.setMouseTracking(True)
    
    def _load_pets_from_config(self):
        if not self.config or not self.config.get("pets"):
            return
        asset_dir = os.path.join(get_data_dir(), "assets")
        for pet_cfg in self.config["pets"]:
            frame_paths = [os.path.join(asset_dir, f) for f in pet_cfg["frames"]]
            if frame_paths and all(os.path.exists(p) for p in frame_paths):
                pet = PetSprite(frame_paths, self.screen_width, self.screen_height,
                                self.window_manager, name=pet_cfg.get("name"))
                self.pets.append(pet)

    def reload_pets(self, config):
        self.config = config
        self.pets.clear()
        self._load_pets_from_config()

    def _open_config_wizard(self):
        self.timer.stop()
        self.hide()
        wizard = ConfigWizard(self)
        if wizard.exec_() == QDialog.Accepted:
            config = load_config()
            self.reload_pets(config)
        self.show()
        self.timer.start(33)

    def _setup_tray(self):
        self.tray_icon = None

        if not QSystemTrayIcon.isSystemTrayAvailable():
            return

        tray_pixmap = QPixmap(32, 32)
        tray_pixmap.fill(Qt.transparent)
        tray_painter = QPainter(tray_pixmap)
        tray_painter.setRenderHint(QPainter.Antialiasing)
        tray_painter.setBrush(Qt.white)
        tray_painter.setPen(Qt.NoPen)
        tray_painter.drawEllipse(2, 2, 28, 28)
        tray_painter.setBrush(Qt.black)
        tray_painter.drawEllipse(10, 10, 5, 5)
        tray_painter.drawEllipse(18, 10, 5, 5)
        tray_painter.drawArc(10, 12, 12, 10, 0, -16 * 16)
        tray_painter.end()

        self.tray_icon = QSystemTrayIcon(QIcon(tray_pixmap), self)
        self.tray_icon.setToolTip("桌面宠物 - 右键打开菜单")

        self.tray_menu = QMenu()
        self.manage_action = self.tray_menu.addAction("管理角色")
        self.manage_action.triggered.connect(self._open_config_wizard)
        self.tray_menu.addSeparator()
        self.tray_quit_action = self.tray_menu.addAction("退出")
        self.tray_quit_action.triggered.connect(self.close)

        self.tray_icon.setContextMenu(self.tray_menu)
        self.tray_icon.activated.connect(self._on_tray_activated)
        self.tray_icon.show()

    def _on_tray_activated(self, reason):
        if reason == QSystemTrayIcon.DoubleClick:
            pass
        elif reason == QSystemTrayIcon.Context:
            self.tray_menu.popup(QCursor.pos())

    def closeEvent(self, event):
        if hasattr(self, 'tray_icon'):
            self.tray_icon.hide()
        super().closeEvent(event)

    def update_frame(self):
        """Update frame"""
        # Periodically update window list
        self.window_update_counter += 1
        if self.window_update_counter >= 60:
            self.window_update_counter = 0
            self.window_manager.update_windows()
        
        # Update all pets
        for pet in self.pets:
            pet.update()
        
        self.update()
    
    def paintEvent(self, event):
        """Paint event"""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setRenderHint(QPainter.SmoothPixmapTransform)
        
        # Draw all pets
        for pet in self.pets:
            pet.draw(painter)
    
    def _pet_at(self, pos):
        for pet in reversed(self.pets):
            if pet.contains_point(pos.x(), pos.y()):
                return pet
        return None

    def mousePressEvent(self, event):
        pet = self._pet_at(event.pos())

        if event.button() == Qt.LeftButton:
            if pet:
                self.drag_pet = pet
                self.drag_offset_x = pet.x - event.pos().x()
                self.drag_offset_y = pet.y - event.pos().y()
                pet.dragging = True

        elif event.button() == Qt.RightButton:
            menu = QMenu(self)
            if pet:
                call_action = menu.addAction("叫爸爸")
                call_action.triggered.connect(lambda: pet.show_bubble("爸爸"))
                menu.addSeparator()
            menu.addAction("管理角色", self._open_config_wizard)
            menu.addSeparator()
            menu.addAction("退出", self.close)
            menu.popup(event.globalPos())

    def mouseMoveEvent(self, event):
        if self.drag_pet:
            new_x = event.pos().x() + self.drag_offset_x
            new_y = event.pos().y() + self.drag_offset_y
            self.drag_pet.x = max(0, min(new_x, self.screen_width - self.drag_pet.pixmap.width()))
            self.drag_pet.y = max(0, min(new_y, self.screen_height - self.drag_pet.pixmap.height()))
            self.update()

    def mouseReleaseEvent(self, event):
        if self.drag_pet:
            self.drag_pet.dragging = False
            self.drag_pet.slow_timer = 300
            self.drag_pet = None


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("DesktopMonkeyPet")

    config = load_config()
    pets = config.get("pets", [])

    if not pets:
        print("首次启动 - 打开配置向导...")
        wizard = ConfigWizard()
        if wizard.exec_() != QDialog.Accepted:
            return
        config = load_config()
        pets = config.get("pets", [])
        print(f"配置完成! 已创建 {len(pets)} 个角色.\n")

    print(f"桌面宠物 - {len(pets)} 个角色在桌面上爬行中!")
    print("右键点击桌面或托盘图标打开菜单\n")

    window = DesktopPetWindow(config)
    window.show()

    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
