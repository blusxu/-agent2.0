"""
侧边栏 —— 标签筛选 + 新建居民 + 最近导入 + 收起/展开

功能：
- 显示所有居民标签及数量，点击筛选
- 「新建居民」按钮，通知对话区AI引导录入
- 显示最近5条文档导入记录
- 支持收起/展开，给对话区腾空间
"""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QLabel, QScrollArea, QFrame, QSizePolicy,
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont

from database.resident_dao import get_all_tags
from database.document_dao import get_recent_documents


class Sidebar(QWidget):
    """侧边栏面板"""

    # 信号：发送给外部（main_window 串联用）
    tag_selected = pyqtSignal(str)          # 点击某个标签（传标签名）
    filter_cleared = pyqtSignal()           # 点击「全部显示」
    new_resident_requested = pyqtSignal()   # 点击「新建居民」

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("sidebar")
        self.setMinimumWidth(200)
        self.setMaximumWidth(400)

        self._collapsed = False
        self._normal_width = 280

        self._build_ui()
        self._apply_styles()

    # ==================== 界面搭建 ====================

    def _build_ui(self):
        """搭建侧边栏整体布局"""
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ---- 标题栏（含收起按钮） ----
        self._header = QFrame()
        self._header.setObjectName("sidebarHeader")
        header_layout = QHBoxLayout(self._header)
        header_layout.setContentsMargins(14, 10, 8, 10)

        title = QLabel("居民档案")
        title.setObjectName("sidebarTitle")
        header_layout.addWidget(title)

        header_layout.addStretch()

        self._collapse_btn = QPushButton("◀")
        self._collapse_btn.setObjectName("collapseBtn")
        self._collapse_btn.setFixedSize(28, 28)
        self._collapse_btn.setToolTip("收起侧边栏")
        self._collapse_btn.clicked.connect(self._toggle_collapse)
        header_layout.addWidget(self._collapse_btn)

        root.addWidget(self._header)

        # ---- 可滚动内容区 ----
        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        self._scroll.setStyleSheet("""
            QScrollArea {
                border: none;
                background-color: #E8F5E9;
            }
        """)

        self._content = QWidget()
        self._content.setObjectName("sidebarContent")
        content_layout = QVBoxLayout(self._content)
        content_layout.setContentsMargins(12, 14, 12, 14)
        content_layout.setSpacing(16)

        # 1. 标签筛选区
        content_layout.addWidget(self._build_tag_section())

        # 2. 新建居民按钮
        content_layout.addWidget(self._build_new_resident_btn())

        # 3. 最近导入区
        content_layout.addWidget(self._build_recent_section())

        content_layout.addStretch()

        self._scroll.setWidget(self._content)
        root.addWidget(self._scroll)

    def _build_tag_section(self) -> QWidget:
        """构建标签筛选区块"""
        section = QWidget()
        layout = QVBoxLayout(section)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        # 区块标题
        header = QLabel("标签筛选")
        header.setObjectName("sectionHeader")
        layout.addWidget(header)

        # 标签容器（动态填充）
        self._tag_container = QWidget()
        self._tag_layout = QVBoxLayout(self._tag_container)
        self._tag_layout.setContentsMargins(0, 0, 0, 0)
        self._tag_layout.setSpacing(3)

        # 初始加载标签
        self._load_tags()

        layout.addWidget(self._tag_container)

        # 「全部显示」按钮
        self._clear_filter_btn = QPushButton("显示全部居民")
        self._clear_filter_btn.setObjectName("clearFilterBtn")
        self._clear_filter_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._clear_filter_btn.clicked.connect(self._on_clear_filter)
        layout.addWidget(self._clear_filter_btn)

        return section

    def _build_new_resident_btn(self) -> QWidget:
        """构建新建居民按钮"""
        btn = QPushButton("＋ 新建居民")
        btn.setObjectName("newResidentBtn")
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setMinimumHeight(42)
        btn.clicked.connect(self._on_new_resident)
        return btn

    def _build_recent_section(self) -> QWidget:
        """构建最近导入区块"""
        section = QWidget()
        layout = QVBoxLayout(section)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        header = QLabel("最近导入")
        header.setObjectName("sectionHeader")
        layout.addWidget(header)

        # 导入记录容器（动态填充）
        self._recent_container = QWidget()
        self._recent_layout = QVBoxLayout(self._recent_container)
        self._recent_layout.setContentsMargins(0, 0, 0, 0)
        self._recent_layout.setSpacing(3)

        self._load_recent_docs()

        layout.addWidget(self._recent_container)

        return section

    # ==================== 数据加载 ====================

    def _load_tags(self):
        """从数据库加载标签列表并渲染"""
        # 清空旧标签
        while self._tag_layout.count():
            item = self._tag_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        tags = get_all_tags()
        if not tags:
            empty = QLabel("暂无标签")
            empty.setObjectName("emptyHint")
            empty.setStyleSheet("color: #9E9E9E; font-size: 13px; padding: 4px 0;")
            self._tag_layout.addWidget(empty)
            return

        for tag_info in tags:
            tag_widget = self._create_tag_item(tag_info["name"], tag_info["count"])
            self._tag_layout.addWidget(tag_widget)

    def _create_tag_item(self, name: str, count: int) -> QWidget:
        """创建单个标签行"""
        row = QWidget()
        row.setCursor(Qt.CursorShape.PointingHandCursor)
        layout = QHBoxLayout(row)
        layout.setContentsMargins(8, 5, 8, 5)
        layout.setSpacing(8)

        # 标签名
        name_label = QLabel(name)
        name_label.setStyleSheet("color: #333333; font-size: 13px;")

        # 数量
        count_label = QLabel(str(count))
        count_label.setStyleSheet("""
            QLabel {
                color: #757575;
                font-size: 12px;
                background-color: #E0E0E0;
                border-radius: 10px;
                padding: 1px 8px;
            }
        """)

        layout.addWidget(name_label)
        layout.addStretch()
        layout.addWidget(count_label)

        # 点击事件
        row.mousePressEvent = lambda evt, n=name: self._on_tag_clicked(n)

        return row

    def _load_recent_docs(self):
        """从数据库加载最近导入记录"""
        while self._recent_layout.count():
            item = self._recent_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        docs = get_recent_documents(5)
        if not docs:
            empty = QLabel("暂无导入记录")
            empty.setObjectName("emptyHint")
            empty.setStyleSheet("color: #9E9E9E; font-size: 13px; padding: 4px 0;")
            self._recent_layout.addWidget(empty)
            return

        for doc in docs:
            doc_label = self._create_recent_item(doc)
            self._recent_layout.addWidget(doc_label)

    def _create_recent_item(self, doc: dict) -> QWidget:
        """创建单条导入记录"""
        filename = doc.get("filename", "未知文件")
        count = doc.get("resident_count", 0)

        row = QWidget()
        layout = QHBoxLayout(row)
        layout.setContentsMargins(8, 4, 8, 4)
        layout.setSpacing(6)

        name_label = QLabel(filename)
        name_label.setStyleSheet("color: #555555; font-size: 12px;")
        name_label.setToolTip(filename)

        info_label = QLabel(f"+{count}人")
        info_label.setStyleSheet("color: #9E9E9E; font-size: 11px;")

        layout.addWidget(name_label, 1)
        layout.addWidget(info_label)

        return row

    # ==================== 槽函数 ====================

    def _on_tag_clicked(self, tag_name: str):
        """点击标签 → 发出筛选信号"""
        self.tag_selected.emit(tag_name)

    def _on_clear_filter(self):
        """点击全部显示 → 清除筛选"""
        self.filter_cleared.emit()

    def _on_new_resident(self):
        """点击新建居民 → 发出信号"""
        self.new_resident_requested.emit()

    # ==================== 收起/展开 ====================

    def _toggle_collapse(self):
        """切换侧边栏收起/展开状态"""
        if self._collapsed:
            self._expand()
        else:
            self._collapse()

    def _collapse(self):
        """收起侧边栏（只显示标题栏）"""
        self._collapsed = True
        self._normal_width = self.width()
        self._scroll.hide()
        self.setMinimumWidth(42)
        self.setMaximumWidth(42)
        self._collapse_btn.setText("▶")
        self._collapse_btn.setToolTip("展开侧边栏")

    def _expand(self):
        """展开侧边栏"""
        self._collapsed = False
        self.setMinimumWidth(200)
        self.setMaximumWidth(400)
        self._scroll.show()
        self._collapse_btn.setText("◀")
        self._collapse_btn.setToolTip("收起侧边栏")

    # ==================== 样式 ====================

    def _apply_styles(self):
        """应用侧边栏样式"""
        self.setStyleSheet("""
            #sidebar {
                background-color: #E8F5E9;
            }

            #sidebarHeader {
                background-color: #C8E6C9;
                border-bottom: 1px solid #A5D6A7;
            }

            #sidebarTitle {
                color: #2E7D32;
                font-size: 15px;
                font-weight: bold;
            }

            #collapseBtn {
                background-color: transparent;
                color: #4CAF50;
                border: none;
                font-size: 14px;
                padding: 2px;
            }
            #collapseBtn:hover {
                color: #2E7D32;
                background-color: #A5D6A7;
                border-radius: 4px;
            }

            #sectionHeader {
                color: #33691E;
                font-size: 13px;
                font-weight: bold;
                padding: 0 0 4px 0;
            }

            #clearFilterBtn {
                background-color: transparent;
                color: #757575;
                border: 1px solid #C8E6C9;
                border-radius: 6px;
                padding: 6px 0;
                font-size: 12px;
            }
            #clearFilterBtn:hover {
                background-color: #C8E6C9;
                color: #333333;
            }

            #newResidentBtn {
                background-color: #C62828;
                color: #FFFFFF;
                border: none;
                border-radius: 8px;
                font-size: 14px;
                font-weight: bold;
            }
            #newResidentBtn:hover {
                background-color: #B71C1C;
            }

            #sidebarContent {
                background-color: #E8F5E9;
            }
        """)

    # ==================== 公开方法 ====================

    def refresh_data(self):
        """刷新标签列表和最近导入记录（外部数据变更后调用）"""
        self._load_tags()
        self._load_recent_docs()
