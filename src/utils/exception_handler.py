"""异常处理模块"""

import logging
import traceback
from typing import Optional, Callable, Any

logger = logging.getLogger(__name__)


class InvoiceOCRError(Exception):
    """发票OCR系统异常基类

    所有发票OCR相关异常的父类，用于统一异常处理。
    """
    pass


class PDFExtractionError(InvoiceOCRError):
    """PDF提取异常

    当PDF文本提取失败时抛出。

    可能的原因:
    - 文件损坏或非PDF格式
    - PDF加密需要密码
    - 文件权限不足
    - PDF页面为空或无法读取
    """
    pass


class CoordinateOptimizationError(InvoiceOCRError):
    """坐标优化异常

    当文本块坐标优化失败时抛出。

    可能的原因:
    - 坐标数据格式错误
    - 优化算法参数无效
    - 内存不足
    """
    pass


class InvoiceExtractionError(InvoiceOCRError):
    """发票信息提取异常

    当发票关键字段提取失败时抛出。

    可能的原因:
    - PDF结构不符合预期格式
    - 正则表达式匹配失败
    - 表格单元格数据缺失
    """
    pass


class ExcelExportError(InvoiceOCRError):
    """Excel导出异常

    当结果导出到Excel文件失败时抛出。

    可能的原因:
    - 文件被其他程序占用（如Excel）
    - 磁盘空间不足
    - 文件路径无效或无写入权限
    - 数据格式错误无法序列化
    """
    pass


def handle_exception(func: Callable) -> Callable:
    """异常处理装饰器

    Args:
        func: 被装饰的函数

    Returns:
        装饰后的函数
    """

    def wrapper(*args, **kwargs) -> Any:
        try:
            return func(*args, **kwargs)
        except Exception as e:
            logger.error(f"函数 {func.__name__} 执行失败: {e}")
            logger.error(traceback.format_exc())
            # 重新抛出异常，让调用者可以处理
            raise

    return wrapper


def safe_execute(func: Callable, *args, **kwargs) -> Optional[Any]:
    """安全执行函数，捕获并处理异常

    Args:
        func: 要执行的函数
        *args: 函数参数
        **kwargs: 函数关键字参数

    Returns:
        函数执行结果，失败返回None
    """
    try:
        return func(*args, **kwargs)
    except Exception as e:
        logger.error(f"执行函数 {func.__name__} 时出错: {e}")
        logger.error(traceback.format_exc())
        return None
