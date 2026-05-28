"""
居民详情弹窗 —— 查看和编辑居民完整信息

布局分区（从上到下）：
1. 基本信息：姓名（不可改）、身份证号、电话
2. 居住信息：小区、网格、楼号、单元、层、户
3. 标签区：彩色标签展示，可新增/删除标签
4. 备注区：额外信息
5. 底部按钮：编辑/保存 + 关闭
"""

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout,
    QLineEdit, QLabel, QPushButton, QFrame, QScrollArea,
    QWidget, QMessageBox,
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont

from database.resident_dao import get_resident, update_resident


class DetailPanel(QDialog):
    """居民详情弹窗（模态对话框）"""

    def __init__(self, resident_id: int, parent=None):
        super().__init__(parent)
        self._resident_id = resident_id
        self._editing = False  # 是否处于编辑模式

        self.setWindowTitle("居民详情")
        self.resize(520, 620)
        self.setMinimumSize(440, 500)

        # 去掉问号按钮
        self.setWindowFlags(
            self.windowFlags() & ~Qt.WindowType.WindowContextHelpButtonHint
        )

        self._build_ui()
        self._load_data()
        self._apply_styles()

    # ==================== 界面搭建 ====================

    def _build_ui(self):
        """搭建整体布局"""
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ---- 可滚动内容区 ----
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )

        content = QWidget()
        content.setObjectName("detailContent")
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(24, 20, 24, 20)
        content_layout.setSpacing(16)

        # 1. 基本信息区
        content_layout.addWidget(self._build_basic_section())

        # 2. 居住信息区
        content_layout.addWidget(self._build_residence_section())

        # 3. 标签区
        content_layout.addWidget(self._build_tags_section())

        # 4. 备注区
        content_layout.addWidget(self._build_notes_section())

        content_layout.addStretch()

        scroll.setWidget(content)
        root.addWidget(scroll)

        # ---- 底部按钮栏 ----
        root.addWidget(self._build_button_bar())

    def _build_basic_section(self) -> QFrame:
        """基本信息区"""
        frame = self._make_section_frame("基本信息")

        form = QFormLayout()
        form.setSpacing(12)
        form.setContentsMargins(16, 12, 16, 12)

        # 姓名（只读）
        self._name_label = QLabel("—")
        self._name_label.setObjectName("fieldValue")
        form.addRow(self._make_label("姓名："), self._name_label)

        # 身份证号
        self._id_card_edit = QLineEdit()
        self._id_card_edit.setPlaceholderText("18位身份证号")
        self._id_card_edit.setReadOnly(True)
        form.addRow(self._make_label("身份证号："), self._id_card_edit)

        # 电话
        self._phone_edit = QLineEdit()
        self._phone_edit.setPlaceholderText("手机号码")
        self._phone_edit.setReadOnly(True)
        form.addRow(self._make_label("电话："), self._phone_edit)

        frame.layout().addLayout(form)
        return frame

    def _build_residence_section(self) -> QFrame:
        """居住信息区"""
        frame = self._make_section_frame("居住信息")

        form = QFormLayout()
        form.setSpacing(12)
        form.setContentsMargins(16, 12, 16, 12)

        self._community_edit = QLineEdit()
        self._community_edit.setPlaceholderText("如：阳光花园")
        self._community_edit.setReadOnly(True)
        form.addRow(self._make_label("小区："), self._community_edit)

        self._grid_edit = QLineEdit()
        self._grid_edit.setPlaceholderText("如：第一网格")
        self._grid_edit.setReadOnly(True)
        form.addRow(self._make_label("网格："), self._grid_edit)

        # 楼号 + 单元 放一行
        row1 = QHBoxLayout()
        row1.setSpacing(12)
        self._building_edit = QLineEdit()
        self._building_edit.setPlaceholderText("楼号")
        self._building_edit.setReadOnly(True)
        row1.addWidget(self._building_edit)

        self._unit_edit = QLineEdit()
        self._unit_edit.setPlaceholderText("单元")
        self._unit_edit.setReadOnly(True)
        row1.addWidget(self._unit_edit)

        form.addRow(self._make_label("楼号/单元："), row1)

        # 层 + 户 放一行
        row2 = QHBoxLayout()
        row2.setSpacing(12)
        self._floor_edit = QLineEdit()
        self._floor_edit.setPlaceholderText("楼层")
        self._floor_edit.setReadOnly(True)
        row2.addWidget(self._floor_edit)

        self._room_edit = QLineEdit()
        self._room_edit.setPlaceholderText("户号")
        self._room_edit.setReadOnly(True)
        row2.addWidget(self._room_edit)

        form.addRow(self._make_label("层/户："), row2)

        frame.layout().addLayout(form)
        return frame

    def _build_tags_section(self) -> QFrame:
        """标签区"""
        frame = self._make_section_frame("标签")

        layout = frame.layout()

        # 标签展示容器
        self._tags_container = QWidget()
        self._tags_layout = QHBoxLayout(self._tags_container)
        self._tags_layout.setContentsMargins(16, 8, 16, 8)
        self._tags_layout.setSpacing(8)
        self._tags_layout.addStretch()

        layout.addWidget(self._tags_container)

        # 新增标签输入行（编辑模式才显示）
        self._tag_input_row = QWidget()
        tag_input_layout = QHBoxLayout(self._tag_input_row)
        tag_input_layout.setContentsMargins(16, 0, 16, 8)
        tag_input_layout.setSpacing(8)

        self._tag_input = QLineEdit()
        self._tag_input.setPlaceholderText("输入新标签，回车添加")
        self._tag_input.returnPressed.connect(self._add_tag)
        tag_input_layout.addWidget(self._tag_input)

        add_tag_btn = QPushButton("添加")
        add_tag_btn.setObjectName("smallRedBtn")
        add_tag_btn.clicked.connect(self._add_tag)
        tag_input_layout.addWidget(add_tag_btn)

        self._tag_input_row.hide()
        layout.addWidget(self._tag_input_row)

        return frame

    def _build_notes_section(self) -> QFrame:
        """备注区"""
        frame = self._make_section_frame("备注")

        layout = frame.layout()

        self._notes_edit = QLineEdit()
        self._notes_edit.setPlaceholderText("额外说明信息…")
        self._notes_edit.setReadOnly(True)
        layout.addWidget(self._notes_edit)

        return frame

    def _build_button_bar(self) -> QFrame:
        """底部按钮栏"""
        bar = QFrame()
        bar.setObjectName("buttonBar")
        bar_layout = QHBoxLayout(bar)
        bar_layout.setContentsMargins(24, 14, 24, 14)
        bar_layout.setSpacing(12)

        bar_layout.addStretch()

        # 编辑/保存按钮
        self._edit_btn = QPushButton("编辑")
        self._edit_btn.setObjectName("redBtn")
        self._edit_btn.setMinimumSize(100, 38)
        self._edit_btn.clicked.connect(self._on_edit_save)
        bar_layout.addWidget(self._edit_btn)

        # 关闭按钮
        close_btn = QPushButton("关闭")
        close_btn.setObjectName("grayBtn")
        close_btn.setMinimumSize(100, 38)
        close_btn.clicked.connect(self.close)
        bar_layout.addWidget(close_btn)

        return bar

    # ==================== 辅助组件 ====================

    def _make_section_frame(self, title: str) -> QFrame:
        """创建带标题的分区框"""
        frame = QFrame()
        frame.setObjectName("sectionFrame")
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        header = QLabel(title)
        header.setObjectName("sectionHeader")
        layout.addWidget(header)

        return frame

    def _make_label(self, text: str) -> QLabel:
        """创建表单标签"""
        label = QLabel(text)
        label.setObjectName("formLabel")
        label.setMinimumWidth(80)
        return label

    # ==================== 数据加载 ====================

    def _load_data(self):
        """从数据库加载居民信息并填充"""
        data = get_resident(self._resident_id)
        if not data:
            QMessageBox.warning(self, "错误", "未找到该居民信息。")
            self.close()
            return

        self._name_label.setText(data.get("name", "—"))
        self._id_card_edit.setText(data.get("id_card", ""))
        self._phone_edit.setText(data.get("phone", ""))
        self._community_edit.setText(data.get("community_name", ""))
        self._grid_edit.setText(data.get("grid_name", ""))
        self._building_edit.setText(data.get("building_number", ""))
        self._unit_edit.setText(data.get("unit_number", ""))
        self._floor_edit.setText(data.get("floor", ""))
        self._room_edit.setText(data.get("room", ""))
        self._notes_edit.setText(data.get("extra_data", ""))

        # 渲染标签
        raw_tags = data.get("tags", "")
        self._render_tags(raw_tags)

    def _render_tags(self, raw_tags: str):
        """渲染彩色标签"""
        # 清空旧标签
        while self._tags_layout.count() > 1:
            item = self._tags_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        # 标签颜色列表（循环使用）
        colors = [
            ("#E3F2FD", "#1565C0"),  # 蓝
            ("#FCE4EC", "#C62828"),  # 红
            ("#F3E5F5", "#7B1FA2"),  # 紫
            ("#FFF3E0", "#E65100"),  # 橙
            ("#E8F5E9", "#2E7D32"),  # 绿
            ("#FFF9C4", "#F9A825"),  # 黄
            ("#E0F7FA", "#00838F"),  # 青
        ]

        if not raw_tags.strip():
            empty = QLabel("暂无标签")
            empty.setStyleSheet("color: #9E9E9E; font-size: 13px;")
            self._tags_layout.insertWidget(0, empty)
            return

        tags = [t.strip() for t in raw_tags.split(",") if t.strip()]
        for i, tag in enumerate(tags):
            bg, fg = colors[i % len(colors)]
            tag_widget = QWidget()
            tag_layout = QHBoxLayout(tag_widget)
            tag_layout.setContentsMargins(0, 0, 0, 0)
            tag_layout.setSpacing(0)

            tag_label = QLabel(tag)
            tag_label.setStyleSheet(f"""
                QLabel {{
                    background-color: {bg};
                    color: {fg};
                    border-radius: 12px;
                    padding: 4px 12px;
                    font-size: 12px;
                    font-weight: bold;
                }}
            """)
            tag_layout.addWidget(tag_label)

            # 编辑模式下显示删除按钮
            if self._editing:
                del_btn = QPushButton("✕")
                del_btn.setFixedSize(18, 18)
                del_btn.setStyleSheet(f"""
                    QPushButton {{
                        background-color: transparent;
                        color: {fg};
                        border: none;
                        font-size: 11px;
                        font-weight: bold;
                    }}
                    QPushButton:hover {{
                        color: #C62828;
                    }}
                """)
                del_btn.clicked.connect(
                    lambda checked, t=tag: self._remove_tag(t)
                )
                tag_layout.addWidget(del_btn)

            self._tags_layout.insertWidget(
                self._tags_layout.count() - 1, tag_widget
            )

    # ==================== 编辑模式 ====================

    def _on_edit_save(self):
        """编辑/保存按钮"""
        if self._editing:
            self._save()
        else:
            self._enter_edit()

    def _enter_edit(self):
        """进入编辑模式"""
        self._editing = True
        self._edit_btn.setText("保存")

        # 启用所有输入框
        for edit in [
            self._id_card_edit, self._phone_edit,
            self._community_edit, self._grid_edit,
            self._building_edit, self._unit_edit,
            self._floor_edit, self._room_edit,
            self._notes_edit,
        ]:
            edit.setReadOnly(False)
            edit.setStyleSheet(self._edit_style())

        # 显示标签输入行
        self._tag_input_row.show()

        # 刷新标签（显示删除按钮）
        raw_tags = self._get_current_tags_text()
        self._render_tags(raw_tags)

    def _save(self):
        """保存修改"""
        data = {
            "id_card": self._id_card_edit.text().strip(),
            "phone": self._phone_edit.text().strip(),
            "community_name": self._community_edit.text().strip(),
            "grid_name": self._grid_edit.text().strip(),
            "building_number": self._building_edit.text().strip(),
            "unit_number": self._unit_edit.text().strip(),
            "floor": self._floor_edit.text().strip(),
            "room": self._room_edit.text().strip(),
            "tags": self._get_current_tags_text(),
            "extra_data": self._notes_edit.text().strip(),
        }

        ok = update_resident(self._resident_id, data)
        if ok:
            QMessageBox.information(self, "提示", "保存成功！")
            self._exit_edit()
            self._load_data()  # 刷新显示
        else:
            QMessageBox.warning(self, "错误", "保存失败，请稍后重试。")

    def _exit_edit(self):
        """退出编辑模式"""
        self._editing = False
        self._edit_btn.setText("编辑")

        for edit in [
            self._id_card_edit, self._phone_edit,
            self._community_edit, self._grid_edit,
            self._building_edit, self._unit_edit,
            self._floor_edit, self._room_edit,
            self._notes_edit,
        ]:
            edit.setReadOnly(True)
            edit.setStyleSheet("")

        self._tag_input_row.hide()
        self._tag_input.clear()

    def _get_current_tags_text(self) -> str:
        """获取当前所有标签文本（从widget中读取）"""
        tags = []
        for i in range(self._tags_layout.count()):
            item = self._tags_layout.itemAt(i)
            widget = item.widget()
            if widget:
                # 标签widget里有子layout，取第一个QLabel
                child_layout = widget.layout()
                if child_layout and child_layout.count() > 0:
                    first = child_layout.itemAt(0)
                    if first and first.widget():
                        tags.append(first.widget().text())
        return ", ".join(tags)

    def _add_tag(self):
        """添加新标签"""
        tag = self._tag_input.text().strip()
        if not tag:
            return

        # 检查是否已存在
        existing = self._get_current_tags_text()
        current_tags = [t.strip() for t in existing.split(",") if t.strip()]
        if tag in current_tags:
            QMessageBox.information(self, "提示", f"标签「{tag}」已存在。")
            return

        current_tags.append(tag)
        new_text = ", ".join(current_tags)
        self._render_tags(new_text)
        self._tag_input.clear()

    def _remove_tag(self, tag: str):
        """删除标签"""
        existing = self._get_current_tags_text()
        current_tags = [t.strip() for t in existing.split(",") if t.strip()]
        if tag in current_tags:
            current_tags.remove(tag)
        new_text = ", ".join(current_tags)
        self._render_tags(new_text)

    # ==================== 样式 ====================

    def _edit_style(self) -> str:
        """编辑模式下输入框样式"""
        return """
            QLineEdit {
                border: 1px solid #BDBDBD;
                border-radius: 6px;
                padding: 6px 12px;
                font-size: 14px;
                color: #333333;
                background-color: #FFFFFF;
            }
            QLineEdit:focus {
                border-color: #C62828;
            }
        """

    def _apply_styles(self):
        """应用全局样式"""
        self.setStyleSheet("""
            QDialog {
                background-color: #FAFAFA;
            }

            #detailContent {
                background-color: #FAFAFA;
            }

            #sectionFrame {
                background-color: #FFFFFF;
                border: 1px solid #E0E0E0;
                border-radius: 8px;
            }

            #sectionHeader {
                color: #424242;
                font-size: 14px;
                font-weight: bold;
                padding: 12px 16px 6px 16px;
            }

            #formLabel {
                color: #757575;
                font-size: 14px;
            }

            #fieldValue {
                color: #333333;
                font-size: 14px;
                padding: 6px 0;
            }

            QLineEdit {
                border: none;
                background-color: transparent;
                color: #333333;
                font-size: 14px;
                padding: 6px 0;
            }
            QLineEdit[readOnly="true"] {
                color: #333333;
            }

            #buttonBar {
                background-color: #FFFFFF;
                border-top: 1px solid #E0E0E0;
            }

            #redBtn {
                background-color: #C62828;
                color: #FFFFFF;
                border: none;
                border-radius: 8px;
                font-size: 14px;
                font-weight: bold;
            }
            #redBtn:hover {
                background-color: #B71C1C;
            }

            #grayBtn {
                background-color: #F5F5F5;
                color: #616161;
                border: 1px solid #E0E0E0;
                border-radius: 8px;
                font-size: 14px;
            }
            #grayBtn:hover {
                background-color: #E0E0E0;
            }

            #smallRedBtn {
                background-color: #C62828;
                color: #FFFFFF;
                border: none;
                border-radius: 6px;
                padding: 6px 14px;
                font-size: 12px;
            }
            #smallRedBtn:hover {
                background-color: #B71C1C;
            }
        """)
