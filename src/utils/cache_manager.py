"""缓存管理模块"""

import os
import json
import time
import threading
import logging
from pathlib import Path
from typing import Optional, Dict, Any

from src.config import settings_manager
from src.core.interfaces.cache_manager import ICacheManager
from src.utils.helpers import ensure_directory, calculate_file_hash

logger = logging.getLogger(__name__)


class CacheManager(ICacheManager):
    """缓存管理器（线程安全）"""

    def __init__(self, cache_dir: Optional[str] = None):
        """初始化缓存管理器

        Args:
            cache_dir: 缓存目录路径
        """
        # 如果没有指定缓存目录，使用系统temp目录
        if cache_dir is None:
            import tempfile

            cache_dir = os.path.join(tempfile.gettempdir(), "票智汇_cache")

        self.cache_dir = cache_dir or settings_manager.get("cache_dir", "cache")
        self.max_size = settings_manager.get("cache_max_size", 100)  # MB
        self.expire_days = settings_manager.get("cache_expire_days", 7)
        # 用于保护 set / clear / _check_cache_size 并发访问
        self._lock = threading.Lock()

        # 确保缓存目录存在
        self._ensure_cache_dir()

        # 清理过期缓存（非致命操作，失败不影响正常使用）
        try:
            self._clean_expired_cache()
        except Exception as e:
            logger.warning(f"初始化时清理过期缓存失败，已跳过: {e}")

        # 检查缓存大小（非致命操作，失败不影响正常使用）
        try:
            self._check_cache_size()
        except Exception as e:
            logger.warning(f"初始化时检查缓存大小失败，已跳过: {e}")

    def _ensure_cache_dir(self) -> None:
        """确保缓存目录存在"""
        try:
            if ensure_directory(self.cache_dir):
                logger.info(f"缓存目录: {self.cache_dir}")
        except Exception as e:
            logger.error(f"创建缓存目录失败: {e}")

    def get_cache_path(self, key: str) -> str:
        """获取缓存文件路径（安全处理，防止路径遍历）

        Args:
            key: 缓存键

        Returns:
            缓存文件路径
        """
        # 使用文件的绝对路径生成唯一的缓存键，避免不同路径下相同文件名的文件被缓存覆盖
        # 获取文件的绝对路径
        abs_path = os.path.abspath(key)
        # 对绝对路径进行哈希处理，生成唯一的缓存文件名
        hash_key = calculate_file_hash(abs_path, is_string=True)
        # 保留原始文件名作为前缀，便于调试（安全处理，只取文件名部分）
        original_name = Path(key).name
        cache_filename = f"{original_name}_{hash_key}.json"
        # 确保最终路径在缓存目录内
        cache_path = os.path.abspath(os.path.join(self.cache_dir, cache_filename))
        # 双重验证路径在缓存目录内
        if not cache_path.startswith(os.path.abspath(self.cache_dir) + os.sep):
            raise ValueError(f"非法的缓存路径: {cache_path}")
        return cache_path

    def get(self, key: str) -> Optional[Dict[str, Any]]:
        """获取缓存

        Args:
            key: 缓存键

        Returns:
            缓存数据，如果不存在或已过期则返回None
        """
        if not settings_manager.get("cache_enabled", True):
            return None

        cache_path = self.get_cache_path(key)
        if not os.path.exists(cache_path):
            return None

        try:
            # 检查缓存是否过期
            if self._is_expired(cache_path):
                logger.info(f"缓存已过期: {cache_path}")
                os.remove(cache_path)
                return None

            # 读取缓存数据
            with open(cache_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                # 验证数据结构
                if not isinstance(data, (dict, list)):
                    logger.warning(f"缓存数据格式错误: {key}")
                    return None
                logger.info(f"从缓存读取数据: {key}")
                return data
        except Exception as e:
            logger.error(f"读取缓存失败: {e}")
            return None

    def set(self, key: str, value: Any, expire_seconds: Optional[int] = None) -> bool:
        """设置缓存（线程安全）

        Args:
            key: 缓存键
            value: 缓存值
            expire_seconds: 过期时间（秒），暂未使用，预留接口兼容

        Returns:
            是否设置成功
        """
        if not settings_manager.get("cache_enabled", True):
            return False

        cache_path = self.get_cache_path(key)

        with self._lock:
            try:
                # 写入缓存数据
                with open(cache_path, "w", encoding="utf-8") as f:
                    json.dump(value, f, ensure_ascii=False, indent=2)
                logger.info(f"缓存数据: {key}")

                # 检查缓存大小（已在锁内，直接调用内部逻辑）
                self._check_cache_size_locked()
                return True
            except Exception as e:
                logger.error(f"写入缓存失败: {e}")
                return False

    def delete(self, key: str) -> bool:
        """删除缓存

        Args:
            key: 缓存键

        Returns:
            是否删除成功
        """
        cache_path = self.get_cache_path(key)

        if os.path.exists(cache_path):
            try:
                os.remove(cache_path)
                logger.info(f"删除缓存: {key}")
                return True
            except Exception as e:
                logger.error(f"删除缓存失败: {e}")
                return False
        return True

    def clear(self) -> bool:
        """清空所有缓存（线程安全）

        Returns:
            是否清空成功
        """
        with self._lock:
            try:
                for filename in os.listdir(self.cache_dir):
                    if filename.endswith(".json"):
                        file_path = os.path.join(self.cache_dir, filename)
                        os.remove(file_path)
                logger.info("清空所有缓存")
                return True
            except (PermissionError, OSError) as e:
                logger.error(f"清空缓存失败，权限或系统错误: {e}")
                return False
            except Exception as e:
                logger.error(f"清空缓存失败，未知错误: {e}")
                return False

    def get_cache_size(self) -> int:
        """获取缓存大小（MB）

        Returns:
            缓存大小（MB）
        """
        total_size = 0
        for filename in os.listdir(self.cache_dir):
            if filename.endswith(".json"):
                file_path = os.path.join(self.cache_dir, filename)
                total_size += os.path.getsize(file_path)
        return total_size // (1024 * 1024)

    def _is_expired(self, cache_path: str) -> bool:
        """检查缓存是否过期

        Args:
            cache_path: 缓存文件路径

        Returns:
            是否过期
        """
        try:
            mtime = os.path.getmtime(cache_path)
            current_time = time.time()
            return (current_time - mtime) > (self.expire_days * 24 * 3600)
        except Exception:
            return True

    def _clean_expired_cache(self) -> None:
        """清理过期缓存"""
        try:
            expired_count = 0
            for filename in os.listdir(self.cache_dir):
                if filename.endswith(".json"):
                    file_path = os.path.join(self.cache_dir, filename)
                    if self._is_expired(file_path):
                        os.remove(file_path)
                        expired_count += 1
            if expired_count > 0:
                logger.info(f"清理过期缓存: {expired_count} 个文件")
        except Exception as e:
            logger.error(f"清理过期缓存失败: {e}")

    def _check_cache_size(self) -> None:
        """检查缓存大小，如果超过限制则清理最旧的缓存（加锁入口）"""
        with self._lock:
            self._check_cache_size_locked()

    def _check_cache_size_locked(self) -> None:
        """检查缓存大小，内部实现（调用方须已持有 _lock）"""
        try:
            cache_files = []
            for filename in os.listdir(self.cache_dir):
                if filename.endswith(".json"):
                    file_path = os.path.join(self.cache_dir, filename)
                    mtime = os.path.getmtime(file_path)
                    size = os.path.getsize(file_path)
                    cache_files.append((file_path, mtime, size))

            # 按修改时间排序（最旧的在前）
            cache_files.sort(key=lambda x: x[1])

            # 以字节计算总大小，避免整除为0导致无法减少
            total_bytes = sum(f[2] for f in cache_files)
            max_bytes = self.max_size * 1024 * 1024

            # 如果超过限制，删除最旧的文件
            while total_bytes > max_bytes and cache_files:
                file_path, _, size = cache_files.pop(0)
                try:
                    os.remove(file_path)
                    total_bytes -= size
                    logger.info(f"删除最旧缓存: {os.path.basename(file_path)}")
                except OSError as e:
                    logger.warning(f"删除缓存文件失败，跳过: {e}")
                    break  # 避免无限循环

        except Exception as e:
            logger.error(f"检查缓存大小失败: {e}")


# 创建缓存管理器实例，使用系统temp目录
import tempfile

cache_dir = os.path.join(tempfile.gettempdir(), "票智汇_cache")
cache_manager = CacheManager(cache_dir=cache_dir)
