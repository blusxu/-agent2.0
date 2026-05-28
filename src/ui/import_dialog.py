"""
导入对话框 —— 选择文件 → 预览解析结果 → 确认导入

支持 xlsx、docx、pdf 三种格式。
解析失败时显示友好提示。
"""

import os
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QLineEdit, QTableWidget, QTableWidgetItem,
    QHeaderView, QFrame, QMessageBox, QFileDialog,
    QWidget, QAbstractItemView,
)
from PyQt6.QtCore import Qt

from parser.doc_parser import parse_file
from database.resident_dao import batch_add_residents
from database.document_dao import add_document


class ImportDialog(QDialog):
    """导入文件对话框"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._residents = []       # 解析出的居民数据
        self._file_path = ""       # 当前文件路径

        self.setWindowTitle("导入居民数据")
        self.resize(640, 560)
        self.setMinimumSize(500, 420)

        # 去掉问号按钮
        self.setWindowFlags(
            self.windowFlags() & ~Qt.WindowType.WindowContextHelpButtonHint
        )

        self._build_ui()
        self._apply_styles()

    # ==================== 界面搭建 ====================

    def _build_ui(self):
        """搭建整体界面"""
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(16)

        # ---- 第1步：选择文件 ----
        step1_label = QLabel("第1步：选择文件")
        step1_label.setObjectName("stepTitle")
        root.addWidget(step1_label)

        root.addWidget(self._build_file_picker())

        # ---- 第2步：预览结果 ----
        step2_label = QLabel("第2步：预览解析结果")
        step2_label.setObjectName("stepTitle")
        root.addWidget(step2_label)

        root.addWidget(self._build_preview_table())

        # 错误提示区
        self._error_label = QLabel("")
        self._error_label.setObjectName("errorLabel")
        self._error_label.setWordWrap(True)
        self._error_label.hide()
        root.addWidget(self._error_label)

        # ---- 底部按钮 ----
        root.addSpacing(8)
        root.addWidget(self._build_button_bar())

    def _build_file_picker(self) -> QFrame:
        """文件选择行"""
        frame = QFrame()
        frame.setObjectName("pickerFrame")
        layout = QHBoxLayout(frame)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        self._path_input = QLineEdit()
        self._path_input.setPlaceholderText("请选择 Excel、Word 或 PDF 文件…")
        self._path_input.setReadOnly(True)
        layout.addWidget(self._path_input)

        browse_btn = QPushButton("浏览…")
        browse_btn.setObjectName("redBtn")
        browse_btn.setMinimumWidth(80)
        browse_btn.clicked.connect(self._on_browse)
        layout.addWidget(browse_btn)

        return frame

    def _build_preview_table(self) -> QTableWidget:
        """预览表格"""
        self._preview_table = QTableWidget()
        self._preview_table.setColumnCount(5)
        self._preview_table.setHorizontalHeaderLabels(
            ["姓名", "电话", "身份证号", "小区", "标签"]
        )
        self._preview_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        self._preview_table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )
        self._preview_table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )
        self._preview_table.setAlternatingRowColors(True)
        self._preview_table.verticalHeader().setVisible(False)

        return self._preview_table

    def _build_button_bar(self) -> QFrame:
        """底部按钮栏"""
        bar = QFrame()
        layout = QHBoxLayout(bar)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        # 状态提示
        self._status_label = QLabel("")
        self._status_label.setObjectName("statusLabel")
        layout.addWidget(self._status_label)

        layout.addStretch()

        # 导入按钮
        self._import_btn = QPushButton("确认导入")
        self._import_btn.setObjectName("redBtn")
        self._import_btn.setMinimumSize(120, 38)
        self._import_btn.setEnabled(False)
        self._import_btn.clicked.connect(self._on_import)
        layout.addWidget(self._import_btn)

        # 关闭按钮
        close_btn = QPushButton("关闭")
        close_btn.setObjectName("grayBtn")
        close_btn.setMinimumSize(100, 38)
        close_btn.clicked.connect(self.close)
        layout.addWidget(close_btn)

        return bar

    # ==================== 事件处理 ====================

    def _on_browse(self):
        """点击浏览按钮，打开文件选择对话框"""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "选择居民数据文件",
            "",
            "支持的文件 (*.xlsx *.docx *.pdf);;Excel文件 (*.xlsx);;"
            "Word文件 (*.docx);;PDF文件 (*.pdf)",
        )
        if not file_path:
            return  # 用户取消

        self._file_path = file_path
        self._path_input.setText(file_path)

        # 自动解析
        self._parse_and_preview()

    def _parse_and_preview(self):
        """解析文件并显示预览"""
        self._status_label.setText("正在解析…")
        self._error_label.hide()

        result = parse_file(self._file_path)

        if not result["success"]:
            # 解析失败
            self._preview_table.setRowCount(0)
            self._import_btn.setEnabled(False)
            self._status_label.setText("")

            error_text = "解析失败："
            if result["errors"]:
                error_text += "\n".join(result["errors"])
            else:
                error_text += "文件中未找到有效的居民数据。"
            self._error_label.setText(error_text)
            self._error_label.show()
            return

        # 解析成功，填充预览表格
        self._residents = result["residents"]
        self._preview_table.setRowCount(len(self._residents))

        for row_idx, resident in enumerate(self._residents):
            self._preview_table.setItem(
                row_idx, 0,
                QTableWidgetItem(resident.get("name", ""))
            )
            self._preview_table.setItem(
                row_idx, 1,
                QTableWidgetItem(resident.get("phone", ""))
            )
            self._preview_table.setItem(
                row_idx, 2,
                QTableWidgetItem(resident.get("id_card", ""))
            )
            self._preview_table.setItem(
                row_idx, 3,
                QTableWidgetItem(resident.get("community_name", ""))
            )
            self._preview_table.setItem(
                row_idx, 4,
                QTableWidgetItem(resident.get("tags", ""))
            )

        total = len(self._residents)
        self._status_label.setText(f"共解析出 {total} 条居民数据")
        self._import_btn.setEnabled(True)

        # 显示解析中的警告
        if result["errors"]:
            self._error_label.setText(
                "提示：部分内容未能解析（" + "；".join(result["errors"]) + "）"
            )
            self._error_label.show()

    def _on_import(self):
        """确认导入"""
        if not self._residents:
            QMessageBox.information(self, "提示", "没有可导入的数据。")
            return

        # 1. 记录文档导入
        filename = os.path.basename(self._file_path)
        try:
            file_size = os.path.getsize(self._file_path)
        except OSError:
            file_size = 0
        _, ext = os.path.splitext(self._file_path)

        doc_id = add_document({
            "filename": filename,
            "file_path": self._file_path,
            "file_type": ext.replace(".", ""),
            "file_size": file_size,
            "resident_count": len(self._residents),
            "notes": "",
        })

        # 2. 给每条居民数据标记来源文档ID
        if doc_id > 0:
            for r in self._residents:
                r["source_doc_id"] = doc_id

        # 3. 批量写入居民
        count, skipped = batch_add_residents(self._residents)

        # 4. 显示结果
        if count > 0:
            msg = f"成功导入 {count} 条居民数据。"
            if skipped > 0:
                msg += f"\n跳过 {skipped} 条（姓名信息不完整）。"
            QMessageBox.information(self, "导入完成", msg)
            self.accept()  # 关闭对话框并返回 QDialog.Accepted
        else:
            QMessageBox.warning(
                self, "导入失败",
                "未能导入任何数据，请检查文件中是否包含有效的姓名信息。"
            )

    # ==================== 样式 ====================

    def _apply_styles(self):
        """应用样式"""
        self.setStyleSheet("""
            QDialog {
                background-color: #FAFAFA;
            }

            #stepTitle {
                color: #424242;
                font-size: 15px;
                font-weight: bold;
            }

            #pickerFrame {
                background-color: #FFFFFF;
                border: 1px solid #E0E0E0;
                border-radius: 8px;
                padding: 8px;
            }

            QLineEdit {
                border: 1px solid #E0E0E0;
                border-radius: 6px;
                padding: 8px 12px;
                font-size: 14px;
                color: #333333;
                background-color: #FFFFFF;
            }

            QTableWidget {
                background-color: #FFFFFF;
                border: 1px solid #E0E0E0;
                border-radius: 8px;
                gridline-color: #F0F0F0;
                font-size: 13px;
            }

            QTableWidget::item {
                padding: 6px 10px;
                color: #333333;
            }

            QTableWidget::item:selected {
                background-color: #FFCDD2;
                color: #333333;
            }

            QHeaderView::section {
                background-color: #F5F5F5;
                color: #616161;
                font-weight: bold;
                font-size: 13px;
                padding: 8px 10px;
                border: none;
                border-bottom: 2px solid #E0E0E0;
            }

            #errorLabel {
                color: #E65100;
                font-size: 13px;
                padding: 8px 12px;
                background-color: #FFF3E0;
                border: 1px solid #FFCC80;
                border-radius: 6px;
            }

            #statusLabel {
                color: #757575;
                font-size: 13px;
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
            #redBtn:disabled {
                background-color: #E0E0E0;
                color: #9E9E9E;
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
