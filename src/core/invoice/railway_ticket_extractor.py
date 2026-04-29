"""
铁路电子客票专用提取器
针对铁路电子客票的特殊格式进行字段提取
"""

import re
import logging
from typing import Dict, List, Any, Optional
from decimal import Decimal, ROUND_HALF_UP

logger = logging.getLogger(__name__)


class RailwayTicketExtractor:
    """铁路电子客票提取器"""

    # 预编译正则表达式
    _RE_RAILWAY_TICKET = re.compile(r"电子发票\s*\(铁路电子客票\)")  # 匹配"电子发票 (铁路电子客票)"或"电子发票 (铁路电子客票)"
    _RE_INVOICE_NUMBER_RAILWAY = re.compile(r"发票号码 [:：]?\s*([0-9]{10,20})")
    _RE_INVOICE_DATE_RAILWAY = re.compile(r"开票日期[:：]?\s*(\d{4}年\d{2}月\d{2}日|\d{4}-\d{2}-\d{2})")
    _RE_BUYER_NAME = re.compile(r"购买方名称[:：]?\s*(.+?)(?=\s*统一|\s*社会|\s*\n|$)")
    _RE_TAX_ID = re.compile(r"统一社会信用代码[:：]?\s*([A-Z0-9]{15,20})")
    _RE_TOTAL_AMOUNT_YUAN = re.compile(r"￥\s*(\d+\.\d{2})\s*票价")
    # 车次信息格式：上海虹桥 杭州东 G1343 站 站
    _RE_TICKET_INFO = re.compile(r"(\S+?)\s+(\S+?)\s+([GCDZKT]\d+)\s+站\s+站")
    _RE_PASSENGER_INFO = re.compile(r"(\d{17}[*]\d{4}|\d{18})\s+(\S+)")
    _RE_NO_TABLE_PATTERN = re.compile(r"^\|.*\|$")  # 检测单个大文本块
    # 从"票价: 身份证号(带掩码) 姓名 电子客票号:"格式中提取姓名
    _RE_PASSENGER_NAME = re.compile(r"票价[:：]?\s*\d+\*+\d*[Xx]?\s+(\S+?)\s+电子客票号")

    def __init__(self):
        """初始化铁路客票提取器"""
        self.tax_rate = Decimal("0.09")  # 铁路客票税率固定为 9%

    def is_railway_ticket(self, text_blocks: List[Dict[str, Any]]) -> bool:
        """
        判断是否为铁路电子客票

        Args:
            text_blocks: 文本块列表

        Returns:
            如果是铁路客票返回 True
        """
        # 合并所有文本
        full_text = " ".join([block.get("text", "") for block in text_blocks])
        return bool(self._RE_RAILWAY_TICKET.search(full_text))

    def extract_from_single_block(self, text_block: str) -> Dict[str, Any]:
        """
        从单个大文本块中提取铁路客票信息

        Args:
            text_block: 单个大文本块字符串

        Returns:
            提取的字段字典
        """
        result = {
            "发票类型": "电子发票 (铁路电子客票)",
            "发票代码": None,  # 铁路客票通常无发票代码
            "发票号码": None,
            "开票日期": None,
            "购买方名称": None,
            "购买方税号": None,
            "销售方名称": "中国铁路",  # 固定值
            "销售方税号": None,
            "项目名称": "*运输服务*铁路客运服务",  # 固定值
            "金额": None,
            "税率": "9%",  # 固定值
            "税额": None,
            "价税合计大写": None,
            "价税合计": None,
            "备注": None,
        }

        # 1. 提取发票号码
        match = self._RE_INVOICE_NUMBER_RAILWAY.search(text_block)
        if match:
            result["发票号码"] = match.group(1)
            logger.info(f"从铁路客票提取到发票号码：{result['发票号码']}")

        # 2. 提取开票日期
        match = self._RE_INVOICE_DATE_RAILWAY.search(text_block)
        if match:
            date_str = match.group(1)
            # 格式化日期
            if "年" in date_str and "月" in date_str:
                # 2026 年 04 月 24 日 -> 2026-04-24
                date_str = re.sub(r"(\d{4}) 年 (\d{2}) 月 (\d{2}) 日", r"\1-\2-\3", date_str)
            result["开票日期"] = date_str
            logger.info(f"从铁路客票提取到开票日期：{result['开票日期']}")

        # 3. 提取购买方名称
        match = self._RE_BUYER_NAME.search(text_block)
        if match:
            result["购买方名称"] = match.group(1).strip()
            logger.info(f"从铁路客票提取到购买方名称：{result['购买方名称']}")

        # 4. 提取购买方税号（统一社会信用代码）
        match = self._RE_TAX_ID.search(text_block)
        if match:
            result["购买方税号"] = match.group(1)
            logger.info(f"从铁路客票提取到购买方税号：{result['购买方税号']}")

        # 5. 提取价税合计（￥符号）
        match = self._RE_TOTAL_AMOUNT_YUAN.search(text_block)
        if match:
            result["价税合计"] = match.group(1)
            logger.info(f"从铁路客票提取到价税合计：{result['价税合计']}")

            # 6. 计算金额和税额
            self._calculate_amount_and_tax(result)

        # 7. 提取备注信息（车次、站点、乘车人等）
        remark_info = self._extract_remark_info(text_block)
        if remark_info:
            result["备注"] = remark_info
            logger.info(f"从铁路客票提取到备注：{result['备注']}")

        return result

    def _calculate_amount_and_tax(self, result: Dict[str, Any]) -> None:
        """
        计算金额和税额

        金额 = 价税合计 / 1.09
        税额 = 价税合计 / 1.09 * 0.09

        Args:
            result: 结果字典
        """
        if not result.get("价税合计"):
            return

        try:
            total_amount = Decimal(result["价税合计"])
            
            # 计算金额（不含税）
            amount = (total_amount / Decimal("1.09")).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP
            )
            result["金额"] = str(amount)
            
            # 计算税额
            tax = (total_amount / Decimal("1.09") * Decimal("0.09")).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP
            )
            result["税额"] = str(tax)
            
            logger.info(f"计算金额：{result['金额']}, 税额：{result['税额']}")
            
        except Exception as e:
            logger.warning(f"计算金额和税额失败：{e}")

    def _extract_remark_info(self, text_block: str) -> str:
        """
        提取备注信息（乘车人姓名、车次、出发站、到达站）

        根据规律：
        1. 车次信息在"某某税务"后面，格式是"出发站 终点站 车次"
        2. 乘车人姓名从"票价: 身份证号 姓名 电子客票"格式中提取

        Args:
            text_block: 文本块字符串

        Returns:
            备注信息字符串（格式：乘车人姓名+车次+出发站+终点站）
        """
        remark_parts = []

        # 1. 提取乘车人姓名（从"票价: 身份证号 姓名 电子客票"格式）
        match = self._RE_PASSENGER_NAME.search(text_block)
        if match:
            passenger_name = match.group(1)
            remark_parts.append(passenger_name)

        # 2. 提取车次信息（上海虹桥 站 镇江南 站 G1204）
        match = self._RE_TICKET_INFO.search(text_block)
        if match:
            departure = match.group(1)  # 出发站
            arrival = match.group(2)    # 到达站
            train_no = match.group(3)   # 车次
            
            if train_no:
                remark_parts.append(f"{train_no}次")
            
            # 添加出发站和到达站
            remark_parts.append(f"{departure}站")
            remark_parts.append(f"{arrival}站")

        return " ".join(remark_parts) if remark_parts else None

    def extract_from_blocks(
        self, text_blocks: List[Dict[str, Any]], qr_data: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        从文本块中提取铁路客票信息

        Args:
            text_blocks: 文本块列表
            qr_data: 二维码提取的数据（可选）

        Returns:
            提取的字段字典
        """
        # 合并所有文本
        full_text = " ".join([block.get("text", "") for block in text_blocks])

        # 检查是否为单个大文本块
        is_single_block = len(text_blocks) == 1 and text_blocks[0].get("type") == "text_combine"

        if is_single_block:
            # 从单个大文本块提取
            result = self.extract_from_single_block(full_text)
        else:
            # 从多个文本块提取（标准流程）
            result = self._extract_from_multiple_blocks(text_blocks)

        # 优先使用二维码数据
        if qr_data:
            self._apply_qr_data(result, qr_data)

        return result

    def _extract_from_multiple_blocks(
        self, text_blocks: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        从多个文本块中提取铁路客票信息

        Args:
            text_blocks: 文本块列表

        Returns:
            提取的字段字典
        """
        result = {
            "发票类型": "电子发票 (铁路电子客票)",
            "发票代码": None,
            "发票号码": None,
            "开票日期": None,
            "购买方名称": None,
            "购买方税号": None,
            "销售方名称": "中国铁路",  # 固定值
            "销售方税号": None,
            "项目名称": "*运输服务*铁路客运服务",  # 固定值
            "金额": None,
            "税率": "9%",  # 固定值
            "税额": None,
            "价税合计大写": None,
            "价税合计": None,
            "备注": None,
        }

        # 合并文本
        full_text = " ".join([block.get("text", "") for block in text_blocks])

        # 使用单个文本块的提取逻辑
        temp_result = self.extract_from_single_block(full_text)

        # 更新结果
        result.update(temp_result)

        return result

    def _apply_qr_data(
        self, result: Dict[str, Any], qr_data: Dict[str, Any]
    ) -> None:
        """
        应用二维码数据（优先使用）

        Args:
            result: 提取结果字典
            qr_data: 二维码数据字典
        """
        # 优先使用二维码的发票号码
        if qr_data.get("invoice_number") and not result.get("发票号码"):
            result["发票号码"] = qr_data["invoice_number"]
            logger.info(f"从二维码更新发票号码：{result['发票号码']}")

        # 优先使用二维码的价税合计
        if qr_data.get("amount") and not result.get("价税合计"):
            result["价税合计"] = qr_data["amount"]
            logger.info(f"从二维码更新价税合计：{result['价税合计']}")

        # 优先使用二维码的开票日期
        if qr_data.get("date") and not result.get("开票日期"):
            date_str = qr_data["date"]
            if len(date_str) == 8 and date_str.isdigit():
                date_str = f"{date_str[:4]}-{date_str[4:6]}-{date_str[6:8]}"
            result["开票日期"] = date_str
            logger.info(f"从二维码更新开票日期：{result['开票日期']}")
        
        # 如果价税合计有值（无论文本块还是二维码），都计算金额和税额
        if result.get("价税合计") and not result.get("金额"):
            self._calculate_amount_and_tax(result)
