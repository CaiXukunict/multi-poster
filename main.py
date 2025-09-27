#!/usr/bin/env python3
"""
多平台内容发布工具 - 主程序入口
支持YouTube和TikTok平台的自动化内容发布
"""

import sys
import os
import logging
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

def check_dependencies():
    """检查依赖包"""
    required_imports = [
        ('selenium', 'selenium'),
        ('yaml', 'PyYAML'), 
        ('tkinterdnd2', 'tkinterdnd2'),
        ('PIL', 'Pillow'),
        ('webdriver_manager', 'webdriver-manager')
    ]
    
    missing_packages = []
    for import_name, package_name in required_imports:
        try:
            __import__(import_name)
            print(f"✓ {package_name} 已安装")
        except ImportError:
            missing_packages.append(package_name)
            print(f"✗ {package_name} 未安装")
    
    if missing_packages:
        print("\n错误：缺少以下依赖包：")
        for package in missing_packages:
            print(f"  - {package}")
        print("\n请运行以下命令安装依赖：")
        print(f"pip install {' '.join(missing_packages)}")
        return False
    
    print("✓ 所有依赖包检查通过")
    return True

def setup_application():
    """设置应用程序环境"""
    # 创建必要的目录
    directories = ['config', 'logs', 'screenshots']
    for directory in directories:
        os.makedirs(directory, exist_ok=True)
        print(f"✓ 目录 {directory} 已创建")
    
    # 设置基础日志
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    logger = logging.getLogger("content_publisher")
    return logger

def main():
    """主函数"""
    try:
        print("多平台内容发布工具 v1.0")
        print("=" * 50)
        
        # 检查依赖
        print("正在检查依赖包...")
        if not check_dependencies():
            input("\n按回车键退出...")
            return
        
        # 设置应用程序
        print("\n正在初始化应用程序...")
        logger = setup_application()
        logger.info("应用程序启动")
        logger.info("=" * 50)
        logger.info("多平台内容发布工具 v1.0")
        logger.info("支持平台: YouTube, TikTok")
        logger.info("=" * 50)
        
        # 动态导入UI模块（避免启动时的导入错误）
        print("正在加载用户界面...")
        try:
            from ui.main_window import MainWindow
            print("✓ UI模块加载成功")
        except ImportError as e:
            print(f"✗ UI模块加载失败: {e}")
            input("\n按回车键退出...")
            return
        
        # 创建并运行主窗口
        print("正在启动主窗口...")
        app = MainWindow()
        logger.info("主窗口已创建，开始运行...")
        print("✓ 程序启动成功，界面已打开")
        app.run()
        
        logger.info("应用程序正常退出")
        
    except KeyboardInterrupt:
        print("\n用户中断，程序退出")
    except Exception as e:
        print(f"程序运行出错: {e}")
        logging.error(f"程序运行出错: {e}", exc_info=True)
        input("按回车键退出...")

if __name__ == "__main__":
    main()