"""缓存管理器接口"""

from abc import ABC, abstractmethod
from typing import Optional, Any


class ICacheManager(ABC):
    """缓存管理器接口"""

    @abstractmethod
    def get(self, key: str) -> Optional[Any]:
        """获取缓存

        Args:
            key: 缓存键

        Returns:
            缓存值
        """
        pass

    @abstractmethod
    def set(self, key: str, value: Any, expire_seconds: Optional[int] = None) -> bool:
        """设置缓存

        Args:
            key: 缓存键
            value: 缓存值
            expire_seconds: 过期时间（秒）

        Returns:
            是否设置成功
        """
        pass

    @abstractmethod
    def delete(self, key: str) -> bool:
        """删除缓存

        Args:
            key: 缓存键

        Returns:
            是否删除成功
        """
        pass

    @abstractmethod
    def get_cache_path(self, key: str) -> str:
        """获取缓存文件路径

        Args:
            key: 缓存键

        Returns:
            缓存文件路径
        """
        pass
