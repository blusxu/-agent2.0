"""
对话面板 —— 微信风格气泡消息 + 输入栏

功能：
- 用户消息：右对齐，浅绿气泡
- AI消息：左对齐，浅灰气泡
- 底部输入栏 + 发送按钮
- 支持 Enter 发送消息
- AI 思考时显示「思考中…」，禁用输入
- 后台线程调用AI，不卡界面
"""

import threading
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QScrollArea,
    QTextEdit, QPushButton, QLabel, QFrame, QSizePolicy
)
from PyQt6.QtCore import Qt, pyqtSignal, QTimer
from PyQt6.QtGui import QKeyEvent

from agent.agent_core import chat as ai_chat


# ============================================================
# 自定义输入框（支持 Enter 发送、Shift+Enter 换行）
# ============================================================

class ChatInput(QTextEdit):
    """聊天输入框 —— Enter 发送，Shift+Enter 换行"""

    send_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setPlaceholderText("输入您的问题…")
        # 限制高度：最小40px，最大120px
        self.setMinimumHeight(40)
        self.setMaximumHeight(120)

    def keyPressEvent(self, event: QKeyEvent):
        """拦截按键：Enter 发送，Shift+Enter 换行"""
        if event.key() == Qt.Key.Key_Return or event.key() == Qt.Key.Key_Enter:
            if event.modifiers() & Qt.KeyboardModifier.ShiftModifier:
                # Shift+Enter → 正常换行
                super().keyPressEvent(event)
            else:
                # 纯 Enter → 发送信号
                self.send_requested.emit()
        else:
            super().keyPressEvent(event)


# ============================================================
# 消息气泡组件
# ============================================================

class ChatBubble(QFrame):
    """单条消息气泡"""

    def __init__(self, text: str, is_user: bool = False, parent=None):
        super().__init__(parent)
        self._build(text, is_user)

    def _build(self, text: str, is_user: bool):
        """搭建气泡布局"""
        self.setObjectName("chatBubble")

        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 3, 12, 3)

        label = QLabel(text)
        label.setWordWrap(True)
        label.setMaximumWidth(520)
        label.setSizePolicy(
            QSizePolicy.Policy.Preferred,
            QSizePolicy.Policy.Preferred
        )

        if is_user:
            label.setStyleSheet("""
                QLabel {
                    background-color: #C8E6C9;
                    color: #333333;
                    border-radius: 12px;
                    padding: 10px 16px;
                    font-size: 14px;
                }
            """)
            layout.addStretch()
            layout.addWidget(label)
        else:
            label.setStyleSheet("""
                QLabel {
                    background-color: #F5F5F5;
                    color: #333333;
                    border-radius: 12px;
                    padding: 10px 16px;
                    font-size: 14px;
                }
            """)
            layout.addWidget(label)
            layout.addStretch()


# ============================================================
# 对话面板主体
# ============================================================

class ChatPanel(QWidget):
    """对话面板 —— 消息列表 + 输入区"""

    # 信号（必须定义为类属性，PyQt6要求）
    resident_clicked = pyqtSignal(int)   # 点击居民卡片（预留）
    _ai_ready = pyqtSignal(str)          # AI回复完成（跨线程安全）

    def __init__(self, parent=None):
        super().__init__(parent)

        # 对话历史（给AI用的）
        self._history: list[dict] = []

        # 连接AI回复信号
        self._ai_ready.connect(self._on_ai_response)

        # 「思考中」气泡引用
        self._typing_bubble: ChatBubble | None = None

        self._build_ui()

    # ==================== 界面搭建 ====================

    def _build_ui(self):
        """搭建整体界面结构"""
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ---- 消息滚动区 ----
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        self.scroll_area.setStyleSheet("""
            QScrollArea {
                border: none;
                background-color: #FAFAFA;
            }
        """)

        # 消息容器
        self._msg_container = QWidget()
        self._msg_container.setObjectName("msgContainer")
        self._msg_layout = QVBoxLayout(self._msg_container)
        self._msg_layout.setContentsMargins(6, 10, 6, 10)
        self._msg_layout.setSpacing(6)
        # 底部弹簧：让消息从上往下排列
        self._msg_layout.addStretch()

        self.scroll_area.setWidget(self._msg_container)
        root.addWidget(self.scroll_area)

        # ---- 输入区 ----
        input_frame = QFrame()
        input_frame.setObjectName("inputFrame")
        input_frame.setStyleSheet("""
            #inputFrame {
                background-color: #FFFFFF;
                border-top: 1px solid #E0E0E0;
            }
        """)

        input_layout = QHBoxLayout(input_frame)
        input_layout.setContentsMargins(12, 10, 12, 10)
        input_layout.setSpacing(10)

        # 输入框（多行，Enter 发送 / Shift+Enter 换行）
        self.input_field = ChatInput()
        self.input_field.setStyleSheet("""
            QTextEdit {
                border: 1px solid #E0E0E0;
                border-radius: 8px;
                padding: 6px 14px;
                font-size: 14px;
                color: #333333;
                background-color: #FFFFFF;
            }
            QTextEdit:focus {
                border-color: #C62828;
            }
        """)
        self.input_field.send_requested.connect(self._send_message)
        input_layout.addWidget(self.input_field)

        # 发送按钮
        self.send_btn = QPushButton("发送")
        self.send_btn.setMinimumHeight(40)
        self.send_btn.setMinimumWidth(72)
        self.send_btn.setStyleSheet("""
            QPushButton {
                background-color: #C62828;
                color: #FFFFFF;
                border: none;
                border-radius: 8px;
                padding: 6px 18px;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #B71C1C;
            }
            QPushButton:disabled {
                background-color: #E0E0E0;
                color: #9E9E9E;
            }
        """)
        self.send_btn.clicked.connect(self._send_message)
        input_layout.addWidget(self.send_btn)

        root.addWidget(input_frame)

    # ==================== 公开方法 ====================

    def add_message(self, text: str, is_user: bool = False):
        """添加一条消息气泡到对话区"""
        bubble = ChatBubble(text, is_user)
        # 插入到弹簧前面（弹簧始终在最后）
        insert_at = self._msg_layout.count() - 1
        self._msg_layout.insertWidget(insert_at, bubble)
        self._scroll_to_bottom()

    def show_welcome(self):
        """显示欢迎消息"""
        self.add_message(
            "早上好！我是您的社区文档管家。\n\n"
            "我可以帮您：\n"
            "  · 搜索居民信息\n"
            "  · 导入文档数据\n"
            "  · 新增或修改居民\n"
            "  · 导出数据\n\n"
            "请随时告诉我您需要什么帮助！",
            is_user=False
        )

    def set_input_enabled(self, enabled: bool):
        """启用或禁用输入区"""
        self.input_field.setEnabled(enabled)
        self.send_btn.setEnabled(enabled)

    def get_history(self) -> list[dict]:
        """获取当前对话历史"""
        return self._history.copy()

    def clear_history(self):
        """清空对话历史"""
        self._history.clear()

    # ==================== 消息发送 ====================

    def _send_message(self):
        """用户点击发送或按回车"""
        text = self.input_field.toPlainText().strip()
        if not text:
            return

        # 1. 显示用户消息
        self.add_message(text, is_user=True)
        self._history.append({"role": "user", "content": text})
        self.input_field.clear()

        # 2. 禁用输入，显示思考中
        self.set_input_enabled(False)
        self._show_typing()

        # 3. 后台调用AI
        thread = threading.Thread(
            target=self._call_ai, args=(text,), daemon=True
        )
        thread.start()

    def _call_ai(self, text: str):
        """在后台线程中调用AI（不卡界面）"""
        try:
            # 传 history[:-1]：排除刚加入的当前用户消息，
            # 因为 ai_chat() 内部会再把 user_message 追加到消息列表
            response = ai_chat(text, self._history[:-1])
        except Exception:
            response = "抱歉，网络连接出现问题，请稍后重试。"
        # pyqtSignal.emit() 跨线程安全，会自动排队到主线程
        self._ai_ready.emit(response)

    def _on_ai_response(self, response: str):
        """AI回复完成（在主线程执行）"""
        self._hide_typing()
        self._history.append({"role": "assistant", "content": response})
        self.add_message(response, is_user=False)
        self.set_input_enabled(True)

    # ==================== 思考中提示 ====================

    def _show_typing(self):
        """显示「思考中」提示"""
        bubble = ChatBubble("思考中…", is_user=False)
        self._typing_bubble = bubble
        insert_at = self._msg_layout.count() - 1
        self._msg_layout.insertWidget(insert_at, bubble)
        self._scroll_to_bottom()

    def _hide_typing(self):
        """移除「思考中」提示"""
        if self._typing_bubble:
            self._typing_bubble.deleteLater()
            self._typing_bubble = None

    # ==================== 辅助 ====================

    def _scroll_to_bottom(self):
        """滚动到消息列表底部"""
        QTimer.singleShot(60, lambda: (
            self.scroll_area.verticalScrollBar().setValue(
                self.scroll_area.verticalScrollBar().maximum()
            )
        ))
