"""依赖注入容器"""

from typing import Dict, Type, Any, Optional


class Container:
    """依赖注入容器"""

    def __init__(self):
        """初始化容器"""
        self._services: Dict[Type, Any] = {}

    def register(self, interface: Type, implementation: Any) -> None:
        """注册服务

        Args:
            interface: 接口类型
            implementation: 实现实例
        """
        self._services[interface] = implementation

    def resolve(self, interface: Type) -> Optional[Any]:
        """解析服务

        Args:
            interface: 接口类型

        Returns:
            实现实例
        """
        return self._services.get(interface)

    def clear(self) -> None:
        """清空容器"""
        self._services.clear()


# 创建全局容器实例
container = Container()
