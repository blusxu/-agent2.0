"""
文件工具 —— 让 AI 能读写电脑文件的工具集合

每个工具继承 BaseTool，提供文件读写、文件夹浏览等功能。
AI 调用这些工具来查看文件内容、导出数据、浏览目录。
工具返回的都是文字，AI 直接读给用户看。
"""
import os

from agent.tools.base_tool import BaseTool
from utils import logger

# 文件读取大小上限（字节），防止读超大文件撑爆上下文
MAX_READ_SIZE = 10 * 1024 * 1024  # 10MB


class ReadFileTool(BaseTool):
    """读取文件内容"""

    name = "read_file"
    description = "读取一个文本文件的内容。支持 .txt、.csv、.json、.md 等文本格式。不能读取 Word、Excel、PDF（这些要用导入功能）。"

    parameters = {
        "type": "object",
        "properties": {
            "file_path": {
                "type": "string",
                "description": "文件路径，如 D:/数据/名单.txt",
            },
            "encoding": {
                "type": "string",
                "description": "文件编码，默认 utf-8。如果读出来乱码可以试试 gbk",
            },
        },
        "required": ["file_path"],
    }

    def run(self, **kwargs) -> str:
        file_path = kwargs.get("file_path", "").strip()
        encoding = kwargs.get("encoding", "utf-8")

        if not file_path:
            return "读取失败：请提供文件路径。"

        if not os.path.exists(file_path):
            return f"文件不存在：{file_path}"

        if not os.path.isfile(file_path):
            return f"这不是文件：{file_path}"

        # 检查文件大小
        size = os.path.getsize(file_path)
        if size > MAX_READ_SIZE:
            return f"文件太大（{size} 字节），超过读取上限（{MAX_READ_SIZE} 字节）。请用其他方式打开。"

        try:
            with open(file_path, "r", encoding=encoding) as f:
                content = f.read()
        except UnicodeDecodeError:
            return f"读取失败：文件编码不是 {encoding}，请尝试其他编码（如 gbk）。"
        except PermissionError:
            return f"读取失败：没有权限读取文件 {file_path}。"
        except Exception as e:
            return f"读取文件时出错：{e}"

        logger.log_operation("read_file", f"读取文件：{file_path}")

        if not content.strip():
            return "文件是空的。"

        # 如果内容很长，截断并提示
        if len(content) > 3000:
            preview = content[:3000]
            return f"文件内容（共 {len(content)} 字符，以下显示前 3000 字符）：\n\n{preview}\n\n... 后面还有 {len(content) - 3000} 字符，如需完整内容请用其他方式打开。"

        return f"文件内容（{len(content)} 字符）：\n\n{content}"


class WriteFileTool(BaseTool):
    """写入文件"""

    name = "write_file"
    description = "将内容写入文件。可用于导出数据、保存结果。写入前会检查路径是否安全，建议只写到项目数据目录或用户桌面。如果文件已存在会被覆盖。"

    parameters = {
        "type": "object",
        "properties": {
            "file_path": {
                "type": "string",
                "description": "要写入的文件路径，如 D:/数据/导出结果.csv",
            },
            "content": {
                "type": "string",
                "description": "要写入的内容",
            },
            "encoding": {
                "type": "string",
                "description": "文件编码，默认 utf-8。导出 CSV 时可用 utf-8-sig 让 Excel 正常打开中文",
            },
        },
        "required": ["file_path", "content"],
    }

    def run(self, **kwargs) -> str:
        file_path = kwargs.get("file_path", "").strip()
        content = kwargs.get("content", "")
        encoding = kwargs.get("encoding", "utf-8")

        if not file_path:
            return "写入失败：请提供文件路径。"

        if not content:
            return "写入失败：内容不能为空。"

        # 安全检查：不覆盖系统关键目录（Windows 路径不区分大小写，统一转小写比较）
        dangerous_paths = [
            "c:/windows",
            "c:/program files",
            "c:/program files (x86)",
            "/system",
            "/etc",
            "/bin",
            "/usr",
        ]
        file_path_normalized = file_path.replace("\\", "/").lower()
        for danger in dangerous_paths:
            if file_path_normalized.startswith(danger):
                return f"写入失败：不能写入系统目录（{danger}）。请选择其他路径，如桌面或数据文件夹。"

        # 确保目录存在
        dir_path = os.path.dirname(file_path)
        if dir_path and not os.path.exists(dir_path):
            try:
                os.makedirs(dir_path, exist_ok=True)
            except Exception as e:
                return f"写入失败：无法创建目录 {dir_path}（{e}）。"

        try:
            with open(file_path, "w", encoding=encoding) as f:
                f.write(content)
        except PermissionError:
            return f"写入失败：没有权限写入 {file_path}。"
        except Exception as e:
            return f"写入文件时出错：{e}"

        logger.log_operation("write_file", f"写入文件：{file_path}（{len(content)} 字符）")

        return f"已成功写入文件：{file_path}（共 {len(content)} 字符）。"


class ListFilesTool(BaseTool):
    """列出文件夹内容"""

    name = "list_files"
    description = "列出指定文件夹下的文件和子文件夹。用于浏览目录、查找文件。"

    parameters = {
        "type": "object",
        "properties": {
            "dir_path": {
                "type": "string",
                "description": "文件夹路径，如 D:/数据/ 或 C:/Users/用户名/Desktop/",
            },
            "pattern": {
                "type": "string",
                "description": "文件名筛选，如 *.xlsx 只看Excel文件，*.csv 只看CSV文件。不填则显示全部。",
            },
        },
        "required": ["dir_path"],
    }

    def run(self, **kwargs) -> str:
        dir_path = kwargs.get("dir_path", "").strip()
        pattern = kwargs.get("pattern", "").strip()

        if not dir_path:
            return "浏览失败：请提供文件夹路径。"

        if not os.path.exists(dir_path):
            return f"文件夹不存在：{dir_path}"

        if not os.path.isdir(dir_path):
            return f"这不是文件夹：{dir_path}"

        try:
            items = os.listdir(dir_path)
        except PermissionError:
            return f"浏览失败：没有权限访问 {dir_path}。"
        except Exception as e:
            return f"浏览文件夹时出错：{e}"

        if not items:
            return f"文件夹「{dir_path}」是空的。"

        # 分离文件夹和文件
        files = []
        folders = []
        for name in items:
            full_path = os.path.join(dir_path, name)
            if os.path.isdir(full_path):
                folders.append(name)
            else:
                files.append(name)

        # 按模式筛选
        if pattern:
            import fnmatch
            files = [f for f in files if fnmatch.fnmatch(f, pattern)]

        folders.sort()
        files.sort()

        lines = [f"文件夹「{dir_path}」的内容："]
        if pattern:
            lines.append(f"（已按 {pattern} 筛选）")
        lines.append("")

        if folders:
            lines.append(f"[文件夹]（{len(folders)} 个）：")
            for name in folders:
                lines.append(f"  [{name}]")
            lines.append("")

        if files:
            lines.append(f"[文件]（{len(files)} 个）：")
            for name in files:
                full_path = os.path.join(dir_path, name)
                try:
                    size = os.path.getsize(full_path)
                    if size < 1024:
                        size_str = f"{size} B"
                    elif size < 1024 * 1024:
                        size_str = f"{size / 1024:.1f} KB"
                    else:
                        size_str = f"{size / (1024 * 1024):.1f} MB"
                except Exception:
                    size_str = "未知"
                lines.append(f"  {name}（{size_str}）")
        else:
            if not folders:
                lines.append("文件夹为空。")
            else:
                lines.append("没有文件。")

        logger.log_operation("list_files", f"浏览文件夹：{dir_path}")

        return "\n".join(lines)
