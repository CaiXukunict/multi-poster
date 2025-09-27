from core.platform_base import IPlatform
from core.content_model import ContentModel, PublishResult, PlatformInfo
from selenium.webdriver.common.by import By
import time
import logging

class TikTokAdapter(IPlatform):
    """TikTok平台适配器 - 完整版本"""
    
    def __init__(self, name: str, config: dict, browser_manager):
        super().__init__(name, config, browser_manager)
        self.logger = logging.getLogger(__name__)
        
        # TikTok特定的选择器
        self.selectors = {
            'file_input': 'input[type="file"]',
            'upload_area': '[data-e2e="upload-btn"], .upload-btn, .tiktok-upload-video',
            'caption_input': '[data-text="true"], .public-DraftEditor-content, [contenteditable="true"]',
            'privacy_public': '[data-e2e="privacy-public"], input[value="0"]',
            'privacy_private': '[data-e2e="privacy-private"], input[value="1"]',
            'privacy_friends': '[data-e2e="privacy-friends"], input[value="2"]',
            'post_button': '[data-e2e="publish-button"], button:contains("Post"), button:contains("发布")',
            'upload_progress': '.upload-progress, .progress-bar, [role="progressbar"]',
            'error_message': '.error-message, [data-e2e="error-message"]'
        }
    
    def validate_connection(self) -> bool:
        """验证TikTok连接状态"""
        try:
            # TikTok的多个登录/验证URL
            check_urls = [
                # 主要的signup URL（有Google登录）
                "https://www.tiktok.com/signup?redirect_url=https%3A%2F%2Fwww.tiktok.com%2Fcreator-center%2Fupload&enter_method=redirect&enter_from=tiktokstudio",
                # TikTok Studio上传页面
                "https://www.tiktok.com/tiktokstudio/upload",
                # 创作者中心上传页面
                "https://www.tiktok.com/creator-center/upload"
            ]
            
            self.logger.info("检查TikTok连接状态...")
            
            for url in check_urls:
                try:
                    if not self.browser_manager.open_url(url):
                        continue
                    
                    time.sleep(5)
                    current_url = self.browser_manager.get_current_url()
                    
                    # 检查是否已经登录（直接进入上传页面）
                    if self._is_upload_page(current_url):
                        upload_elements = self.browser_manager.find_elements_safe(self.selectors['upload_area'])
                        creator_elements = self.browser_manager.find_elements_safe('[data-e2e="nav-upload"]')
                        studio_elements = self.browser_manager.find_elements_safe('[data-e2e="upload-btn"]')
                        
                        if upload_elements or creator_elements or studio_elements:
                            self.logger.info(f"TikTok连接验证成功（通过 {url}）")
                            return True
                    
                    # 检查是否在登录页面，并且有Google登录选项
                    if self._is_login_page(current_url):
                        if self._has_google_login():
                            self.logger.warning("TikTok未登录，但检测到Google登录选项。请使用Google账户登录。")
                        else:
                            self.logger.warning("TikTok未登录。")
                        return False
                        
                except Exception as e:
                    self.logger.warning(f"尝试URL {url} 失败: {e}")
                    continue
            
            self.logger.warning("TikTok连接验证失败，所有URL都无法访问")
            return False
            
        except Exception as e:
            self.logger.error(f"TikTok连接验证失败: {e}")
            return False
    
    def _is_upload_page(self, url: str) -> bool:
        """检查是否为上传页面"""
        upload_indicators = [
            'creator-center/upload',
            'tiktokstudio/upload',
            'upload'
        ]
        return any(indicator in url.lower() for indicator in upload_indicators)
    
    def _is_login_page(self, url: str) -> bool:
        """检查是否为登录页面"""
        login_indicators = [
            'signup', 'login', 'signin', 'auth', 'passport'
        ]
        return any(indicator in url.lower() for indicator in login_indicators)
    
    def _has_google_login(self) -> bool:
        """检查页面是否有Google登录选项"""
        google_login_selectors = [
            '[data-e2e="google-icon"]',
            'button:contains("Google")',
            'div:contains("Continue with Google")',
            'div:contains("使用 Google 登录")',
            '[aria-label*="Google" i]',
            'svg[aria-label*="Google" i]',
            '.google-login-btn'
        ]
        
        for selector in google_login_selectors:
            elements = self.browser_manager.find_elements_safe(selector)
            if elements:
                self.logger.info("检测到Google登录选项")
                return True
        
        return False
    
    def publish_content(self, content: ContentModel) -> PublishResult:
        """发布内容到TikTok - 在当前标签页中执行"""
        try:
            # 验证内容
            errors = content.validate()
            if errors:
                return PublishResult(
                    success=False, 
                    platform=self.name,
                    error_message=f"内容验证失败: {'; '.join(errors)}"
                )
            
            # 只处理视频文件
            primary_media = content.primary_media
            if not primary_media or not primary_media.is_video:
                return PublishResult(
                    success=False,
                    platform=self.name,
                    error_message="TikTok只支持视频文件"
                )
            
            # 检查视频时长限制 (10分钟)
            if hasattr(primary_media, 'duration') and primary_media.duration:
                if primary_media.duration > 600:  # 10分钟
                    return PublishResult(
                        success=False,
                        platform=self.name,
                        error_message="视频时长超过TikTok限制（最大10分钟）"
                    )
            
            # 检查当前页面，确保在正确的TikTok上传页面
            current_url = self.browser_manager.get_current_url()
            if not self._is_upload_page(current_url):
                # 在当前标签页中导航到TikTok上传页面
                upload_urls = [
                    "https://www.tiktok.com/tiktokstudio/upload",
                    "https://www.tiktok.com/creator-center/upload"
                ]
                
                upload_successful = False
                for url in upload_urls:
                    try:
                        self.logger.info(f"尝试导航到TikTok上传页面: {url}")
                        
                        if self.browser_manager.open_url(url):
                            time.sleep(5)
                            current_url = self.browser_manager.get_current_url()
                            
                            if self._is_upload_page(current_url):
                                self.logger.info(f"成功进入TikTok上传页面: {current_url}")
                                upload_successful = True
                                break
                                
                    except Exception as e:
                        self.logger.warning(f"尝试URL {url} 失败: {e}")
                        continue
                
                if not upload_successful:
                    return PublishResult(
                        success=False,
                        platform=self.name,
                        error_message="无法访问TikTok上传页面，请确保已登录"
                    )
            
            # 步骤1: 上传文件
            if not self._upload_file(content):
                return PublishResult(
                    success=False,
                    platform=self.name,
                    error_message="文件上传失败"
                )
            
            # 步骤2: 等待上传完成
            if not self._wait_for_upload_complete():
                return PublishResult(
                    success=False,
                    platform=self.name,
                    error_message="文件上传处理超时"
                )
            
            # 步骤3: 填写标题和描述
            if not self._fill_caption(content):
                return PublishResult(
                    success=False,
                    platform=self.name,
                    error_message="填写标题失败"
                )
            
            # 步骤4: 设置隐私设置
            if not self._set_privacy(content.visibility):
                return PublishResult(
                    success=False,
                    platform=self.name,
                    error_message="设置隐私失败"
                )
            
            # 步骤5: 发布视频
            if not self._publish_video():
                return PublishResult(
                    success=False,
                    platform=self.name,
                    error_message="发布视频失败"
                )
            
            # 获取视频URL
            video_url = self._get_video_url()
            
            self.logger.info(f"TikTok发布成功，视频将继续在后台处理")
            
            return PublishResult(
                success=True,
                platform=self.name,
                content_url=video_url
            )
            
        except Exception as e:
            self.logger.error(f"TikTok发布失败: {e}")
            return PublishResult(
                success=False,
                platform=self.name,
                error_message=f"发布过程中出现错误: {str(e)}"
            )
    
    def _upload_file(self, content: ContentModel) -> bool:
        """上传文件"""
        try:
            primary_media = content.primary_media
            if not primary_media:
                self.logger.error("没有找到主要媒体文件")
                return False
            
            # 尝试多种方法查找上传区域
            upload_methods = [
                # 方法1: 直接查找文件输入
                lambda: self._try_direct_file_input(primary_media.file_path),
                # 方法2: 点击上传按钮后查找文件输入
                lambda: self._try_click_upload_button(primary_media.file_path),
                # 方法3: 拖拽到上传区域
                lambda: self._try_drag_drop_upload(primary_media.file_path)
            ]
            
            for method in upload_methods:
                try:
                    if method():
                        self.logger.info(f"文件上传成功: {primary_media.file_name}")
                        return True
                except Exception as e:
                    self.logger.warning(f"上传方法失败: {e}")
                    continue
            
            self.logger.error("所有上传方法都失败")
            return False
            
        except Exception as e:
            self.logger.error(f"上传文件时出错: {e}")
            return False
    
    def _try_direct_file_input(self, file_path: str) -> bool:
        """尝试直接文件输入"""
        file_input = self.browser_manager.wait_for_element(self.selectors['file_input'], timeout=10)
        if file_input:
            return self.browser_manager.upload_file(self.selectors['file_input'], file_path)
        return False
    
    def _try_click_upload_button(self, file_path: str) -> bool:
        """尝试点击上传按钮"""
        upload_selectors = [
            '[data-e2e="upload-btn"]',
            '.upload-btn',
            'button:contains("Upload")',
            'button:contains("上传")',
            '.tiktok-upload-video',
            '[aria-label*="upload" i]'
        ]
        
        for selector in upload_selectors:
            if self.browser_manager.click_element(selector, timeout=5):
                time.sleep(2)
                # 点击后查找文件输入
                file_input = self.browser_manager.wait_for_element(self.selectors['file_input'], timeout=10)
                if file_input:
                    return self.browser_manager.upload_file(self.selectors['file_input'], file_path)
        
        return False
    
    def _try_drag_drop_upload(self, file_path: str) -> bool:
        """尝试拖拽上传（简化版，实际使用文件输入）"""
        # TikTok的拖拽比较复杂，这里简化为查找隐藏的文件输入
        hidden_inputs = self.browser_manager.find_elements_safe('input[type="file"]')
        for input_elem in hidden_inputs:
            try:
                input_elem.send_keys(file_path)
                time.sleep(2)
                return True
            except:
                continue
        return False
    
    def _wait_for_upload_complete(self) -> bool:
        """等待上传完成"""
        try:
            max_wait_time = 300  # 5分钟最大等待时间
            start_time = time.time()
            
            self.logger.info("等待文件上传完成...")
            
            while time.time() - start_time < max_wait_time:
                # 检查是否出现了编辑界面
                caption_input = self.browser_manager.find_element_safe(self.selectors['caption_input'])
                if caption_input:
                    self.logger.info("文件上传并处理完成")
                    return True
                
                # 检查上传进度
                progress_elements = self.browser_manager.find_elements_safe(self.selectors['upload_progress'])
                if progress_elements:
                    self.logger.info("文件正在上传中...")
                
                # 检查错误信息
                error_elements = self.browser_manager.find_elements_safe(self.selectors['error_message'])
                if error_elements:
                    error_text = error_elements[0].text
                    self.logger.error(f"上传出现错误: {error_text}")
                    return False
                
                time.sleep(3)
            
            self.logger.error("等待上传完成超时")
            return False
            
        except Exception as e:
            self.logger.error(f"等待上传完成时出错: {e}")
            return False
    
    def _fill_caption(self, content: ContentModel) -> bool:
        """填写视频标题"""
        try:
            # 构建完整的标题文本
            caption_text = content.title
            if content.description:
                caption_text += f"\n\n{content.description}"
            
            # 添加标签
            if content.tags:
                tags_text = " ".join([f"#{tag.replace(' ', '')}" for tag in content.tags])
                caption_text += f"\n\n{tags_text}"
            
            # 查找标题输入框
            caption_selectors = [
                '[data-text="true"]',
                '.public-DraftEditor-content',
                '[contenteditable="true"]',
                'textarea[placeholder*="caption" i]',
                'div[data-e2e="video-caption"]'
            ]
            
            caption_filled = False
            for selector in caption_selectors:
                caption_input = self.browser_manager.find_element_safe(selector)
                if caption_input:
                    try:
                        # 点击聚焦
                        caption_input.click()
                        time.sleep(1)
                        
                        # 清空现有内容
                        caption_input.clear()
                        
                        # 使用JavaScript设置内容（对于contenteditable元素）
                        if caption_input.get_attribute('contenteditable') == 'true':
                            self.browser_manager.execute_script(
                                "arguments[0].innerText = arguments[1];", 
                                caption_input, 
                                caption_text
                            )
                        else:
                            # 逐字符输入
                            for char in caption_text:
                                caption_input.send_keys(char)
                                time.sleep(0.02)
                        
                        caption_filled = True
                        break
                        
                    except Exception as e:
                        self.logger.warning(f"使用选择器 {selector} 填写标题失败: {e}")
                        continue
            
            if not caption_filled:
                self.logger.error("填写标题失败")
                return False
            
            time.sleep(2)
            self.logger.info("视频标题填写完成")
            return True
            
        except Exception as e:
            self.logger.error(f"填写标题时出错: {e}")
            return False
    
    def _set_privacy(self, visibility: str) -> bool:
        """设置隐私设置"""
        try:
            # 映射隐私设置
            privacy_map = {
                'public': 'privacy_public',
                'private': 'privacy_private', 
                'friends': 'privacy_friends'
            }
            
            privacy_key = privacy_map.get(visibility.lower(), 'privacy_public')
            
            # 查找隐私设置按钮
            privacy_selectors = [
                self.selectors[privacy_key],
                f'[data-e2e="{privacy_key}"]',
                f'input[value="{["0", "1", "2"][list(privacy_map.keys()).index(visibility.lower())]}"]'
            ]
            
            for selector in privacy_selectors:
                if self.browser_manager.click_element(selector, timeout=5):
                    self.logger.info(f"设置隐私为: {visibility}")
                    return True
            
            self.logger.warning("设置隐私失败，使用默认设置")
            return True  # 不阻断发布流程
            
        except Exception as e:
            self.logger.error(f"设置隐私时出错: {e}")
            return True  # 不阻断发布流程
    
    def _publish_video(self) -> bool:
        """发布视频"""
        try:
            # 查找并点击发布按钮
            publish_selectors = [
                '[data-e2e="publish-button"]',
                'button:contains("Post")',
                'button:contains("发布")',
                'button:contains("Publish")',
                '.btn-post',
                '[aria-label*="post" i]',
                '[aria-label*="publish" i]'
            ]
            
            for selector in publish_selectors:
                post_button = self.browser_manager.find_element_safe(selector)
                if post_button:
                    # 确保按钮可见并可点击
                    self.browser_manager.scroll_to_element(post_button)
                    time.sleep(1)
                    
                    if self.browser_manager.click_element(selector, timeout=5):
                        self.logger.info("点击发布按钮成功")
                        time.sleep(5)
                        return True
            
            self.logger.error("找不到发布按钮")
            return False
            
        except Exception as e:
            self.logger.error(f"发布视频时出错: {e}")
            return False
    
    def _get_video_url(self) -> str:
        """获取视频URL"""
        try:
            # 等待页面跳转
            time.sleep(10)
            current_url = self.browser_manager.get_current_url()
            
            # 检查是否跳转到了视频页面
            if '@' in current_url and '/video/' in current_url:
                return current_url
            
            # 尝试查找页面上的视频链接
            link_selectors = [
                'a[href*="/video/"]',
                'a[href*="tiktok.com"]',
                '[data-e2e="video-link"]'
            ]
            
            for selector in link_selectors:
                elements = self.browser_manager.find_elements_safe(selector)
                for element in elements:
                    href = element.get_attribute('href')
                    if href and '/video/' in href:
                        return href
            
            # 如果无法获取具体URL，返回当前页面URL
            return current_url
            
        except Exception as e:
            self.logger.error(f"获取视频URL时出错: {e}")
            return self.browser_manager.get_current_url()
    
    def get_platform_info(self) -> PlatformInfo:
        """获取平台信息"""
        return PlatformInfo(
            name=self.name,
            display_name=self.config.get('name', 'TikTok'),
            enabled=self.enabled,
            connected=self.validate_connection()
        )
    
    def get_required_fields(self) -> list:
        """获取必需字段"""
        return ['title', 'media_files']
    
    def get_supported_file_types(self) -> list:
        """获取支持的文件类型"""
        return ['mp4', 'mov', 'avi', 'webm']
    
    def prepare_content(self, content: ContentModel) -> ContentModel:
        """预处理内容数据"""
        # TikTok特定的内容预处理
        if content.primary_media and content.primary_media.is_video:
            # 检查文件大小限制 (4GB)
            max_size = 4 * 1024 * 1024 * 1024  # 4GB in bytes
            if content.primary_media.file_size > max_size:
                self.logger.warning(f"文件大小 {content.primary_media.file_size / (1024**3):.1f}GB 超过TikTok限制")
            
            # TikTok标签处理：移除空格，确保格式正确
            if content.tags:
                content.tags = [tag.replace(' ', '').replace('#', '') for tag in content.tags if tag.strip()]
        
        return content