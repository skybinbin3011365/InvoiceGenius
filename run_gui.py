"""启动GUI界面的脚本"""

import logging

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def main():
    """主函数"""
    logger.info("发票OCR系统GUI启动")
    
    # 导入GUI模块
    try:
        from src.presentation import main as gui_main
        gui_main()
    except ImportError as e:
        logger.error(f"导入GUI模块失败: {e}")
    except Exception as e:
        logger.error(f"系统运行失败: {e}")


if __name__ == '__main__':
    main()
