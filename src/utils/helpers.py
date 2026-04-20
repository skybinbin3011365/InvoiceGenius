"""辅助工具模块
提供通用的辅助功能和工具函数
"""

import os
import re
import time
import logging
from pathlib import Path
from typing import List, Dict, Any, Optional
import json
import hashlib

logger = logging.getLogger(__name__)


def ensure_directory(directory: str) -> bool:
    """确保目录存在，如果不存在则创建"""
    try:
        dir_path = Path(directory)
        if not dir_path.exists():
            dir_path.mkdir(parents=True)
        return True
    except Exception as e:
        logger.error("创建目录失败: %s, 错误: %s", directory, e)
        return False


def validate_pdf_file(file_path: str) -> bool:
    """验证文件是否为有效的PDF文件"""
    path = Path(file_path)
    if not path.exists():
        return False

    # 检查文件扩展名
    if not file_path.lower().endswith(".pdf"):
        return False

    # 检查文件大小（至少要有几个字节）
    if path.stat().st_size < 10:
        return False

    # 检查文件头是否为PDF签名
    try:
        with open(file_path, "rb") as f:
            header = f.read(4)
            return header == b"%PDF"
    except IOError:
        return False


def extract_file_info(file_path: str) -> Dict[str, Any]:
    """提取文件信息"""
    try:
        path = Path(file_path)
        stat = path.stat()
        return {
            "name": path.name,
            "path": file_path,
            "size": stat.st_size,
            "created": time.strftime(
                "%Y-%m-%d %H:%M:%S", time.localtime(stat.st_ctime)
            ),
            "modified": time.strftime(
                "%Y-%m-%d %H:%M:%S", time.localtime(stat.st_mtime)
            ),
        }
    except OSError as e:
        logger.error("提取文件信息失败: %s", e)
        return {}


def calculate_file_hash(file_path: str, is_string: bool = False) -> str:
    """计算文件的SHA256哈希值或字符串的SHA256哈希值

    Args:
        file_path: 文件路径或字符串
        is_string: 是否为字符串输入

    Returns:
        SHA256哈希值
    """
    try:
        hasher = hashlib.sha256()
        if is_string:
            # 处理字符串输入
            hasher.update(file_path.encode())
        else:
            # 处理文件输入
            with open(file_path, "rb") as f:
                for chunk in iter(lambda: f.read(4096), b""):
                    hasher.update(chunk)
        return hasher.hexdigest()
    except IOError as e:
        logger.error("计算文件哈希失败: %s", e)
        return ""


def format_text(text: str) -> str:
    """格式化文本，去除多余的空白字符"""
    # 去除首尾空白
    text = text.strip()

    # 替换多个空格为单个空格
    text = re.sub(r"\s+", " ", text)

    # 替换换行符为空格
    text = text.replace("\n", " ").replace("\r", "")

    return text


def extract_numbers(text: str) -> List[str]:
    """从文本中提取数字"""
    # 匹配数字（包括小数和负数）
    numbers = re.findall(r"-?\d+\.?\d*", text)
    return numbers


def extract_amount(text: str) -> Optional[float]:
    """从文本中提取金额"""
    numbers = extract_numbers(text)
    if numbers:
        try:
            # 通常金额是最大的数字
            amounts = [float(num) for num in numbers]
            return max(amounts)
        except ValueError:
            return None
    return None


def load_json(file_path: str) -> Optional[Dict[str, Any]]:
    """加载JSON文件"""
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError) as e:
        logger.error("加载JSON文件失败: %s, 错误: %s", file_path, e)
        return None


def save_json(data: Dict[str, Any], file_path: str) -> bool:
    """保存数据到JSON文件"""
    try:
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        return True
    except IOError as e:
        logger.error("保存JSON文件失败: %s, 错误: %s", file_path, e)
        return False


def get_file_list(directory: str, extensions: List[str] = None) -> List[str]:
    """获取目录中的文件列表"""
    files = []
    try:
        for root, dirs, filenames in os.walk(directory):
            for filename in filenames:
                if extensions:
                    if any(filename.lower().endswith(ext) for ext in extensions):
                        files.append(str(Path(root) / filename))
                else:
                    files.append(str(Path(root) / filename))
        return files
    except Exception as e:
        logger.error("获取文件列表失败: %s, 错误: %s", directory, e)
        return []


def format_time(seconds: float) -> str:
    """格式化时间（秒）为易读格式"""
    if seconds < 60:
        return f"{seconds:.2f}秒"
    elif seconds < 3600:
        minutes = seconds // 60
        seconds %= 60
        return f"{int(minutes)}分{int(seconds)}秒"
    else:
        hours = seconds // 3600
        minutes = (seconds % 3600) // 60
        seconds %= 60
        return f"{int(hours)}小时{int(minutes)}分{int(seconds)}秒"



