import sys
import os
import json
import shutil
import uuid
from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QPushButton,
                             QListWidget, QListWidgetItem, QFileDialog,
                             QInputDialog, QLabel, QMessageBox, QLineEdit)
from PyQt5.QtCore import Qt


CONFIG_FILE = "pets_config.json"
USER_ASSETS_DIR = "assets"
IMAGE_EXTENSIONS = {'.png', '.jpg', '.jpeg', '.bmp', '.gif', '.webp'}


def get_data_dir():
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def load_config():
    path = os.path.join(get_data_dir(), CONFIG_FILE)
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"pets": []}


def save_config(config):
    path = os.path.join(get_data_dir(), CONFIG_FILE)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(config, f, ensure_ascii=False, indent=2)


class PetEditDialog(QDialog):
    def __init__(self, pet, parent=None):
        super().__init__(parent)
        self.pet = pet
        is_new = not pet['name'] and not pet['frames']
        self.setWindowTitle("添加角色" if is_new else f"编辑角色 - {pet['name']}")
        self.setFixedSize(440, 400)
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowContextHelpButtonHint)
        self.setAcceptDrops(True)

        layout = QVBoxLayout()
        layout.setSpacing(8)

        name_layout = QHBoxLayout()
        name_layout.addWidget(QLabel("名字:"))
        self.name_edit = QLineEdit(pet['name'])
        name_layout.addWidget(self.name_edit)
        layout.addLayout(name_layout)

        layout.addWidget(QLabel("图片列表 (支持拖入):"))

        self.frame_list = QListWidget()
        self.frame_list.setStyleSheet("font-size: 13px;")
        for f in pet['frames']:
            self.frame_list.addItem(f)
        layout.addWidget(self.frame_list)

        btn_row = QHBoxLayout()
        add_btn = QPushButton("添加图片")
        add_btn.clicked.connect(self.add_frame)
        del_btn = QPushButton("删除选中")
        del_btn.clicked.connect(self.del_frame)
        btn_row.addWidget(add_btn)
        btn_row.addWidget(del_btn)
        layout.addLayout(btn_row)

        ok_cancel = QHBoxLayout()
        ok_btn = QPushButton("确定")
        ok_btn.clicked.connect(self.save)
        cancel_btn = QPushButton("取消")
        cancel_btn.clicked.connect(self.reject)
        ok_cancel.addWidget(ok_btn)
        ok_cancel.addWidget(cancel_btn)
        layout.addLayout(ok_cancel)

        tip = QLabel("提示: 可直接将图片拖入此窗口添加")
        tip.setAlignment(Qt.AlignCenter)
        tip.setStyleSheet("color: gray; font-size: 11px;")
        layout.addWidget(tip)

        self.setLayout(layout)

    def add_frame(self):
        files, _ = QFileDialog.getOpenFileNames(
            self, "选择图片", "",
            "Images (*.png *.jpg *.jpeg *.bmp *.gif *.webp)"
        )
        self._add_files(files)

    def _add_files(self, files):
        if not files:
            return
        data_dir = get_data_dir()
        asset_dir = os.path.join(data_dir, USER_ASSETS_DIR)
        os.makedirs(asset_dir, exist_ok=True)

        batch_id = uuid.uuid4().hex[:8]
        for i, src in enumerate(files):
            ext = os.path.splitext(src)[1] or ".png"
            dst_name = f"pet_{batch_id}_{i}{ext}"
            dst = os.path.join(asset_dir, dst_name)
            shutil.copy2(src, dst)
            self.pet['frames'].append(dst_name)
            self.frame_list.addItem(dst_name)

    def del_frame(self):
        row = self.frame_list.currentRow()
        if row >= 0:
            self.pet['frames'].pop(row)
            self.frame_list.takeItem(row)

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            for url in event.mimeData().urls():
                ext = os.path.splitext(url.toLocalFile())[1].lower()
                if ext in IMAGE_EXTENSIONS:
                    event.acceptProposedAction()
                    return

    def dropEvent(self, event):
        files = []
        for url in event.mimeData().urls():
            path = url.toLocalFile()
            ext = os.path.splitext(path)[1].lower()
            if ext in IMAGE_EXTENSIONS and os.path.isfile(path):
                files.append(path)
        self._add_files(files)

    def save(self):
        name = self.name_edit.text().strip()
        if not name:
            QMessageBox.warning(self, "提示", "请输入角色名字")
            self.name_edit.setFocus()
            return
        if not self.pet['frames']:
            QMessageBox.warning(self, "提示", "请至少添加一张图片")
            return
        self.pet['name'] = name
        self.accept()


class ConfigWizard(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.pets = []
        self.setWindowTitle("桌面宠物 - 配置向导")
        self.setFixedSize(540, 460)
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowContextHelpButtonHint)

        self._setup_ui()
        self._load_existing_pets()

    def _setup_ui(self):
        layout = QVBoxLayout()
        layout.setSpacing(10)

        title = QLabel("创建你的桌面宠物")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("font-size: 18px; font-weight: bold; margin: 10px 0;")
        layout.addWidget(title)

        self.pet_list = QListWidget()
        self.pet_list.setStyleSheet("font-size: 14px;")
        self.pet_list.itemDoubleClicked.connect(self.edit_pet)
        layout.addWidget(self.pet_list)

        btn_row = QHBoxLayout()
        self.add_btn = QPushButton("+ 添加角色")
        self.add_btn.setFixedHeight(36)
        self.add_btn.clicked.connect(self.add_pet)
        self.edit_btn = QPushButton("编辑")
        self.edit_btn.setFixedHeight(36)
        self.edit_btn.clicked.connect(self.edit_pet)
        self.del_btn = QPushButton("删除选中")
        self.del_btn.setFixedHeight(36)
        self.del_btn.clicked.connect(self.delete_pet)
        self.start_btn = QPushButton("开始!")
        self.start_btn.setFixedHeight(36)
        self.start_btn.clicked.connect(self.finish)
        btn_row.addWidget(self.add_btn)
        btn_row.addWidget(self.edit_btn)
        btn_row.addWidget(self.del_btn)
        btn_row.addWidget(self.start_btn)
        layout.addLayout(btn_row)

        tip = QLabel("提示: 选 1 张图静止不动，选 2 张以上自动播放动画")
        tip.setAlignment(Qt.AlignCenter)
        tip.setStyleSheet("color: gray; font-size: 12px;")
        layout.addWidget(tip)

        self.setLayout(layout)

    def _load_existing_pets(self):
        config = load_config()
        for pet in config.get("pets", []):
            self.pets.append(pet)
            frame_count = len(pet['frames'])
            anim_text = "张图" if frame_count >= 2 else "张图 (静止)"
            self.pet_list.addItem(
                QListWidgetItem(f"{pet['name']} ({frame_count} {anim_text})")
            )

    def add_pet(self):
        pet = {"name": "", "frames": []}
        dialog = PetEditDialog(pet, self)
        if dialog.exec_() == QDialog.Accepted:
            if not pet['name'].strip():
                pet['name'] = f"宠物 {len(self.pets) + 1}"
            self.pets.append(pet)
            frame_count = len(pet['frames'])
            anim_text = "张图" if frame_count >= 2 else "张图 (静止)"
            self.pet_list.addItem(
                QListWidgetItem(f"{pet['name']} ({frame_count} {anim_text})")
            )

    def edit_pet(self):
        row = self.pet_list.currentRow()
        if row < 0 or row >= len(self.pets):
            return
        dialog = PetEditDialog(self.pets[row], self)
        if dialog.exec_() == QDialog.Accepted:
            self._refresh_list_item(row)

    def _refresh_list_item(self, index):
        item = self.pet_list.item(index)
        if item:
            pet = self.pets[index]
            frame_count = len(pet['frames'])
            anim_text = "张图" if frame_count >= 2 else "张图 (静止)"
            item.setText(f"{pet['name']} ({frame_count} {anim_text})")

    def delete_pet(self):
        row = self.pet_list.currentRow()
        if row < 0 or row >= len(self.pets):
            return
        reply = QMessageBox.question(
            self, "删除角色",
            f"确定删除 '{self.pets[row]['name']}' 吗？",
            QMessageBox.Yes | QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            self.pets.pop(row)
            self.pet_list.takeItem(row)

    def finish(self):
        valid_pets = [p for p in self.pets if p.get('frames')]
        if not valid_pets:
            reply = QMessageBox.question(
                self, "没有角色",
                "还没有创建任何角色，确定开始吗？\n"
                "(之后可以通过托盘菜单随时添加)",
                QMessageBox.Yes | QMessageBox.No
            )
            if reply == QMessageBox.No:
                return

        save_config({"pets": valid_pets})
        self.accept()
