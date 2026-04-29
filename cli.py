"""命令行接口"""

import os
import argparse
import logging
from typing import List

from src.core import PDFExtractor, InvoiceExtractor
from src.utils import CoordinateOptimizer
from src.services import ExcelExporter

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def process_single_pdf(pdf_path: str, threshold: int = 2) -> dict:
    """处理单个PDF文件

    Args:
        pdf_path: PDF文件路径
        threshold: 坐标阈值

    Returns:
        处理结果
    """
    logger.info(f"开始处理PDF文件: {pdf_path}")

    # 初始化组件
    coordinate_optimizer = CoordinateOptimizer(threshold=threshold)
    pdf_extractor = PDFExtractor(
        threshold=threshold,
        coordinate_optimizer=coordinate_optimizer
    )
    invoice_extractor = InvoiceExtractor()

    # 提取文本块（返回 4 元组：text_blocks, original_count, filtered_count, retry_count）
    text_blocks, orig_count, filtered_count, retry_count = pdf_extractor.extract_text_blocks(pdf_path)
    logger.info(f"提取到 {len(text_blocks)} 个文本块（原始={orig_count}，过滤后={filtered_count}，重试={retry_count}）")

    # 计算表格单元格数量
    table_cell_count = sum(1 for block in text_blocks if block.get('type') == 'table_cell')
    logger.info(f"表格单元格数量: {table_cell_count}")

    # 拼接文本
    concatenated_text = pdf_extractor.concatenate_text(text_blocks)
    logger.info("文本拼接完成")

    # 提取关键字段
    key_fields = invoice_extractor.extract_key_fields(concatenated_text, text_blocks)
    logger.info("关键字段提取完成")

    # 提取发票类型
    invoice_type = invoice_extractor.extract_invoice_type(concatenated_text)
    logger.info(f"发票类型: {invoice_type}")

    # 提取文本块摘要
    text_blocks_summary = invoice_extractor.extract_text_blocks_summary(text_blocks)
    logger.info("文本块摘要提取完成")

    # 构建结果
    result = {
        'filename': os.path.basename(pdf_path),
        'text_summary': concatenated_text,
        'table_cell_count': table_cell_count,
        'invoice_type': invoice_type,
        **key_fields,
        **text_blocks_summary
    }

    # 项目名称文本块
    for block in text_blocks:
        if '项目' in block['text'] or '商品' in block['text']:
            result['项目名称文本块'] = block['text']
            break

    logger.info(f"PDF文件处理完成: {pdf_path}")
    return result


def process_folder(folder_path: str, threshold: int = 2) -> List[dict]:
    """处理文件夹中的所有PDF文件

    Args:
        folder_path: 文件夹路径
        threshold: 坐标阈值

    Returns:
        处理结果列表
    """
    logger.info(f"开始处理文件夹: {folder_path}")

    results = []
    # 遍历文件夹中的所有PDF文件
    for filename in os.listdir(folder_path):
        if filename.lower().endswith('.pdf'):
            pdf_path = os.path.join(folder_path, filename)
            try:
                result = process_single_pdf(pdf_path, threshold)
                results.append(result)
            except Exception as e:
                logger.error(f"处理文件 {pdf_path} 时出错: {e}")
                # 继续处理其他文件
                continue

    logger.info(f"文件夹处理完成，共处理 {len(results)} 个PDF文件")
    return results


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='发票OCR系统 - 提取发票信息并导出到Excel')
    parser.add_argument('input', help='输入PDF文件路径或文件夹路径')
    parser.add_argument('--output', '-o', default='invoice_results.xlsx', help='输出Excel文件名')
    parser.add_argument('--threshold', '-t', type=int, default=2, help='坐标阈值，用于判断文本块是否属于同一行')

    args = parser.parse_args()

    # 处理输入
    input_path = args.input
    if os.path.isfile(input_path):
        # 处理单个文件
        results = [process_single_pdf(input_path, args.threshold)]
    elif os.path.isdir(input_path):
        # 处理文件夹
        results = process_folder(input_path, args.threshold)
    else:
        logger.error(f"输入路径不存在: {input_path}")
        return

    # 导出到Excel
    if results:
        excel_exporter = ExcelExporter()
        output_path = excel_exporter.export_invoice_results(results, args.output)
        logger.info(f"结果已导出到: {output_path}")
    else:
        logger.warning("没有处理任何PDF文件")


if __name__ == '__main__':
    main()
