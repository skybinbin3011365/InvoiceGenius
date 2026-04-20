"""配置管理模块"""

import logging
from typing import Optional, Dict, Any

from pydantic_settings import BaseSettings, SettingsConfigDict

logger = logging.getLogger(__name__)


class Settings(BaseSettings):
    """配置类"""

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", case_sensitive=False
    )

    # 应用配置
    app_name: str = "票智汇"
    app_version: str = "1.0.0"

    # PDF处理配置
    pdf_extraction_timeout: int = 30  # 秒
    pdf_max_pages: int = 10  # 最大处理页数

    # 坐标优化配置
    coordinate_threshold: int = 2  # 坐标阈值

    # 并行处理配置
    parallel_enabled: bool = True
    parallel_max_workers: Optional[int] = 1  # 暂时限定为1

    # 缓存配置
    cache_enabled: bool = True
    cache_dir: str = "cache"  # 默认值，实际使用时会替换为系统temp目录
    cache_max_size: int = 100  # MB
    cache_expire_days: int = 7  # 天

    # 输出配置
    output_dir: str = "outputs"
    output_format: str = "excel"  # excel, csv, json

    # 日志配置
    log_level: str = "INFO"
    log_file: Optional[str] = None

    # 提取配置
    extract_invoice_code: bool = True
    extract_invoice_number: bool = True
    extract_invoice_date: bool = True
    extract_buyer_info: bool = True
    extract_seller_info: bool = True
    extract_items: bool = True
    extract_amount: bool = True
    extract_tax: bool = True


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
        # 先从自定义配置中获取
        if key in self._custom_settings:
            return self._custom_settings[key]

        # 从设置对象中获取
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
