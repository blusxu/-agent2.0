"""
数据校验模块 —— 检查身份证号、手机号格式是否正确。

所有校验函数返回 bool，不抛异常。
空字符串视为"未填写"，返回 True（不强制要求必填）。
"""

import re
from datetime import datetime


# 身份证号加权因子（GB 11643-1999）
_ID_WEIGHTS = [7, 9, 10, 5, 8, 4, 2, 1, 6, 3, 7, 9, 10, 5, 8, 4, 2]
# 校验码对应表
_ID_CHECK_CODES = "10X98765432"


def validate_id_card(id_card: str) -> bool:
    """
    校验身份证号格式是否合法。

    规则：
    - 18位长度
    - 前17位为数字
    - 第18位为数字或大写X
    - 校验位正确
    - 出生日期合法

    返回 True 表示格式正确或为空。
    """
    if not id_card:
        return True  # 空值不强制校验

    # 长度检查
    if len(id_card) != 18:
        return False

    # 前17位必须为数字，第18位为数字或X
    if not re.match(r"^\d{17}[\dX]$", id_card):
        return False

    # 校验出生日期（第7-14位）
    birth_str = id_card[6:14]
    try:
        birth_date = datetime.strptime(birth_str, "%Y%m%d")
        # 出生日期不能晚于今天
        if birth_date > datetime.now():
            return False
    except ValueError:
        return False

    # 校验位检查
    total = 0
    for i in range(17):
        total += int(id_card[i]) * _ID_WEIGHTS[i]
    expected_check = _ID_CHECK_CODES[total % 11]

    if id_card[17] != expected_check:
        return False

    return True


def validate_phone(phone: str) -> bool:
    """
    校验手机号格式是否合法（中国大陆手机号）。

    规则：
    - 11位数字
    - 以1开头
    - 第二位为 3-9

    返回 True 表示格式正确或为空。
    """
    if not phone:
        return True  # 空值不强制校验

    # 11位数字，1开头，第二位3-9
    if re.match(r"^1[3-9]\d{9}$", phone):
        return True

    return False
