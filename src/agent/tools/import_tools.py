"""
导入工具 —— 让 AI 能导入文档中的居民数据

AI 调用这个工具来：
  1. 解析文档（docx/xlsx/pdf）
  2. 把居民数据批量写入数据库
  3. 记录导入日志

工具返回的都是中文文字，AI 直接读给用户看。
"""
import os

from agent.tools.base_tool import BaseTool
from database import resident_dao, document_dao
from parser import doc_parser
from utils import logger


class ImportDocumentTool(BaseTool):
    """导入文档中的居民数据"""

    name = "import_document"
    description = (
        "导入一个文档文件（支持 docx、xlsx、pdf），"
        "自动解析文件中的居民信息并存入数据库。"
        "适用于用户说「导入XX文件」或「帮我把XX里的信息录进去」等场景。"
    )

    parameters = {
        "type": "object",
        "properties": {
            "file_path": {
                "type": "string",
                "description": "要导入的文件完整路径，如 D:/数据/走访记录.xlsx",
            },
        },
        "required": ["file_path"],
    }

    def run(self, **kwargs) -> str:
        file_path = kwargs.get("file_path", "").strip()

        # 1. 检查路径是否为空
        if not file_path:
            return "导入失败：请提供要导入的文件路径。"

        # 2. 检查文件是否存在
        if not os.path.exists(file_path):
            return f"导入失败：找不到文件「{file_path}」，请检查路径是否正确。"

        # 3. 解析文件
        result = doc_parser.parse_file(file_path)

        # 如果有解析错误，先记下来
        parse_errors = result.get("errors", [])
        residents = result.get("residents", [])

        # 4. 没有提取到居民数据
        if not residents:
            msg = f"文件中未提取到居民数据。"
            if parse_errors:
                msg += f"\n解析时遇到的问题：{'；'.join(parse_errors)}"
            return msg

        # 5. 先记录文档导入（获取文档ID）
        file_size = os.path.getsize(file_path)
        doc_data = {
            "filename": os.path.basename(file_path),
            "file_path": file_path,
            "file_type": os.path.splitext(file_path)[1].lower().lstrip("."),
            "file_size": file_size,
            "resident_count": len(residents),
        }
        doc_id = document_dao.add_document(doc_data)

        # 6. 给每条居民数据标记来源文档
        for r in residents:
            r["source_doc_id"] = doc_id if doc_id > 0 else 0

        # 7. 批量写入数据库
        added_count, skipped_count = resident_dao.batch_add_residents(residents)

        # 8. 记录操作日志
        logger.log_operation(
            "导入文档",
            f"文件={os.path.basename(file_path)}, 提取={len(residents)}条, 成功写入={added_count}条, 跳过={skipped_count}条"
        )

        # 9. 组装返回结果
        lines = [
            f"导入完成！",
            f"文件：{os.path.basename(file_path)}",
            f"从文件中提取到 {len(residents)} 条居民信息，",
            f"成功写入数据库 {added_count} 条。",
        ]

        skipped = len(residents) - added_count
        if skipped > 0:
            lines.append(f"有 {skipped} 条因为缺少姓名被跳过。")

        if parse_errors:
            lines.append(f"\n解析时遇到的问题：{'；'.join(parse_errors)}")

        return "\n".join(lines)
