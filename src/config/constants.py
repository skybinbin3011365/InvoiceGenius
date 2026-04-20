"""常量定义模块"""

# 发票类型
INVOICE_TYPES = {
    "普通发票": ["增值税普通发票", "普通发票", "普票"],
    "专用发票": ["增值税专用发票", "专用发票", "专票"],
    "电子发票": ["电子发票", "电子普通发票", "电子专用发票"],
    "通行费发票": ["通行费", "高速公路", "过路费"],
    "火车票": ["铁路客票", "火车票"],
    "机票": ["航空运输", "机票"],
    "出租车票": ["出租车", "的士"],
    "加油票": ["加油", "汽油", "柴油"],
    "餐饮票": ["餐饮", "餐费", "饭店"],
    "住宿费发票": ["住宿", "酒店", "旅馆"],
}

# 文件类型
FILE_TYPES = {
    "pdf": [".pdf"],
    "image": [".jpg", ".jpeg", ".png", ".bmp", ".tiff", ".tif"],
}

# 输出格式
OUTPUT_FORMATS = ["excel", "csv", "json"]

# 错误消息
ERROR_MESSAGES = {
    "file_not_found": "文件不存在",
    "invalid_pdf": "无效的PDF文件",
    "extraction_failed": "提取失败",
    "output_failed": "输出失败",
    "timeout": "处理超时",
    "unknown_error": "未知错误",
}

# 成功消息
SUCCESS_MESSAGES = {
    "extraction_success": "提取成功",
    "output_success": "输出成功",
    "cache_cleared": "缓存已清理",
    "process_completed": "处理完成",
}

# 日志级别
LOG_LEVELS = {"DEBUG": 10, "INFO": 20, "WARNING": 30, "ERROR": 40, "CRITICAL": 50}

# 并行处理任务类型
TASK_TYPES = {"io": "io", "cpu": "cpu"}
