"""导出服务模块，负责将发票提取结果写出为 Excel / CSV / JSON 文件。"""

import json
import logging
import os
import re
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd

logger = logging.getLogger(__name__)


def _timestamp() -> str:
    """生成 YYYYMMDD_HHMM 格式的时间戳字符串。"""
    return time.strftime("%Y%m%d_%H%M")


def _save_df_to_excel(df: pd.DataFrame, output_path: str, max_retries: int = 3) -> str:
    """将 DataFrame 写出为 Excel，使用临时文件策略防止竞态条件（防止文件被 Excel 占用）。

    Args:
        df: 要保存的 DataFrame
        output_path: 目标文件路径（绝对或相对）
        max_retries: 最大重试次数

    Returns:
        实际写出的文件路径
    """
    # 确保输出目录存在
    output_dir = os.path.dirname(output_path)
    if output_dir and not os.path.exists(output_dir):
        os.makedirs(output_dir, exist_ok=True)
    
    for attempt in range(max_retries):
        try:
            # 使用临时文件策略：先写临时文件，成功后再重命名
            temp_dir = os.path.dirname(output_path) or os.getcwd()
            with tempfile.NamedTemporaryFile(
                mode='w',
                suffix='.xlsx',
                dir=temp_dir,
                delete=False
            ) as tmp:
                tmp_path = tmp.name
            
            df.to_excel(tmp_path, index=False, engine="openpyxl")
            
            # 尝试重命名为目标文件
            try:
                if os.path.exists(output_path):
                    os.remove(output_path)
                os.rename(tmp_path, output_path)
            except (PermissionError, OSError):
                # 如果重命名失败，清理临时文件
                try:
                    os.remove(tmp_path)
                except:
                    pass
                raise
            
            logger.info(f"Excel 导出成功: {output_path}")
            return output_path
        except PermissionError:
            if attempt < max_retries - 1:
                time.sleep(1)
            else:
                raise
    return output_path


class ExcelExporter:
    """发票结果导出器（支持 Excel / CSV / JSON）。

    GUI 统一通过此类完成所有文件写出，不再内联 pandas 调用。
    """

    # 结果文件的固定列顺序（保证与历史格式一致）
    RESULT_COLUMNS = [
        "文件名",
        "发票类型",
        "发票代码",
        "发票号码",
        "开票日期",
        "购买方名称",
        "购买方税号",
        "销售方名称",
        "销售方税号",
        "项目名称",
        "金额",
        "税率",
        "税额",
        "价税合计大写",
        "价税合计",
        "备注",
        "发票单元格数量",
        "合并文本",  # 原text_combine列
    ]

    def __init__(self, output_dir: str = None):
        """初始化导出器。

        Args:
            output_dir: 输出目录，如果为None，则使用发票文件所在目录
        """
        self.output_dir = output_dir
        if output_dir and not os.path.exists(output_dir):
            os.makedirs(output_dir, exist_ok=True)
            logger.info(f"ExcelExporter 初始化，输出目录: {output_dir}")
        else:
            logger.info(f"ExcelExporter 初始化，将使用发票文件所在目录作为输出目录")

    # ------------------------------------------------------------------
    # 公共导出方法
    # ------------------------------------------------------------------

    def export_results(
        self,
        results: List[Dict[str, Any]],
        output_format: str = "excel",
        output_file: Optional[str] = None,
        invoice_file_path: Optional[str] = None,
    ) -> str:
        """导出最终识别结果（Excel / CSV / JSON）。

        Args:
            results: 每条含关键字段的发票结果列表（含 cell_id 列）
            output_format: "excel" | "csv" | "json"
            output_file: 指定输出文件名（不指定则自动按格式命名）
            invoice_file_path: 发票文件路径，用于确定输出目录

        Returns:
            输出文件的绝对路径
        """
        # 确定输出目录
        if self.output_dir:
            output_dir = self.output_dir
        elif invoice_file_path:
            # 使用发票文件所在目录作为输出目录
            output_dir = os.path.dirname(invoice_file_path)
        else:
            # 默认使用当前目录
            output_dir = os.getcwd()

        # 确保输出目录存在
        if not os.path.exists(output_dir):
            os.makedirs(output_dir, exist_ok=True)

        fmt = output_format.lower()
        if output_file is None:
            ext = {"excel": "xlsx", "csv": "csv", "json": "json"}.get(fmt, "xlsx")
            output_file = f"invoice_results_{_timestamp()}.{ext}"

        # 安全处理文件名，防止路径遍历
        safe_filename = Path(output_file).name
        output_path = os.path.join(output_dir, safe_filename)
        # 确保路径在输出目录内
        output_path = os.path.abspath(output_path)
        abs_output_dir = os.path.abspath(output_dir)
        if not output_path.startswith(abs_output_dir + os.sep):
            raise ValueError(f"非法的输出路径: {output_path}")

        # 按发票单元格数量升序排序
        results = self._sort_by_cell_count(results)

        if fmt == "excel":
            return self._export_excel(results, output_path)
        elif fmt == "csv":
            return self._export_csv(results, output_path)
        elif fmt == "json":
            return self._export_json(results, output_path)
        else:
            logger.warning(f"未知输出格式 '{fmt}'，回退为 excel")
            return self._export_excel(results, output_path)

    # ------------------------------------------------------------------
    # 私有辅助方法
    # ------------------------------------------------------------------

    def _sort_by_cell_count(
        self,
        results: List[Dict[str, Any]],
    ) -> List[Dict[str, Any]]:
        """按发票单元格数量升序排序结果列表。"""
        def get_cell_count(row: Dict[str, Any]) -> int:
            cell_count = row.get("发票单元格数量", 0)
            try:
                return int(cell_count) if cell_count else 0
            except (ValueError, TypeError):
                return 0

        sorted_results = sorted(results, key=get_cell_count)
        logger.info(f"已按发票单元格数量升序排序，共 {len(sorted_results)} 条记录")
        return sorted_results

    def _build_df(self, results: List[Dict[str, Any]]) -> pd.DataFrame:
        """构建 DataFrame，固定列优先，动态列（单元格N）追加在后。"""
        if not results:
            return pd.DataFrame(columns=self.RESULT_COLUMNS)

        # 确保所有行都有必要的列
        for row in results:
            # 处理 text_combine 到 合并文本 的映射
            if "text_combine" in row and "合并文本" not in row:
                row["合并文本"] = row["text_combine"]
            # 确保固定列存在
            for col in self.RESULT_COLUMNS:
                row.setdefault(col, "")

        # 构建列列表
        all_keys = set()
        for row in results:
            all_keys.update(row.keys())
        all_keys = list(all_keys)
        
        fixed = [c for c in self.RESULT_COLUMNS if c in all_keys]
        # 动态单元格列（使用cell_id格式如1A, 1B等，按行号+列号排序）

        def sort_cell_id(key):
            """将 cell_id（如 1A, 2B, 10AA）转换为可排序的 (row, col) 元组。
            支持单字母列（A-Z）和多字母列（AA, AB, ...）。
            """
            m = re.fullmatch(r"(\d+)([A-Za-z]+)", key)
            if m:
                row_num = int(m.group(1))
                col_str = m.group(2).upper()
                # 将列字母转为 0-based 数字（类 Excel 列号）
                col_num = 0
                for ch in col_str:
                    col_num = col_num * 26 + (ord(ch) - ord('A') + 1)
                col_num -= 1  # 转为 0-based
                return (row_num, col_num)
            return (0, 0)

        dynamic = sorted(
            [k for k in all_keys if re.fullmatch(r"\d+[A-Za-z]+", k)],
            key=sort_cell_id
        )
        # 确保所有行都包含所有动态单元格列
        for row in results:
            for col in dynamic:
                row.setdefault(col, "")
        # 其他非固定列（排除text_combine和dynamic中的列，因为已经有合并文本列和单元格列）
        other_cols = [k for k in all_keys if k not in fixed and not k.startswith("单元格") and k != "text_combine" and k not in dynamic]
        # 最终列顺序：固定列 + 其他列 + 单元格列
        columns = fixed + other_cols + dynamic
        return pd.DataFrame(results, columns=columns)

    def _export_excel(
        self,
        results: List[Dict[str, Any]],
        output_path: str,
    ) -> str:
        """将结果导出为 Excel 文件。

        Args:
            results: 发票结果列表
            output_path: 输出文件路径

        Returns:
            输出文件的绝对路径
        """
        results_df = self._build_df(results)
        return _save_df_to_excel(results_df, output_path)

    def _export_csv(
        self, results: List[Dict[str, Any]], output_path: str
    ) -> str:
        df = self._build_df(results)
        df.to_csv(output_path, index=False, encoding="utf-8-sig")
        logger.info(f"CSV 导出成功: {output_path}")
        return output_path

    def _export_json(
        self, results: List[Dict[str, Any]], output_path: str
    ) -> str:
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(results, f, ensure_ascii=False, indent=2)
        logger.info(f"JSON 导出成功: {output_path}")
        return output_path

    # ------------------------------------------------------------------
    # 旧接口兼容（保留，避免破坏其他调用方）
    # ------------------------------------------------------------------

    def export_invoice_results(
        self,
        results: List[Dict[str, Any]],
        output_file: str = "invoice_results.xlsx",
    ) -> str:
        """兼容旧接口：导出发票结果到 Excel。"""
        out_dir = self.output_dir or os.getcwd()
        return self._export_excel(results, os.path.join(out_dir, output_file))

    def export_table_cells(
        self,
        table_cells: List[Dict[str, Any]],
        output_file: str = "table_cells.xlsx",
    ) -> str:
        """导出表格单元格坐标信息（调试用途）。"""
        data = [
            {
                "页面": c.get("page"),
                "表格索引": c.get("table_index"),
                "行号": c.get("row"),
                "列号": c.get("col"),
                "文本内容": c.get("text"),
                "x0坐标": c.get("x0"),
                "y0坐标": c.get("y0"),
                "x1坐标": c.get("x1"),
                "y1坐标": c.get("y1"),
                "宽度": c.get("x1", 0) - c.get("x0", 0),
                "高度": c.get("y1", 0) - c.get("y0", 0),
            }
            for c in table_cells
        ]
        df = pd.DataFrame(data)
        # 安全处理文件名，防止路径遍历
        safe_filename = Path(output_file).name
        output_path = os.path.join(self.output_dir, safe_filename)
        # 确保路径在输出目录内
        output_path = os.path.abspath(output_path)
        abs_output_dir = os.path.abspath(self.output_dir)
        if not output_path.startswith(abs_output_dir + os.sep):
            raise ValueError(f"非法的输出路径: {output_path}")
        return _save_df_to_excel(df, output_path)
