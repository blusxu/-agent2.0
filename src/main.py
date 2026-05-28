"""
应用入口 —— 启动社区AI文档管家

启动流程：
1. 读配置
2. 初始化数据库
3. 初始化AI（失败不阻止启动，提示离线模式）
4. 创建所有界面组件
5. 串联信号槽
6. 显示主窗口
"""

import sys
import os
import traceback
from datetime import datetime
from PyQt6.QtWidgets import QApplication, QMessageBox

from ui.main_window import MainWindow
from ui.chat_panel import ChatPanel
from ui.sidebar import Sidebar
from ui.resident_table import ResidentTable
from ui.detail_panel import DetailPanel
from ui.import_dialog import ImportDialog
from ui.settings_dialog import SettingsDialog
from utils.config import APP_VERSION, get_project_root


def _get_icon_path() -> str:
    """获取图标文件路径，兼容开发模式和打包模式。"""
    if getattr(sys, "frozen", False):
        # PyInstaller 打包后，资源在 sys._MEIPASS 临时目录
        base = sys._MEIPASS  # type: ignore[attr-defined]
    else:
        base = get_project_root()
    return os.path.join(base, "resources", "app_icon.ico")


def _write_crash_log(exc_info: str) -> str:
    """把崩溃信息写入文件，返回文件路径。写入失败返回空字符串。"""
    log_dir = os.path.join(get_project_root(), "logs")
    try:
        os.makedirs(log_dir, exist_ok=True)
        log_path = os.path.join(log_dir, "crash.log")
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(f"\n{'='*60}\n")
            f.write(f"崩溃时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"应用版本：{APP_VERSION}\n")
            f.write(f"{exc_info}\n")
        return log_path
    except Exception:
        return ""


def _global_exception_handler(exc_type, exc_value, exc_tb):
    """全局未捕获异常处理器：写崩溃日志 + 弹窗提示"""
    exc_info = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
    log_path = _write_crash_log(exc_info)

    # 尝试弹窗告知用户
    msg = f"程序发生错误，已记录崩溃日志。\n\n错误：{exc_value}"
    if log_path:
        msg += f"\n日志位置：{log_path}"
    try:
        QMessageBox.critical(None, "程序错误", msg)
    except Exception:
        pass

    # 调用默认处理器（打印到 stderr）
    sys.__excepthook__(exc_type, exc_value, exc_tb)


def main():
    # 设置全局异常捕获
    sys.excepthook = _global_exception_handler

    app = QApplication(sys.argv)

    # ---- 1. 读配置 ----
    from utils.config import load_config
    config = load_config()

    # ---- 2. 初始化数据库（建表） ----
    from database.init_db import init_db
    init_db()

    # ---- 3. 初始化AI（失败不阻止启动） ----
    ai_ok = False
    api_key = config.get("api_key", "")
    if api_key:
        from agent.agent_core import init_agent
        ai_ok = init_agent(api_key)

    # ---- 4. 创建主窗口 ----
    window = MainWindow()
    window.setWindowTitle(f"社区AI文档管家 v{APP_VERSION}")

    # 设置窗口图标
    from PyQt6.QtGui import QIcon
    icon_path = _get_icon_path()
    if os.path.exists(icon_path):
        window.setWindowIcon(QIcon(icon_path))

    # ---- 5. 创建所有子组件 ----
    sidebar = Sidebar()
    resident_table = ResidentTable()
    chat_panel = ChatPanel()

    # ---- 6. 插入组件到主窗口 ----
    window.set_sidebar(sidebar)
    window.set_resident_table(resident_table)
    window.set_chat_panel(chat_panel)

    # ---- 7. 加载初始数据 ----
    resident_table.load_data()
    sidebar.refresh_data()

    # ---- 8. 串联信号槽 ----

    # 8a. 侧边栏点击标签 → 表格筛选 + 对话区提示
    def on_tag_selected(tag_name: str):
        resident_table.filter_by_tag(tag_name)
        chat_panel.add_message(f"已筛选标签：{tag_name}", is_user=False)

    sidebar.tag_selected.connect(on_tag_selected)

    # 8b. 侧边栏点击「全部显示」→ 清除筛选
    sidebar.filter_cleared.connect(resident_table.clear_filter)

    # 8c. 侧边栏点击「新建居民」→ 对话区提示AI引导录入
    def on_new_resident():
        chat_panel.add_message(
            "好的，请告诉我新居民的基本信息（姓名、电话、身份证号、小区等），"
            "我会帮您录入系统。",
            is_user=False,
        )

    sidebar.new_resident_requested.connect(on_new_resident)

    # 8d. 表格双击 → 打开详情弹窗
    def open_detail(resident_id: int):
        dlg = DetailPanel(resident_id, parent=window)
        dlg.exec()
        # 弹窗关闭后刷新（可能编辑过）
        resident_table.refresh()
        sidebar.refresh_data()

    resident_table.resident_double_clicked.connect(open_detail)

    # 8e. 标题栏「导入文件」按钮 → 打开导入对话框
    def open_import():
        dlg = ImportDialog(parent=window)
        if dlg.exec():
            resident_table.refresh()
            sidebar.refresh_data()

    window.btn_import.clicked.connect(open_import)

    # 8f. 标题栏「设置」按钮 → 打开设置对话框
    def open_settings():
        dlg = SettingsDialog(parent=window)
        dlg.exec()
        # 设置保存后重新初始化AI
        new_config = load_config()
        new_key = new_config.get("api_key", "")
        if new_key:
            from agent.agent_core import init_agent
            init_agent(new_key)

    window.btn_settings.clicked.connect(open_settings)

    # ---- 9. 显示欢迎消息 ----
    if ai_ok:
        chat_panel.show_welcome()
    else:
        chat_panel.add_message(
            "AI未连接，当前为离线模式。\n\n"
            "您仍然可以：\n"
            "  · 浏览和搜索居民信息\n"
            "  · 导入文档数据\n\n"
            "如需使用AI功能，请点击右上角「设置」按钮，配置API密钥。",
            is_user=False,
        )

    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
