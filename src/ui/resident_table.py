"""
居民表格 —— 只读表格，显示居民列表

功能：
- 表格列：姓名 | 电话 | 年龄 | 标签 | 小区
- 只读，不可直接编辑（改数据必须通过AI）
- 双击某行 → 发出信号，外部打开详情弹窗
- 支持按标签、关键词筛选
- 支持分页（每页20条）
"""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTableWidget,
    QTableWidgetItem, QHeaderView, QLabel, QPushButton,
    QLineEdit, QAbstractItemView, QFrame,
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont

from database.resident_dao import search_residents


class ResidentTable(QWidget):
    """居民列表表格"""

    # 信号
    resident_double_clicked = pyqtSignal(int)  # 双击某行，传居民ID

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("residentTable")

        # 当前筛选条件
        self._current_tag: str = ""
        self._current_keyword: str = ""
        self._current_page: int = 1
        self._total_count: int = 0
        self._page_size: int = 20

        self._build_ui()
        self._apply_styles()

    # ==================== 界面搭建 ====================

    def _build_ui(self):
        """搭建表格界面"""
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ---- 顶部工具栏：搜索 + 分页 ----
        toolbar = QFrame()
        toolbar.setObjectName("tableToolbar")
        toolbar_layout = QHBoxLayout(toolbar)
        toolbar_layout.setContentsMargins(10, 8, 10, 8)
        toolbar_layout.setSpacing(10)

        # 搜索框
        self._search_input = QLineEdit()
        self._search_input.setPlaceholderText("搜索姓名、电话…")
        self._search_input.setMinimumHeight(32)
        self._search_input.setStyleSheet("""
            QLineEdit {
                border: 1px solid #E0E0E0;
                border-radius: 6px;
                padding: 4px 12px;
                font-size: 13px;
                color: #333333;
            }
            QLineEdit:focus {
                border-color: #C62828;
            }
        """)
        self._search_input.returnPressed.connect(self._on_search)
        toolbar_layout.addWidget(self._search_input)

        # 搜索按钮
        search_btn = QPushButton("搜索")
        search_btn.setObjectName("searchBtn")
        search_btn.setMinimumHeight(32)
        search_btn.clicked.connect(self._on_search)
        toolbar_layout.addWidget(search_btn)

        toolbar_layout.addStretch()

        # 统计文字
        self._count_label = QLabel("共 0 条")
        self._count_label.setStyleSheet("color: #757575; font-size: 12px;")
        toolbar_layout.addWidget(self._count_label)

        # 分页按钮
        self._prev_btn = QPushButton("上一页")
        self._prev_btn.setObjectName("pageBtn")
        self._prev_btn.setMinimumHeight(32)
        self._prev_btn.clicked.connect(self._on_prev_page)
        toolbar_layout.addWidget(self._prev_btn)

        self._page_label = QLabel("第 1 页")
        self._page_label.setStyleSheet("color: #757575; font-size: 12px;")
        toolbar_layout.addWidget(self._page_label)

        self._next_btn = QPushButton("下一页")
        self._next_btn.setObjectName("pageBtn")
        self._next_btn.setMinimumHeight(32)
        self._next_btn.clicked.connect(self._on_next_page)
        toolbar_layout.addWidget(self._next_btn)

        root.addWidget(toolbar)

        # ---- 表格 ----
        self._table = QTableWidget()
        self._table.setColumnCount(5)
        self._table.setHorizontalHeaderLabels(["姓名", "电话", "年龄", "标签", "小区"])

        # 表格设置
        self._table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )
        self._table.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )
        self._table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )
        self._table.setAlternatingRowColors(True)
        self._table.verticalHeader().setVisible(False)
        self._table.setShowGrid(False)

        # 表头自适应
        header = self._table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.Stretch)

        # 双击事件
        self._table.cellDoubleClicked.connect(self._on_double_click)

        root.addWidget(self._table)

    # ==================== 数据加载 ====================

    def load_data(self, keyword: str = "", tag: str = "", page: int = 1):
        """从数据库加载居民数据并填充表格"""
        self._current_keyword = keyword
        self._current_tag = tag
        self._current_page = page

        result = search_residents(
            keyword=keyword, tag=tag, page=page, page_size=self._page_size
        )
        self._total_count = result["total"]
        items = result["items"]

        # 填充表格
        self._table.setRowCount(len(items))
        for row_idx, resident in enumerate(items):
            self._set_row(row_idx, resident)

        # 更新工具栏状态
        self._update_toolbar()

    def refresh(self):
        """刷新当前页数据（外部增删改后调用）"""
        self.load_data(
            keyword=self._current_keyword,
            tag=self._current_tag,
            page=self._current_page,
        )

    def filter_by_tag(self, tag: str):
        """按标签筛选"""
        self.load_data(tag=tag, page=1)

    def clear_filter(self):
        """清除筛选"""
        self.load_data(page=1)

    # ==================== 内部方法 ====================

    def _set_row(self, row_idx: int, resident: dict):
        """填充表格的一行数据"""
        rid = resident.get("id", 0)

        # 姓名
        name_item = QTableWidgetItem(resident.get("name", ""))
        name_item.setData(Qt.ItemDataRole.UserRole, rid)
        self._table.setItem(row_idx, 0, name_item)

        # 电话
        phone = resident.get("phone", "")
        self._table.setItem(row_idx, 1, QTableWidgetItem(phone))

        # 年龄（从身份证号推算）
        age = self._calc_age(resident.get("id_card", ""))
        self._table.setItem(row_idx, 2, QTableWidgetItem(str(age) if age else ""))

        # 标签
        tags = resident.get("tags", "")
        self._table.setItem(row_idx, 3, QTableWidgetItem(tags))

        # 小区
        community = resident.get("community_name", "")
        self._table.setItem(row_idx, 4, QTableWidgetItem(community))

    def _calc_age(self, id_card: str) -> int | None:
        """从身份证号推算年龄"""
        if not id_card or len(id_card) != 18:
            return None
        try:
            birth_year = int(id_card[6:10])
            birth_month = int(id_card[10:12])
            birth_day = int(id_card[12:14])

            from datetime import date
            today = date.today()
            age = today.year - birth_year
            # 如果还没到生日，减一岁
            if (today.month, today.day) < (birth_month, birth_day):
                age -= 1
            return age
        except (ValueError, IndexError):
            return None

    def _update_toolbar(self):
        """更新工具栏文字和按钮状态"""
        total_pages = max(1, (self._total_count + self._page_size - 1)
                          // self._page_size)

        self._count_label.setText(f"共 {self._total_count} 条")
        self._page_label.setText(f"第 {self._current_page} / {total_pages} 页")

        self._prev_btn.setEnabled(self._current_page > 1)
        self._next_btn.setEnabled(self._current_page < total_pages)

    # ==================== 事件处理 ====================

    def _on_search(self):
        """搜索按钮/回车"""
        keyword = self._search_input.text().strip()
        self.load_data(keyword=keyword, tag=self._current_tag, page=1)

    def _on_prev_page(self):
        """上一页"""
        if self._current_page > 1:
            self.load_data(
                keyword=self._current_keyword,
                tag=self._current_tag,
                page=self._current_page - 1,
            )

    def _on_next_page(self):
        """下一页"""
        total_pages = max(1, (self._total_count + self._page_size - 1)
                          // self._page_size)
        if self._current_page < total_pages:
            self.load_data(
                keyword=self._current_keyword,
                tag=self._current_tag,
                page=self._current_page + 1,
            )

    def _on_double_click(self, row: int, col: int):
        """双击某行 → 发出信号"""
        item = self._table.item(row, 0)
        if item:
            resident_id = item.data(Qt.ItemDataRole.UserRole)
            self.resident_double_clicked.emit(resident_id)

    # ==================== 样式 ====================

    def _apply_styles(self):
        """应用表格样式"""
        self.setStyleSheet("""
            #residentTable {
                background-color: #FFFFFF;
            }

            #tableToolbar {
                background-color: #FFFFFF;
                border-bottom: 1px solid #E0E0E0;
            }

            QTableWidget {
                background-color: #FFFFFF;
                border: none;
                font-size: 13px;
                color: #333333;
            }

            QTableWidget::item {
                padding: 8px 12px;
                border-bottom: 1px solid #F5F5F5;
            }

            QTableWidget::item:selected {
                background-color: #FFEBEE;
                color: #333333;
            }

            QHeaderView::section {
                background-color: #FAFAFA;
                color: #616161;
                font-size: 12px;
                font-weight: bold;
                padding: 8px 12px;
                border: none;
                border-bottom: 2px solid #E0E0E0;
            }

            #searchBtn {
                background-color: #C62828;
                color: #FFFFFF;
                border: none;
                border-radius: 6px;
                padding: 4px 16px;
                font-size: 13px;
            }
            #searchBtn:hover {
                background-color: #B71C1C;
            }

            #pageBtn {
                background-color: #F5F5F5;
                color: #616161;
                border: 1px solid #E0E0E0;
                border-radius: 6px;
                padding: 4px 14px;
                font-size: 12px;
            }
            #pageBtn:hover {
                background-color: #E0E0E0;
            }
            #pageBtn:disabled {
                color: #BDBDBD;
            }
        """)
