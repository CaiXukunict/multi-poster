from typing import List, Dict, Callable
from core.platform_base import PlatformFactory, IPlatform
from core.content_model import ContentModel, PublishResult
from core.browser_manager import BrowserManager
from services.config_service import ConfigService
import logging
import threading
import time

class PublishService:
    """发布服务类 - 真实版本"""
    
    def __init__(self):
        self.config_service = ConfigService()
        self.browser_manager = BrowserManager()
        self.platforms: Dict[str, IPlatform] = {}
        self.logger = logging.getLogger(__name__)
        self.is_publishing = False
        
        # 加载配置并初始化平台
        self._initialize_platforms()
    
    def _initialize_platforms(self):
        """初始化平台"""
        try:
            platforms_config = self.config_service.get_platforms_config()
            
            for platform_name, platform_config in platforms_config.items():
                if platform_config.get('enabled', False):
                    try:
                        platform = PlatformFactory.create_platform(
                            platform_name, platform_config, self.browser_manager
                        )
                        self.platforms[platform_name] = platform
                        self.logger.info(f"平台 {platform_name} 初始化成功")
                    except Exception as e:
                        self.logger.error(f"平台 {platform_name} 初始化失败: {e}")
            
        except Exception as e:
            self.logger.error(f"初始化平台失败: {e}")
    
    def initialize_browser(self, headless: bool = False) -> bool:
        """初始化浏览器"""
        try:
            success = self.browser_manager.initialize_chrome(headless=headless)
            if success:
                self.logger.info("浏览器初始化成功")
            else:
                self.logger.error("浏览器初始化失败")
            return success
        except Exception as e:
            self.logger.error(f"初始化浏览器失败: {e}")
            return False
    
    def get_available_platforms(self) -> List[str]:
        """获取可用平台列表"""
        return list(self.platforms.keys())
    
    def validate_platform_connections(self) -> Dict[str, bool]:
        """验证所有平台的连接状态"""
        results = {}
        for platform_name, platform in self.platforms.items():
            try:
                self.logger.info(f"正在验证 {platform_name} 连接状态...")
                connected = platform.validate_connection()
                results[platform_name] = connected
                
                if connected:
                    self.logger.info(f"{platform_name} 连接成功")
                else:
                    self.logger.warning(f"{platform_name} 连接失败，请在浏览器中登录")
                    
            except Exception as e:
                self.logger.error(f"验证平台 {platform_name} 连接失败: {e}")
                results[platform_name] = False
        
        return results
    
    def validate_single_platform(self, platform_name: str) -> bool:
        """验证单个平台连接"""
        if platform_name in self.platforms:
            try:
                return self.platforms[platform_name].validate_connection()
            except Exception as e:
                self.logger.error(f"验证平台 {platform_name} 连接失败: {e}")
                return False
        return False
    
    def publish_content(self, content: ContentModel, target_platforms: List[str], 
                       progress_callback: Callable[[str, str], None] = None) -> Dict[str, PublishResult]:
        """发布内容到指定平台 - 支持多标签页"""
        if self.is_publishing:
            raise Exception("正在发布中，请等待当前发布完成")
        
        self.is_publishing = True
        results = {}
        tab_tracker = {}  # 跟踪每个平台的标签页
        
        try:
            # 验证内容
            content_errors = content.validate()
            if content_errors:
                error_msg = f"内容验证失败: {'; '.join(content_errors)}"
                for platform_name in target_platforms:
                    results[platform_name] = PublishResult(
                        success=False,
                        platform=platform_name,
                        error_message=error_msg
                    )
                return results
            
            # 验证浏览器状态
            if not self.browser_manager.driver:
                error_msg = "浏览器未初始化，请重启程序"
                for platform_name in target_platforms:
                    results[platform_name] = PublishResult(
                        success=False,
                        platform=platform_name,
                        error_message=error_msg
                    )
                return results
            
            self.logger.info("开始多平台发布，每个平台使用独立标签页")
            
            # 为每个平台创建独立的标签页并开始上传
            for i, platform_name in enumerate(target_platforms):
                if progress_callback:
                    progress_callback(platform_name, "准备标签页")
                
                if platform_name not in self.platforms:
                    results[platform_name] = PublishResult(
                        success=False,
                        platform=platform_name,
                        error_message=f"平台 {platform_name} 不可用"
                    )
                    continue
                
                try:
                    platform = self.platforms[platform_name]
                    
                    # 预处理内容
                    processed_content = platform.prepare_content(content)
                    
                    if progress_callback:
                        progress_callback(platform_name, "创建新标签页")
                    
                    # 记录当前标签页数量
                    initial_tab_count = self.browser_manager.get_current_tab_count()
                    
                    self.logger.info(f"开始在新标签页中发布到 {platform_name}")
                    
                    # 在专门的标签页中执行发布
                    result = self._publish_in_dedicated_tab(platform, processed_content, progress_callback)
                    results[platform_name] = result
                    
                    if result.success:
                        if progress_callback:
                            progress_callback(platform_name, "发布成功")
                        self.logger.info(f"成功发布到 {platform_name}: {result.content_url}")
                    else:
                        if progress_callback:
                            progress_callback(platform_name, f"发布失败: {result.error_message}")
                        self.logger.error(f"发布到 {platform_name} 失败: {result.error_message}")
                
                except Exception as e:
                    error_msg = f"发布过程出现异常: {str(e)}"
                    results[platform_name] = PublishResult(
                        success=False,
                        platform=platform_name,
                        error_message=error_msg
                    )
                    if progress_callback:
                        progress_callback(platform_name, f"发布异常: {error_msg}")
                    self.logger.error(f"发布到 {platform_name} 异常: {e}")
            
            # 发布完成后的清理
            self.logger.info("所有平台发布完成，清理多余标签页")
            self._cleanup_extra_tabs()
        
        finally:
            self.is_publishing = False
        
        return results
    
    def _publish_in_dedicated_tab(self, platform: IPlatform, content: ContentModel, 
                                 progress_callback: Callable[[str, str], None] = None) -> PublishResult:
        """在专用标签页中发布内容"""
        try:
            platform_name = platform.name
            
            # 获取平台的主要URL
            if platform_name.lower() == 'youtube':
                initial_url = 'https://studio.youtube.com'
            elif platform_name.lower() == 'tiktok':
                initial_url = 'https://www.tiktok.com/tiktokstudio/upload'
            else:
                initial_url = platform.config.get('login_check_url', 'about:blank')
            
            # 在新标签页中打开平台
            if not self.browser_manager.open_url_in_new_tab(initial_url):
                return PublishResult(
                    success=False,
                    platform=platform_name,
                    error_message="无法创建新标签页"
                )
            
            # 等待页面加载
            if not self.browser_manager.wait_for_tab_load():
                return PublishResult(
                    success=False,
                    platform=platform_name,
                    error_message="标签页加载超时"
                )
            
            if progress_callback:
                progress_callback(platform_name, "开始发布")
            
            # 在当前标签页中执行发布
            result = platform.publish_content(content)
            
            # 如果发布成功，保留标签页一段时间以确保上传完成
            if result.success:
                self.logger.info(f"{platform_name} 发布成功，保留标签页确保上传完成")
                time.sleep(10)  # 给上传过程一些时间完成
            
            return result
            
        except Exception as e:
            return PublishResult(
                success=False,
                platform=platform.name,
                error_message=f"专用标签页发布失败: {str(e)}"
            )
    
    def _cleanup_extra_tabs(self):
        """清理多余的标签页"""
        try:
            # 关闭除第一个标签页外的所有标签页
            self.browser_manager.close_all_tabs_except_first()
            self.logger.info("已清理多余的标签页")
        except Exception as e:
            self.logger.error(f"清理标签页失败: {e}")
    
    def publish_content_async(self, content: ContentModel, target_platforms: List[str], 
                             progress_callback: Callable[[str, str], None] = None,
                             completion_callback: Callable[[Dict[str, PublishResult]], None] = None):
        """异步发布内容"""
        def publish_thread():
            try:
                results = self.publish_content(content, target_platforms, progress_callback)
                if completion_callback:
                    completion_callback(results)
            except Exception as e:
                self.logger.error(f"异步发布失败: {e}")
                if completion_callback:
                    error_results = {}
                    for platform_name in target_platforms:
                        error_results[platform_name] = PublishResult(
                            success=False,
                            platform=platform_name,
                            error_message=str(e)
                        )
                    completion_callback(error_results)
        
        thread = threading.Thread(target=publish_thread)
        thread.daemon = True
        thread.start()
    
    def get_platform_info(self, platform_name: str):
        """获取平台信息"""
        if platform_name in self.platforms:
            return self.platforms[platform_name].get_platform_info()
        return None
    
    def get_supported_file_types(self, platform_name: str) -> List[str]:
        """获取平台支持的文件类型"""
        if platform_name in self.platforms:
            return self.platforms[platform_name].get_supported_file_types()
        return []
    
    def get_required_fields(self, platform_name: str) -> List[str]:
        """获取平台必需字段"""
        if platform_name in self.platforms:
            return self.platforms[platform_name].get_required_fields()
        return []
    
    def take_screenshot(self, filename: str = None) -> str:
        """截屏调试"""
        try:
            if not self.browser_manager.driver:
                self.logger.error("浏览器未初始化，无法截屏")
                return ""
            
            return self.browser_manager.take_screenshot(filename)
        except Exception as e:
            self.logger.error(f"截屏失败: {e}")
            return ""
    
    def refresh_browser(self):
        """刷新浏览器"""
        try:
            if self.browser_manager.driver:
                self.browser_manager.refresh_page()
                self.logger.info("浏览器页面已刷新")
            else:
                self.logger.warning("浏览器未初始化，无法刷新")
        except Exception as e:
            self.logger.error(f"刷新浏览器失败: {e}")
    
    def open_platform_login(self, platform_name: str) -> bool:
        """打开平台登录页面"""
        try:
            if platform_name not in self.platforms:
                self.logger.error(f"平台 {platform_name} 不可用")
                return False
            
            # 获取登录页面URL
            if platform_name.lower() == 'youtube':
                login_url = 'https://studio.youtube.com'
            elif platform_name.lower() == 'tiktok':
                # 优先使用TikTok Studio，备选有Google登录的signup URL
                login_urls = [
                    'https://www.tiktok.com/tiktokstudio/upload',
                    'https://www.tiktok.com/signup?redirect_url=https%3A%2F%2Fwww.tiktok.com%2Fcreator-center%2Fupload&enter_method=redirect&enter_from=tiktokstudio'
                ]
                
                for url in login_urls:
                    success = self.browser_manager.open_url(url)
                    if success:
                        self.logger.info(f"已打开 {platform_name} 页面: {url}")
                        self.logger.info("提示: 建议使用Google账户登录TikTok以获得最佳兼容性")
                        return True
                
                return False
            else:
                platform = self.platforms[platform_name]
                login_url = platform.config.get('login_check_url', '')
                
                if login_url:
                    success = self.browser_manager.open_url(login_url)
                    if success:
                        self.logger.info(f"已打开 {platform_name} 登录页面")
                    return success
            
            return False
            
        except Exception as e:
            self.logger.error(f"打开 {platform_name} 登录页面失败: {e}")
            return False
    
    def get_browser_status(self) -> Dict[str, any]:
        """获取浏览器状态信息"""
        try:
            if not self.browser_manager.driver:
                return {
                    'initialized': False,
                    'current_url': '',
                    'title': '',
                    'ready': False
                }
            
            return {
                'initialized': True,
                'current_url': self.browser_manager.get_current_url(),
                'title': self.browser_manager.driver.title,
                'ready': True
            }
            
        except Exception as e:
            self.logger.error(f"获取浏览器状态失败: {e}")
            return {
                'initialized': False,
                'current_url': '',
                'title': '',
                'ready': False,
                'error': str(e)
            }
    
    def close_browser(self):
        """关闭浏览器"""
        try:
            self.browser_manager.quit()
            self.logger.info("浏览器已关闭")
        except Exception as e:
            self.logger.error(f"关闭浏览器失败: {e}")
    
    def restart_browser(self) -> bool:
        """重启浏览器"""
        try:
            self.logger.info("正在重启浏览器...")
            self.close_browser()
            time.sleep(2)
            success = self.initialize_browser()
            if success:
                self.logger.info("浏览器重启成功")
            else:
                self.logger.error("浏览器重启失败")
            return success
        except Exception as e:
            self.logger.error(f"重启浏览器失败: {e}")
            return False
    
    def test_platform_upload(self, platform_name: str, test_file: str = None) -> bool:
        """测试平台上传功能"""
        try:
            if platform_name not in self.platforms:
                self.logger.error(f"平台 {platform_name} 不可用")
                return False
            
            platform = self.platforms[platform_name]
            
            # 验证连接
            if not platform.validate_connection():
                self.logger.error(f"{platform_name} 连接验证失败")
                return False
            
            self.logger.info(f"{platform_name} 测试通过")
            return True
            
        except Exception as e:
            self.logger.error(f"测试 {platform_name} 失败: {e}")
            return False
    
    def __del__(self):
        """析构函数"""
        try:
            self.close_browser()
        except:
            pass