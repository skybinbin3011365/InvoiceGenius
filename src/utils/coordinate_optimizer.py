"""坐标优化器模块，用于优化文本块的坐标并按阈值进行转换"""

import logging
from typing import List, Dict, Any

logger = logging.getLogger(__name__)


class CoordinateOptimizer:
    """坐标优化器，用于优化文本块的坐标并按阈值进行转换"""

    def __init__(self, threshold: int = 2):
        """初始化坐标优化器

        Args:
            threshold: 坐标阈值，用于判断文本块是否属于同一行
        """
        self.threshold = threshold
        logger.info(f"坐标优化器初始化，阈值: {threshold}")

    def optimize_coordinates(
        self, text_blocks: List[Dict[str, Any]], pdf_path: str = None
    ) -> List[Dict[str, Any]]:
        """优化文本块的坐标

        Args:
            text_blocks: 文本块列表
            pdf_path: PDF文件路径（可选）

        Returns:
            优化后的文本块列表
        """
        if not text_blocks:
            return []

        logger.info(f"开始优化 {len(text_blocks)} 个文本块的坐标")

        # 按页面分组处理
        pages = {}
        for block in text_blocks:
            page = block.get("page", 1)
            if page not in pages:
                pages[page] = []
            pages[page].append(block)

        optimized_blocks = []

        # 处理每个页面的文本块
        for page, blocks in pages.items():
            # 按y0坐标排序
            sorted_blocks = sorted(blocks, key=lambda b: b["y0"])

            # 优化y坐标，按阈值分组
            optimized_page_blocks = self._optimize_page_coordinates(sorted_blocks)
            optimized_blocks.extend(optimized_page_blocks)

        logger.info(f"坐标优化完成，共处理 {len(optimized_blocks)} 个文本块")
        return optimized_blocks

    def _optimize_page_coordinates(
        self, blocks: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """优化单个页面的文本块坐标

        Args:
            blocks: 单个页面的文本块列表

        Returns:
            优化后的文本块列表
        """
        if not blocks:
            return []

        # 按y0坐标分组
        y_groups = []
        current_group = [blocks[0]]

        for block in blocks[1:]:
            # 计算与当前组最后一个块的y0差值
            y_diff = abs(block["y0"] - current_group[-1]["y0"])
            if y_diff <= self.threshold:
                # 属于同一组，添加到当前组
                current_group.append(block)
            else:
                # 新组，保存当前组并开始新组
                y_groups.append(current_group)
                current_group = [block]

        # 添加最后一组
        if current_group:
            y_groups.append(current_group)

        # 对每组计算平均y坐标
        optimized_blocks = []
        for group in y_groups:
            if not group:
                continue
            # 计算组内的平均y0坐标
            avg_y0 = sum(block["y0"] for block in group) / len(group)
            avg_y0 = round(avg_y0)

            # 更新组内所有块的y坐标
            for block in group:
                # 先计算原始高度，再更新 y0，防止计算 delta 时 y0 已被覆盖
                original_height = block["y1"] - block["y0"]
                block["y0"] = avg_y0
                block["y1"] = round(avg_y0 + original_height)
                optimized_blocks.append(block)

        # 按y0和x0排序
        optimized_blocks.sort(key=lambda b: (b["y0"], b["x0"]))
        return optimized_blocks

    def group_text_blocks_by_row(
        self, text_blocks: List[Dict[str, Any]]
    ) -> List[List[Dict[str, Any]]]:
        """按行分组文本块

        Args:
            text_blocks: 文本块列表

        Returns:
            按行分组的文本块列表
        """
        if not text_blocks:
            return []

        # 按y0坐标排序
        sorted_blocks = sorted(text_blocks, key=lambda b: b["y0"])

        # 按阈值分组
        rows = []
        current_row = [sorted_blocks[0]]

        for block in sorted_blocks[1:]:
            y_diff = abs(block["y0"] - current_row[-1]["y0"])
            if y_diff <= self.threshold:
                current_row.append(block)
            else:
                # 对当前行按x0排序
                current_row.sort(key=lambda b: b["x0"])
                rows.append(current_row)
                current_row = [block]

        # 处理最后一行
        if current_row:
            current_row.sort(key=lambda b: b["x0"])
            rows.append(current_row)

        return rows

    def arrange_text_by_rows(self, text_blocks: List[Dict[str, Any]]) -> str:
        """按行排列文本

        Args:
            text_blocks: 文本块列表

        Returns:
            按行排列的文本
        """
        # 按行分组
        rows = self.group_text_blocks_by_row(text_blocks)

        # 拼接每行文本
        lines = []
        for row in rows:
            row_text = " ".join(
                [block["text"] for block in row if block["text"].strip()]
            )
            if row_text.strip():
                lines.append(row_text)

        return "\n".join(lines)
