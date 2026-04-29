"""性能监控模块"""

import time
import logging
from functools import wraps
from typing import Callable, Any, Dict

# 配置日志
logger = logging.getLogger(__name__)


class PerformanceMonitor:
    """性能监控器"""

    def __init__(self):
        """初始化性能监控器"""
        self._metrics: Dict[str, Dict[str, Any]] = {}
        logger.info("性能监控器初始化完成")

    def track_time(self, func: Callable) -> Callable:
        """跟踪函数执行时间的装饰器

        Args:
            func: 要跟踪的函数

        Returns:
            装饰后的函数
        """

        @wraps(func)
        def wrapper(*args, **kwargs):
            start_time = time.time()
            success = False
            try:
                result = func(*args, **kwargs)
                success = True
                return result
            finally:
                end_time = time.time()
                execution_time = end_time - start_time
                func_name = func.__qualname__

                # 记录性能数据（成功/失败分开统计，避免异常耗时污染正常指标）
                if func_name not in self._metrics:
                    self._metrics[func_name] = {
                        "count": 0,
                        "error_count": 0,
                        "total_time": 0,
                        "min_time": float("inf"),
                        "max_time": 0,
                    }

                metric = self._metrics[func_name]
                if success:
                    metric["count"] += 1
                    metric["total_time"] += execution_time
                    metric["min_time"] = min(metric["min_time"], execution_time)
                    metric["max_time"] = max(metric["max_time"], execution_time)
                else:
                    metric["error_count"] += 1

                # 记录日志
                status = "成功" if success else "失败"
                logger.info(f"函数 {func_name} 执行时间: {execution_time:.4f} 秒 [{status}]")

        return wrapper

    def get_metrics(self) -> Dict[str, Dict[str, Any]]:
        """获取性能指标

        Returns:
            性能指标字典
        """
        return self._metrics

    def clear(self):
        """清除性能指标"""
        self._metrics.clear()
        logger.info("性能指标已清除")

    def print_metrics(self):
        """打印性能指标"""
        logger.info("===== 性能指标报告 =====")
        for func_name, metric in self._metrics.items():
            count = metric.get("count", 0)
            error_count = metric.get("error_count", 0)
            logger.info(f"函数: {func_name}")
            logger.info(f"  成功次数: {count}  失败次数: {error_count}")
            if count > 0:
                avg_time = metric["total_time"] / count
                logger.info(f"  总执行时间(成功): {metric['total_time']:.4f} 秒")
                logger.info(f"  平均执行时间: {avg_time:.4f} 秒")
                logger.info(f"  最小执行时间: {metric['min_time']:.4f} 秒")
                logger.info(f"  最大执行时间: {metric['max_time']:.4f} 秒")
        logger.info("========================")


# 创建全局性能监控器实例
performance_monitor = PerformanceMonitor()


# 便捷装饰器
def track_performance(func: Callable) -> Callable:
    """跟踪函数执行时间的装饰器

    Args:
        func: 要跟踪的函数

    Returns:
        装饰后的函数
    """
    return performance_monitor.track_time(func)
