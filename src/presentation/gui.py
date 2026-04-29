"""GUI界面"""

import datetime
import json
import logging
import os
import threading
from typing import List, Dict, Any, Optional

import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext, ttk

from src.services.excel_exporter import ExcelExporter
from src.utils import ensure_directory, get_file_list, cache_manager

__version__ = "1.1.0"

# 获取logger，不在模块级别调用basicConfig
logger = logging.getLogger(__name__)


class InvoiceOCRApp:
    """发票OCR识别系统主窗口"""

    APP_TITLE = f"发票OCR识别系统 v{__version__}"
    MIN_WIDTH = 1000
    MIN_HEIGHT = 700

    def __init__(self, root: tk.Tk) -> None:
        self._root = root
        self._selected_files: List[str] = []
        self._processing = False
        self._cancel_event = threading.Event()

        self._setup_window()
        self._build_ui()
        self._init_app_async()

    # ------------------------------------------------------------------
    # 窗口与布局
    # ------------------------------------------------------------------

    def _setup_window(self) -> None:
        """配置主窗口属性"""
        self._root.title(self.APP_TITLE)
        self._root.minsize(600, self.MIN_HEIGHT)  # 减小最小宽度
        self._root.resizable(True, True)

        # 居中显示
        sw = self._root.winfo_screenwidth()
        sh = self._root.winfo_screenheight()
        x = (sw - self.MIN_WIDTH) // 2
        y = (sh - self.MIN_HEIGHT) // 2
        self._root.geometry(f"{self.MIN_WIDTH}x{self.MIN_HEIGHT}+{x}+{y}")

        self._root.protocol("WM_DELETE_WINDOW", self._on_close)

    def _build_ui(self) -> None:
        """构建界面布局"""
        # ---- 顶部工具栏 ----
        toolbar = tk.Frame(self._root, relief=tk.RAISED, bd=1, bg="#f0f0f0")
        toolbar.pack(side=tk.TOP, fill=tk.X, padx=4, pady=(4, 0))

        tk.Button(toolbar, text="📁 选择文件", width=12, command=self._select_files).pack(
            side=tk.LEFT, padx=4, pady=4
        )

        tk.Button(toolbar, text="📂 选择目录", width=12, command=self._select_directory).pack(
            side=tk.LEFT, padx=4, pady=4
        )

        # 输出格式
        tk.Label(toolbar, text="输出格式:", bg="#f0f0f0").pack(side=tk.LEFT, padx=(16, 2), pady=4)
        self._output_format = tk.StringVar(value="excel")
        ttk.Combobox(
            toolbar,
            textvariable=self._output_format,
            values=["excel", "csv", "json"],
            width=8,
            state="readonly",
        ).pack(side=tk.LEFT, pady=4)

        self._start_btn = tk.Button(
            toolbar,
            text="⏳ 初始化中...",
            width=14,
            command=self._start_processing,
            state=tk.DISABLED,
        )
        self._start_btn.pack(side=tk.RIGHT, padx=4, pady=4)

        # 汇总结果按钮
        self._open_result_btn = tk.Button(
            toolbar,
            text="📊 汇总结果",
            width=12,
            command=self._open_result,
            state=tk.DISABLED,
        )
        self._open_result_btn.pack(side=tk.RIGHT, padx=4, pady=4)

        # ---- 主体区域（左右分栏，支持鼠标拖动调整宽度）----
        main_pane = ttk.PanedWindow(self._root, orient=tk.HORIZONTAL)
        main_pane.pack(fill=tk.BOTH, expand=True, padx=4, pady=4)

        # 左侧：文件列表
        left_frame = tk.LabelFrame(main_pane, text="待处理文件", width=360)
        main_pane.add(left_frame)

        self._file_listbox = tk.Listbox(left_frame, selectmode=tk.EXTENDED, font=("Consolas", 9))
        left_scrollbar = tk.Scrollbar(
            left_frame, orient=tk.VERTICAL, command=self._file_listbox.yview
        )
        self._file_listbox.configure(yscrollcommand=left_scrollbar.set)
        left_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self._file_listbox.pack(fill=tk.BOTH, expand=True, padx=4, pady=4)

        self._file_count_label = tk.Label(left_frame, text="共 0 个文件", anchor="w")
        self._file_count_label.pack(fill=tk.X, padx=4, pady=(0, 4))

        # 右侧：日志输出
        right_frame = tk.LabelFrame(main_pane, text="运行日志")
        main_pane.add(right_frame)

        self._log_text = scrolledtext.ScrolledText(
            right_frame, font=("Consolas", 9), state=tk.DISABLED, wrap=tk.WORD
        )

        # 添加文本标签样式
        self._log_text.tag_config("time", background="#E0E0E0", foreground="#333333")
        self._log_text.tag_config("success", foreground="#006600", font=("Consolas", 9, "bold"))
        self._log_text.tag_config("complete", foreground="#0066CC", font=("Consolas", 9, "bold"))
        self._log_text.tag_config("error", foreground="#CC0000", font=("Consolas", 9, "bold"))
        self._log_text.tag_config("warning", foreground="#CC6600", font=("Consolas", 9, "bold"))
        self._log_text.tag_config("normal", foreground="#000000")

        self._log_text.pack(fill=tk.BOTH, expand=True, padx=4, pady=4)

        # ---- 底部状态栏 ----
        status_bar = tk.Frame(self._root, relief=tk.SUNKEN, bd=1)
        status_bar.pack(side=tk.BOTTOM, fill=tk.X)

        self._status_label = tk.Label(status_bar, text="就绪", anchor=tk.W, padx=6)
        self._status_label.pack(side=tk.LEFT, fill=tk.X, expand=True)

        self._progress = ttk.Progressbar(status_bar, mode="determinate", length=200)
        self._progress.pack(side=tk.RIGHT, padx=6, pady=2)

    # ------------------------------------------------------------------
    # 应用核心初始化（异步，不阻塞 UI）
    # ------------------------------------------------------------------

    def _init_app_async(self) -> None:
        """在后台线程初始化应用，避免阻塞 UI 启动"""

        def _init():
            try:
                self._log("🔄 正在加载系统组件，请耐心等候...")
                self._set_status("正在初始化...")

                # 初始化坐标优化器
                from src.utils.coordinate_optimizer import CoordinateOptimizer

                coordinate_optimizer = CoordinateOptimizer(threshold=2)

                # 初始化 PDF 提取器
                self._log("🔄 正在初始化 PDF 提取器...")
                from src.core.pdf import PDFExtractor

                self._pdf_extractor = PDFExtractor(
                    coordinate_optimizer=coordinate_optimizer,
                    cache_manager=cache_manager,
                )

                # 初始化发票信息提取器
                self._log("🔄 正在初始化发票信息提取器...")
                from src.core.invoice import InvoiceExtractor

                self._invoice_extractor = InvoiceExtractor()

                # 注册到依赖注入容器（供其他模块使用）
                from src.core.interfaces.pdf_extractor import IPDFExtractor
                from src.core.interfaces.invoice_extractor import IInvoiceExtractor
                from src.core.di.container import container

                container.register(IPDFExtractor, self._pdf_extractor)
                container.register(IInvoiceExtractor, self._invoice_extractor)

                # 不再创建固定的输出目录，而是使用发票文件所在目录
                self._output_dir = None  # 使用发票文件所在目录

                # 获取全局cache_manager的缓存目录
                self._cache_dir = cache_manager.cache_dir
                if not os.path.exists(self._cache_dir):
                    ensure_directory(self._cache_dir)

                # 初始化导出服务
                self._exporter = ExcelExporter(output_dir=self._output_dir)

                # 自动清理缓存
                self._log("🧹 正在清理缓存...")
                cache_manager.clear()
                self._log("✅ 缓存清理完成")

                self._log("✅ 系统初始化完成，可以开始识别。")
                self._set_status("就绪")
                # 初始化成功后启用按钮
                self._root.after(0, self._on_init_success)
            except Exception as e:
                logger.exception("系统初始化异常")
                err_msg = str(e)
                self._log(f"❌ 系统初始化失败: {err_msg}", level="error")
                self._set_status(f"初始化失败: {err_msg}")
                # 初始化失败后更新按钮状态
                self._root.after(0, lambda: self._on_init_failed(err_msg))

        threading.Thread(target=_init, daemon=True, name="app-init").start()

    def _on_init_success(self) -> None:
        """初始化成功，启用开始识别按钮"""
        self._start_btn.config(text="▶ 开始识别", width=12, state=tk.NORMAL)

    def _on_init_failed(self, err_msg: str) -> None:
        """初始化失败，更新按钮提示"""
        self._start_btn.config(
            text="⚠ 初始化失败", width=14, bg="#FF5722", fg="white", state=tk.NORMAL
        )
        # 点击失败按钮时弹出详细错误
        self._start_btn.config(
            command=lambda: messagebox.showerror(
                "初始化失败",
                f"系统初始化失败，无法识别。\n\n错误信息：\n{err_msg}\n\n"
                "常见原因：\n"
                "1. 缺少必要的依赖库\n\n"
                "请查看右侧日志了解详情，或重启程序重试。",
            )
        )

    # ------------------------------------------------------------------
    # 文件操作
    # ------------------------------------------------------------------

    def _select_files(self) -> None:
        """选择文件"""
        filetypes = [
            ("PDF文件", "*.pdf"),
            ("所有文件", "*.*"),
        ]
        paths = filedialog.askopenfilenames(title="选择PDF发票文件", filetypes=filetypes)
        if paths:
            # 先清空列表，再添加新文件
            self._clear_files()
            self._add_files(list(paths))

    def _select_directory(self) -> None:
        """选择目录"""
        directory = filedialog.askdirectory(title="选择PDF发票目录")
        if not directory:
            return
        files = get_file_list(directory, [".pdf"])
        if files:
            # 先清空列表，再添加新文件
            self._clear_files()
            self._add_files(files)
            self._log(f"从目录 {directory} 添加了 {len(files)} 个文件")
        else:
            messagebox.showinfo("提示", "所选目录中没有PDF文件。")

    def _add_files(self, paths: List[str]) -> None:
        """添加文件到列表（去重）"""
        existing = set(self._selected_files)
        new_files = [p for p in paths if p not in existing]
        self._selected_files.extend(new_files)
        for f in new_files:
            self._file_listbox.insert(tk.END, os.path.basename(f))
        self._update_file_count()
        if new_files:
            self._log(
                f"已添加 {len(new_files)} 个文件（已过滤 {len(paths) - len(new_files)} 个重复项）"
            )

    def _clear_files(self) -> None:
        """清空文件列表"""
        self._selected_files.clear()
        self._file_listbox.delete(0, tk.END)
        self._update_file_count()
        self._log("🗑 已清空文件列表")

    def _clear_cache(self) -> None:
        """清理缓存（直接执行，不弹窗确认）"""
        try:
            self._log("🧹 正在清理缓存...")
            success = cache_manager.clear()
            if success:
                self._log("✅ 缓存清理完成")
            else:
                self._log("❌ 缓存清理失败", level="error")
        except Exception as e:
            logger.error(f"清理缓存失败: {e}")
            self._log(f"❌ 清理缓存失败: {e}", level="error")

    def _update_file_count(self) -> None:
        self._file_count_label.config(text=f"共 {len(self._selected_files)} 个文件")

    # ------------------------------------------------------------------
    # 识别处理
    # ------------------------------------------------------------------

    # ------------------------------------------------------------------
    # 单文件处理（线程工作单元）—— 纯计算，绝不写文件
    # ------------------------------------------------------------------

    def _extract_text_blocks(self, file_path: str) -> Dict[str, Any]:
        """提取PDF文本块并处理

        Args:
            file_path: PDF文件路径

        Returns:
            包含文本块处理结果的字典
        """
        text_blocks, original_table_cell_count, filtered_table_cell_count, retry_count = (
            self._pdf_extractor.extract_text_blocks(file_path)
        )

        # 计算各类型文本块数量
        table_cell_count = filtered_table_cell_count  # 使用过滤后的数量
        text_combine_count = len([b for b in text_blocks if b.get("type") == "text_combine"])
        text_count = len([b for b in text_blocks if b.get("type") == "text"])

        # 只保留保留 text_combine 和 table_cell 类型（过滤 "text" 兜底类型）
        text_blocks = [b for b in text_blocks if b.get("type") in ("text_combine", "table_cell")]

        # 分离
        table_cells_raw = [b for b in text_blocks if b.get("type") == "table_cell"]
        text_combine_blocks = [b for b in text_blocks if b.get("type") == "text_combine"]

        # 按页、y0、x0 排序单元格（保证稳定顺序）
        sorted_cells = sorted(
            table_cells_raw,
            key=lambda b: (b.get("page", 1), b.get("y0", 0), b.get("x0", 0)),
        )

        # 拼接 text_combine 文本
        combined_text: str = self._pdf_extractor.concatenate_text(text_combine_blocks)

        return {
            "text_blocks": text_blocks,
            "sorted_cells": sorted_cells,
            "combined_text": combined_text,
            "original_table_cell_count": original_table_cell_count,
            "table_cell_count": table_cell_count,
            "text_combine_count": text_combine_count,
            "text_count": text_count,
            "retry_count": retry_count,
        }

    def _process_single_file(self, file_path: str, file_index: int) -> Dict[str, Any]:
        """处理单个 PDF 文件，返回结构化结果字典。

        该方法在工作线程中调用，**只做计算，不写任何共享文件**。
        所有输出通过返回值传递给主线程，由主线程统一写入。

        Returns:
            包含以下键的字典：
            - file_index : 原始文件顺序索引，用于主线程排序
            - file_name  : 文件名（不含路径）
            - ok         : True 表示成功，False 表示失败
            - result_row : 字段提取结果行（dict，含 cell_id 列）
        """
        file_name = os.path.basename(file_path)
        try:
            # ── PDF 文本块提取 ─────────────────────────────────────
            extract_result = self._extract_text_blocks(file_path)
            sorted_cells = extract_result["sorted_cells"]
            combined_text = extract_result["combined_text"]

            # ── 字段提取 ──────────────────────────────────
            full_text_blocks: List[Dict[str, Any]] = []
            if combined_text:
                full_text_blocks.append({"type": "text_combine", "text": combined_text})
            full_text_blocks.extend(
                {
                    "type": "table_cell",
                    "text": c.get("text", ""),
                    "cell_id": c.get("cell_id", ""),
                    "cell_bbox": c.get("cell_bbox"),
                    "text_bbox": c.get("text_bbox"),
                    "row": c.get("row", 0),
                    "col": c.get("col", 0),
                    "x0": c.get("x0", 0),
                    "y0": c.get("y0", 0),
                    "x1": c.get("x1", 0),
                    "y1": c.get("y1", 0),
                }
                for c in sorted_cells
            )

            # 传递 PDF 路径用于二维码识别
            key_fields = self._invoice_extractor.extract_key_fields_from_blocks(
                full_text_blocks, pdf_path=file_path
            )
            invoice_type = self._invoice_extractor.extract_invoice_type_from_blocks(
                full_text_blocks
            )

            result_row: Dict[str, Any] = {
                "文件名": file_name,
                "发票单元格数量": len(sorted_cells),
                "发票类型": invoice_type,
                "text_combine": combined_text,
                **key_fields,
            }
            # 将 cell_id 列合并到 result_row（如 1A, 2B 等）
            for cell in sorted_cells:
                cell_id = cell.get("cell_id", "")
                if cell_id:
                    result_row[cell_id] = cell.get("text", "")

            return {
                "file_index": file_index,
                "file_name": file_name,
                "ok": True,
                "result_row": result_row,
            }

        except Exception as exc:
            logger.error(f"处理文件 {file_name} 失败: {exc}", exc_info=True)
            return {
                "file_index": file_index,
                "file_name": file_name,
                "ok": False,
                "result_row": {"文件名": file_name, "错误": str(exc)},
            }

    # ------------------------------------------------------------------
    # 识别处理
    # ------------------------------------------------------------------

    def _start_processing(self) -> None:
        """开始识别"""
        if not self._validate_processing_start():
            return

        self._prepare_processing()
        output_format = self._output_format.get()
        file_paths = list(self._selected_files)

        def _run() -> None:
            """
            后台线程：串行处理文件
            """
            raw_results = self._process_files(file_paths)
            if raw_results is None:
                return

            self._finalize_processing(raw_results, file_paths, output_format)

        threading.Thread(target=_run, daemon=True, name="process-coordinator").start()

    def _validate_processing_start(self) -> bool:
        """验证处理开始条件"""
        if self._processing:
            return False
        if not self._selected_files:
            messagebox.showwarning("提示", "请先选择要识别的文件。")
            return False
        return True

    def _prepare_processing(self) -> None:
        """准备处理环境"""
        # 清空缓存
        self._log("🧹 正在清空缓存...")
        try:
            cache_manager.clear()
            self._log("✅ 缓存清空完成")
        except Exception as e:
            logger.error(f"清空缓存失败: {e}")
            self._log(f"❌ 清空缓存失败: {e}", level="error")

        # 设置处理状态
        self._processing = True
        self._cancel_event.clear()
        self._start_btn.config(state=tk.DISABLED)
        self._progress["value"] = 0
        self._progress["maximum"] = len(self._selected_files)
        self._log(
            f"开始处理 {len(self._selected_files)} 个文件，输出格式: {self._output_format.get()}"
        )

    def _process_files(self, file_paths: List[str]) -> Optional[List[Dict[str, Any]]]:
        """处理文件并返回结果"""
        raw_results: List[Dict[str, Any]] = []

        try:
            # 串行处理每个文件
            for idx, file_path in enumerate(file_paths):
                if self._cancel_event.is_set():
                    self._root.after(
                        0,
                        lambda: self._on_complete(
                            False,
                            "",
                            {
                                "total": len(file_paths),
                                "success": 0,
                                "failed": 0,
                                "error": "用户取消",
                            },
                        ),
                    )
                    return None

                # 调用处理方法
                item_result = self._process_single_file(file_path, idx)
                raw_results.append(item_result)

                # 更新进度
                current = idx + 1
                total = len(file_paths)
                fname = item_result["file_name"]
                self._root.after(
                    0,
                    lambda c=current, t=total, n=fname: self._on_progress(c, t, n),
                )

        except Exception as e:
            logger.exception("处理阶段发生异常")
            error_msg = str(e)
            self._root.after(0, lambda msg=error_msg: self._on_error(msg))
            return None

        return raw_results

    def _finalize_processing(
        self, raw_results: List[Dict[str, Any]], file_paths: List[str], output_format: str
    ) -> None:
        """完成处理并导出结果"""
        # 按原始顺序排序（保证输出与输入文件列表顺序完全一致）
        raw_results.sort(key=lambda r: r["file_index"])

        results: List[Dict[str, Any]] = [r["result_row"] for r in raw_results]
        success_count = sum(1 for r in raw_results if r["ok"])
        failed_count = len(raw_results) - success_count

        # 导出文件
        try:
            # 获取第一个文件的路径作为输出目录参考
            if file_paths:
                invoice_file_path = file_paths[0]
            else:
                invoice_file_path = None

            output_file = self._exporter.export_results(
                results=results,
                output_format=output_format,
                invoice_file_path=invoice_file_path,
            )
        except Exception as e:
            logger.exception("写入文件阶段发生异常")
            error_msg = str(e)
            self._root.after(0, lambda msg=error_msg: self._on_error(msg))
            return

        # 完成处理
        stats = {
            "total": len(file_paths),
            "success": success_count,
            "failed": failed_count,
            "output_path": output_file,
        }
        self._root.after(0, lambda: self._on_complete(True, output_file, stats))

    # ------------------------------------------------------------------
    # cell_id 工具方法（格式：{row数字}{col字母}，如 1A / 2B / 1AA）
    # ------------------------------------------------------------------

    @staticmethod
    def _parse_cell_id(cell_id: str):
        """解析 cell_id，返回 (row: int, col: int) 或 None（解析失败时）。

        cell_id 格式：行号（纯数字）+ 列字母（A-Z / AA-ZZ...），例如 1A、2B、1AA。
        列字母转整数规则与 Excel 列名相同（A=0, B=1, ..., Z=25, AA=26 ...）。
        """
        import re as _re

        m = _re.fullmatch(r"(\d+)([A-Z]+)", cell_id)
        if not m:
            return None
        row = int(m.group(1)) - 1  # 转为 0-based
        col_str = m.group(2)
        col = 0
        for ch in col_str:
            col = col * 26 + (ord(ch) - ord("A") + 1)
        col -= 1  # 转为 0-based
        return row, col

    @staticmethod
    def _make_cell_id(row: int, col: int) -> str:
        """由 0-based row/col 生成 cell_id（格式与 pdf_extractor 保持一致）。"""
        row_number = row + 1
        col_letter = ""
        temp_col = col
        while temp_col >= 0:
            col_letter = chr(65 + temp_col % 26) + col_letter
            temp_col = temp_col // 26 - 1
            if temp_col < 0:
                break
        return f"{row_number}{col_letter}"

    def _on_progress(self, current: int, total: int, file_name: str) -> None:
        """在主线程中直接更新进度（调用方已通过 after(0,...) 保证在主线程，无需再次调度）"""
        self._progress["value"] = current
        self._set_status(f"处理中 {current}/{total}: {file_name}")
        self._log(f"  [{current}/{total}] {file_name} ✓")

    def _open_result(self) -> None:
        """打开识别结果文件"""
        if hasattr(self, "_last_output_path") and self._last_output_path:
            try:
                os.startfile(self._last_output_path)
                self._log(f"打开识别结果文件: {self._last_output_path}")
            except Exception as e:
                logger.error(f"打开识别结果文件失败: {e}")
                messagebox.showerror("错误", f"打开识别结果文件失败: {str(e)}")
        else:
            messagebox.showinfo("提示", "还没有识别结果，请先执行识别操作")

    def _on_complete(self, success: bool, output_path: str, stats: dict) -> None:
        self._processing = False
        self._start_btn.config(state=tk.NORMAL)
        self._progress["value"] = self._progress["maximum"]

        total = stats.get("total", len(self._selected_files))
        suc = stats.get("success", 0)
        fail = stats.get("failed", 0)

        if success:
            self._log(f"✅ 处理完成！成功: {suc}，失败: {fail}，输出: {output_path}")
            self._set_status(f"完成 - 成功 {suc}/{total}")
            if output_path and os.path.exists(output_path):
                # 存储输出路径并启用汇总结果按钮
                self._last_output_path = output_path
                self._open_result_btn.config(state=tk.NORMAL)

                # 记录完成信息到日志
                self._log("📊 识别完成！请点击'汇总结果'按钮查看输出文件")
        else:
            err = stats.get("error", "未知错误")
            self._log(f"❌ 处理失败: {err}")
            self._set_status(f"失败 - {err[:60]}")
            messagebox.showerror("处理失败", f"处理失败！\n{err}")

    def _on_error(self, error_msg: str) -> None:
        self._processing = False
        self._start_btn.config(state=tk.NORMAL)
        self._log(f"❌ 发生异常: {error_msg}", level="error")
        self._set_status(f"异常: {error_msg[:60]}")
        messagebox.showerror("异常", f"处理时发生异常:\n{error_msg}")

    # ------------------------------------------------------------------
    # 辅助方法
    # ------------------------------------------------------------------

    def _log(self, message: str, level: str = "info") -> None:
        """线程安全地向日志区追加消息"""
        ts = datetime.datetime.now().strftime("%H:%M:%S")

        def _append():
            self._log_text.config(state=tk.NORMAL)

            # 插入时间戳（带底色）
            self._log_text.insert(tk.END, "[", "time")
            self._log_text.insert(tk.END, ts, "time")
            self._log_text.insert(tk.END, "] ", "time")

            # 根据消息内容设置不同的样式
            if "✅ 处理完成！" in message or "成功:" in message:
                # 处理完成消息
                self._log_text.insert(tk.END, message, "success")
            elif "📊 识别完成！" in message:
                # 识别完成消息
                self._log_text.insert(tk.END, message, "complete")
            elif "❌" in message or level == "error":
                # 错误消息
                self._log_text.insert(tk.END, message, "error")
            elif "⚠️" in message or level == "warning":
                # 警告消息
                self._log_text.insert(tk.END, message, "warning")
            else:
                # 普通消息
                self._log_text.insert(tk.END, message, "normal")

            self._log_text.insert(tk.END, "\n")
            self._log_text.see(tk.END)
            self._log_text.config(state=tk.DISABLED)

        # 如果在主线程则直接执行，否则通过 after 调度
        try:
            self._root.after(0, _append)
        except Exception as e:
            logger.warning(f"日志UI调度失败: {e}")

        if level == "error":
            logger.error(message)
        else:
            logger.info(message)

    def _set_status(self, text: str) -> None:
        """更新状态栏（线程安全）"""
        self._root.after(0, lambda: self._status_label.config(text=text))

    def _on_close(self) -> None:
        """关闭窗口时清理资源"""
        if self._processing:
            if not messagebox.askyesno("确认", "正在处理文件，确定要退出吗？"):
                return
        self._root.destroy()


def main():
    """启动 GUI 应用程序入口"""
    import sys
    
    # 设置异常处理器，捕获所有未处理的异常
    def excepthook(exctype, value, traceback):
        logger.error(f"未处理的异常：{exctype.__name__}: {value}", exc_info=(exctype, value, traceback))
    sys.excepthook = excepthook
    
    # 创建 Tk 实例
    root = tk.Tk()
    
    # 设置窗口标题
    root.title(f"发票 OCR 识别系统 v{__version__}")
    
    app = InvoiceOCRApp(root)  # noqa: F841 - 需要保持引用避免垃圾回收
    root.mainloop()


if __name__ == "__main__":
    main()
