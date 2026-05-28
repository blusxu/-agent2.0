"""
设置对话框 —— API Key、数据路径等配置项修改。

API Key 输入时用小圆点隐藏，可切换显示/隐藏。
"请不要泄露您的API密钥" 红色提示。
预留扩展空间，以后可加更多配置项。
"""

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QLineEdit, QFrame, QMessageBox,
    QFileDialog, QWidget,
)
from PyQt6.QtCore import Qt, pyqtSignal

from utils.config import load_config, save_config


class SettingsDialog(QDialog):
    """设置对话框"""

    # 配置保存成功后发出的信号
    config_saved = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._config = load_config()
        self._key_visible = False  # API Key 是否明文显示

        self.setWindowTitle("设置")
        self.resize(500, 340)
        self.setMinimumSize(420, 280)

        # 去掉问号按钮
        self.setWindowFlags(
            self.windowFlags() & ~Qt.WindowType.WindowContextHelpButtonHint
        )

        self._build_ui()
        self._load_config_values()
        self._apply_styles()

    # ==================== 界面搭建 ====================

    def _build_ui(self):
        """搭建整体界面"""
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(16)

        # ---- API Key 设置 ----
        root.addWidget(self._build_api_key_section())

        # ---- 数据路径 ----
        root.addWidget(self._build_data_path_section())

        # 预留扩展区域（占位，未来可加更多配置项）
        root.addStretch()

        # ---- 底部按钮 ----
        root.addWidget(self._build_button_bar())

    def _build_api_key_section(self) -> QFrame:
        """API Key 设置区域"""
        card = QFrame()
        card.setObjectName("configCard")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)

        # 标题行
        header = QHBoxLayout()
        title = QLabel("API 密钥")
        title.setObjectName("configTitle")
        header.addWidget(title)

        # 状态指示灯
        self._key_status = QLabel("未设置")
        self._key_status.setObjectName("statusBadge")
        header.addWidget(self._key_status)
        header.addStretch()
        layout.addLayout(header)

        # 输入行
        input_row = QHBoxLayout()
        input_row.setSpacing(8)

        self._key_input = QLineEdit()
        self._key_input.setPlaceholderText("请输入您的 DeepSeek API Key")
        self._key_input.setEchoMode(QLineEdit.EchoMode.Password)
        input_row.addWidget(self._key_input)

        # 显示/隐藏按钮
        self._toggle_btn = QPushButton("显示")
        self._toggle_btn.setObjectName("textBtn")
        self._toggle_btn.setFixedWidth(50)
        self._toggle_btn.clicked.connect(self._toggle_key_visibility)
        input_row.addWidget(self._toggle_btn)

        layout.addLayout(input_row)

        # 红色安全提示
        warning = QLabel("请不要泄露您的API密钥")
        warning.setObjectName("keyWarning")
        layout.addWidget(warning)

        return card

    def _build_data_path_section(self) -> QFrame:
        """数据路径设置区域"""
        card = QFrame()
        card.setObjectName("configCard")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)

        title = QLabel("数据存放路径")
        title.setObjectName("configTitle")
        layout.addWidget(title)

        path_row = QHBoxLayout()
        path_row.setSpacing(8)

        self._path_input = QLineEdit()
        self._path_input.setPlaceholderText("data/")
        self._path_input.setReadOnly(True)
        path_row.addWidget(self._path_input)

        browse_btn = QPushButton("浏览…")
        browse_btn.setObjectName("textBtn")
        browse_btn.setMinimumWidth(70)
        browse_btn.clicked.connect(self._on_browse_path)
        path_row.addWidget(browse_btn)

        layout.addLayout(path_row)

        hint = QLabel("所有居民数据、导入记录均存放在此目录下")
        hint.setObjectName("configHint")
        layout.addWidget(hint)

        return card

    def _build_button_bar(self) -> QFrame:
        """底部按钮栏"""
        bar = QFrame()
        layout = QHBoxLayout(bar)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        layout.addStretch()

        # 保存按钮
        save_btn = QPushButton("保存")
        save_btn.setObjectName("redBtn")
        save_btn.setMinimumSize(100, 38)
        save_btn.clicked.connect(self._on_save)
        layout.addWidget(save_btn)

        # 取消按钮
        cancel_btn = QPushButton("取消")
        cancel_btn.setObjectName("grayBtn")
        cancel_btn.setMinimumSize(100, 38)
        cancel_btn.clicked.connect(self.close)
        layout.addWidget(cancel_btn)

        return bar

    # ==================== 数据加载 ====================

    def _load_config_values(self):
        """把当前配置加载到界面上"""
        api_key = self._config.get("api_key", "")
        data_path = self._config.get("db_path", "data/")

        # 截取路径的目录部分（db_path 是 "data/community.db"，我们显示 "data/"）
        import os
        dir_path = os.path.dirname(data_path) or data_path

        self._key_input.setText(api_key)
        self._path_input.setText(dir_path)

        # 更新状态指示
        if api_key:
            # 有 Key：显示部分字符
            masked = api_key[:4] + "****" + api_key[-4:] if len(api_key) > 8 else "****"
            self._key_status.setText(f"已设置 ({masked})")
            self._key_status.setObjectName("statusBadgeOk")
        else:
            self._key_status.setText("未设置")
            self._key_status.setObjectName("statusBadge")

        # 刷新样式
        self._key_status.style().unpolish(self._key_status)
        self._key_status.style().polish(self._key_status)

    # ==================== 事件处理 ====================

    def _toggle_key_visibility(self):
        """切换 API Key 显示/隐藏"""
        self._key_visible = not self._key_visible
        if self._key_visible:
            self._key_input.setEchoMode(QLineEdit.EchoMode.Normal)
            self._toggle_btn.setText("隐藏")
        else:
            self._key_input.setEchoMode(QLineEdit.EchoMode.Password)
            self._toggle_btn.setText("显示")

    def _on_browse_path(self):
        """选择数据存放目录"""
        current = self._path_input.text() or "data/"
        dir_path = QFileDialog.getExistingDirectory(
            self, "选择数据存放目录", current
        )
        if dir_path:
            self._path_input.setText(dir_path)

    def _on_save(self):
        """保存配置"""
        api_key = self._key_input.text().strip()
        data_dir = self._path_input.text().strip() or "data/"

        # 确保路径以 / 结尾
        if not data_dir.endswith("/") and not data_dir.endswith("\\"):
            data_dir += "/"

        # 构建保存数据
        save_data = {
            "api_key": api_key,
            "db_path": data_dir + "community.db",
        }

        save_config(save_data)
        self._config = load_config()
        self._load_config_values()

        self.config_saved.emit()
        QMessageBox.information(self, "保存成功", "配置已保存。")

    # ==================== 样式 ====================

    def _apply_styles(self):
        """应用样式"""
        self.setStyleSheet("""
            QDialog {
                background-color: #FAFAFA;
            }

            #configCard {
                background-color: #FFFFFF;
                border: 1px solid #E0E0E0;
                border-radius: 8px;
            }

            #configTitle {
                color: #424242;
                font-size: 15px;
                font-weight: bold;
            }

            #keyWarning {
                color: #C62828;
                font-size: 12px;
                padding: 2px 0px;
            }

            #configHint {
                color: #9E9E9E;
                font-size: 12px;
            }

            #statusBadge {
                color: #9E9E9E;
                font-size: 12px;
                padding: 2px 10px;
                background-color: #F5F5F5;
                border-radius: 10px;
            }

            #statusBadgeOk {
                color: #2E7D32;
                font-size: 12px;
                padding: 2px 10px;
                background-color: #E8F5E9;
                border-radius: 10px;
            }

            QLineEdit {
                border: 1px solid #E0E0E0;
                border-radius: 6px;
                padding: 8px 12px;
                font-size: 14px;
                color: #333333;
                background-color: #FFFFFF;
            }
            QLineEdit:focus {
                border-color: #C62828;
            }

            QLineEdit[readOnly="true"] {
                background-color: #F5F5F5;
                color: #757575;
            }

            #textBtn {
                background-color: transparent;
                color: #616161;
                border: 1px solid #E0E0E0;
                border-radius: 6px;
                font-size: 13px;
                padding: 6px 12px;
            }
            #textBtn:hover {
                background-color: #F5F5F5;
            }

            #redBtn {
                background-color: #C62828;
                color: #FFFFFF;
                border: none;
                border-radius: 8px;
                font-size: 14px;
                font-weight: bold;
                padding: 8px 20px;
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
                padding: 8px 20px;
            }
            #grayBtn:hover {
                background-color: #E0E0E0;
            }
        """)
