import re
import logging
from typing import Dict, List, Any, Optional, Tuple

from src.core.interfaces.invoice_extractor import IInvoiceExtractor
from src.core.qrcode.qr_extractor import QRCodeExtractor
from src.core.invoice.railway_ticket_extractor import RailwayTicketExtractor

logger = logging.getLogger(__name__)


class InvoiceExtractor(IInvoiceExtractor):
    """发票关键字段提取器（集成二维码识别和铁路客票）"""

    # 预编译正则表达式（性能优化）
    _RE_INVOICE_TYPE = re.compile(
        r"(电子发票 | 增值税发票 | 通用机打发票 | 定额发票).*?发票 [\)\s]*"
    )
    _RE_INVOICE_CODE = re.compile(r"发票代码[:：]?\s*([0-9]{10,12})")
    _RE_INVOICE_NUMBER = re.compile(r"发票号码[:：]?\s*([0-9]{8,20})")
    _RE_CODE_AND_NUMBER = re.compile(r"发票代码[:：]?\s*[0-9]{10,12}[^\d]*([0-9]{8,20})")
    _RE_DATE_PATTERNS = [
        re.compile(r"开票日期[:：]?\s*(\d{4}年\d{2}月\d{2}日)"),
        re.compile(r"开票日期[:：]?\s*(\d{4}-\d{2}-\d{2})"),
        re.compile(r"开票日期[:：]?\s*(\d{4}/\d{2}/\d{2})"),
        re.compile(r"(\d{4}年\d{2}月\d{2}日)"),
        re.compile(r"(\d{4}-\d{2}-\d{2})"),
        re.compile(r"(\d{4}/\d{2}/\d{2})"),
    ]
    _RE_TAX_ID = re.compile(r"(?:纳税人识别号 | 统一社会信用代码)[:：]\s*([A-Z0-9]{15,20})")
    _RE_STAR_PATTERN = re.compile(r"\*[^*]+\*[^0-9]+?(?=\s+\d)")
    _RE_SERVICE_PATTERN = re.compile(r"([^\d]+?)(?=\s+\d+\s*%?\s*\d+\.\d+)")
    _RE_AMOUNTS = re.compile(r"(\d+\.\d{2})\s+([\d.]+%)\s+(\d+\.\d{2})")
    _RE_TOTAL_AMOUNT = re.compile(r"(?:价税合计 | 合计)[:：]?\s*[¥￥]?\s*([0-9,]+\.\d{2})")
    _RE_UPPERCASE_AMOUNT = re.compile(
        r"(壹 | 贰 | 叁 | 肆 | 伍 | 陆 | 柒 | 捌 | 玖 | 拾 | 佰 | 仟 | 万 | 亿 | 零 | 圆 | 元 | 角 | 分 | 整)+"
    )
    _RE_REMARK = re.compile(r"备注[:：]\s*(.+?)(?=\s*(?:购买方 | 销售方 | 合计|$))")

    def __init__(self):
        """初始化发票提取器"""
        self.qr_extractor = QRCodeExtractor()  # 二维码提取器
        self.railway_extractor = RailwayTicketExtractor()  # 铁路客票提取器

    def _safe_extract(
        self,
        text: str,
        result: Dict[str, Optional[str]],
        key: str,
        pattern: re.Pattern,
        log_msg: str,
        group: int = 1,
    ) -> bool:
        """通用的安全提取方法（减少重复代码）

        Args:
            text: 文本内容
            result: 结果字典
            key: 要设置的键
            pattern: 正则表达式模式
            log_msg: 日志消息
            group: 要提取的组号

        Returns:
            是否成功提取
        """
        if result.get(key):
            return False
        match = pattern.search(text)
        if match:
            result[key] = match.group(group)
            logger.info(log_msg)
            return True
        return False

    def _try_extract_patterns(
        self,
        text: str,
        result: Dict[str, Optional[str]],
        key: str,
        patterns: List[re.Pattern],
        log_msg_prefix: str,
    ) -> bool:
        """尝试多个正则表达式模式（减少重复代码）

        Args:
            text: 文本内容
            result: 结果字典
            key: 要设置的键
            patterns: 正则表达式模式列表
            log_msg_prefix: 日志消息前缀

        Returns:
            是否成功提取
        """
        if result.get(key):
            return False
        for pattern in patterns:
            match = pattern.search(text)
            if match:
                result[key] = match.group(1)
                logger.info(f"{log_msg_prefix}: {result[key]}")
                return True
        return False

    def _init_result_dict(self) -> Dict[str, Optional[str]]:
        """初始化结果字典"""
        return {
            "发票类型": None,
            "发票代码": None,
            "发票号码": None,
            "开票日期": None,
            "购买方名称": None,
            "购买方税号": None,
            "销售方名称": None,
            "销售方税号": None,
            "项目名称": None,
            "金额": None,
            "税率": None,
            "税额": None,
            "价税合计大写": None,
            "价税合计": None,
            "备注": None,
        }

    def extract_key_fields_from_blocks(
        self, text_blocks: List[Dict[str, Any]], pdf_path: Optional[str] = None
    ) -> Dict[str, Optional[str]]:
        """从文本块中提取关键字段

        Args:
            text_blocks: 文本块列表
            pdf_path: PDF 文件路径（可选，用于二维码识别）

        Returns:
            提取的关键字段字典
        """
        # 重置结果字典
        result = self._init_result_dict()

        # 1. 检测是否为铁路电子客票
        if self.railway_extractor.is_railway_ticket(text_blocks):
            logger.info("检测到铁路电子客票，使用专用提取器")

            # 提取二维码信息（如果有 PDF 路径）
            qr_data = {}
            if pdf_path:
                qr_data = self.qr_extractor.extract_to_dict(pdf_path)

            # 使用铁路客票提取器
            railway_result = self.railway_extractor.extract_from_blocks(
                text_blocks, qr_data if qr_data else None
            )

            # 合并结果
            result.update(railway_result)
            return result

        # 2. 优先从二维码提取（如果不是铁路客票）
        if pdf_path:
            self._extract_from_qrcode(pdf_path, result)

        # 3. 合并所有文本块
        concatenated_text = " ".join([block.get("text", "") for block in text_blocks])

        # 4. 提取关键字段（从合并文本开始）
        self._extract_from_concatenated_text(concatenated_text, result)

        # 5. 从表格单元格中提取（如果合并文本中没有提取到）
        self._extract_from_table_cells(text_blocks, result)

        return result

    def _extract_from_qrcode(self, pdf_path: str, result: Dict[str, Optional[str]]) -> None:
        """从 PDF 发票的二维码中提取信息（优先级最高）

        提取策略：
        - 发票号码：优先使用二维码提取
        - 价税合计：优先使用二维码提取（对应金额字段）
        - 开票日期：优先使用二维码提取

        Args:
            pdf_path: PDF 文件路径
            result: 结果字典
        """
        try:
            # 提取二维码信息
            qr_data = self.qr_extractor.extract_to_dict(pdf_path)

            if not qr_data:
                logger.info(f"未在 PDF 中检测到二维码：{pdf_path}")
                return

            logger.info(f"从二维码提取到数据：{qr_data.get('data', '')[:50]}...")

            # 优先使用二维码提取的字段
            # 1. 发票号码
            if qr_data.get("invoice_number") and not result.get("发票号码"):
                result["发票号码"] = qr_data["invoice_number"]
                logger.info(f"从二维码提取到发票号码：{result['发票号码']}")

            # 2. 价税合计（对应二维码中的金额）
            if qr_data.get("amount") and not result.get("价税合计"):
                result["价税合计"] = qr_data["amount"]
                logger.info(f"从二维码提取到价税合计：{result['价税合计']}")

            # 3. 开票日期
            if qr_data.get("date") and not result.get("开票日期"):
                # 格式化日期：将 20260424 转换为 2026-04-24
                date_str = qr_data["date"]
                if len(date_str) == 8 and date_str.isdigit():
                    formatted_date = f"{date_str[:4]}-{date_str[4:6]}-{date_str[6:8]}"
                else:
                    formatted_date = date_str

                result["开票日期"] = formatted_date
                logger.info(f"从二维码提取到开票日期：{result['开票日期']}")

            # 4. 发票代码（如果二维码中有）
            if qr_data.get("invoice_code") and not result.get("发票代码"):
                result["发票代码"] = qr_data["invoice_code"]
                logger.info(f"从二维码提取到发票代码：{result['发票代码']}")

        except Exception as e:
            logger.warning(f"从二维码提取失败：{e}")

    def _extract_from_concatenated_text(
        self, concatenated_text: str, result: Dict[str, Optional[str]]
    ) -> None:
        """从合并文本中提取关键字段

        注意：合并文本只提取发票类型、发票号码、开票日期和发票代码这四个基本字段。
        其他字段（购买方信息、销售方信息、项目名称、金额、税率、税额、价税合计等）
        必须从table_cell文本块中提取。
        """
        # 清理文本
        cleaned_text = concatenated_text.replace("\n", " ").replace("  ", " ")

        # 1. 提取发票类型（必须从合并文本中提取）
        if not result["发票类型"]:
            self._extract_invoice_type(cleaned_text, result)

        # 2. 提取发票号码（必须从合并文本中提取）
        if not result["发票号码"]:
            self._extract_invoice_number(cleaned_text, result)

        # 3. 提取发票代码（只有部分发票有）
        if not result["发票代码"]:
            self._extract_invoice_code(cleaned_text, result)

        # 4. 提取开票日期（必须从合并文本中提取）
        if not result["开票日期"]:
            self._extract_invoice_date(cleaned_text, result)

        # 注意：其他字段（购买方信息、销售方信息、项目名称、金额、税率、税额、价税合计等）
        # 必须从table_cell文本块中提取，不在合并文本中处理

    def _extract_invoice_type(self, text: str, result: Dict[str, Optional[str]]) -> None:
        """提取发票类型"""
        # 首先：正则匹配（处理 OCR 乱码如 电?发票/电⼦发票 → 电子发票）
        normalized = text.replace("?", "子").replace("\u2f26", "子")
        match = self._RE_INVOICE_TYPE.search(normalized)
        if match:
            result["发票类型"] = match.group(0)
            logger.info(f"从文本提取到发票类型(正则): {result['发票类型']}")
            return

        # 备选：使用预定义的发票类型列表进行精确匹配（优先匹配更具体的类型）
        invoice_types = [
            "电子发票(铁路电子客票)",
            "电子发票(普通发票)",
            "电子发票(专用发票)",
            "电子发票(增值税专用发票)",
            "增值税普通发票",
            "增值税专用发票",
            "通用机打发票",
            "定额发票",
        ]

        for invoice_type in invoice_types:
            if invoice_type in text:
                result["发票类型"] = invoice_type
                logger.info(f"从文本提取到发票类型(列表): {invoice_type}")
                return

        # 兜底：新版全电发票各省前缀，用通用正则一次覆盖所有省市/计划单列市
        # 省级行政区汉字名称 2-4 个字 + "增值税电子普通发票"
        provincial_match = re.search(r"[\u4e00-\u9fa5]{2,4}增值税电子普通发票", text)
        if provincial_match:
            result["发票类型"] = provincial_match.group(0)
            logger.info(f"从文本提取到发票类型(省级正则): {result['发票类型']}")

    def _extract_invoice_code(self, text: str, result: Dict[str, Optional[str]]) -> None:
        """提取发票代码

        只有部分发票有发票代码，通常是10-12位数字
        """
        self._safe_extract(
            text,
            result,
            "发票代码",
            self._RE_INVOICE_CODE,
            f"从合并文本提取到发票代码: {result.get('发票代码')}",
        )

    def _extract_invoice_number(self, text: str, result: Dict[str, Optional[str]]) -> None:
        """提取发票号码

        发票号码通常是8-20位数字
        """
        if self._safe_extract(
            text,
            result,
            "发票号码",
            self._RE_INVOICE_NUMBER,
            f"从合并文本提取到发票号码: {result.get('发票号码')}",
        ):
            return

        # 备选：无标签的发票号码（在"发票代码"后面的数字）
        self._safe_extract(
            text,
            result,
            "发票号码",
            self._RE_CODE_AND_NUMBER,
            f"从合并文本提取到发票号码: {result.get('发票号码')}",
        )

    def _extract_invoice_date(self, text: str, result: Dict[str, Optional[str]]) -> None:
        """提取开票日期"""
        self._try_extract_patterns(
            text, result, "开票日期", self._RE_DATE_PATTERNS, "从文本提取到开票日期"
        )

    def _extract_party_info(
        self, text: str, result: Dict[str, Optional[str]], party_type: str
    ) -> None:
        """提取交易方信息（购买方或销售方）

        Args:
            text: 文本内容
            result: 结果字典
            party_type: 交易方类型，"购买方"或"销售方"
        """
        name_key = f"{party_type}名称"
        tax_id_key = f"{party_type}税号"

        # 1. 提取名称
        if not result[name_key]:
            # 模式1：XX方名称:XXX
            name_pattern = (
                rf"{party_type}名称[:：]\s*([^\s]+?)(?=\s*(?:纳税人识别号|统一社会信用代码|$))"
            )
            match = re.search(name_pattern, text)
            if match:
                result[name_key] = match.group(1)
                logger.info(f"从文本提取到{party_type}名称: {result[name_key]}")
            else:
                # 模式2：X X 方:XXX（支持空格分隔）
                party_chars = "".join(party_type)
                name_pattern2 = rf"{party_chars[0]}.*{party_chars[1]}.*{party_chars[2]}[:：]\s*([^\s]+?)(?=\s*(?:纳税人识别号|统一社会信用代码|$))"
                match2 = re.search(name_pattern2, text)
                if match2:
                    result[name_key] = match2.group(1)
                    logger.info(f"从文本提取到{party_type}名称: {result[name_key]}")

        # 2. 提取税号
        self._safe_extract(
            text,
            result,
            tax_id_key,
            self._RE_TAX_ID,
            f"从文本提取到{party_type}税号: {result.get(tax_id_key)}",
        )

    def _extract_buyer_info(self, text: str, result: Dict[str, Optional[str]]) -> None:
        """提取购买方信息"""
        self._extract_party_info(text, result, "购买方")

    def _extract_seller_info(self, text: str, result: Dict[str, Optional[str]]) -> None:
        """提取销售方信息"""
        self._extract_party_info(text, result, "销售方")

    def _extract_project_name(self, text: str, result: Dict[str, Optional[str]]) -> None:
        """提取项目名称"""
        if result.get("项目名称"):
            return
        # 模式1：*服务类型*项目名称
        match = self._RE_STAR_PATTERN.search(text)
        if match:
            result["项目名称"] = match.group(0).strip()
            logger.info(f"从文本提取到项目名称: {result['项目名称']}")
            return
        # 模式2：查找包含"服务"、"商品"等关键词的文本
        match2 = self._RE_SERVICE_PATTERN.search(text)
        if match2:
            result["项目名称"] = match2.group(1).strip()
            logger.info(f"从文本提取到项目名称: {result['项目名称']}")

    def _extract_amounts(self, text: str, result: Dict[str, Optional[str]]) -> None:
        """提取金额、税率、税额"""
        if result.get("金额") and result.get("税率") and result.get("税额"):
            return
        match = self._RE_AMOUNTS.search(text)
        if match:
            result["金额"] = match.group(1)
            result["税率"] = match.group(2)
            result["税额"] = match.group(3)
            logger.info(
                f"从文本提取到金额: {result['金额']}, 税率: {result['税率']}, 税额: {result['税额']}"
            )

    def _extract_total_amount(self, text: str, result: Dict[str, Optional[str]]) -> None:
        """提取价税合计"""
        # 提取小写
        self._safe_extract(
            text,
            result,
            "价税合计",
            self._RE_TOTAL_AMOUNT,
            f"从文本提取到价税合计: {result.get('价税合计')}",
        )
        # 提取大写
        if result.get("价税合计大写"):
            return
        match2 = self._RE_UPPERCASE_AMOUNT.search(text)
        if match2:
            result["价税合计大写"] = match2.group(0)
            logger.info(f"从文本提取到价税合计大写: {result['价税合计大写']}")

    def _extract_remark(self, text: str, result: Dict[str, Optional[str]]) -> None:
        """提取备注"""
        self._safe_extract(
            text, result, "备注", self._RE_REMARK, f"从文本提取到备注: {result.get('备注')}"
        )

    def extract_invoice_type_from_blocks(self, text_blocks: List[Dict[str, Any]]) -> Optional[str]:
        """从文本块中动态提取发票类型（不依赖预定义列表）

        通过正则表达式从文本内容中匹配发票类型模式，动态识别各种发票类型。

        Args:
            text_blocks: 文本块列表

        Returns:
            发票类型字符串，如果未找到则返回None
        """
        # 合并所有文本
        concatenated_text = " ".join([block.get("text", "") for block in text_blocks])
        cleaned_text = concatenated_text.replace("\n", " ").replace("  ", " ")

        # 从文本中动态匹配发票类型（不限制具体类型）
        invoice_type_pattern = (
            r"(?:^|[^\u4e00-\u9fa5])([^\s不满\d]{2,10}?发票(?:[（(][^）)]+[)）])?)"
        )
        match = re.search(invoice_type_pattern, cleaned_text)
        if match:
            invoice_type = match.group(1)
            logger.info(f"从文本块动态识别到发票类型: {invoice_type}")
            return invoice_type

        # 备选：直接匹配"X发票"或"X发票（Y）"格式
        simple_pattern = r"([^\s不满\d]{2,10}发票(?:[（(][^）)]+[)）])?)"
        match = re.search(simple_pattern, cleaned_text)
        if match:
            invoice_type = match.group(1)
            logger.info(f"从文本块识别到发票类型: {invoice_type}")
            return invoice_type

        logger.info("未从文本块中识别到发票类型")
        return None

    # =====================================================================
    # 表格单元格提取 - 新架构：格式检测 + 策略分发
    # =====================================================================

    def _detect_invoice_layout(
        self,
        table_cells: List[Dict[str, Any]],
        cell_dict: Dict[int, Dict[int, Dict[str, Any]]],
        cid_map: Dict[str, str],
    ) -> str:
        """检测发票表格布局格式

        通过 table_cell 数量和结构特征判断发票类型：
        - "merged": 新版电子发票，2A 是单列合并单元格（含表头+明细+合计）
        - "multi_column": 旧版通行费发票，项目行分散为多列（2A~2H）
        - "multi_row_total": 新版通行费(ETC)，价税合计分散在多个单元格

        Args:
            table_cells: 所有表格单元格
            cell_dict: {row: {col: cell}} 字典
            cid_map: {cell_id: text} 字典

        Returns:
            布局格式标识字符串
        """
        cell_count = len(table_cells)
        has_2f = "2F" in cid_map
        has_2h = "2H" in cid_map

        # 判断是否为旧版多列格式：有 2F/2H 单元格说明项目行被拆分为多列
        if has_2f or has_2h:
            logger.info(
                f"检测到旧版多列布局 (cell_count={cell_count}, has_2F={has_2f}, has_2H={has_2h})"
            )
            return "multi_column"

        # 判断是否为多行价税合计：2A 单列但价税合计跨多列
        # 特征：有 3C 或 3D 单元格（价税合计行拆分）
        if "3C" in cid_map or "3D" in cid_map:
            logger.info(f"检测到多行价税合计布局 (cell_count={cell_count})")
            return "multi_row_total"

        logger.info(f"检测到合并单列布局 (cell_count={cell_count})")
        return "merged"

    def _extract_party_from_cells(
        self,
        cell_dict: Dict[int, Dict[int, Dict[str, Any]]],
        result: Dict[str, Optional[str]],
        party_type: str,
    ) -> None:
        """通用提取交易方信息（购买方/销售方）

        支持两种场景：
        1. 标题和内容在同一行（col+1 相邻）——绝大多数情况
        2. 标题和内容不在同一行 —— 先尝试同行，失败后跨行搜索

        Args:
            cell_dict: {row: {col: cell}} 字典
            result: 结果字典
            party_type: "购买方" 或 "销售方"
        """
        name_key = f"{party_type}名称"
        tax_id_key = f"{party_type}税号"
        pattern = r"购.*买.*方" if party_type == "购买方" else r"销.*售.*方"

        for row, cols in sorted(cell_dict.items()):
            for col, cell in sorted(cols.items()):
                cleaned_text = cell.get("text", "").replace("\n", " ").replace("  ", " ")
                if not re.search(pattern, cleaned_text):
                    continue

                # 优先：同行右侧相邻单元格
                right_cell = cols.get(col + 1)
                if right_cell:
                    right_text = right_cell.get("text", "").replace("\n", " ").replace("  ", " ")
                    self._parse_party_text(right_text, result, party_type)
                    if result[name_key] and result[tax_id_key]:
                        return

                # 兜底：跨行搜索（同列下一行的单元格可能包含完整信息）
                for next_row in sorted(cell_dict.keys()):
                    if next_row <= row:
                        continue
                    next_cols = cell_dict[next_row]
                    for next_col, next_cell in sorted(next_cols.items()):
                        next_text = next_cell.get("text", "").replace("\n", " ").replace("  ", " ")
                        if f"{party_type}名称" not in next_text and "名称" not in next_text:
                            continue
                        self._parse_party_text(next_text, result, party_type)
                        if result[name_key]:
                            return

                # 最后兜底：取同行右侧所有列合并的文本
                if not right_cell:
                    all_right_text = ""
                    for rc in sorted(cols.keys()):
                        if rc > col:
                            all_right_text += " " + cols[rc].get("text", "").replace("\n", " ")
                    if all_right_text.strip():
                        self._parse_party_text(all_right_text, result, party_type)
                        if result[name_key]:
                            return

    def _parse_party_text(
        self, text: str, result: Dict[str, Optional[str]], party_type: str
    ) -> None:
        """从文本中解析交易方名称和税号

        Args:
            text: 包含交易方信息的文本
            result: 结果字典
            party_type: "购买方" 或 "销售方"
        """
        name_key = f"{party_type}名称"
        tax_id_key = f"{party_type}税号"

        # 提取名称
        if not result[name_key]:
            name_match = re.search(
                r"名\s*称[:：]\s*(.+?)(?=(?:纳税人识别号|统一社会信用代码|$))", text
            )
            if name_match:
                result[name_key] = name_match.group(1).strip()
                logger.info(f"提取到{party_type}名称: {result[name_key]}")

        # 提取税号
        if not result[tax_id_key]:
            tax_id_match = re.search(
                r"(?:统一社会信用代码|纳税人识别号)(?:/\s*(?:纳税人识别号|统一社会信用代码))?\s*[:：]\s*([A-Z0-9]{15,20})",
                text,
            )
            if tax_id_match:
                result[tax_id_key] = tax_id_match.group(1).strip()
                logger.info(f"提取到{party_type}税号: {result[tax_id_key]}")

    def _extract_project_name_star(self, text: str) -> Optional[str]:
        """从文本中提取星号格式的项目名称

        策略：
        1. 跳过表头（项目名称 ... 税 额）
        2. 找到 *xxx* 起始位置
        3. 检查两个星号间是否包含空格
        4. 若包含空格，则遇到数字停止
        5. 若不含空格，遇到空格截断
        6. 清理末尾的残留符号和碎片

        典型文本：
        - *餐饮服务*餐饮服务 1 29.72 29.72 6% 1.78
        - *汽油*95号车用汽油(VIB 95号 升 40.87 6.49 265.49 13% 34.51
        - *乙醇汽油*92#车用乙醇 升 27.89 6.34 176.99 13% 23.01
        - *经营租赁*通行费 沪EPS316 客车 20251122 20251122 6.03
        - *物流辅助服务*收派服务 期 1 561.31 561.31 6% 33.68
        - *餐饮服务*餐饮服务 1 29.72 *物流辅助服务*配送费 1 4.72 (多行明细)

        Args:
            text: 单元格文本

        Returns:
            提取到的项目名称，或 None
        """
        if not re.search(r"\*[^*]+\*", text):
            return None

        cleaned = text.replace("\n", " ").replace("  ", " ")

        # 跳过表头行：找到最后一个表头关键词"税 额"或"税额"后面的位置
        start_idx = 0
        header_match = re.search(r"税\s*额\s+", cleaned)
        if header_match:
            start_idx = header_match.end()

        # 找到第一个星号（项目名称起始）
        star_idx = cleaned.find("*", start_idx)
        if star_idx == -1:
            return None

        # 截取到 "合 计" 之前
        segment = cleaned[star_idx:]
        heji_idx = re.search(r"\s+合\s*计", segment)
        if heji_idx:
            segment = segment[: heji_idx.start()]

        # 找到第一个 *xxx* 模式的结束（第二个星号的位置）
        # 例如 *汽油*95号... 中的第二个 *
        first_star_end = segment.find("*", 1)  # 跳过第一个 *
        if first_star_end == -1:
            return None

        # 检查两个星号间是否包含空格
        star_content = segment[1:first_star_end]  # 两个星号之间的内容
        has_space_between_stars = " " in star_content

        # 从 *xxx* 结束位置开始，根据星号间是否有空格决定截断策略
        after_name = segment[first_star_end + 1 :]

        # 终止点 1：第二个 *xxx* 模式（多行明细第二行，如"*物流辅助服务*"）
        second_star = re.search(r"\*", after_name)

        # 高优先级截断：第二个*星号后面，连续文本出现"费"就截断，若没有"费"则出现"服务"就截断
        # 优先于其他所有截断逻辑
        fee_pattern = re.search(r"费", after_name)
        service_pattern = re.search(r"服务", after_name)

        # 确定高优先级截断点
        high_priority_end_pos = len(after_name)
        if fee_pattern:
            # 出现"费"就截断（包含"费"字）
            high_priority_end_pos = fee_pattern.start() + 1
        elif service_pattern:
            # 出现"服务"就截断（包含"服务"二字）
            high_priority_end_pos = service_pattern.start() + 2

        # 根据星号间是否有空格决定截断策略
        if has_space_between_stars:
            # 若两个星号间包含空格，则遇到数字停止
            end_pattern = re.search(r"\d", after_name)
            # 取先到的终止点
            end_pos = len(after_name)
            if end_pattern and end_pattern.start() < end_pos:
                end_pos = end_pattern.start()
            if second_star and second_star.start() < end_pos:
                end_pos = second_star.start()
            # 应用高优先级截断
            if high_priority_end_pos < end_pos:
                end_pos = high_priority_end_pos
        else:
            # 若两个星号间不含空格，优先使用"空格 + 单字 + 空格"，再考虑"空格 + 数字"
            # 空格 + 单字 + 空格：\s+[\u4e00-\u9fa5]{1}\s
            # 空格 + 数字：\s+\d
            single_char_pattern = re.search(r"\s+[\u4e00-\u9fa5]{1}\s", after_name)
            digit_pattern = re.search(r"\s+\d", after_name)

            # 优先使用"空格 + 单字 + 空格"
            if single_char_pattern:
                end_pos = single_char_pattern.start()
            elif digit_pattern:
                end_pos = digit_pattern.start()
            else:
                end_pos = len(after_name)

            # 检查第二个星号
            if second_star and second_star.start() < end_pos:
                end_pos = second_star.start()

            # 应用高优先级截断
            if high_priority_end_pos < end_pos:
                end_pos = high_priority_end_pos

        # 提取项目名称：从第一个星号到终止点
        initial_result = segment[: first_star_end + 1 + end_pos].strip()

        # 清理末尾的残留符号
        initial_result = initial_result.rstrip(" \t)）").strip()

        # 检查括号是否完整，补全单边左括号
        open_brackets = 0
        for char in initial_result:
            if char in "（(":
                open_brackets += 1
            elif char in "）)":
                open_brackets -= 1

        # 补全右括号
        while open_brackets > 0:
            # 检测使用的括号类型
            if "（" in initial_result:
                initial_result += "）"
            else:
                initial_result += ")"
            open_brackets -= 1

        # 继续向后提取，排除“空格+单字+空格”，排除中英文百分号、带小数点的小数、其他数字
        # 从终止点后开始
        remaining_text = after_name[end_pos:]

        # 定义需要排除的模式
        # 1. 空格+单字+空格
        # 2. 中英文百分号：% 或 ％
        # 3. 带小数点的小数：如 1.23, 0.5
        # 4. 其他数字：如 123
        # 5. 遇到*星号截断
        # 6. 遇到“合计”的“合”截断

        # 提取所有中文字符，排除上述模式
        additional_chinese = ""
        current_position = 0

        while current_position < len(remaining_text):
            # 检查是否遇到*星号
            star_match = re.search(r"\*", remaining_text[current_position:])
            if star_match:
                break

            # 检查是否遇到“合”（合计）
            he_match = re.search(r"\s*合", remaining_text[current_position:])
            if he_match:
                break

            # 检查是否遇到空格+单字+空格
            single_char_match = re.search(
                r"\s+[\u4e00-\u9fa5]{1}\s", remaining_text[current_position:]
            )
            if single_char_match:
                # 跳过这个模式
                current_position += single_char_match.end()
                continue

            # 检查是否遇到中英文百分号
            percent_match = re.search(r"[%％]", remaining_text[current_position:])
            if percent_match:
                # 跳过百分号
                current_position += percent_match.end()
                continue

            # 检查是否遇到带小数点的小数
            decimal_match = re.search(r"\d+\.\d+", remaining_text[current_position:])
            if decimal_match:
                # 跳过小数
                current_position += decimal_match.end()
                continue

            # 检查是否遇到其他数字
            digit_match = re.search(r"\d+", remaining_text[current_position:])
            if digit_match:
                # 跳过数字
                current_position += digit_match.end()
                continue

            # 提取中文字符
            chinese_match = re.search(r"[\u4e00-\u9fa5]+", remaining_text[current_position:])
            if chinese_match:
                # 拼接中文字符
                additional_chinese += chinese_match.group()
                current_position += chinese_match.end()
            else:
                # 没有更多中文字符，跳出循环
                break

        # 拼接初始结果和额外提取的中文字符
        if additional_chinese:
            project_name = f"{initial_result}{additional_chinese}"
        else:
            project_name = initial_result

        if project_name and "*" in project_name and len(project_name) > 3:
            return project_name
        return None

    def _extract_from_merged_2a(
        self, cid_map: Dict[str, str], result: Dict[str, Optional[str]]
    ) -> None:
        """从合并单列的 2A 单元格提取金额/税率/税额（策略A）

        2A 文本示例："项目名称 规格 单位 数量 单价 金额 税率 税额
                      *餐饮服务*餐饮 1 81.19 81.19 1% 0.81 合 计 ¥81.19 ¥0.81"

        Args:
            cid_map: {cell_id: text} 字典
            result: 结果字典
        """
        if "2A" not in cid_map:
            return
        text_2a = cid_map["2A"].replace("\n", " ").replace("  ", " ")

        # 提取项目名称
        if not result["项目名称"]:
            pname = self._extract_project_name_star(text_2a)
            if pname:
                result["项目名称"] = pname
                logger.info(f"从2A(策略A)提取到项目名称: {pname}")

        # 从合计行提取金额和税额
        if re.search(r"合\s*计", text_2a):
            heji_match = re.search(r"合\s*计(.*)$", text_2a)
            after_heji = heji_match.group(1) if heji_match else ""
            heji_numbers = re.findall(r"[¥￥]?\s*([0-9,]+\.[0-9]{2})", after_heji)
            if len(heji_numbers) >= 2:
                heji_sorted = sorted(heji_numbers, key=lambda x: float(x.replace(",", "")))
                if not result["税额"]:
                    result["税额"] = heji_sorted[0]
                    logger.info(f"从2A合计行提取到税额: {result['税额']}")
                if not result["金额"]:
                    result["金额"] = heji_sorted[-1]
                    logger.info(f"从2A合计行提取到金额: {result['金额']}")
            elif len(heji_numbers) == 1 and not result["金额"]:
                result["金额"] = heji_numbers[0]
                logger.info(f"从2A合计行提取到金额(单值): {result['金额']}")

        # 兜底：合 计后无数字时，尝试从合 计前提取 ¥金额 和 ¥税额
        if not result["金额"] or not result["税额"]:
            before_heji = ""
            heji_pos = re.search(r"\s+合\s*计", text_2a)
            if heji_pos:
                before_heji = text_2a[: heji_pos.start()]
            # 找 [¥?][数字.数字] 模式的所有值
            yen_numbers = re.findall(r"[¥￥\?]\s*([0-9,]+\.[0-9]{2})", before_heji)
            if len(yen_numbers) >= 2:
                yen_sorted = sorted(yen_numbers, key=lambda x: float(x.replace(",", "")))
                if not result["税额"]:
                    result["税额"] = yen_sorted[0]
                    logger.info(f"从2A合计前提取到税额: {result['税额']}")
                if not result["金额"]:
                    result["金额"] = yen_sorted[-1]
                    logger.info(f"从2A合计前提取到金额: {result['金额']}")
            elif len(yen_numbers) == 1 and not result["金额"]:
                result["金额"] = yen_numbers[0]
                logger.info(f"从2A合计前提取到金额(单值): {result['金额']}")

        # 提取税率
        if not result["税率"]:
            tax_match = re.search(r"(\d+(?:\.\d+)?%)", text_2a)
            if tax_match:
                result["税率"] = tax_match.group(1)
                logger.info(f"从2A提取到税率(策略A): {result['税率']}")

    def _extract_from_multi_column(
        self, cid_map: Dict[str, str], result: Dict[str, Optional[str]]
    ) -> None:
        """从旧版多列布局提取金额/税率/税额（策略B）

        旧版通行费发票项目行分散为多列：
        - 2A: 项目名称 *经营租赁*通行费 合 计
        - 2F: 金 额 3.69 ￥3.69
        - 2G: 税率 3%
        - 2H: 税 额 0.11 ￥0.11

        Args:
            cid_map: {cell_id: text} 字典
            result: 结果字典
        """
        # 项目名称（从 2A 提取星号格式）
        if "2A" in cid_map and not result["项目名称"]:
            txt_2a = cid_map["2A"].replace("\n", " ").replace("  ", " ")
            pname = self._extract_project_name_star(txt_2a)
            if pname:
                result["项目名称"] = pname
                logger.info(f"从2A(策略B)提取到项目名称: {pname}")

        # 金额
        if "2F" in cid_map and not result["金额"]:
            m = re.search(r"(\d+(?:\.\d+)?)", cid_map["2F"])
            if m:
                result["金额"] = m.group(1)
                logger.info(f"从2F提取到金额(策略B): {result['金额']}")

        # 税率
        if "2G" in cid_map and not result["税率"]:
            m = re.search(r"(\d+(?:\.\d+)?%)", cid_map["2G"])
            if m:
                result["税率"] = m.group(1)
                logger.info(f"从2G提取到税率(策略B): {result['税率']}")
            elif "不征税" in cid_map["2G"]:
                result["税率"] = "不征税"
                logger.info(f"从2G提取到税率(策略B): 不征税")

        # 税额
        if "2H" in cid_map and not result["税额"]:
            m = re.search(r"(\d+(?:\.\d+)?)", cid_map["2H"])
            if m:
                result["税额"] = m.group(1)
                logger.info(f"从2H提取到税额(策略B): {result['税额']}")
            elif "不征税" in (cid_map.get("2G", "") or ""):
                # 不征税发票税额为0
                result["税额"] = "0.00"
                logger.info(f"从2G推断税额(不征税): 0.00")

    def _extract_from_multi_row_total(
        self,
        cell_dict: Dict[int, Dict[int, Dict[str, Any]]],
        cid_map: Dict[str, str],
        result: Dict[str, Optional[str]],
    ) -> None:
        """从多行价税合计布局提取金额/税率/税额（策略C）

        ETC/新版通行费发票特征：
        - 2A 是单列合并，包含项目名称+金额+税率+税额+合计
        - 但价税合计行被拆分为多个单元格（3B大写+3C"(小写)"+3D金额）

        先走策略A提取项目名称/金额/税率/税额（从2A合计行），
        再处理分散的价税合计行。

        Args:
            cell_dict: {row: {col: cell}} 字典
            cid_map: {cell_id: text} 字典
            result: 结果字典
        """
        # 先尝试从2A提取（同策略A逻辑）
        self._extract_from_merged_2a(cid_map, result)

        # 处理分散的价税合计行
        # 特征：3B 含大写金额，3C 含"(小写)"，3D 含 ¥金额
        if "3B" in cid_map and not result["价税合计大写"]:
            txt_3b = cid_map["3B"]
            m = re.search(
                r"((?:壹|贰|叁|肆|伍|陆|柒|捌|玖|拾|佰|仟|万|亿|零|圆|元|角|分|整)+)", txt_3b
            )
            if m:
                result["价税合计大写"] = m.group(1)
                logger.info(f"从3B提取到价税合计大写(策略C): {result['价税合计大写']}")

        # 从 3D 或其他右侧单元格提取价税合计小写
        if not result["价税合计"]:
            # 尝试 3D
            if "3D" in cid_map:
                txt_3d = cid_map["3D"]
                m = re.search(r"[¥￥]\s*([0-9,]+(?:\.[0-9]{2}))", txt_3d)
                if m:
                    result["价税合计"] = m.group(1)
                    logger.info(f"从3D提取到价税合计(策略C): {result['价税合计']}")

            # 尝试合并价税合计行的所有文本
            if not result["价税合计"]:
                # 找到价税合计行（含"价税合计"或"(小写)"的行）
                for row, cols in sorted(cell_dict.items()):
                    row_text = ""
                    has_xiaoxi = False
                    for col, cell in sorted(cols.items()):
                        cell_text = cell.get("text", "").replace("\n", " ").replace("  ", " ")
                        row_text += " " + cell_text
                        if re.search(r"小\s*写", cell_text):
                            has_xiaoxi = True
                    if has_xiaoxi:
                        row_text_no_space = row_text.replace(" ", "")
                        m = re.search(
                            r"小\s*写[）)]?[^\d]*([0-9,]+(?:\.[0-9]{2}))", row_text_no_space
                        )
                        if m:
                            result["价税合计"] = m.group(1)
                            logger.info(
                                f"从价税合计行合并文本提取到价税合计(策略C): {result['价税合计']}"
                            )
                            break

    def _extract_total_from_standard(
        self,
        cell_dict: Dict[int, Dict[int, Dict[str, Any]]],
        cid_map: Dict[str, str],
        result: Dict[str, Optional[str]],
    ) -> None:
        """从标准价税合计行提取大写/小写金额（通用方法）

        适用于大多数发票格式，价税合计行在同一单元格中：
        - 3B: "壹仟壹佰叁拾肆圆整 (小写)¥ 1134.00"
        - 3B: "叁元捌角 (小写) ￥3.80"

        也处理价税合计行跨列的情况。

        Args:
            cell_dict: {row: {col: cell}} 字典
            cid_map: {cell_id: text} 字典
            result: 结果字典
        """
        # 遍历所有单元格，寻找含"小写"或大写金额的价税合计行
        for row, cols in sorted(cell_dict.items()):
            for col, cell in sorted(cols.items()):
                cleaned_text = cell.get("text", "").replace("\n", " ").replace("  ", " ")
                has_xiaoxi = re.search(r"小\s*写", cleaned_text)
                has_daxie = re.search(
                    r"(?:壹|贰|叁|肆|伍|陆|柒|捌|玖|拾|佰|仟|万|亿|零|圆|元|角|分|整){2,}",
                    cleaned_text,
                )
                if not (has_xiaoxi or has_daxie):
                    continue
                if not ("价税合计" in cleaned_text or "合计" in cleaned_text or has_daxie):
                    continue

                # 提取小写金额
                if not result["价税合计"]:
                    cleaned_no_space = cleaned_text.replace(" ", "")
                    lowercase_match = re.search(
                        r"(?:小\s*写|[（(]小\s*写[)）])[\s¥￥]*([0-9,]+(?:\.[0-9]{2})?)",
                        cleaned_no_space,
                    )
                    if lowercase_match:
                        result["价税合计"] = lowercase_match.group(1).strip()
                        logger.info(f"从table_cell提取到价税合计(小写): {result['价税合计']}")
                    else:
                        # 尝试 "圆整" 后面的金额
                        amount_match = re.search(
                            r"(?:圆整|元)[^\d]*([¥￥]?\s*[0-9,]+(?:\.[0-9]{2}))", cleaned_text
                        )
                        if amount_match:
                            val = (
                                amount_match.group(1)
                                .replace("¥", "")
                                .replace("￥", "")
                                .replace(" ", "")
                                .strip()
                            )
                            result["价税合计"] = val
                            logger.info(f"从table_cell提取到价税合计(小写): {result['价税合计']}")

                # 提取大写金额
                if not result["价税合计大写"]:
                    uppercase_match = re.search(
                        r"(壹|贰|叁|肆|伍|陆|柒|捌|玖|拾|佰|仟|万|亿|零|圆|元|角|分|整)+",
                        cleaned_text,
                    )
                    if uppercase_match:
                        result["价税合计大写"] = uppercase_match.group(0)
                        logger.info(f"从table_cell提取到价税合计(大写): {result['价税合计大写']}")

    def _extract_remark_from_cells(
        self,
        cell_dict: Dict[int, Dict[int, Dict[str, Any]]],
        cid_map: Dict[str, str],
        result: Dict[str, Optional[str]],
    ) -> None:
        """从表格单元格提取备注

        支持两种格式：
        1. 备注标题和内容在同一个单元格
        2. 备注标题在4D单元格（旧格式），内容在右侧单元格

        Args:
            cell_dict: {row: {col: cell}} 字典
            cid_map: {cell_id: text} 字典
            result: 结果字典
        """
        # 方式1：遍历所有单元格找"备注"关键字
        for row, cols in sorted(cell_dict.items()):
            for col, cell in sorted(cols.items()):
                cleaned_text = cell.get("text", "").replace("\n", " ").replace("  ", " ")
                if not re.search(r"备.*注", cleaned_text):
                    continue
                remark_match = re.search(r"(?:备\s*注)[:：]?\s*(.+?)(?=$)", cleaned_text)
                if remark_match and remark_match.group(1).strip():
                    result["备注"] = remark_match.group(1).strip()
                    logger.info(f"从table_cell提取到备注: {result['备注']}")
                    return

        # 方式2：旧格式，4D 单元格
        if "4D" in cid_map and not result["备注"]:
            result["备注"] = cid_map["4D"].strip()
            logger.info(f"从4D提取到备注(旧格式): {result['备注']}")

    def _extract_from_table_cells(
        self, text_blocks: List[Dict[str, Any]], result: Dict[str, Optional[str]]
    ) -> None:
        """从表格单元格中提取关键字段（新架构）

        新架构流程：
        1. 构建数据结构（cell_dict, cid_map）
        2. 检测发票布局格式（merged / multi_column / multi_row_total）
        3. 通用提取：购买方/销售方/备注（所有格式复用）
        4. 按格式分发：项目名称/金额/税率/税额/价税合计
        5. 旧格式兜底：发票代码/开票日期从 text_combine 提取
        """
        # 过滤出表格单元格
        table_cells = [block for block in text_blocks if block.get("type") == "table_cell"]

        # 按行和列组织单元格
        cell_dict: Dict[int, Dict[int, Dict[str, Any]]] = {}
        for cell in table_cells:
            row = cell.get("row", 0)
            col = cell.get("col", 0)
            if row not in cell_dict:
                cell_dict[row] = {}
            cell_dict[row][col] = cell

        # 构建 cell_id → text 快速查询
        cid_map: Dict[str, str] = {
            cell.get("cell_id", ""): cell.get("text", "").strip()
            for cell in table_cells
            if cell.get("cell_id")
        }

        # ====== 1. 通用提取：购买方/销售方/备注（所有格式复用） ======
        self._extract_party_from_cells(cell_dict, result, "购买方")
        self._extract_party_from_cells(cell_dict, result, "销售方")
        self._extract_remark_from_cells(cell_dict, cid_map, result)

        # ====== 2. 检测布局格式，按策略分发 ======
        layout = self._detect_invoice_layout(table_cells, cell_dict, cid_map)

        if layout == "multi_column":
            # 旧版多列格式（通行费/公共交通）
            self._extract_from_multi_column(cid_map, result)
            self._extract_total_from_standard(cell_dict, cid_map, result)

        elif layout == "multi_row_total":
            # 新版通行费(ETC)，价税合计跨多列
            self._extract_from_multi_row_total(cell_dict, cid_map, result)

        else:
            # 合并单列格式（大多数电子发票）
            self._extract_from_merged_2a(cid_map, result)
            self._extract_total_from_standard(cell_dict, cid_map, result)

        # ====== 3. 旧格式兜底：发票代码/开票日期从 text_combine 提取 ======
        text_combine_blocks = [b for b in text_blocks if b.get("type") == "text_combine"]

        if not result["发票代码"]:
            for tc in text_combine_blocks:
                tc_text = tc.get("text", "").strip()
                m = re.fullmatch(r"[0-9]{10,12}", tc_text)
                if m:
                    result["发票代码"] = tc_text
                    logger.info(f"从text_combine提取到发票代码(旧格式): {result['发票代码']}")
                    break

        if not result["开票日期"]:
            texts = [b.get("text", "").strip() for b in text_combine_blocks]
            for idx, t in enumerate(texts):
                if re.fullmatch(r"20\d{2}", t):  # 年
                    if idx + 2 < len(texts):
                        month = texts[idx + 1]
                        day = texts[idx + 2]
                        if re.fullmatch(r"\d{1,2}", month) and re.fullmatch(r"\d{1,2}", day):
                            result["开票日期"] = f"{t}年{month.zfill(2)}月{day.zfill(2)}日"
                            logger.info(
                                f"从text_combine拼接到开票日期(旧格式): {result['开票日期']}"
                            )
                            break

    def extract_key_fields(
        self, text: str, text_blocks: List[Dict[str, Any]]
    ) -> Dict[str, Optional[str]]:
        """从原始文本和文本块中提取发票关键字段（接口兼容入口）

        当调用方同时持有原始字符串和 text_blocks 时使用此方法。
        内部将 text 包装成 text_combine block 后统一走
        extract_key_fields_from_blocks。

        Args:
            text: 发票原始文本
            text_blocks: 文本块列表

        Returns:
            关键字段字典
        """
        combined_blocks: List[Dict[str, Any]] = []
        if text and text.strip():
            combined_blocks.append({"type": "text_combine", "text": text})
        combined_blocks.extend(text_blocks)
        return self.extract_key_fields_from_blocks(combined_blocks)

    def extract_invoice_type(self, text: str) -> Optional[str]:
        """从纯文本中提取发票类型（接口兼容入口）

        Args:
            text: 发票文本

        Returns:
            发票类型字符串，未找到则返回 None
        """
        if not text:
            return None
        blocks = [{"type": "text_combine", "text": text}]
        return self.extract_invoice_type_from_blocks(blocks)

    def extract_text_blocks_summary(
        self, text_blocks: List[Dict[str, Any]], max_blocks: int = 81
    ) -> Dict[str, Optional[str]]:
        """提取文本块摘要，返回与 extract_key_fields_from_blocks 相同的字段字典

        max_blocks 参数保留以兼容旧接口，当前实现不做截断。

        Args:
            text_blocks: 文本块列表
            max_blocks: 最大文本块数量（保留参数，未使用）

        Returns:
            关键字段字典
        """
        return self.extract_key_fields_from_blocks(text_blocks)
