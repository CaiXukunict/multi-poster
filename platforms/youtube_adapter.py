from core.platform_base import IPlatform
from core.content_model import ContentModel, PublishResult, PlatformInfo
from selenium.webdriver.common.by import By
import time
import logging

class YouTubeAdapter(IPlatform):
    """YouTube平台适配器 - 完整版本"""
    
    def __init__(self, name: str, config: dict, browser_manager):
        super().__init__(name, config, browser_manager)
        self.logger = logging.getLogger(__name__)
        
        # YouTube特定的选择器
        self.selectors = {
            'file_input': 'input[type="file"]',
            'title_input': '#textbox[aria-label*="title" i], #textbox[aria-label*="标题" i]',
            'description_input': '#textbox[aria-label*="description" i], #textbox[aria-label*="描述" i]',
            'visibility_button': 'tp-yt-paper-radio-button[name="PUBLIC"], tp-yt-paper-radio-button[name="PRIVATE"], tp-yt-paper-radio-button[name="UNLISTED"]',
            'next_button': '#next-button, button:contains("下一步"), button:contains("Next")',
            'publish_button': '#done-button, button:contains("发布"), button:contains("Publish")',
            'upload_progress': '.upload-progress, .progress-bar',
            'processing_message': '[aria-label*="processing" i], [aria-label*="处理" i]'
        }
    
    def validate_connection(self) -> bool:
        """验证YouTube连接状态"""
        try:
            login_check_url = 'https://studio.youtube.com'
            
            if not self.browser_manager.open_url(login_check_url):
                return False
            
            time.sleep(5)
            current_url = self.browser_manager.get_current_url()
            
            # 检查是否重定向到登录页面
            if 'accounts.google.com' in current_url or 'signin' in current_url:
                self.logger.warning("YouTube未登录，需要先登录")
                return False
            
            # 检查是否成功进入YouTube Studio
            if 'studio.youtube.com' in current_url:
                # 进一步检查是否有创建按钮或频道信息
                create_button = self.browser_manager.find_element_safe('[aria-label*="Create" i], [aria-label*="创建" i]')
                if create_button:
                    self.logger.info("YouTube连接验证成功")
                    return True
            
            self.logger.warning("YouTube连接验证失败，可能需要登录")
            return False
            
        except Exception as e:
            self.logger.error(f"YouTube连接验证失败: {e}")
            return False            
    def publish_content(self, content: ContentModel) -> PublishResult:
        """发布内容到YouTube - 严格按照指定顺序执行"""
        try:
            # 验证内容
            errors = content.validate()
            if errors:
                return PublishResult(
                    success=False, 
                    platform=self.name,
                    error_message=f"内容验证失败: {'; '.join(errors)}"
                )
            
            # 检查是否为视频文件
            primary_media = content.primary_media
            if not primary_media or not primary_media.is_video:
                return PublishResult(
                    success=False,
                    platform=self.name,
                    error_message="YouTube只支持视频文件上传"
                )
            
            # 确保在YouTube Studio页面
            current_url = self.browser_manager.get_current_url()
            if 'studio.youtube.com' not in current_url:
                upload_url = 'https://studio.youtube.com'
                if not self.browser_manager.open_url(upload_url):
                    return PublishResult(
                        success=False,
                        platform=self.name,
                        error_message="无法访问YouTube Studio"
                    )
                time.sleep(3)
            
            # 步骤1: 点击"Create"
            if not self._click_create_button():
                return PublishResult(success=False, platform=self.name, error_message="无法点击Create按钮")
            
            # 步骤2: 点击Upload videos
            if not self._click_upload_videos():
                return PublishResult(success=False, platform=self.name, error_message="无法点击Upload videos")
            
            # 步骤3: 放入目标文件
            if not self._upload_file(content):
                return PublishResult(success=False, platform=self.name, error_message="文件上传失败")
            
            # 步骤4: 输入标题和描述
            if not self._wait_for_upload_and_fill_details(content):
                return PublishResult(success=False, platform=self.name, error_message="填写标题和描述失败")
            
            # 步骤5: 点击Next（第1次）
            if not self._click_next_button():
                return PublishResult(success=False, platform=self.name, error_message="第1次点击Next失败")
            
            # 步骤6: 点击Yes, it's made for kids
            if not self._click_made_for_kids():
                return PublishResult(success=False, platform=self.name, error_message="点击'Yes, it's made for kids'失败")
            
            # 步骤7: 点击Next（第2次）
            if not self._click_next_button():
                return PublishResult(success=False, platform=self.name, error_message="第2次点击Next失败")
            
            # 步骤8: 再次点击Next（第3次）
            if not self._click_next_button():
                return PublishResult(success=False, platform=self.name, error_message="第3次点击Next失败")
            
            # 步骤9: 再1次点击Next（第4次）
            if not self._click_next_button():
                return PublishResult(success=False, platform=self.name, error_message="第4次点击Next失败")
            
            # 步骤10: 点击Public
            if not self._click_public_option():
                return PublishResult(success=False, platform=self.name, error_message="点击Public选项失败")
            
            # 步骤11: 点击Publish完成上传
            if not self._click_publish_button():
                return PublishResult(success=False, platform=self.name, error_message="点击Publish按钮失败")
            
            # 获取视频URL
            video_url = self._get_video_url()
            
            self.logger.info(f"YouTube发布成功，视频链接: {video_url}")
            
            return PublishResult(
                success=True,
                platform=self.name,
                content_url=video_url
            )
            
        except Exception as e:
            self.logger.error(f"YouTube发布失败: {e}")
            return PublishResult(
                success=False,
                platform=self.name,
                error_message=f"发布过程中出现错误: {str(e)}"
            )
    
    def _click_made_for_kids(self) -> bool:
        """点击'Yes, it's made for kids'选项"""
        try:
            # 查找包含完整文本的选择器
            kids_selectors = [
                'tp-yt-paper-radio-button:contains("Yes, it\'s made for kids")',
                'paper-radio-button:contains("Yes, it\'s made for kids")',
                'label:contains("Yes, it\'s made for kids")',
                '[aria-label*="Yes, it\'s made for kids" i]',
                'input[aria-label*="Yes, it\'s made for kids" i]'
            ]
            
            for selector in kids_selectors:
                if self.browser_manager.click_element(selector, timeout=10):
                    self.logger.info("成功点击'Yes, it's made for kids'")
                    time.sleep(2)
                    return True
            
            # 备选方案：查找所有单选按钮，然后检查文本内容
            radio_buttons = self.browser_manager.find_elements_safe('input[type="radio"], tp-yt-paper-radio-button, paper-radio-button')
            for button in radio_buttons:
                try:
                    # 检查按钮的父元素或相关标签文本
                    parent_element = button.find_element("xpath", "..")
                    button_text = parent_element.text.lower()
                    
                    if "yes, it's made for kids" in button_text or "yes, it's made for kids" in button_text:
                        button.click()
                        self.logger.info("通过文本匹配成功点击'Yes, it's made for kids'")
                        time.sleep(2)
                        return True
                except:
                    continue
            
            # 最后的备选方案：查找所有包含"yes"和"kids"的元素
            all_elements = self.browser_manager.find_elements_safe('*')
            for element in all_elements:
                try:
                    element_text = element.text.lower()
                    if "yes, it's made for kids" in element_text:
                        # 查找这个元素内的单选按钮或可点击元素
                        clickable = element.find_elements("xpath", ".//input[@type='radio'] | .//tp-yt-paper-radio-button | .//paper-radio-button")
                        if clickable:
                            clickable[0].click()
                            self.logger.info("通过深度搜索成功点击'Yes, it's made for kids'")
                            time.sleep(2)
                            return True
                        else:
                            # 直接点击包含文本的元素
                            element.click()
                            self.logger.info("直接点击包含'Yes, it's made for kids'文本的元素")
                            time.sleep(2)
                            return True
                except:
                    continue
            
            self.logger.error("找不到'Yes, it's made for kids'选项")
            return False
            
        except Exception as e:
            self.logger.error(f"点击'Yes, it's made for kids'失败: {e}")
            return False
    
    def _click_public_option(self) -> bool:
        """点击Public可见性选项"""
        try:
            public_selectors = [
                'tp-yt-paper-radio-button[name="PUBLIC"]',
                'input[value="PUBLIC"]',
                'paper-radio-button[name="PUBLIC"]',
                'input[aria-label*="Public" i]',
                '#privacy-public'
            ]
            
            for selector in public_selectors:
                if self.browser_manager.click_element(selector, timeout=10):
                    self.logger.info("成功点击Public选项")
                    time.sleep(2)
                    return True
            
            # 备选方案：查找包含"Public"文本的元素
            public_elements = self.browser_manager.find_elements_safe('*')
            for element in public_elements:
                try:
                    if element.text.strip().lower() == "public":
                        element.click()
                        self.logger.info("通过文本匹配成功点击Public选项")
                        time.sleep(2)
                        return True
                except:
                    continue
            
            self.logger.error("找不到Public可见性选项")
            return False
            
        except Exception as e:
            self.logger.error(f"点击Public选项失败: {e}")
            return False
            
            # 获取视频URL
            video_url = self._get_video_url()
            
            self.logger.info(f"YouTube发布成功，视频链接: {video_url}")
            
            return PublishResult(
                success=True,
                platform=self.name,
                content_url=video_url
            )
            
        except Exception as e:
            self.logger.error(f"YouTube发布失败: {e}")
            return PublishResult(
                success=False,
                platform=self.name,
                error_message=f"发布过程中出现错误: {str(e)}"
            )
    
    def _click_create_button(self) -> bool:
        """点击Create按钮"""
        try:
            create_selectors = [
                'button[aria-label="Create"]',
                'button:contains("Create")',
                '[aria-label*="Create" i]',
                '#create-icon',
                'ytcp-icon-button[icon="add"]'
            ]
            
            for selector in create_selectors:
                if self.browser_manager.click_element(selector, timeout=10):
                    self.logger.info("成功点击Create按钮")
                    time.sleep(2)
                    return True
            
            self.logger.error("找不到Create按钮")
            return False
            
        except Exception as e:
            self.logger.error(f"点击Create按钮失败: {e}")
            return False
    
    def _click_upload_videos(self) -> bool:
        """点击Upload videos选项"""
        try:
            upload_selectors = [
                'tp-yt-paper-item:contains("Upload videos")',
                '[aria-label*="Upload videos" i]',
                'div:contains("Upload videos")',
                '#text-item-0',
                'ytcp-ve[slot="trigger"] tp-yt-paper-item'
            ]
            
            for selector in upload_selectors:
                if self.browser_manager.click_element(selector, timeout=10):
                    self.logger.info("成功点击Upload videos")
                    time.sleep(3)
                    return True
            
            self.logger.error("找不到Upload videos选项")
            return False
            
        except Exception as e:
            self.logger.error(f"点击Upload videos失败: {e}")
            return False
    
    def _wait_for_upload_and_fill_details(self, content: ContentModel) -> bool:
        """等待上传完成并填写详情"""
        try:
            # 等待上传完成和详情页面出现
            max_wait_time = 600  # 10分钟
            start_time = time.time()
            
            while time.time() - start_time < max_wait_time:
                # 检查是否出现了标题输入框
                title_input = self.browser_manager.find_element_safe('input[aria-label*="Title" i], #textbox[aria-label*="Title" i]')
                if title_input:
                    self.logger.info("检测到详情输入页面")
                    break
                
                # 检查上传进度
                progress_elements = self.browser_manager.find_elements_safe('.upload-progress, [role="progressbar"]')
                if progress_elements:
                    self.logger.info("视频正在上传中...")
                
                time.sleep(5)
            else:
                self.logger.error("等待上传完成超时")
                return False
            
            # 填写标题
            if not self._fill_title(content.title):
                return False
            
            # 填写描述
            if content.description and not self._fill_description(content.description):
                self.logger.warning("填写描述失败，但继续进行")
            
            return True
            
        except Exception as e:
            self.logger.error(f"等待上传和填写详情失败: {e}")
            return False
    
    def _fill_title(self, title: str) -> bool:
        """填写视频标题"""
        try:
            title_selectors = [
                'input[aria-label*="Title" i]',
                '#textbox[aria-label*="Title" i]',
                'div[aria-label*="Title" i]',
                '#movie_title'
            ]
            
            for selector in title_selectors:
                if self.browser_manager.input_text(selector, title, timeout=5):
                    self.logger.info("成功填写标题")
                    return True
            
            self.logger.error("找不到标题输入框")
            return False
            
        except Exception as e:
            self.logger.error(f"填写标题失败: {e}")
            return False
    
    def _fill_description(self, description: str) -> bool:
        """填写视频描述"""
        try:
            desc_selectors = [
                'div[aria-label*="Description" i]',
                '#textbox[aria-label*="Description" i]',
                'textarea[aria-label*="Description" i]'
            ]
            
            for selector in desc_selectors:
                if self.browser_manager.input_text(selector, description, timeout=5):
                    self.logger.info("成功填写描述")
                    return True
            
            return False
            
        except Exception as e:
            self.logger.error(f"填写描述失败: {e}")
            return False
    
    def _click_next_button(self) -> bool:
        """点击Next按钮"""
        try:
            next_selectors = [
                '#next-button',
                'button[aria-label*="Next" i]',
                'button:contains("Next")',
                'ytcp-button[label="Next"]'
            ]
            
            for selector in next_selectors:
                if self.browser_manager.click_element(selector, timeout=10):
                    self.logger.info("成功点击Next按钮")
                    time.sleep(3)
                    return True
            
            self.logger.error("找不到Next按钮")
            return False
            
        except Exception as e:
            self.logger.error(f"点击Next按钮失败: {e}")
            return False
    
    def _get_video_url(self) -> str:
        """获取视频URL"""
        try:
            # 等待页面跳转或显示成功信息
            time.sleep(10)
            
            # 尝试从当前URL获取视频ID
            current_url = self.browser_manager.get_current_url()
            
            if 'studio.youtube.com' in current_url and '/video/' in current_url:
                # 从Studio URL提取视频ID
                video_id = current_url.split('/video/')[-1].split('/')[0]
                if video_id and len(video_id) == 11:  # YouTube视频ID长度为11
                    return f"https://www.youtube.com/watch?v={video_id}"
            
            # 尝试查找页面上的视频链接
            link_selectors = [
                'a[href*="youtube.com/watch"]',
                'a[href*="/watch?v="]',
                '[data-video-id]'
            ]
            
            for selector in link_selectors:
                elements = self.browser_manager.find_elements_safe(selector)
                for element in elements:
                    href = element.get_attribute('href')
                    if href and 'watch?v=' in href:
                        return href
                    
                    video_id = element.get_attribute('data-video-id')
                    if video_id:
                        return f"https://www.youtube.com/watch?v={video_id}"
            
            # 如果无法获取具体URL，返回当前页面URL
            return current_url
            
        except Exception as e:
            self.logger.error(f"获取视频URL时出错: {e}")
            return self.browser_manager.get_current_url()
    
    def get_platform_info(self) -> PlatformInfo:
        """获取平台信息"""
        return PlatformInfo(
            name=self.name,
            display_name=self.config.get('name', 'YouTube'),
            enabled=self.enabled,
            connected=self.validate_connection()
        )
    
    def get_required_fields(self) -> list:
        """获取必需字段"""
        return ['title', 'media_files']
    
    def get_supported_file_types(self) -> list:
        """获取支持的文件类型"""
        return ['mp4', 'mov', 'avi', 'wmv', 'flv', 'webm', 'mkv', 'm4v']
    
    def prepare_content(self, content: ContentModel) -> ContentModel:
        """预处理内容数据"""
        # YouTube特定的内容预处理
        if content.primary_media and content.primary_media.is_video:
            # 检查文件大小限制 (256GB)
            max_size = 256 * 1024 * 1024 * 1024  # 256GB in bytes
            if content.primary_media.file_size > max_size:
                self.logger.warning(f"文件大小 {content.primary_media.file_size / (1024**3):.1f}GB 超过YouTube限制")
        
        return content
    
    def _click_publish_button(self) -> bool:
        """点击Publish按钮"""
        try:
            publish_selectors = [
                '#done-button',
                'button[aria-label*="Publish" i]',
                'button:contains("Publish")',
                'ytcp-button[label="Publish"]'
            ]
            
            for selector in publish_selectors:
                if self.browser_manager.click_element(selector, timeout=10):
                    self.logger.info("成功点击Publish按钮")
                    time.sleep(5)
                    return True
            
            self.logger.error("找不到Publish按钮")
            return False
            
        except Exception as e:
            self.logger.error(f"点击Publish按钮失败: {e}")
            return False
    
    def _upload_file(self, content: ContentModel) -> bool:
        """上传文件"""
        try:
            primary_media = content.primary_media
            if not primary_media:
                self.logger.error("没有找到主要媒体文件")
                return False
            
            # 查找文件输入元素
            file_input = self.browser_manager.wait_for_element(
                self.selectors['file_input'], 
                timeout=15
            )
            
            if not file_input:
                # 尝试点击上传按钮
                upload_buttons = [
                    '[aria-label*="upload" i]',
                    '[aria-label*="上传" i]',
                    'button:contains("SELECT FILES")',
                    'button:contains("选择文件")',
                    '.upload-button'
                ]
                
                for selector in upload_buttons:
                    if self.browser_manager.click_element(selector, timeout=5):
                        time.sleep(2)
                        file_input = self.browser_manager.wait_for_element(
                            self.selectors['file_input'], 
                            timeout=10
                        )
                        if file_input:
                            break
            
            if not file_input:
                self.logger.error("无法找到文件上传输入框")
                return False
            
            # 上传文件
            if self.browser_manager.upload_file(
                self.selectors['file_input'], 
                primary_media.file_path
            ):
                self.logger.info(f"文件上传成功: {primary_media.file_name}")
                return True
            
            return False
            
        except Exception as e:
            self.logger.error(f"上传文件时出错: {e}")
            return False
    
    def _wait_for_upload_complete(self) -> bool:
        """等待上传完成"""
        try:
            max_wait_time = 600  # 10分钟最大等待时间
            start_time = time.time()
            
            self.logger.info("等待文件上传和处理完成...")
            
            while time.time() - start_time < max_wait_time:
                # 检查是否出现了详情编辑界面
                title_input = self.browser_manager.find_element_safe(self.selectors['title_input'])
                if title_input:
                    self.logger.info("文件上传并处理完成")
                    return True
                
                # 检查是否有上传进度
                progress_elements = self.browser_manager.find_elements_safe(self.selectors['upload_progress'])
                if progress_elements:
                    self.logger.info("文件正在上传中...")
                
                # 检查是否有处理消息
                processing_elements = self.browser_manager.find_elements_safe(self.selectors['processing_message'])
                if processing_elements:
                    self.logger.info("文件正在处理中...")
                
                time.sleep(5)
            
            self.logger.error("等待上传完成超时")
            return False
            
        except Exception as e:
            self.logger.error(f"等待上传完成时出错: {e}")
            return False
    
    def _fill_video_details(self, content: ContentModel) -> bool:
        """填写视频详情"""
        try:
            # 填写标题
            title_selectors = [
                '#textbox[aria-label*="title" i]',
                '#textbox[aria-label*="标题" i]',
                'input[aria-label*="title" i]',
                'textarea[aria-label*="title" i]'
            ]
            
            title_filled = False
            for selector in title_selectors:
                if self.browser_manager.input_text(selector, content.title, timeout=5):
                    title_filled = True
                    break
            
            if not title_filled:
                self.logger.error("填写标题失败")
                return False
            
            time.sleep(2)
            
            # 填写描述
            if content.description:
                description_selectors = [
                    '#textbox[aria-label*="description" i]',
                    '#textbox[aria-label*="描述" i]',
                    'textarea[aria-label*="description" i]',
                    'div[aria-label*="description" i]'
                ]
                
                for selector in description_selectors:
                    if self.browser_manager.input_text(selector, content.description, timeout=5):
                        break
            
            self.logger.info("视频详情填写完成")
            return True
            
        except Exception as e:
            self.logger.error(f"填写详情时出错: {e}")
            return False
    
    def _set_visibility(self, visibility: str) -> bool:
        """设置视频可见性"""
        try:
            # 点击可见性选项
            visibility_map = {
                'public': ['PUBLIC', '公开'],
                'private': ['PRIVATE', '私享'],
                'unlisted': ['UNLISTED', '不公开']
            }
            
            target_visibility = visibility_map.get(visibility.lower(), ['PUBLIC', '公开'])
            
            # 查找可见性按钮
            visibility_selectors = [
                f'tp-yt-paper-radio-button[name="{target_visibility[0]}"]',
                f'[aria-label*="{target_visibility[0]}" i]',
                f'[aria-label*="{target_visibility[1]}" i]'
            ]
            
            for selector in visibility_selectors:
                if self.browser_manager.click_element(selector, timeout=5):
                    self.logger.info(f"设置可见性为: {visibility}")
                    return True
            
            self.logger.warning("设置可见性失败，使用默认设置")
            return True  # 不阻断发布流程
            
        except Exception as e:
            self.logger.error(f"设置可见性时出错: {e}")
            return True  # 不阻断发布流程
    
    def _navigate_to_publish(self) -> bool:
        """导航到发布页面"""
        try:
            # 可能需要点击多个"下一步"按钮
            max_steps = 3
            
            for step in range(max_steps):
                # 查找下一步按钮
                next_selectors = [
                    '#next-button',
                    'button:contains("下一步")',
                    'button:contains("Next")',
                    '[aria-label*="next" i]',
                    '[aria-label*="下一步" i]'
                ]
                
                next_clicked = False
                for selector in next_selectors:
                    if self.browser_manager.click_element(selector, timeout=5):
                        next_clicked = True
                        time.sleep(2)
                        break
                
                if not next_clicked:
                    # 检查是否已经到了发布页面
                    publish_button = self.browser_manager.find_element_safe(self.selectors['publish_button'])
                    if publish_button:
                        return True
                    
                    # 如果没有下一步按钮，可能已经在发布页面
                    break
                
                time.sleep(2)
            
            return True
            
        except Exception as e:
            self.logger.error(f"导航到发布页面时出错: {e}")
            return False
    
    def _publish_video(self) -> bool:
        """发布视频"""
        try:
            # 导航到发布页面
            if not self._navigate_to_publish():
                self.logger.warning("导航到发布页面失败，尝试直接查找发布按钮")
            
            # 查找并点击发布按钮
            publish_selectors = [
                '#done-button',
                'button:contains("发布")',
                'button:contains("Publish")',
                '[aria-label*="publish" i]',
                '[aria-label*="发布" i]'
            ]
            
            for selector in publish_selectors:
                if self.browser_manager.click_element(selector, timeout=10):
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
            # 等待页面跳转或显示成功信息
            time.sleep(10)
            
            # 尝试从当前URL获取视频ID
            current_url = self.browser_manager.get_current_url()
            
            if 'studio.youtube.com' in current_url and '/video/' in current_url:
                # 从Studio URL提取视频ID
                video_id = current_url.split('/video/')[-1].split('/')[0]
                if video_id and len(video_id) == 11:  # YouTube视频ID长度为11
                    return f"https://www.youtube.com/watch?v={video_id}"
            
            # 尝试查找页面上的视频链接
            link_selectors = [
                'a[href*="youtube.com/watch"]',
                'a[href*="/watch?v="]',
                '[data-video-id]'
            ]
            
            for selector in link_selectors:
                elements = self.browser_manager.find_elements_safe(selector)
                for element in elements:
                    href = element.get_attribute('href')
                    if href and 'watch?v=' in href:
                        return href
                    
                    video_id = element.get_attribute('data-video-id')
                    if video_id:
                        return f"https://www.youtube.com/watch?v={video_id}"
            
            # 如果无法获取具体URL，返回当前页面URL
            return current_url
            
        except Exception as e:
            self.logger.error(f"获取视频URL时出错: {e}")
            return self.browser_manager.get_current_url()
    
    def get_platform_info(self) -> PlatformInfo:
        """获取平台信息"""
        return PlatformInfo(
            name=self.name,
            display_name=self.config.get('name', 'YouTube'),
            enabled=self.enabled,
            connected=self.validate_connection()
        )
    
    def get_required_fields(self) -> list:
        """获取必需字段"""
        return ['title', 'media_files']
    
    def get_supported_file_types(self) -> list:
        """获取支持的文件类型"""
        return ['mp4', 'mov', 'avi', 'wmv', 'flv', 'webm', 'mkv', 'm4v']
    
    def prepare_content(self, content: ContentModel) -> ContentModel:
        """预处理内容数据"""
        # YouTube特定的内容预处理
        if content.primary_media and content.primary_media.is_video:
            # 检查文件大小限制 (256GB)
            max_size = 256 * 1024 * 1024 * 1024  # 256GB in bytes
            if content.primary_media.file_size > max_size:
                self.logger.warning(f"文件大小 {content.primary_media.file_size / (1024**3):.1f}GB 超过YouTube限制")
        
        return content