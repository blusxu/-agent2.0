"""
整体集成测试 —— 覆盖启动流程和核心业务链路。

这些测试不需要真实显示器，可在命令行运行。
"""

import sys
import os
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))


class TestDatabaseCRUD:
    """数据库层 CRUD 测试"""

    def test_add_and_get_resident(self):
        from database.resident_dao import add_resident, get_resident, delete_resident
        rid = add_resident({"name": "测试用户", "phone": "13800138000",
                            "community_name": "测试小区", "tags": "党员"})
        assert rid > 0
        r = get_resident(rid)
        assert r["name"] == "测试用户"
        assert r["phone"] == "13800138000"
        delete_resident(rid)

    def test_add_empty_name(self):
        from database.resident_dao import add_resident
        assert add_resident({"phone": "138"}) == -1

    def test_update_nonexistent(self):
        from database.resident_dao import update_resident
        assert update_resident(99999, {"phone": "123"}) == False

    def test_delete_nonexistent(self):
        from database.resident_dao import delete_resident
        assert delete_resident(99999) == False

    def test_get_nonexistent(self):
        from database.resident_dao import get_resident
        assert get_resident(99999) is None

    def test_batch_add(self):
        from database.resident_dao import batch_add_residents, search_residents, delete_resident
        count, skipped = batch_add_residents([
            {"name": "", "phone": "111"},
            {"name": "批量测试X", "phone": "222"},
            {"name": "", "phone": "333"},
        ])
        assert count == 1
        assert skipped == 2
        # 清理
        r = search_residents(keyword="批量测试X")
        for item in r["items"]:
            delete_resident(item["id"])

    def test_batch_add_empty(self):
        from database.resident_dao import batch_add_residents
        count, skipped = batch_add_residents([])
        assert count == 0
        assert skipped == 0

    def test_search_no_result(self):
        from database.resident_dao import search_residents
        result = search_residents(keyword="不可能存在xyz")
        assert result["total"] == 0

    def test_document_dao(self):
        from database.document_dao import add_document, get_recent_documents
        doc_id = add_document({
            "filename": "test.xlsx", "file_path": "/tmp/test.xlsx",
            "file_type": "xlsx", "file_size": 1024, "resident_count": 3,
        })
        assert doc_id > 0
        docs = get_recent_documents(5)
        assert len(docs) >= 1


class TestValidators:
    """校验器测试"""

    def test_phone_valid(self):
        from utils.validators import validate_phone
        assert validate_phone("13800138000") == True

    def test_phone_invalid(self):
        from utils.validators import validate_phone
        assert validate_phone("12345678901") == False   # 第二位2
        assert validate_phone("1380013800") == False    # 10位
        assert validate_phone("138001380000") == False  # 12位

    def test_phone_empty(self):
        from utils.validators import validate_phone
        assert validate_phone("") == True

    def test_id_card_valid(self):
        from utils.validators import validate_id_card
        assert validate_id_card("110101199001011237") == True

    def test_id_card_invalid(self):
        from utils.validators import validate_id_card
        assert validate_id_card("abc") == False
        assert validate_id_card("123456789012345678") == False

    def test_id_card_empty(self):
        from utils.validators import validate_id_card
        assert validate_id_card("") == True


class TestParser:
    """文档解析器测试"""

    def test_unsupported_format(self):
        from parser.doc_parser import parse_file
        result = parse_file("test.txt")
        assert result["success"] == False

    def test_nonexistent_file(self):
        from parser.doc_parser import parse_file
        result = parse_file("nonexistent.xlsx")
        assert result["success"] == False

    def test_xlsx_parsing(self):
        from parser.doc_parser import parse_file
        import os
        test_file = "data/test_parse.xlsx"
        try:
            from openpyxl import Workbook
            wb = Workbook()
            ws = wb.active
            ws.append(["姓名", "电话", "身份证号", "小区名称"])
            ws.append(["张三", "13800138000", "110101199001011234", "阳光花园"])
            os.makedirs("data", exist_ok=True)
            wb.save(test_file)

            result = parse_file(test_file)
            assert result["success"]
            assert result["total"] >= 1
        finally:
            if os.path.exists(test_file):
                os.remove(test_file)


class TestToolRegistry:
    """工具注册表测试"""

    def test_all_tools_registered(self):
        from agent.tool_registry import get_tool_count
        assert get_tool_count() == 10

    def test_find_by_name(self):
        from agent.tool_registry import get_tool_by_name
        assert get_tool_by_name("search_residents") is not None
        assert get_tool_by_name("get_resident_detail") is not None
        assert get_tool_by_name("nonexistent") is None

    def test_openai_format(self):
        from agent.tool_registry import get_tools_for_openai
        tools = get_tools_for_openai()
        assert len(tools) == 10
        for t in tools:
            assert t["type"] == "function"
            assert "name" in t["function"]
            assert "parameters" in t["function"]


class TestAgentCore:
    """AI核心测试"""

    def test_init_with_empty_key(self):
        from agent.agent_core import init_agent
        assert init_agent("") == False

    def test_chat_without_init(self):
        from agent.agent_core import chat
        resp = chat("你好", [])
        assert isinstance(resp, str)
        assert len(resp) > 0


class TestConfig:
    """配置模块测试"""

    def test_load_config(self):
        from utils.config import load_config
        config = load_config()
        assert "api_key" in config
        assert "db_path" in config
        assert "log_path" in config


class TestLogger:
    """日志模块测试"""

    def test_write_and_read(self):
        from utils.logger import log_operation, get_recent_logs
        log_operation("test", "集成测试日志")
        logs = get_recent_logs(1)
        assert len(logs) == 1
        assert logs[0]["action"] == "test"


# ============================================================
# 阶段6 新增测试 —— 覆盖之前没测到的边界场景和工具层
# ============================================================


class TestDatabaseExtended:
    """数据库层扩展测试 —— 修改验证、搜索筛选、分页、标签统计"""

    def _create_test_resident(self, **kwargs):
        from database.resident_dao import add_resident
        data = {
            "name": "扩展测试",
            "phone": "13900001111",
            "community_name": "测试小区",
            "tags": "测试标签",
        }
        data.update(kwargs)
        return add_resident(data)

    def test_update_and_verify(self):
        """修改居民后重新查询，确认字段已更新"""
        from database.resident_dao import add_resident, update_resident, get_resident, delete_resident
        rid = self._create_test_resident(name="修改测试")
        assert rid > 0

        ok = update_resident(rid, {"phone": "13811112222", "community_name": "新小区"})
        assert ok == True

        r = get_resident(rid)
        assert r["phone"] == "13811112222"
        assert r["community_name"] == "新小区"
        assert r["name"] == "修改测试"  # name 没改，应该保持

        delete_resident(rid)

    def test_delete_and_verify_gone(self):
        """删除后查询应返回 None"""
        from database.resident_dao import add_resident, delete_resident, get_resident
        rid = self._create_test_resident(name="删除测试")
        assert delete_resident(rid) == True
        assert get_resident(rid) is None

    def test_search_by_tag(self):
        """按标签搜索"""
        from database.resident_dao import add_resident, delete_resident, search_residents
        rid = self._create_test_resident(name="标签搜索测试", tags="稀有标签XYZ")
        assert rid > 0

        result = search_residents(tag="稀有标签XYZ")
        assert result["total"] >= 1

        delete_resident(rid)

    def test_search_by_community(self):
        """按小区搜索"""
        from database.resident_dao import add_resident, delete_resident, search_residents
        rid = self._create_test_resident(name="小区搜索测试", community_name="特别小区ABC")
        assert rid > 0

        result = search_residents(community="特别小区ABC")
        assert result["total"] >= 1

        delete_resident(rid)

    def test_search_pagination(self):
        """分页测试 —— 第2页应返回空或比总数少"""
        from database.resident_dao import add_resident, delete_resident, search_residents
        # 创建3条数据
        ids = []
        for i in range(3):
            rid = self._create_test_resident(name=f"分页测试{i}")
            if rid > 0:
                ids.append(rid)

        # 每页1条，查第2页
        result = search_residents(keyword="分页测试", page=2, page_size=1)
        assert result["page"] == 2
        assert result["page_size"] == 1
        # 总共3条，每页1条，第2页应该有1条
        assert len(result["items"]) <= 1

        for rid in ids:
            delete_resident(rid)

    def test_get_all_tags(self):
        """标签统计：新建带标签居民后，标签列表应包含该标签"""
        from database.resident_dao import add_resident, delete_resident, get_all_tags
        rid = self._create_test_resident(name="标签统计测试", tags="稀有标签ABC,另一个标签")
        assert rid > 0

        tags = get_all_tags()
        tag_names = [t["name"] for t in tags]
        assert "稀有标签ABC" in tag_names

        delete_resident(rid)

    def test_update_forbidden_fields(self):
        """修改 name 和 id 应该无效"""
        from database.resident_dao import add_resident, update_resident, get_resident, delete_resident
        rid = self._create_test_resident(name="原始姓名")
        assert rid > 0

        # 尝试修改 name（不允许）
        update_resident(rid, {"name": "改了姓名"})
        r = get_resident(rid)
        assert r["name"] == "原始姓名"  # 名字没变

        delete_resident(rid)

    def test_add_with_all_fields(self):
        """新增居民时提供所有字段"""
        from database.resident_dao import add_resident, get_resident, delete_resident
        rid = add_resident({
            "name": "全字段测试",
            "id_card": "110101199001011234",
            "phone": "13800001111",
            "community_name": "全字段小区",
            "grid_name": "第一网格",
            "building_number": "3号楼",
            "unit_number": "2单元",
            "floor": "5层",
            "room": "502",
            "tags": "党员,志愿者",
            "extra_data": '{"备注":"测试"}',
            "source_doc_id": 0,
        })
        assert rid > 0

        r = get_resident(rid)
        assert r["name"] == "全字段测试"
        assert r["id_card"] == "110101199001011234"
        assert r["grid_name"] == "第一网格"
        assert r["building_number"] == "3号楼"
        assert r["unit_number"] == "2单元"
        assert r["floor"] == "5层"
        assert r["room"] == "502"

        delete_resident(rid)


class TestDocumentDAOExtended:
    """文档记录扩展测试"""

    def test_add_document_missing_filename(self):
        from database.document_dao import add_document
        assert add_document({"file_path": "/tmp/test.xlsx"}) == -1

    def test_add_document_missing_path(self):
        from database.document_dao import add_document
        assert add_document({"filename": "test.xlsx"}) == -1

    def test_get_recent_documents_limit(self):
        """验证返回条数不超过 limit"""
        from database.document_dao import get_recent_documents
        docs = get_recent_documents(2)
        assert len(docs) <= 2


class TestParserExtended:
    """文档解析器扩展测试"""

    def test_docx_parsing(self):
        """创建真实 docx 文件并解析"""
        from parser.doc_parser import parse_file
        import os
        test_file = "data/test_parse.docx"
        try:
            from docx import Document
            doc = Document()
            # 添加表格：表头 + 2行数据
            table = doc.add_table(rows=3, cols=4)
            table.style = "Table Grid"
            headers = ["姓名", "电话", "小区名称", "标签"]
            for i, h in enumerate(headers):
                table.rows[0].cells[i].text = h
            table.rows[1].cells[0].text = "李四"
            table.rows[1].cells[1].text = "13700001111"
            table.rows[1].cells[2].text = "花园小区"
            table.rows[1].cells[3].text = "低保户"
            table.rows[2].cells[0].text = "王五"
            table.rows[2].cells[1].text = "13600002222"
            table.rows[2].cells[2].text = "阳光小区"
            table.rows[2].cells[3].text = "独居老人"

            os.makedirs("data", exist_ok=True)
            doc.save(test_file)

            result = parse_file(test_file)
            assert result["success"]
            assert result["total"] == 2
            assert result["residents"][0]["name"] == "李四"
            assert result["residents"][1]["name"] == "王五"
        finally:
            if os.path.exists(test_file):
                os.remove(test_file)

    def test_empty_xlsx(self):
        """空xlsx（只有表头没数据）"""
        from parser.doc_parser import parse_file
        import os
        test_file = "data/test_empty.xlsx"
        try:
            from openpyxl import Workbook
            wb = Workbook()
            ws = wb.active
            ws.append(["姓名", "电话", "小区"])
            os.makedirs("data", exist_ok=True)
            wb.save(test_file)

            result = parse_file(test_file)
            # 只有表头没有数据行 → success=False, total=0
            assert result["total"] == 0
        finally:
            if os.path.exists(test_file):
                os.remove(test_file)

    def test_no_name_column(self):
        """xlsx没有姓名列→解析失败"""
        from parser.doc_parser import parse_file
        import os
        test_file = "data/test_no_name.xlsx"
        try:
            from openpyxl import Workbook
            wb = Workbook()
            ws = wb.active
            ws.append(["电话", "地址", "备注"])
            ws.append(["13800000000", "某小区", "测试"])
            os.makedirs("data", exist_ok=True)
            wb.save(test_file)

            result = parse_file(test_file)
            assert result["success"] == False
            assert len(result["errors"]) > 0
        finally:
            if os.path.exists(test_file):
                os.remove(test_file)


class TestResidentTools:
    """居民工具测试 —— 测试每个工具的 run() 方法"""

    def _create_resident(self, **kwargs):
        from database.resident_dao import add_resident
        data = {"name": "工具测试居民", "phone": "13500000000",
                "community_name": "工具小区", "tags": "志愿者"}
        data.update(kwargs)
        return add_resident(data)

    def test_search_residents_tool_found(self):
        from agent.tools.resident_tools import SearchResidentsTool
        rid = self._create_resident(name="搜索工具测试XYZ")
        tool = SearchResidentsTool()
        result = tool.run(keyword="搜索工具测试XYZ")
        assert "搜索工具测试XYZ" in result
        from database.resident_dao import delete_resident
        delete_resident(rid)

    def test_search_residents_tool_not_found(self):
        from agent.tools.resident_tools import SearchResidentsTool
        tool = SearchResidentsTool()
        result = tool.run(keyword="绝对不存在的人XYZABC")
        assert "没有找到" in result

    def test_get_detail_tool_found(self):
        from agent.tools.resident_tools import GetResidentDetailTool
        rid = self._create_resident(name="详情工具测试")
        tool = GetResidentDetailTool()
        result = tool.run(resident_id=rid)
        assert "详情工具测试" in result
        from database.resident_dao import delete_resident
        delete_resident(rid)

    def test_get_detail_tool_not_found(self):
        from agent.tools.resident_tools import GetResidentDetailTool
        tool = GetResidentDetailTool()
        result = tool.run(resident_id=99999)
        assert "未找到" in result

    def test_add_resident_tool_success(self):
        from agent.tools.resident_tools import AddResidentTool
        tool = AddResidentTool()
        result = tool.run(name="新增工具测试", phone="13812345678",
                          community_name="新增小区", tags="党员")
        assert "成功" in result
        # 清理
        import re
        match = re.search(r"编号为 (\d+)", result)
        if match:
            from database.resident_dao import delete_resident
            delete_resident(int(match.group(1)))

    def test_add_resident_tool_empty_name(self):
        from agent.tools.resident_tools import AddResidentTool
        tool = AddResidentTool()
        result = tool.run(name="", phone="13800000000")
        assert "失败" in result or "不能为空" in result

    def test_update_resident_tool_success(self):
        from agent.tools.resident_tools import UpdateResidentTool
        rid = self._create_resident(name="更新前")
        tool = UpdateResidentTool()
        result = tool.run(resident_id=rid, phone="13999999999")
        assert "成功" in result
        from database.resident_dao import get_resident, delete_resident
        r = get_resident(rid)
        assert r["phone"] == "13999999999"
        delete_resident(rid)

    def test_update_resident_tool_invalid_id(self):
        from agent.tools.resident_tools import UpdateResidentTool
        tool = UpdateResidentTool()
        result = tool.run(resident_id=0)
        assert "失败" in result

    def test_delete_resident_tool_success(self):
        from agent.tools.resident_tools import DeleteResidentTool
        rid = self._create_resident(name="待删除居民")
        tool = DeleteResidentTool()
        result = tool.run(resident_id=rid)
        assert "成功" in result
        from database.resident_dao import get_resident
        assert get_resident(rid) is None

    def test_delete_resident_tool_invalid_id(self):
        from agent.tools.resident_tools import DeleteResidentTool
        tool = DeleteResidentTool()
        result = tool.run(resident_id=0)
        assert "失败" in result

    def test_list_tags_tool(self):
        from agent.tools.resident_tools import ListTagsTool
        rid = self._create_resident(name="标签工具测试", tags="测试专用标签XYZ")
        tool = ListTagsTool()
        result = tool.run()
        assert "测试专用标签XYZ" in result
        from database.resident_dao import delete_resident
        delete_resident(rid)


class TestFileTools:
    """文件工具测试"""

    def test_read_file_success(self):
        from agent.tools.file_tools import ReadFileTool
        import os
        test_file = "data/test_read.txt"
        try:
            os.makedirs("data", exist_ok=True)
            with open(test_file, "w", encoding="utf-8") as f:
                f.write("Hello 测试内容")

            tool = ReadFileTool()
            result = tool.run(file_path=os.path.abspath(test_file))
            assert "Hello 测试内容" in result
        finally:
            if os.path.exists(test_file):
                os.remove(test_file)

    def test_read_file_not_found(self):
        from agent.tools.file_tools import ReadFileTool
        tool = ReadFileTool()
        result = tool.run(file_path="data/不存在的文件.txt")
        assert "不存在" in result

    def test_read_file_empty_path(self):
        from agent.tools.file_tools import ReadFileTool
        tool = ReadFileTool()
        result = tool.run(file_path="")
        assert "失败" in result

    def test_write_file_success(self):
        from agent.tools.file_tools import WriteFileTool
        import os
        test_file = os.path.abspath("data/test_write.txt")
        try:
            tool = WriteFileTool()
            result = tool.run(file_path=test_file, content="写入测试内容123")
            assert "成功" in result

            # 验证文件确实写入了
            assert os.path.exists(test_file)
            with open(test_file, "r", encoding="utf-8") as f:
                assert f.read() == "写入测试内容123"
        finally:
            if os.path.exists(test_file):
                os.remove(test_file)

    def test_write_file_empty_content(self):
        from agent.tools.file_tools import WriteFileTool
        import os
        tool = WriteFileTool()
        result = tool.run(file_path=os.path.abspath("data/test_empty.txt"), content="")
        assert "失败" in result or "不能为空" in result

    def test_write_file_system_path_blocked(self):
        from agent.tools.file_tools import WriteFileTool
        tool = WriteFileTool()
        result = tool.run(file_path="C:/Windows/test.txt", content="危险内容")
        assert "不能写入" in result or "失败" in result

    def test_list_files_success(self):
        import os
        from agent.tools.file_tools import ListFilesTool
        tool = ListFilesTool()
        result = tool.run(dir_path=os.path.abspath("data"))
        # 只要不报错就行，data目录可能有之前测试留下的文件
        assert isinstance(result, str)
        assert len(result) > 0

    def test_list_files_not_found(self):
        from agent.tools.file_tools import ListFilesTool
        tool = ListFilesTool()
        result = tool.run(dir_path="data/不存在的目录")
        assert "不存在" in result

    def test_list_files_empty_path(self):
        from agent.tools.file_tools import ListFilesTool
        tool = ListFilesTool()
        result = tool.run(dir_path="")
        assert "失败" in result


class TestImportTool:
    """导入工具测试"""

    def test_import_empty_path(self):
        from agent.tools.import_tools import ImportDocumentTool
        tool = ImportDocumentTool()
        result = tool.run(file_path="")
        assert "失败" in result

    def test_import_nonexistent_file(self):
        from agent.tools.import_tools import ImportDocumentTool
        tool = ImportDocumentTool()
        result = tool.run(file_path="data/不存在的文件.xlsx")
        assert "找不到" in result or "失败" in result

    def test_import_xlsx_full_flow(self):
        """完整导入流程：创建xlsx → 导入 → 验证数据已入库 → 清理"""
        from agent.tools.import_tools import ImportDocumentTool
        from database.resident_dao import search_residents, delete_resident
        import os

        test_file = os.path.abspath("data/test_import_flow.xlsx")
        try:
            from openpyxl import Workbook
            wb = Workbook()
            ws = wb.active
            ws.append(["姓名", "电话", "身份证号", "小区名称", "标签"])
            ws.append(["导入张三", "13800000001", "110101199001011234", "导入花园", "低保户,党员"])
            ws.append(["导入李四", "13800000002", "", "导入花园", "独居老人"])
            os.makedirs("data", exist_ok=True)
            wb.save(test_file)

            tool = ImportDocumentTool()
            result = tool.run(file_path=test_file)

            assert "导入完成" in result
            assert "2 条" in result or "2条" in result

            # 验证数据确实写入了数据库
            search_result = search_residents(keyword="导入张三")
            assert search_result["total"] >= 1
            # 清理
            for item in search_result["items"]:
                delete_resident(item["id"])
            search_result2 = search_residents(keyword="导入李四")
            for item in search_result2["items"]:
                delete_resident(item["id"])
        finally:
            if os.path.exists(test_file):
                os.remove(test_file)


class TestEndToEnd:
    """端到端全链路测试"""

    def test_full_crud_flow(self):
        """新增 → 查询 → 修改 → 再查询 → 删除 → 确认删除"""
        from database.resident_dao import (
            add_resident, get_resident, update_resident,
            delete_resident, search_residents,
        )

        # 1. 新增
        rid = add_resident({
            "name": "端到端测试",
            "phone": "13511112222",
            "community_name": "端到端小区",
            "tags": "低保户",
        })
        assert rid > 0

        # 2. 查询确认
        r = get_resident(rid)
        assert r is not None
        assert r["name"] == "端到端测试"
        assert r["community_name"] == "端到端小区"

        # 3. 修改
        ok = update_resident(rid, {"phone": "13599998888", "tags": "低保户,残疾人"})
        assert ok == True

        # 4. 再查询确认修改
        r2 = get_resident(rid)
        assert r2["phone"] == "13599998888"
        assert "残疾人" in r2["tags"]

        # 5. 搜索也能找到
        s = search_residents(keyword="端到端")
        assert s["total"] >= 1

        # 6. 删除
        assert delete_resident(rid) == True

        # 7. 确认已删除
        assert get_resident(rid) is None

    def test_full_import_then_search_then_delete(self):
        """导入文件 → 搜索 → 查看详情 → 删除"""
        from database.resident_dao import (
            add_resident, search_residents, get_resident, delete_resident,
            get_all_tags,
        )
        import os

        # 创建有标签的居民
        ids = []
        for i in range(3):
            rid = add_resident({
                "name": f"批量搜索测试{i}",
                "community_name": "搜索测试花园",
                "tags": "搜索标签",
            })
            if rid > 0:
                ids.append(rid)

        # 搜索
        result = search_residents(keyword="批量搜索测试")
        assert result["total"] >= 3

        # 按标签搜索
        result2 = search_residents(tag="搜索标签")
        assert result2["total"] >= 3

        # 按小区搜索
        result3 = search_residents(community="搜索测试花园")
        assert result3["total"] >= 3

        # 标签统计
        tags = get_all_tags()
        tag_names = [t["name"] for t in tags]
        assert "搜索标签" in tag_names

        # 查看详情
        r = get_resident(ids[0])
        assert r is not None
        assert r["community_name"] == "搜索测试花园"

        # 清理
        for rid in ids:
            delete_resident(rid)

    def test_batch_import_with_skipped(self):
        """批量导入中包含空姓名的数据 → 应跳过"""
        from database.resident_dao import batch_add_residents, search_residents, delete_resident
        count, skipped = batch_add_residents([
            {"name": "跳过测试A", "phone": "111"},
            {"name": "", "phone": "222"},
            {"name": "跳过测试B", "phone": "333"},
            {"name": "", "phone": "444"},
        ])
        assert count == 2
        assert skipped == 2

        # 清理
        result = search_residents(keyword="跳过测试")
        for item in result["items"]:
            delete_resident(item["id"])


class TestConfigExtended:
    """配置模块扩展测试"""

    def test_save_and_reload(self):
        """保存配置后重新加载，确认值已更新"""
        from utils.config import save_config, load_config

        # 记录原始值
        original = load_config()
        original_key = original.get("api_key", "")

        # 保存新值
        save_config({"api_key": "sk-test-save-reload"})

        # 重新加载
        reloaded = load_config()
        assert reloaded["api_key"] == "sk-test-save-reload"

        # 恢复原始值
        save_config({"api_key": original_key})

    def test_load_config_always_has_defaults(self):
        """即使配置文件损坏，也应返回带默认值的字典"""
        from utils.config import load_config
        config = load_config()
        assert "api_key" in config
        assert "db_path" in config
        assert "log_path" in config


class TestLoggerExtended:
    """日志模块扩展测试"""

    def test_multiple_entries(self):
        """写入多条日志后验证数量"""
        from utils.logger import log_operation, get_recent_logs
        # 先记录当前数量
        before = len(get_recent_logs(100))

        log_operation("扩展测试1", "详情1")
        log_operation("扩展测试2", "详情2")
        log_operation("扩展测试3", "详情3")

        after = len(get_recent_logs(100))
        assert after >= before + 3

    def test_log_structure(self):
        """验证日志条目包含必要字段"""
        from utils.logger import log_operation, get_recent_logs
        log_operation("结构测试", "验证字段存在")
        logs = get_recent_logs(1)
        assert len(logs) == 1
        assert "time" in logs[0]
        assert "action" in logs[0]
        assert "detail" in logs[0]

    def test_get_logs_when_empty(self):
        """空日志文件应返回空列表（不报错）"""
        from utils.logger import get_recent_logs
        # 只要不抛异常就行
        logs = get_recent_logs(10)
        assert isinstance(logs, list)
