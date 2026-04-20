"""发票提取器接口"""

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional


class IInvoiceExtractor(ABC):
    """发票提取器接口"""

    @abstractmethod
    def extract_key_fields(
        self, text: str, text_blocks: List[Dict[str, Any]]
    ) -> Dict[str, Optional[str]]:
        """提取发票关键字段

        Args:
            text: 发票文本
            text_blocks: 文本块列表

        Returns:
            关键字段字典
        """
        pass

    @abstractmethod
    def extract_key_fields_from_blocks(
        self, text_blocks: List[Dict[str, Any]]
    ) -> Dict[str, Optional[str]]:
        """从文本块中提取发票关键字段

        Args:
            text_blocks: 文本块列表

        Returns:
            关键字段字典
        """
        pass

    @abstractmethod
    def extract_invoice_type(self, text: str) -> Optional[str]:
        """提取发票类型

        Args:
            text: 发票文本

        Returns:
            发票类型
        """
        pass

    @abstractmethod
    def extract_invoice_type_from_blocks(
        self, text_blocks: List[Dict[str, Any]]
    ) -> Optional[str]:
        """从文本块中提取发票类型

        Args:
            text_blocks: 文本块列表

        Returns:
            发票类型
        """
        pass

    @abstractmethod
    def extract_text_blocks_summary(
        self, text_blocks: List[Dict[str, Any]], max_blocks: int = 81
    ) -> Dict[str, Optional[str]]:
        """提取文本块摘要

        Args:
            text_blocks: 文本块列表
            max_blocks: 最大文本块数量（保留参数以兼容旧接口）

        Returns:
            文本块摘要
        """
        pass
