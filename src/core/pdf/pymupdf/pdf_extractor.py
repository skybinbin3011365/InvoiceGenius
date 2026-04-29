"""使用PyMuPDF提取PDF文件中表格的各个单元格的坐标（单位：点，pt）及表格上方的文本块"""

import os
import re
import logging
from typing import List, Dict, Any, Tuple

import fitz

from src.config import settings_manager
from src.core.interfaces.pdf_extractor import IPDFExtractor

# 配置日志
logger = logging.getLogger(__name__)

# 表格单元格数量上限（超过此数量认为识别有问题，需要重试）
MAX_TABLE_CELLS = 18

# 预编译正则表达式（性能优化）
RE_PASSWORD_AREA = re.compile(r"密\s*码\s*区")
RE_STAR_PATTERN = re.compile(r"\*[^*]+\*")


def _process_table_cells(table, table_index, page_num, table_cells, page):
    """处理表格单元格

    Args:
        table: 表格对象
        table_index: 表格索引
        page_num: 页面编号
        table_cells: 表格单元格列表
        page: 页面对象
    """
    # 获取表格数据
    table_data = table.extract()

    # 获取表格行信息
    rows = table.rows

    # 第一遍：收集所有单元格的基本信息（不含cell_id）
    temp_cells = []

    # 遍历每一行
    for row_idx in range(len(rows)):
        if row_idx < len(table_data):  # 确保不会越界
            row_data = table_data[row_idx]
            row_obj = rows[row_idx]

            # 获取行的单元格边界框
            row_cells = row_obj.cells

            # 遍历这一行的每一列
            for col_idx in range(len(row_cells)):
                if col_idx < len(row_data):  # 确保不会越界
                    cell_text = row_data[col_idx] or ""
                    cell_text = cell_text.replace("\n", " ").strip()
                    cell_bbox = row_cells[col_idx]

                    if isinstance(cell_bbox, (tuple, list)) and len(cell_bbox) == 4:
                        x0, y0, x1, y1 = cell_bbox
                        try:
                            x0 = float(x0)
                            y0 = float(y0)
                            x1 = float(x1)
                            y1 = float(y1)
                        except (ValueError, TypeError):
                            x0 = 0.0
                            y0 = 0.0
                            x1 = 0.0
                            y1 = 0.0

                        # 获取单元格中文本的坐标
                        text_bbox = None
                        if cell_text and page:
                            try:
                                # 获取单元格区域内的单词
                                words = page.get_text("words", clip=cell_bbox)
                                if words:
                                    # 计算所有单词的边界框
                                    min_x0 = min(w[0] for w in words)
                                    min_y0 = min(w[1] for w in words)
                                    max_x1 = max(w[2] for w in words)
                                    max_y1 = max(w[3] for w in words)
                                    text_bbox = (
                                        round(min_x0, 2),
                                        round(min_y0, 2),
                                        round(max_x1, 2),
                                        round(max_y1, 2),
                                    )
                            except Exception as e:
                                logger.debug(f"获取文本坐标时出错: {e}")

                        # 如果没有找到文本坐标，使用单元格坐标
                        if not text_bbox:
                            text_bbox = (round(x0, 2), round(y0, 2), round(x1, 2), round(y1, 2))

                        temp_cells.append(
                            {
                                "type": "table_cell",
                                "text": cell_text,
                                "x0": round(x0, 2),
                                "y0": round(y0, 2),
                                "x1": round(x1, 2),
                                "y1": round(y1, 2),
                                "cell_bbox": (
                                    round(x0, 2),
                                    round(y0, 2),
                                    round(x1, 2),
                                    round(y1, 2),
                                ),
                                "text_bbox": text_bbox,
                                "page": page_num + 1,
                                "row": row_idx,
                                "original_col": col_idx,  # 保存原始列索引
                            }
                        )

    # 第二遍：按行分组，每行内按x坐标排序，重新分配列索引和cell_id
    from collections import defaultdict

    rows_dict = defaultdict(list)
    for cell in temp_cells:
        rows_dict[cell["row"]].append(cell)

    for row_idx, cells in rows_dict.items():
        # 按x坐标排序
        cells.sort(key=lambda x: x["x0"])
        # 重新分配列索引（从0开始）
        for col_idx, cell in enumerate(cells):
            cell["col"] = col_idx
            # 生成行号在前、列号在后的单元格编号（1A, 1B, 2A等）
            # 行号：1, 2, 3...
            # 列号：A, B, C... Z, AA, AB...
            row_number = row_idx + 1
            # 生成列字母
            col_letter = ""
            temp_col = col_idx
            while temp_col >= 0:
                col_letter = chr(65 + temp_col % 26) + col_letter
                temp_col = temp_col // 26 - 1
                if temp_col < 0:
                    break
            # 格式：行号+列字母（如 1A, 1B, 2A）
            cell["cell_id"] = f"{row_number}{col_letter}"
            cell["table_index"] = table_index
            # 添加到结果列表
            table_cells.append(cell)


def _extract_text_blocks_by_y_threshold(
    page,
    page_num,
    text_blocks,
    y_threshold: float = None,  # None表示无穷大（提取所有）
    text_type: str = "text",  # text或text_combine
):
    """根据y坐标阈值提取文本块

    Args:
        page: 页面对象
        page_num: 页面编号
        text_blocks: 文本块列表
        y_threshold: y坐标阈值，文本底部(bbox[3])小于此值时提取
        text_type: 文本类型，"text"或"text_combine"
    """
    text_instances = page.get_text("dict")["blocks"]
    for block in text_instances:
        if "lines" in block:
            for line in block["lines"]:
                for span in line["spans"]:
                    bbox = span["bbox"]
                    text = span["text"].strip()

                    # y_threshold为None或bbox[3]小于阈值时添加
                    if (y_threshold is None or bbox[3] < y_threshold) and text:
                        text_blocks.append(
                            {
                                "type": text_type,
                                "text": text,
                                "x0": round(bbox[0], 2),
                                "y0": round(bbox[1], 2),
                                "x1": round(bbox[2], 2),
                                "y1": round(bbox[3], 2),
                                "page": page_num + 1,
                            }
                        )


def _process_tables_result(tabs, page, page_num, current_table_cells, current_text_blocks):
    """统一处理表格查找结果的辅助函数

    Args:
        tabs: PyMuPDF表格查找结果
        page: 页面对象
        page_num: 页面编号
        current_table_cells: 表格单元格列表
        current_text_blocks: 文本块列表

    Returns:
        int: 找到的表格数量
    """
    if hasattr(tabs, "tables"):
        tables = tabs.tables if tabs.tables else []
    else:
        tables = tabs if tabs else []

    table_count = len(tables) if tables else 0

    for table_index, table in enumerate(tables):
        _process_table_cells(table, table_index, page_num, current_table_cells, page)
        # 提取表格上方文本
        if current_table_cells:
            min_y0_of_table = min(
                cell["y0"] for cell in current_table_cells if cell["page"] == page_num + 1
            )
            _extract_text_blocks_by_y_threshold(
                page,
                page_num,
                current_text_blocks,
                y_threshold=min_y0_of_table,
                text_type="text_combine",
            )

    return table_count


def _find_tables_with_strategy(page, strategy_params):
    """使用指定策略在页面中查找表格

    Args:
        page: 页面对象
        strategy_params: 策略参数字典

    Returns:
        tuple: (tabs结果, 表格数量)
    """
    tabs = page.find_tables(**strategy_params)

    if hasattr(tabs, "tables"):
        table_count = len(tabs.tables) if tabs.tables else 0
    else:
        table_count = len(tabs) if tabs else 0

    return tabs, table_count


def extract_table_cells_from_pdf(
    pdf_path: str,
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], int, int]:
    """使用PyMuPDF提取PDF文件中表格的各个单元格的像素坐标及表格上方的文本块

    Returns:
        Tuple[List[Dict[str, Any]], List[Dict[str, Any]], int, int]:
        (table_cells, text_blocks_above_table, retry_count, original_table_cell_count)
        retry_count: 重试次数，0表示一次性成功
        original_table_cell_count: 第一次识别到的表格单元格数量
    """
    table_cells = []
    text_blocks_above_table = []
    total_retry_count = 0
    original_table_cell_count = 0

    try:
        # 使用 with 语句确保文档句柄被正确关闭
        with fitz.open(pdf_path) as doc:
            for page_num in range(len(doc)):
                page = doc.load_page(page_num)

                # 表格查找策略配置
                strategies = [
                    (
                        "lines_strict",
                        {
                            "strategy": "lines_strict",
                            "vertical_strategy": "lines",
                            "horizontal_strategy": "lines",
                            "line_min_width": 0.1,
                            "line_min_height": 0.1,
                            "snap_x_tolerance": 2,
                            "snap_y_tolerance": 2,
                            "min_touch_lines": 2,
                            "min_words_ignore": 0,
                        },
                    ),
                    ("lines", {"strategy": "lines"}),
                ]

                tables_found = False
                retry_count = 0
                max_retries = 3
                current_table_cells = []
                current_text_blocks = []

                # 重试表格识别
                while retry_count < max_retries and not tables_found:
                    current_table_cells = []
                    current_text_blocks = []

                    for strategy_name, strategy_params in strategies:
                        try:
                            tabs, table_count = _find_tables_with_strategy(page, strategy_params)

                            if table_count > 0:
                                logger.info(
                                    f"页面 {page_num + 1}: 使用策略 '{strategy_name}' 找到 {table_count} 个表格 "
                                    f"(重试 {retry_count + 1}/{max_retries})"
                                )

                                # 使用统一的处理函数
                                _process_tables_result(
                                    tabs, page, page_num, current_table_cells, current_text_blocks
                                )

                                # 记录原始单元格数量
                                if original_table_cell_count == 0:
                                    original_table_cell_count = len(current_table_cells)

                                # 检查单元格数量是否超过上限
                                if len(current_table_cells) <= MAX_TABLE_CELLS:
                                    tables_found = True
                                    table_cells.extend(current_table_cells)
                                    text_blocks_above_table.extend(current_text_blocks)
                                    total_retry_count += retry_count
                                    break
                                else:
                                    logger.warning(
                                        f"页面 {page_num + 1}: 表格单元格数量超过{MAX_TABLE_CELLS}，"
                                        f"实际数量: {len(current_table_cells)}，重新尝试识别"
                                    )
                            else:
                                logger.debug(
                                    f"页面 {page_num + 1}: 策略 '{strategy_name}' 未找到表格"
                                )
                        except Exception as e:
                            logger.debug(f"策略 '{strategy_name}' 失败: {e}")
                            continue

                    retry_count += 1

                # 如果lines策略失败，尝试text策略
                if not tables_found:
                    tables_found = _try_text_strategy(
                        page, page_num, current_table_cells, current_text_blocks
                    )
                    if tables_found:
                        table_cells.extend(current_table_cells)
                        text_blocks_above_table.extend(current_text_blocks)
                        if original_table_cell_count == 0:
                            original_table_cell_count = len(table_cells)

                # 如果仍然没找到表格，尝试get_drawings()兜底方案
                if not tables_found:
                    tables_found = _try_drawings_fallback(
                        page, page_num, current_table_cells, current_text_blocks
                    )
                    if tables_found:
                        table_cells.extend(current_table_cells)
                        text_blocks_above_table.extend(current_text_blocks)
                        if original_table_cell_count == 0:
                            original_table_cell_count = len(table_cells)

                # 如果仍然没找到表格，提取整个页面的文本块
                if not tables_found:
                    logger.info(f"页面 {page_num + 1}: 未找到表格，提取整个页面的文本块")
                    _extract_text_blocks_by_y_threshold(
                        page,
                        page_num,
                        text_blocks_above_table,
                        y_threshold=None,  # 无限制，提取所有文本
                        text_type="text",
                    )
    except FileNotFoundError:
        logger.error(f"PDF文件不存在: {pdf_path}")
    except PermissionError:
        logger.error(f"无权限访问PDF文件: {pdf_path}")
    except fitz.FileDataError:
        logger.error(f"PDF文件损坏或格式错误: {pdf_path}")
    except fitz.EmptyFileError:
        logger.error(f"PDF文件为空: {pdf_path}")
    except Exception as e:
        logger.error(f"处理PDF文件时出错: {pdf_path}, 错误: {e}")

    text_blocks_above_table.sort(key=lambda item: (item["y0"], item["x0"]))

    logger.info(
        f"extract_table_cells_from_pdf返回: table_cells数量={len(table_cells)}, "
        f"original_table_cell_count={original_table_cell_count}, "
        f"total_retry_count={total_retry_count}"
    )
    return table_cells, text_blocks_above_table, total_retry_count, original_table_cell_count


def _try_text_strategy(page, page_num, current_table_cells, current_text_blocks):
    """尝试使用text策略查找表格

    Args:
        page: 页面对象
        page_num: 页面编号
        current_table_cells: 当前表格单元格列表
        current_text_blocks: 当前文本块列表

    Returns:
        bool: 是否找到合适的表格
    """
    logger.info(f"页面 {page_num + 1}: 尝试使用text策略")
    try:
        tabs, table_count = _find_tables_with_strategy(page, {"strategy": "text"})

        logger.info(f"页面 {page_num + 1}: text策略找到 {table_count} 个表格")

        if table_count > 0:
            _process_tables_result(tabs, page, page_num, current_table_cells, current_text_blocks)
            return len(current_table_cells) <= MAX_TABLE_CELLS
    except Exception as e:
        logger.debug(f"text策略失败: {e}")
    return False


def _try_drawings_fallback(page, page_num, current_table_cells, current_text_blocks):
    """尝试使用get_drawings()兜底方案

    Args:
        page: 页面对象
        page_num: 页面编号
        current_table_cells: 当前表格单元格列表
        current_text_blocks: 当前文本块列表

    Returns:
        bool: 是否找到合适的表格
    """
    logger.info(f"页面 {page_num + 1}: 尝试使用get_drawings()兜底方案")
    shapes = page.get_drawings()

    has_rectangle_borders = False
    for s in shapes:
        if s.get("type") == "r":
            logger.info(f"找到矩形边框：{s['rect']}")
            has_rectangle_borders = True
            break

    if has_rectangle_borders:
        logger.info(f"页面 {page_num + 1}: 找到矩形边框，重新尝试表格识别")
        try:
            tabs = page.find_tables(
                strategy="lines",
                vertical_strategy="lines",
                horizontal_strategy="lines",
                line_min_width=0.1,
                line_min_height=0.1,
                snap_x_tolerance=2,
                snap_y_tolerance=2,
                min_touch_lines=2,
                min_words_ignore=0,
            )

            # 直接处理表格结果，不使用table_count变量
            _process_tables_result(tabs, page, page_num, current_table_cells, current_text_blocks)
            return len(current_table_cells) <= MAX_TABLE_CELLS
        except Exception as e:
            logger.debug(f"兜底方案失败: {e}")
    return False


class PDFExtractor(IPDFExtractor):
    """使用 PyMuPDF 提取 PDF 文本块和表格的提取器"""

    # 行分组阈值常量（用于判断文本块是否属于同一行）
    LINE_GROUPING_THRESHOLD = 3

    def __init__(self, threshold: int = 2, coordinate_optimizer=None, cache_manager=None):
        """初始化提取器

        Args:
            threshold: 坐标阈值，用于判断文本块是否属于同一行
            coordinate_optimizer: 坐标优化器实例
            cache_manager: 缓存管理器实例
        """
        self.threshold = threshold
        self.coordinate_optimizer = coordinate_optimizer
        self.cache_manager = cache_manager

        if coordinate_optimizer:
            logger.info("坐标优化器初始化完成")
        if cache_manager:
            logger.info(f"缓存管理器初始化完成，当前缓存大小: {cache_manager.get_cache_size()}")

    def extract_text_blocks(
        self, pdf_path: str, use_optimization: bool = True
    ) -> Tuple[List[Dict[str, Any]], int, int, int]:
        """提取单个 PDF 文件的文本块

        Args:
            pdf_path: PDF 文件路径
            use_optimization: 是否使用坐标优化

        Returns:
            Tuple[List[Dict[str, Any]], int, int, int]:
            (text_blocks, original_table_cell_count, table_cell_count, retry_count)
            text_blocks: 文本块列表
            original_table_cell_count: 原始表格单元格数量
            table_cell_count: 过滤后的表格单元格数量
            retry_count: 重试次数
        """
        try:
            # 尝试从缓存获取结果
            cached_result = self._get_from_cache(pdf_path)
            if cached_result:
                return cached_result

            # 提取PDF文本块
            table_cells, text_blocks_above_table, retry_count, original_table_cell_count = (
                self._extract_from_pdf(pdf_path)
            )

            # 先应用坐标优化
            optimized_table_cells = self._apply_coordinate_optimization(
                table_cells, pdf_path, use_optimization
            )
            optimized_text_blocks = self._apply_coordinate_optimization(
                text_blocks_above_table, pdf_path, use_optimization
            )

            # 合并优化后的文本块
            all_blocks = self._merge_blocks(optimized_table_cells, optimized_text_blocks)

            # 过滤文本块
            (
                all_blocks,
                filtered_table_cell_count,
                filtered_text_combine_count,
                filtered_text_count,
            ) = self._filter_blocks(all_blocks)

            # 将所有text类型的文本块合并为text_combine类型
            if filtered_text_count > 0:
                all_blocks = self._merge_text_blocks_to_combine(all_blocks, filtered_text_count)

            logger.info(
                f"表格单元格数量: {filtered_table_cell_count}, "
                f"text_combine数量: {filtered_text_combine_count}, "
                f"text数量: {filtered_text_count}"
            )

            # 保存调试文件（仅 debug 模式）
            if settings_manager.get("debug_mode", False):
                self._save_debug_intermediate_file(pdf_path, all_blocks)

            # 缓存结果
            self._save_to_cache(
                pdf_path,
                all_blocks,
                original_table_cell_count,
                filtered_table_cell_count,
                filtered_text_combine_count,
                filtered_text_count,
                retry_count,
            )

            return all_blocks, original_table_cell_count, filtered_table_cell_count, retry_count

        except FileNotFoundError:
            logger.error(f"文件不存在: {pdf_path}")
            return [], 0, 0, 0
        except PermissionError:
            logger.error(f"无权限访问文件: {pdf_path}")
            return [], 0, 0, 0
        except Exception as e:
            logger.error(f"提取文本块时出错: {e}")
            return [], 0, 0, 0

    def _get_from_cache(self, pdf_path: str) -> Tuple[List[Dict[str, Any]], int, int, int]:
        """从缓存获取结果

        Args:
            pdf_path: PDF文件路径

        Returns:
            缓存的文本块和统计信息，如果没有缓存则返回None
        """
        if not self.cache_manager:
            return None

        cached_result = self.cache_manager.get(pdf_path)
        if not cached_result:
            return None

        logger.info(f"从缓存中获取文本块: {pdf_path}")

        text_blocks = []
        original_table_cell_count = 0
        table_cell_count = 0
        retry_count = 0

        if isinstance(cached_result, dict):
            text_blocks = cached_result.get("text_blocks", [])
            original_table_cell_count = cached_result.get("original_table_cell_count", 0)
            table_cell_count = cached_result.get("table_cell_count", 0)
            retry_count = cached_result.get("retry_count", 0)
        else:
            text_blocks = cached_result
            original_table_cell_count = len(
                [block for block in text_blocks if block.get("type") == "table_cell"]
            )
            table_cell_count = original_table_cell_count

        # 确保坐标值是数字类型
        for block in text_blocks:
            for key in ["x0", "y0", "x1", "y1"]:
                if key in block:
                    try:
                        block[key] = float(block[key])
                    except (ValueError, TypeError):
                        block[key] = 0.0

        logger.info(
            f"从缓存获取的原始表格单元格数量: {original_table_cell_count}, 过滤后的表格单元格数量: {table_cell_count}"
        )
        return text_blocks, original_table_cell_count, table_cell_count, retry_count

    def _extract_from_pdf(self, pdf_path: str) -> Tuple[List, List, int, int]:
        """从PDF文件提取文本块

        Args:
            pdf_path: PDF文件路径

        Returns:
            tuple: (table_cells, text_blocks_above_table, retry_count, original_table_cell_count)
        """
        logger.info(f"使用 PyMuPDF 提取PDF文件: {pdf_path}")
        return extract_table_cells_from_pdf(pdf_path)

    def _merge_blocks(
        self, table_cells: List, text_blocks_above_table: List
    ) -> List[Dict[str, Any]]:
        """合并表格单元格和文本块

        Args:
            table_cells: 表格单元格列表
            text_blocks_above_table: 文本块列表

        Returns:
            合并后的所有文本块
        """
        all_blocks = []

        # 处理表格上方的文本块
        for block in text_blocks_above_table:
            all_blocks.append(
                {
                    "text": block["text"],
                    "x0": block["x0"],
                    "y0": block["y0"],
                    "x1": block["x1"],
                    "y1": block["y1"],
                    "page": block["page"],
                    "type": block["type"],
                }
            )

        # 处理表格单元格
        for cell in table_cells:
            all_blocks.append(
                {
                    "text": cell["text"],
                    "x0": cell["x0"],
                    "y0": cell["y0"],
                    "x1": cell["x1"],
                    "y1": cell["y1"],
                    "cell_bbox": cell.get("cell_bbox"),
                    "text_bbox": cell.get("text_bbox"),
                    "page": cell["page"],
                    "type": cell["type"],
                    "row": cell.get("row"),
                    "col": cell.get("col"),
                    "cell_id": cell.get("cell_id"),
                    "table_index": cell.get("table_index"),
                }
            )

        # 按页面、y0、x0排序
        all_blocks.sort(key=lambda b: (b["page"], b["y0"], b["x0"]))
        return all_blocks

    def extract_second_row_text_blocks(self, pdf_path: str) -> List[Dict[str, Any]]:
        """提取表格第二行区域内的文本块

        针对表格第二行的y0和y1坐标区域，提取其中的所有文本块，
        按x0坐标排序后，顺序分配2A/2B/2C……列。

        Args:
            pdf_path: PDF文件路径

        Returns:
            第二行区域内的文本块列表，包含cell_id
        """
        # 先提取所有文本块
        all_blocks, _, _, _ = self.extract_text_blocks(pdf_path)

        # 找到表格第二行的单元格
        second_row_cells = [
            block
            for block in all_blocks
            if block.get("type") == "table_cell" and block.get("row") == 1
        ]  # row从0开始，第二行是1

        if not second_row_cells:
            logger.info("未找到表格第二行单元格")
            return []

        # 计算第二行的y范围
        min_y0 = min(cell.get("y0", 0) for cell in second_row_cells)
        max_y1 = max(cell.get("y1", 0) for cell in second_row_cells)
        logger.info(f"表格第二行区域: y0={min_y0}, y1={max_y1}")

        # 提取该区域内的所有文本块（包括非表格单元格）
        region_blocks = []
        for block in all_blocks:
            block_y0 = block.get("y0", 0)
            block_y1 = block.get("y1", 0)

            # 检查文本块是否在第二行区域内
            if block_y0 >= min_y0 - 2 and block_y1 <= max_y1 + 2:
                region_blocks.append(block)

        # 按x0坐标排序
        region_blocks.sort(key=lambda x: x.get("x0", 0))

        # 为文本块分配cell_id（2A, 2B, 2C...）
        for idx, block in enumerate(region_blocks):
            # 生成列字母
            col_letter = ""
            temp_col = idx
            while temp_col >= 0:
                col_letter = chr(65 + temp_col % 26) + col_letter
                temp_col = temp_col // 26 - 1
                if temp_col < 0:
                    break
            # 第二行，行号为2
            block["cell_id"] = f"2{col_letter}"
            block["row"] = 1  # 保持与原始row一致（从0开始）
            block["col"] = idx
            logger.info(
                f"为文本块分配cell_id: {block['cell_id']}, 文本: {block.get('text', '').strip()}"
            )

        logger.info(f"在表格第二行区域内找到 {len(region_blocks)} 个文本块")
        return region_blocks

    def _apply_coordinate_optimization(
        self, all_blocks: List[Dict], pdf_path: str, use_optimization: bool
    ) -> List[Dict[str, Any]]:
        """应用坐标优化

        Args:
            all_blocks: 文本块列表
            pdf_path: PDF文件路径
            use_optimization: 是否使用优化

        Returns:
            处理后的文本块
        """
        if not all_blocks:
            return all_blocks

        # 确保坐标值是数字类型
        for block in all_blocks:
            for key in ["x0", "y0", "x1", "y1"]:
                if key in block:
                    try:
                        block[key] = float(block[key])
                    except (ValueError, TypeError):
                        block[key] = 0.0

        # 应用坐标优化
        if self.coordinate_optimizer and use_optimization:
            logger.info(f"优化 {len(all_blocks)} 个文本块的坐标")
            try:
                all_blocks = self.coordinate_optimizer.optimize_coordinates(all_blocks, pdf_path)
            except Exception as e:
                logger.error(f"优化坐标时出错: {e}")

        # 对坐标进行四舍五入到整数
        for block in all_blocks:
            block["x0"] = round(block["x0"])
            block["y0"] = round(block["y0"])
            block["x1"] = round(block["x1"])
            block["y1"] = round(block["y1"])

        return all_blocks

    def _to_halfwidth(self, text: str) -> str:
        """将全角字符转换为半角字符

        Args:
            text: 原始文本

        Returns:
            处理后的文本（所有字符转为半角）
        """
        chars = []
        for char in text:
            code = ord(char)
            if code == 12288:  # 全角空格
                chars.append(" ")
            elif 65281 <= code <= 65374:  # 全角ASCII字符
                chars.append(chr(code - 65248))
            else:
                chars.append(char)
        return "".join(chars)

    def _filter_blocks(self, all_blocks: List[Dict[str, Any]]) -> Tuple:
        """过滤文本块，删除空文本和密码区相关文本块

        Args:
            all_blocks: 文本块列表

        Returns:
            tuple: (过滤后的块, table_cell数量, text_combine数量, text数量)
        """
        filtered_blocks = []
        password_x0 = None
        password_y0 = None
        password_y1 = None

        for block in all_blocks:
            text = block.get("text", "").strip()
            # 将所有原始文本转换为半角
            text = self._to_halfwidth(text)

            # 检查是否是密码区
            if RE_PASSWORD_AREA.search(text):
                password_x0 = block.get("x0", 0)
                password_y0 = block.get("y0", 0)
                password_y1 = block.get("y1", 0)
                continue

            # 如果当前块在密码区所在单元格范围内且在右侧，跳过
            if password_x0 is not None and password_y0 is not None and password_y1 is not None:
                block_y0 = block.get("y0", 0)
                block_y1 = block.get("y1", 0)
                block_x0 = block.get("x0", 0)
                if block_y0 >= password_y0 and block_y1 <= password_y1 and block_x0 >= password_x0:
                    continue

            # 删除空文本的文本块
            if not text:
                continue

            # 处理换行符：对于包含项目名称的单元格文本（通常内部至少有两个不连续的星号），保留换行符
            # 其他文本块直接把换行符取消掉
            # 注意：先浅拷贝再修改，避免原地改写调用方持有的共享引用
            if block.get("type") == "table_cell":
                # 检查是否包含项目名称格式（至少两个不连续的星号）
                if RE_STAR_PATTERN.search(text):
                    # 保留项目名称单元格的换行符，直接使用原块即可
                    pass
                else:
                    # 其他单元格取消换行符 —— 创建副本再修改
                    block = dict(block)
                    block["text"] = text.replace("\n", " ").replace("  ", " ")
            else:
                # 非单元格文本块取消换行符 —— 创建副本再修改
                block = dict(block)
                block["text"] = text.replace("\n", " ").replace("  ", " ")

            filtered_blocks.append(block)

        # 计算统计信息
        filtered_table_cell_count = len(
            [b for b in filtered_blocks if b.get("type") == "table_cell"]
        )
        filtered_text_combine_count = len(
            [b for b in filtered_blocks if b.get("type") == "text_combine"]
        )
        filtered_text_count = len([b for b in filtered_blocks if b.get("type") == "text"])

        return (
            filtered_blocks,
            filtered_table_cell_count,
            filtered_text_combine_count,
            filtered_text_count,
        )

    def _merge_text_blocks_to_combine(
        self, all_blocks: List[Dict], filtered_text_count: int
    ) -> List[Dict]:
        """将text文本块拼接为text_combine类型

        Args:
            all_blocks: 文本块列表
            filtered_text_count: text类型块的数量

        Returns:
            处理后的文本块
        """
        logger.info(
            f"表格单元格数量为0，但text数量较大({filtered_text_count})，将text文本块拼接为text_combine"
        )

        text_blocks = sorted(
            [b for b in all_blocks if b.get("type") == "text"],
            key=lambda b: (b["page"], b["y0"], b["x0"]),
        )

        if not text_blocks:
            return all_blocks

        combined_text = " ".join([b["text"] for b in text_blocks])

        min_x0 = min(b["x0"] for b in text_blocks)
        min_y0 = min(b["y0"] for b in text_blocks)
        max_x1 = max(b["x1"] for b in text_blocks)
        max_y1 = max(b["y1"] for b in text_blocks)

        text_combine_block = {
            "text": combined_text,
            "x0": min_x0,
            "y0": min_y0,
            "x1": max_x1,
            "y1": max_y1,
            "page": text_blocks[0]["page"],
            "type": "text_combine",
        }

        return [b for b in all_blocks if b.get("type") != "text"] + [text_combine_block]

    def _save_debug_intermediate_file(
        self, pdf_path: str, all_blocks: List[Dict[str, Any]]
    ) -> None:
        """保存调试中间文件

        Args:
            pdf_path: PDF文件路径
            all_blocks: 文本块列表
        """
        try:
            import json

            debug_dir = os.path.join(os.getcwd(), "debug")
            os.makedirs(debug_dir, exist_ok=True)
            debug_file = os.path.join(debug_dir, f"{os.path.basename(pdf_path)}.json")
            with open(debug_file, "w", encoding="utf-8") as f:
                json.dump(all_blocks, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.debug(f"保存调试文件失败: {e}")

    def _save_to_cache(
        self,
        pdf_path: str,
        all_blocks: List,
        original_table_cell_count: int,
        filtered_table_cell_count: int,
        filtered_text_combine_count: int,
        filtered_text_count: int,
        retry_count: int,
    ) -> None:
        """保存结果到缓存

        Args:
            pdf_path: PDF文件路径
            all_blocks: 文本块列表
            original_table_cell_count: 原始表格单元格数量
            filtered_table_cell_count: 过滤后的表格单元格数量
            filtered_text_combine_count: text_combine数量
            filtered_text_count: text数量
            retry_count: 重试次数
        """
        if not all_blocks or not self.cache_manager:
            return

        cache_data = {
            "text_blocks": all_blocks,
            "original_table_cell_count": original_table_cell_count,
            "table_cell_count": filtered_table_cell_count,
            "text_combine_count": filtered_text_combine_count,
            "text_count": filtered_text_count,
            "retry_count": retry_count,
        }
        self.cache_manager.set(pdf_path, cache_data)
        logger.info(f"缓存PDF文本块: {pdf_path}")

    def concatenate_text(self, text_blocks: List[Dict[str, Any]]) -> str:
        """拼接文本块

        Args:
            text_blocks: 文本块列表

        Returns:
            拼接后的文本
        """
        if not text_blocks:
            return ""

        # 按页面、y0、x0排序
        sorted_blocks = sorted(
            text_blocks,
            key=lambda x: (x.get("page", 1), x.get("y0", 0), x.get("x0", 0)),
        )

        # 按照坐标阈值(3pt)进行行分组
        grouped_blocks = []
        current_group = []

        for block in sorted_blocks:
            if not current_group:
                current_group.append(block)
            else:
                # 判断是否与当前组同一行：y0坐标差值在阈值范围内
                if (
                    abs(block.get("y0", 0) - current_group[0].get("y0", 0))
                    <= self.LINE_GROUPING_THRESHOLD
                ):
                    current_group.append(block)
                else:
                    grouped_blocks.append(current_group)
                    current_group = [block]

        if current_group:
            grouped_blocks.append(current_group)

        # 创建组合文本块
        lines = []
        for group in grouped_blocks:
            sorted_group = sorted(group, key=lambda x: x.get("x0", 0))
            line_text = self._process_text_group(sorted_group)
            if line_text:
                lines.append(line_text)

        return "|" + "|".join(lines) + "|"

    def _process_text_group(self, sorted_group: List[Dict]) -> str:
        """处理一组文本块，生成一行文本

        Args:
            sorted_group: 已排序的文本块列表

        Returns:
            处理后的行文本
        """
        # 检查是否包含密码区
        password_block_index = self._find_password_block_index(sorted_group)

        if password_block_index != -1:
            left_blocks = sorted_group[:password_block_index]
            if left_blocks:
                combined_text = "".join([b.get("text", "") for b in left_blocks])
                return combined_text.strip() if combined_text.strip() else None
            return None

        # 检查是否包含密码区特殊字符
        if self._group_has_password_chars(sorted_group):
            return None

        # 正常拼接
        combined_text = "".join([b.get("text", "") for b in sorted_group])
        return combined_text.strip() if combined_text.strip() else None

    def _find_password_block_index(self, sorted_group: List[Dict]) -> int:
        """查找密码区块的索引

        Args:
            sorted_group: 文本块列表

        Returns:
            密码区块的索引，如果没有则返回-1
        """
        for i, block in enumerate(sorted_group):
            text = block.get("text", "").strip()
            if "密码区" in text or ("密" in text and "码" in text and "区" in text):
                return i
        return -1

    def _group_has_password_chars(self, sorted_group: List[Dict]) -> bool:
        """检查组是否包含密码区特殊字符

        Args:
            sorted_group: 文本块列表

        Returns:
            是否包含密码区特殊字符
        """
        for block in sorted_group:
            text = block.get("text", "")
            if "＞" in text or "＜" in text:
                return True
        return False
