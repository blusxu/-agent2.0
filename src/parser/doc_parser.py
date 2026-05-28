"""
文档解析模块。

自动识别文件类型（docx/xlsx/pdf），提取居民信息。
"""

import os

# ---- 字段名映射 ----
# 把文件中常见的列名映射到数据库字段名

_FIELD_MAP = {
    # 姓名
    "姓名": "name", "名字": "name", "名称": "name",
    # 身份证号
    "身份证号": "id_card", "身份证": "id_card", "身份证号码": "id_card",
    "证件号": "id_card", "证件号码": "id_card",
    # 电话
    "电话": "phone", "手机": "phone", "手机号": "phone",
    "电话号码": "phone", "联系电话": "phone", "联系方式": "phone",
    # 小区
    "小区": "community_name", "小区名称": "community_name",
    "社区": "community_name", "所属小区": "community_name",
    # 网格
    "网格": "grid_name", "网格名称": "grid_name", "所属网格": "grid_name",
    # 楼号
    "楼号": "building_number", "楼栋": "building_number",
    "楼": "building_number", "栋": "building_number",
    # 单元
    "单元": "unit_number", "单元号": "unit_number",
    # 层
    "层": "floor", "楼层": "floor",
    # 户
    "户": "room", "户号": "room", "房号": "room", "房间号": "room",
    # 标签
    "标签": "tags", "类型": "tags", "分类": "tags",
    "身份": "tags", "备注": "tags",
}


def _map_headers(headers):
    """把中文表头转成英文字段名。不认识的保留原样。"""
    result = []
    for h in headers:
        h_clean = str(h).strip().replace("\n", "").replace("\r", "")
        result.append(_FIELD_MAP.get(h_clean, None))
    return result


def _clean_value(value):
    """清理单元格值：去空白、转字符串。"""
    if value is None:
        return ""
    s = str(value).strip()
    return s


def _row_to_resident(field_names, row):
    """把一行数据和字段名列表组装成居民字典。"""
    resident = {}
    for i, field in enumerate(field_names):
        if field is None or i >= len(row):
            continue
        value = _clean_value(row[i])
        if value:
            resident[field] = value
    # 只有包含姓名的记录才返回
    if not resident.get("name"):
        return None
    return resident


# ---- 各类型解析函数 ----

def _parse_xlsx(file_path):
    """解析 Excel 文件（.xlsx/.xls）。"""
    from openpyxl import load_workbook

    wb = load_workbook(file_path, read_only=True, data_only=True)
    all_residents = []
    errors = []

    for sheet_name in wb.sheetnames:
        ws = wb[sheet_name]
        rows = list(ws.iter_rows(values_only=True))
        if not rows:
            continue

        # 第一行当表头
        headers = _map_headers(rows[0])
        # 至少要有"姓名"列被识别
        if "name" not in headers:
            errors.append(f"工作表「{sheet_name}」未识别到姓名列，跳过")
            continue

        for row in rows[1:]:
            # 跳过全空行
            if all(v is None or str(v).strip() == "" for v in row):
                continue
            resident = _row_to_resident(headers, row)
            if resident:
                all_residents.append(resident)

    wb.close()
    return all_residents, errors


def _parse_docx(file_path):
    """解析 Word 文件（.docx）。"""
    from docx import Document

    doc = Document(file_path)
    all_residents = []
    errors = []

    for ti, table in enumerate(doc.tables):
        rows_data = []
        for row in table.rows:
            cells = [cell.text for cell in row.cells]
            rows_data.append(cells)

        if not rows_data:
            continue

        headers = _map_headers(rows_data[0])
        if "name" not in headers:
            errors.append(f"第{ti + 1}个表格未识别到姓名列，跳过")
            continue

        for row in rows_data[1:]:
            if all(v.strip() == "" for v in row):
                continue
            resident = _row_to_resident(headers, row)
            if resident:
                all_residents.append(resident)

    return all_residents, errors


def _parse_pdf(file_path):
    """解析 PDF 文件。"""
    import pdfplumber

    all_residents = []
    errors = []

    with pdfplumber.open(file_path) as pdf:
        for pi, page in enumerate(pdf.pages):
            tables = page.extract_tables()
            if not tables:
                continue

            for ti, table in enumerate(tables):
                if not table:
                    continue
                headers = _map_headers(table[0])
                if "name" not in headers:
                    errors.append(f"第{pi + 1}页第{ti + 1}个表格未识别到姓名列，跳过")
                    continue

                for row in table[1:]:
                    if all(v is None or str(v).strip() == "" for v in row):
                        continue
                    resident = _row_to_resident(headers, row)
                    if resident:
                        all_residents.append(resident)

    return all_residents, errors


# ---- 文件类型判断 ----

def _get_file_type(file_path):
    """根据扩展名判断文件类型。"""
    ext = os.path.splitext(file_path)[1].lower()
    if ext == ".xlsx":
        return "xlsx"
    elif ext == ".docx":
        return "docx"
    elif ext == ".pdf":
        return "pdf"
    return None


# ---- 主函数 ----

def parse_file(file_path):
    """
    解析文件，自动识别类型并提取居民信息。

    参数：
        file_path: 文件路径

    返回：
        {
            "success": True/False,
            "residents": [{"name": "张三", "phone": "138...", ...}, ...],
            "errors": ["第1个表格未识别到姓名列，跳过", ...],
            "total": N
        }
    """
    result = {
        "success": False,
        "residents": [],
        "errors": [],
        "total": 0,
    }

    # 检查文件是否存在
    if not os.path.exists(file_path):
        result["errors"].append(f"文件不存在：{file_path}")
        return result

    # 检查文件类型
    file_type = _get_file_type(file_path)
    if file_type is None:
        result["errors"].append(
            f"不支持的文件类型：{os.path.splitext(file_path)[1]}。"
            f"支持的类型：docx、xlsx、pdf"
        )
        return result

    # 根据类型解析
    try:
        if file_type == "xlsx":
            residents, errors = _parse_xlsx(file_path)
        elif file_type == "docx":
            residents, errors = _parse_docx(file_path)
        elif file_type == "pdf":
            residents, errors = _parse_pdf(file_path)
        else:
            # 理论上不会到这里
            result["errors"].append(f"未知文件类型：{file_type}")
            return result
    except Exception as e:
        result["errors"].append(f"解析文件时出错：{str(e)}")
        return result

    result["residents"] = residents
    result["errors"].extend(errors)
    result["total"] = len(residents)
    result["success"] = result["total"] > 0

    return result
