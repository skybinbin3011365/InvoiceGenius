"""主运行脚本"""

import os
import sys
import logging

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def main():
    """主函数"""
    logger.info("发票OCR系统启动")
    
    # 检查命令行参数
    if len(sys.argv) > 1 and sys.argv[1] == "--cli":
        # 运行命令行版本
        logger.info("启动命令行版本")
        try:
            import cli
            cli.main()
        except ImportError as e:
            logger.error(f"导入CLI模块失败: {e}")
        except Exception as e:
            logger.error(f"命令行系统运行失败: {e}")
    else:
        # 默认运行GUI版本
        logger.info("启动GUI版本")
        try:
            from src.presentation import main as gui_main
            gui_main()
        except ImportError as e:
            logger.error(f"导入GUI模块失败: {e}")
        except Exception as e:
            logger.error(f"GUI系统运行失败: {e}")


if __name__ == '__main__':
    main()
