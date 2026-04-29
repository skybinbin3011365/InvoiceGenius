"""配置管理模块

使用 python-dotenv 加载 .env 文件，无需 pydantic-settings 依赖。
pydantic-settings 会引入 asyncio，在 PyInstaller onefile 模式下导致
asyncio.windows_events 初始化失败，因此改用轻量级实现。
"""

import logging
import os
from importlib.metadata import version as _pkg_version, PackageNotFoundError
from typing import Optional, Dict, Any

from dotenv import load_dotenv

logger = logging.getLogger(__name__)

# 加载 .env 文件（如果存在）
load_dotenv()

# 统一版本号来源：读取 pyproject.toml 中声明的包版本，避免双处维护
try:
    _APP_VERSION = _pkg_version("invoice-genius")
except PackageNotFoundError:
    _APP_VERSION = "1.0.0"


class Settings:
    """轻量级配置类，从环境变量和 .env 文件读取配置"""

    # 默认配置值
    _DEFAULTS: Dict[str, Any] = {
        "app_name": "票智汇",
        "app_version": _APP_VERSION,
        "pdf_extraction_timeout": 30,
        "pdf_max_pages": 10,
        "coordinate_threshold": 2,
        "parallel_enabled": False,
        "parallel_max_workers": 1,
        "cache_enabled": True,
        "cache_dir": "cache",
        "cache_max_size": 100,
        "cache_expire_days": 7,
        "output_dir": "outputs",
        "output_format": "excel",
        "log_level": "INFO",
        "log_file": None,
        "extract_invoice_code": True,
        "extract_invoice_number": True,
        "extract_invoice_date": True,
        "extract_buyer_info": True,
        "extract_seller_info": True,
        "extract_items": True,
        "extract_amount": True,
        "extract_tax": True,
    }

    # 布尔类型的环境变量映射（"true"/"1"/"yes" 视为 True）
    _BOOL_KEYS = {
        "parallel_enabled", "cache_enabled",
        "extract_invoice_code", "extract_invoice_number", "extract_invoice_date",
        "extract_buyer_info", "extract_seller_info", "extract_items",
        "extract_amount", "extract_tax",
    }

    # 整数类型的环境变量映射
    _INT_KEYS = {
        "pdf_extraction_timeout", "pdf_max_pages", "coordinate_threshold",
        "parallel_max_workers", "cache_max_size", "cache_expire_days",
    }

    def __init__(self):
        # 从默认值初始化，再用环境变量覆盖
        for key, default_val in self._DEFAULTS.items():
            env_val = os.environ.get(key.upper())
            if env_val is not None:
                setattr(self, key, self._cast(key, env_val))
            else:
                setattr(self, key, default_val)

    @classmethod
    def _cast(cls, key: str, value: str) -> Any:
        """将环境变量字符串转换为正确的类型"""
        if key in cls._BOOL_KEYS:
            return value.lower() in ("true", "1", "yes")
        if key in cls._INT_KEYS:
            try:
                return int(value)
            except ValueError:
                return cls._DEFAULTS.get(key, 0)
        return value


# 创建全局配置实例
settings = Settings()


class SettingsManager:
    """配置管理器"""

    def __init__(self):
        self._settings = settings
        self._custom_settings: Dict[str, Any] = {}

    def get(self, key: str, default: Any = None) -> Any:
        """获取配置值

        Args:
            key: 配置键
            default: 默认值

        Returns:
            配置值
        """
        if key in self._custom_settings:
            return self._custom_settings[key]

        try:
            return getattr(self._settings, key)
        except AttributeError:
            return default

    def set(self, key: str, value: Any) -> None:
        """设置配置值

        Args:
            key: 配置键
            value: 配置值
        """
        self._custom_settings[key] = value

    def reset(self, key: Optional[str] = None) -> None:
        """重置配置值

        Args:
            key: 配置键，为None时重置所有自定义配置
        """
        if key:
            if key in self._custom_settings:
                del self._custom_settings[key]
        else:
            self._custom_settings.clear()

    def reload(self) -> None:
        """重新加载配置"""
        global settings
        settings = Settings()
        self._settings = settings


# 创建全局配置管理器实例
settings_manager = SettingsManager()
