"""主运行脚本"""

import os
import sys


def _setup_frozen_env():
    """PyInstaller 打包环境的运行时修复

    1. 将 pyzbar DLL 目录加入系统搜索路径，解决 onefile 模式下 DLL 加载失败
    2. 设置 asyncio 使用 Selector 事件循环，避免 Proactor 的 socket 兼容问题
    """
    if not getattr(sys, 'frozen', False):
        return

    # 修复 pyzbar DLL 加载：将解压目录加入 PATH 和 DLL 搜索目录
    base_dir = sys._MEIPASS
    pyzbar_dir = os.path.join(base_dir, 'pyzbar')
    if os.path.isdir(pyzbar_dir):
        os.environ['PATH'] = pyzbar_dir + os.pathsep + os.environ.get('PATH', '')
        os.add_dll_directory(pyzbar_dir)
    # 同时将根目录也加入搜索，以防 DLL 放在根目录
    os.environ['PATH'] = base_dir + os.pathsep + os.environ.get('PATH', '')
    try:
        os.add_dll_directory(base_dir)
    except OSError:
        pass


_setup_frozen_env()

import asyncio

# Windows 下使用 Selector 事件循环策略，兼容性更好
if sys.platform == 'win32':
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def main():
    """主函数"""
    logger.info("发票OCR系统启动")

    if len(sys.argv) > 1 and sys.argv[1] == "--cli":
        logger.info("启动命令行版本")
        try:
            from cli import main as cli_main
            cli_main()
        except ImportError as e:
            logger.error(f"导入CLI模块失败: {e}")
        except Exception as e:
            logger.error(f"命令行系统运行失败: {e}")
    else:
        logger.info("启动GUI版本")
        try:
            from src.presentation import main as gui_main
            gui_main()
        except ImportError as e:
            logger.error(f"导入GUI模块失败: {e}")
        except Exception as e:
            import traceback
            logger.error(f"GUI系统运行失败: {e}")
            traceback.print_exc()


if __name__ == '__main__':
    main()
