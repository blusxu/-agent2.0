"""
主窗口 —— 自定义红色标题栏 + 左右分栏布局

左侧：侧边栏（约30%宽度，标签筛选 + 新建居民 + 最近导入）
右侧：上下分栏（约70%宽度）
  - 上方：居民表格（约45%高度）
  - 下方：对话面板（约55%高度）

设计原则：
- 无系统标题栏，使用自定义红色标题栏
- 左右分栏和右上下分栏均用 QSplitter，用户可拖拽调整比例
"""
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QSplitter, QLabel, QPushButton, QFrame
)
from PyQt6.QtCore import Qt, QPoint
from PyQt6.QtGui import QMouseEvent


class MainWindow(QMainWindow):
    """应用主窗口"""

    def __init__(self):
        super().__init__()
        self._drag_pos: QPoint | None = None  # 窗口拖动用

        self.setWindowTitle("社区AI文档管家")
        self.resize(1200, 800)
        self.setMinimumSize(960, 640)

        # 去掉系统默认标题栏
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint)

        self._setup_ui()
        self._apply_styles()

    # ==================== 界面搭建 ====================

    def _setup_ui(self):
        """搭建整体界面结构"""
        central = QWidget()
        self.setCentralWidget(central)

        root_layout = QVBoxLayout(central)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # 1. 自定义标题栏
        self.title_bar = self._create_title_bar()
        root_layout.addWidget(self.title_bar)

        # 2. 内容区：左右分栏（QSplitter 支持拖拽调整）
        self.splitter = QSplitter(Qt.Orientation.Horizontal)

        # ---- 左侧：侧边栏 ----
        self.sidebar_container = QWidget()
        self.sidebar_container.setObjectName("sidebarContainer")
        sidebar_layout = QVBoxLayout(self.sidebar_container)
        sidebar_layout.setContentsMargins(0, 0, 0, 0)
        self.sidebar_placeholder = QLabel("侧边栏\n（待开发）")
        self.sidebar_placeholder.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.sidebar_placeholder.setObjectName("placeholder")
        sidebar_layout.addWidget(self.sidebar_placeholder)

        # ---- 右侧：上下分栏（居民表格 + 对话区） ----
        self.right_splitter = QSplitter(Qt.Orientation.Vertical)

        # 居民表格区（上方）
        self.table_container = QWidget()
        self.table_container.setObjectName("tableContainer")
        table_layout = QVBoxLayout(self.table_container)
        table_layout.setContentsMargins(0, 0, 0, 0)
        self.table_placeholder = QLabel("居民表格\n（待开发）")
        self.table_placeholder.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.table_placeholder.setObjectName("placeholder")
        table_layout.addWidget(self.table_placeholder)

        # 对话区（下方）
        self.chat_container = QWidget()
        self.chat_container.setObjectName("chatContainer")
        chat_layout = QVBoxLayout(self.chat_container)
        chat_layout.setContentsMargins(0, 0, 0, 0)
        self.chat_placeholder = QLabel("对话区\n（待开发）")
        self.chat_placeholder.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.chat_placeholder.setObjectName("placeholder")
        chat_layout.addWidget(self.chat_placeholder)

        self.right_splitter.addWidget(self.table_container)
        self.right_splitter.addWidget(self.chat_container)
        self.right_splitter.setStretchFactor(0, 9)   # 表格约 45%
        self.right_splitter.setStretchFactor(1, 11)  # 对话约 55%

        self.splitter.addWidget(self.sidebar_container)
        self.splitter.addWidget(self.right_splitter)
        self.splitter.setStretchFactor(0, 3)  # 左侧约 30%
        self.splitter.setStretchFactor(1, 7)  # 右侧约 70%

        root_layout.addWidget(self.splitter)

    def _create_title_bar(self) -> QFrame:
        """创建自定义红色标题栏"""
        bar = QFrame()
        bar.setFixedHeight(42)
        bar.setObjectName("titleBar")

        layout = QHBoxLayout(bar)
        layout.setContentsMargins(14, 0, 6, 0)

        # 应用名称
        self.title_label = QLabel("社区AI文档管家")
        self.title_label.setObjectName("titleLabel")
        layout.addWidget(self.title_label)

        layout.addStretch()

        # 导入文件按钮
        self.btn_import = QPushButton("导入文件")
        self.btn_import.setObjectName("titleBtn")
        layout.addWidget(self.btn_import)

        # 设置按钮
        self.btn_settings = QPushButton("设置")
        self.btn_settings.setObjectName("titleBtn")
        layout.addWidget(self.btn_settings)

        # 最小化按钮
        btn_min = QPushButton("─")
        btn_min.setObjectName("titleBtn")
        btn_min.clicked.connect(self.showMinimized)
        layout.addWidget(btn_min)

        # 关闭按钮
        btn_close = QPushButton("✕")
        btn_close.setObjectName("titleBtnClose")
        btn_close.clicked.connect(self.close)
        layout.addWidget(btn_close)

        return bar

    # ==================== 样式 ====================

    def _apply_styles(self):
        """应用整体配色样式"""
        self.setStyleSheet("""
            QMainWindow {
                background-color: #FFFFFF;
            }

            #titleBar {
                background-color: #C62828;
            }

            #titleLabel {
                color: #FFFFFF;
                font-size: 15px;
                font-weight: bold;
            }

            #titleBtn {
                background-color: transparent;
                color: #FFFFFF;
                border: none;
                padding: 4px 12px;
                font-size: 13px;
            }
            #titleBtn:hover {
                background-color: #B71C1C;
            }

            #titleBtnClose {
                background-color: transparent;
                color: #FFFFFF;
                border: none;
                padding: 4px 12px;
                font-size: 14px;
                font-weight: bold;
            }
            #titleBtnClose:hover {
                background-color: #E53935;
            }

            #sidebarContainer {
                background-color: #E8F5E9;
            }

            #tableContainer {
                background-color: #FFFFFF;
            }

            #chatContainer {
                background-color: #FAFAFA;
            }

            #placeholder {
                color: #9E9E9E;
                font-size: 16px;
            }

            QSplitter::handle {
                background-color: #E0E0E0;
                width: 1px;
            }
        """)

    # ==================== 窗口拖动支持 ====================

    def mousePressEvent(self, event: QMouseEvent):
        """记录拖动起始位置（仅在标题栏区域响应）"""
        if event.button() == Qt.MouseButton.LeftButton:
            # 只允许在标题栏区域拖动窗口
            if self.title_bar.geometry().contains(event.position().toPoint()):
                self._drag_pos = event.position().toPoint()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent):
        """拖动窗口"""
        if self._drag_pos is not None:
            delta = event.position().toPoint() - self._drag_pos
            self.move(self.pos() + delta)
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent):
        """结束拖动"""
        self._drag_pos = None
        super().mouseReleaseEvent(event)

    # ==================== 预留接口：供后续模块插入 ====================

    def setWindowTitle(self, title: str):
        """重写：同时更新系统标题（任务栏）和自定义标题栏文字"""
        super().setWindowTitle(title)
        if hasattr(self, "title_label"):
            self.title_label.setText(title)

    def set_sidebar(self, widget: QWidget):
        """替换侧边栏占位为实际组件"""
        self.sidebar_placeholder.hide()
        self.sidebar_container.layout().addWidget(widget)

    def set_resident_table(self, widget: QWidget):
        """替换居民表格占位为实际组件"""
        self.table_placeholder.hide()
        self.table_container.layout().addWidget(widget)

    def set_chat_panel(self, widget: QWidget):
        """替换对话区占位为实际组件"""
        self.chat_placeholder.hide()
        self.chat_container.layout().addWidget(widget)
