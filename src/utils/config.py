"""
配置读写模块 —— 管理 config.json 的读取和保存。

配置文件位置：项目根目录/config.json
如果文件不存在，自动用默认值创建。

PyInstaller 打包后，项目根目录 = exe 文件所在目录。
"""
import json
import os
import sys

# 应用版本号（语义化版本：主版本.次版本.修订号）
APP_VERSION = "0.1.0"

# 默认配置 —— 未来加新配置项只需在这里加一行
_DEFAULT_CONFIG = {
    "api_key": "",
    "db_path": "data/community.db",
    "log_path": "logs/app.log",
}


def get_project_root() -> str:
    """
    获取项目根目录的绝对路径。

    开发模式：基于 __file__ 向上找两级（src/utils → src → 项目根目录）
    打包模式：基于 sys.executable（exe 文件所在目录）
    """
    if getattr(sys, "frozen", False):
        # PyInstaller 打包后，根目录 = exe 所在目录
        return os.path.dirname(os.path.abspath(sys.executable))
    else:
        utils_dir = os.path.dirname(os.path.abspath(__file__))
        src_dir = os.path.dirname(utils_dir)
        return os.path.dirname(src_dir)


def _get_config_path() -> str:
    """获取配置文件路径（项目根目录/config.json）"""
    return os.path.join(get_project_root(), "config.json")


def resolve_path(path: str) -> str:
    """
    把相对路径转为基于项目根目录的绝对路径。
    如果已经是绝对路径，直接返回。
    """
    if os.path.isabs(path):
        return path
    return os.path.join(get_project_root(), path)


def load_config() -> dict:
    """
    读取配置文件，返回配置字典。

    如果文件不存在，自动创建默认配置文件。
    如果文件损坏或读取失败，返回默认配置。
    """
    config_path = _get_config_path()

    if not os.path.exists(config_path):
        # 首次使用，创建默认配置文件
        _write_json(config_path, _DEFAULT_CONFIG)
        return dict(_DEFAULT_CONFIG)

    try:
        with open(config_path, "r", encoding="utf-8") as f:
            saved_config = json.load(f)
    except (json.JSONDecodeError, OSError, UnicodeDecodeError):
        # 文件损坏或无法读取，返回默认值
        return dict(_DEFAULT_CONFIG)

    # 合并：用默认值兜底，确保新加的配置项都有值
    merged = dict(_DEFAULT_CONFIG)
    merged.update(saved_config)
    return merged


def save_config(data: dict) -> None:
    """
    保存配置到文件。

    会先读取现有配置再合并，不会覆盖未传入的配置项。
    data 只传需要修改的字段即可。
    """
    config_path = _get_config_path()

    # 先读取现有配置（文件不存在时用默认值兜底）
    current = dict(_DEFAULT_CONFIG)
    if os.path.exists(config_path):
        try:
            with open(config_path, "r", encoding="utf-8") as f:
                current.update(json.load(f))
        except (json.JSONDecodeError, OSError):
            pass

    # 合并新数据
    current.update(data)
    try:
        _write_json(config_path, current)
    except OSError:
        pass  # 写入失败不影响主流程


def _write_json(file_path: str, data: dict) -> None:
    """将数据写入JSON文件（内部使用）"""
    # 确保目录存在
    dir_path = os.path.dirname(file_path)
    if dir_path and not os.path.exists(dir_path):
        os.makedirs(dir_path, exist_ok=True)

    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)
