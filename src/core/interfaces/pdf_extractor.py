"""PDF提取器接口"""

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Tuple


class IPDFExtractor(ABC):
    """PDF提取器接口"""

    @abstractmethod
    def extract_text_blocks(
        self, pdf_path: str, use_optimization: bool = True
    ) -> Tuple[List[Dict[str, Any]], int, int, int]:
        """提取PDF文本块

        Args:
            pdf_path: PDF文件路径
            use_optimization: 是否使用坐标优化

        Returns:
            Tuple[List[Dict[str, Any]], int, int, int]:
            - text_blocks: 文本块列表
            - original_table_cell_count: 原始表格单元格数量
            - filtered_table_cell_count: 过滤后的表格单元格数量
            - retry_count: 重试次数
        """
        pass
