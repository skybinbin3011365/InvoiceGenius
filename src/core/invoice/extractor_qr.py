import re
import logging
from typing import Dict, List, Any, Optional, Tuple

from src.core.interfaces.invoice_extractor import IInvoiceExtractor
from src.core.qrcode.qr_extractor import QRCodeExtractor

logger = logging.getLogger(__name__)


class InvoiceExtractor(IInvoiceExtractor):
    """发票关键字段提取器（集成二维码识别）"""

    # 预编译正则表达式（性能优化）
    _RE_INVOICE_TYPE = re.compile(r"(电子发票|增值税发票|通用机打发票|定额发票).*?发票[\)\s]*")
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
    _RE_TAX_ID = re.compile(r"(?:纳税人识别号|统一社会信用代码)[:：]\s*([A-Z0-9]{15,20})")
    _RE_STAR_PATTERN = re.compile(r"\*[^*]+\*[^0-9]+?(?=\s+\d)")
    _RE_SERVICE_PATTERN = re.compile(r"([^\d]+?)(?=\s+\d+\s*%?\s*\d+\.\d+)")
    _RE_AMOUNTS = re.compile(r"(\d+\.\d{2})\s+([\d.]+%)\s+(\d+\.\d{2})")
    _RE_TOTAL_AMOUNT = re.compile(r"(?:价税合计|合计)[:：]?\s*[¥￥]?\s*([0-9,]+\.\d{2})")
    _RE_UPPERCASE_AMOUNT = re.compile(
        r"(壹|贰|叁|肆|伍|陆|柒|捌|玖|拾|佰|仟|万|亿|零|圆|元|角|分|整)+"
    )
    _RE_REMARK = re.compile(r"备注[:：]\s*(.+?)(?=\s*(?:购买方|销售方|合计|$))")

    def __init__(self):
        """初始化发票提取器"""
        self.qr_extractor = QRCodeExtractor()  # 二维码提取器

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

        # 1. 优先从二维码提取（如果有 PDF 路径）
        if pdf_path:
            self._extract_from_qrcode(pdf_path, result)

        # 2. 合并所有文本块
        concatenated_text = " ".join([block.get("text", "") for block in text_blocks])

        # 3. 提取关键字段（从合并文本开始）
        self._extract_from_concatenated_text(concatenated_text, result)

        # 4. 从表格单元格中提取（如果合并文本中没有提取到）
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
