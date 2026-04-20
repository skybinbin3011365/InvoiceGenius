# 票智汇项目长期记忆

## 项目概况
- 项目名：票智汇（InvoiceOCR）
- 路径：e:/Python/Python3.12/my_python_project/票智汇
- 技术栈：PyMuPDF(fitz) + pandas + openpyxl + tkinter，Python 3.10+，poetry 管理
- 核心功能：从 PDF 电子发票（增值税专用/普通/电子发票等）批量提取结构化字段，导出 Excel/CSV/JSON
- **坐标系统**：所有坐标统一使用像素（96 DPI），转换系数 `PT_TO_PX = 96/72 ≈ 1.3333`，常量定义于 `pdf_extractor.py` 顶部

## 架构分层
| 层次 | 路径 | 关键文件 |
|------|------|----------|
| 入口 | 根目录 | run.py / run_gui.py / cli.py |
| 表现层 | src/presentation/ | gui.py（tkinter，InvoiceOCRApp） |
| 核心层 | src/core/ | pdf_extractor.py / extractor.py / container.py |
| 接口层 | src/core/interfaces/ | IPDFExtractor / IInvoiceExtractor / ICacheManager |
| 工具层 | src/utils/ | cache_manager / coordinate_optimizer / parallel_processor / performance_monitor |
| 配置层 | src/config/ | settings.py（pydantic-settings）/ constants.py |
| 服务层 | src/services/ | excel_exporter.py |

## 核心处理流程
```
PDF 文件
  → PDFExtractor.extract_text_blocks()
      → PyMuPDF find_tables()（多策略：lines_strict → lines → text → get_drawings 兜底）
      → _process_table_cells()（type=table_cell，坐标统一为像素px）
      → _extract_text_above_table()（type=text_combine）
      → CoordinateOptimizer.optimize_coordinates()
      → 密码区过滤
      → 缓存（JSON 文件 + 内存 CacheManager）
  → InvoiceExtractor.extract_key_fields_from_blocks()
      → _extract_from_concatenated_text()（发票类型/号码/代码/日期）
      → _extract_from_table_cells()（新架构：格式检测 + 策略分发）
          → 通用提取：_extract_party_from_cells()（购买方/销售方）
          → 通用提取：_extract_remark_from_cells()（备注）
          → _detect_invoice_layout() → merged / multi_column / multi_row_total
          → merged: _extract_from_merged_2a() + _extract_total_from_standard()
          → multi_column: _extract_from_multi_column() + _extract_total_from_standard()
          → multi_row_total: _extract_from_multi_row_total()
          → 旧格式兜底：发票代码/日期从 text_combine
  → 生成 invoice_results.xlsx/csv/json（含 cell_id 列如 1A, 2B 等）
```

## 发票表格布局格式（_detect_invoice_layout）
- **merged**: 新版电子发票（大多数），2A 是单列合并单元格（表头+明细+合计）
- **multi_column**: 旧版通行费发票，项目行分散为多列（2A~2H，cell_count=15）
- **multi_row_total**: 新版通行费(ETC)，价税合计分散在 3B+3C+3D（cell_count=10~11）

## 全量测试基线（2026-04-19）
74 个 PDF 全量测试通过率（关键核心字段全部 100%）：
- 发票类型 74/74、发票号码 74/74
- 购买方名称/税号 74/74、销售方名称/税号 74/74
- 项目名称 74/74、金额 74/74、税率 74/74、税额 74/74
- 价税合计大写/小写 74/74
- 发票代码 5/74（新格式电子发票无发票代码，正常）
- 开票日期 70/74（4 个旧格式文件缺失）
- 备注 3/74（大部分发票 PDF 备注区域无文本）

## OCR 乱码处理经验
- `电⼦发票` 中的 `⼦` 是 U+2F26（康熙部首"子"），需 replace('\u2f26', '子')
- `电?发票` 中的 `?` 是 U+003F（半角问号），需 replace('?', '子')
- 两种乱码都在 `_extract_invoice_type` 的备选正则中处理

## 已知技术债务（2026-04-17 全部修复完毕）
~~1. 表格单元格数量上限硬编码为 18（pdf_extractor.py:458），可能影响复杂发票~~
   → 已改为 settings.table_cell_max_count（默认 0 = 不限）
~~2. ExcelExporter 服务类存在但 GUI 未使用，逻辑内联在 gui.py 中，职责混乱~~
   → 已重构 ExcelExporter，GUI 统一走服务层
~~3. constants.py 和 extractor.py 中正则表达式重复定义，存在不一致风险~~
   → 已统一，constants.py 与 extractor.py 正则完全一致
~~4. GUI 中 extract_invoice_type_from_blocks 只传入了 table_cells 而非完整 text_blocks，发票类型识别可能失效~~
   → 已修复，GUI 现在传入 full_text_blocks（含 text_combine）
~~5. 根目录下有大量测试脚本散落（test_*.py），未统一到 tests/ 目录~~
   → 17 个脚本已移入 tests/debug_scripts/，附 README.md

## 用户偏好与习惯
- 使用中文沟通，偏好 GUI 而非命令行
- 调试时要求输出边界框坐标，以便手动验证
- 对 OCR 文本顺序保持有严格要求，逻辑破坏顺序会要求回滚
- 工作风格追求自主运行，不喜逐步确认

## 数据目录说明
- cache/：PDF 提取的 JSON 缓存（坐标为像素px，2026-04-17 统一更新）
- debug/：调试中间文件（75 个 JSON）
- Fapiao/：测试用 PDF 发票（75 个）
- outputs/：导出结果（xlsx/csv）

## 重要实现约束
- **table_cell 的 row/col 字段不可省略**：`_extract_from_table_cells` 依赖 `row`/`col` 定位购买方/销售方的相邻单元格（通过 `cols.get(col + 1)`）。GUI 构造 `full_text_blocks` 时必须保留这两个字段，否则购买方/销售方/金额/税率/税额全部提取失败（2026-04-19 踩坑）

## 未来规划
- （已完成）invoicetext.xlsx 中间文件已合并到最终输出，cell_id 列直接包含在 invoice_results 中
