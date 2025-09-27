from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.keys import Keys
from selenium.common.exceptions import TimeoutException, WebDriverException, NoSuchElementException
import time
import os
import logging
import platform

class BrowserManager:
    """浏览器管理器 - 简化备用版本"""
    
    def __init__(self):
        self.driver = None
        self.wait = None
        self.logger = logging.getLogger(__name__)
        self.system = platform.system()
        
    def initialize_chrome(self, headless: bool = False, profile_path: str = None) -> bool:
        """初始化Chrome浏览器 - 修复版本"""
        try:
            chrome_options = Options()
            
            # 基本选项配置
            chrome_options.add_argument("--no-sandbox")
            chrome_options.add_argument("--disable-dev-shm-usage")
            chrome_options.add_argument("--disable-blink-features=AutomationControlled")
            chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
            chrome_options.add_experimental_option('useAutomationExtension', False)
            
            if headless:
                chrome_options.add_argument("--headless")
            
            # 尝试多种方法初始化Chrome
            success = False
            error_messages = []
            
            # 方法1: 尝试使用系统PATH中的chromedriver
            try:
                self.driver = webdriver.Chrome(options=chrome_options)
                self.logger.info("使用系统chromedriver成功")
                success = True
                
            except Exception as e1:
                error_messages.append(f"系统chromedriver: {e1}")
                self.logger.warning(f"系统chromedriver失败: {e1}")
                
                # 方法2: 使用WebDriverManager (简化版)
                try:
                    from webdriver_manager.chrome import ChromeDriverManager
                    
                    # 简化的WebDriverManager使用
                    driver_path = ChromeDriverManager().install()
                    service = Service(driver_path)
                    self.driver = webdriver.Chrome(service=service, options=chrome_options)
                    self.logger.info("使用WebDriverManager成功")
                    success = True
                    
                except Exception as e2:
                    error_messages.append(f"WebDriverManager: {e2}")
                    self.logger.warning(f"WebDriverManager失败: {e2}")
                    
                    # 方法3: 尝试常见的chromedriver路径
                    common_paths = [
                        "./chromedriver.exe",
                        "./chromedriver",
                        "chromedriver.exe",
                        "chromedriver"
                    ]
                    
                    for path in common_paths:
                        try:
                            if os.path.exists(path):
                                service = Service(path)
                                self.driver = webdriver.Chrome(service=service, options=chrome_options)
                                self.logger.info(f"使用本地chromedriver成功: {path}")
                                success = True
                                break
                        except Exception as e3:
                            error_messages.append(f"本地路径 {path}: {e3}")
                            continue
            
            if not success:
                # 所有方法都失败了
                error_detail = "\n".join(error_messages)
                raise Exception(f"""
Chrome浏览器初始化失败！

尝试的方法都失败了：
{error_detail}

解决方案：
1. 确保Chrome浏览器已安装并是最新版本
2. 手动下载ChromeDriver：
   - 访问: https://googlechromelabs.github.io/chrome-for-testing/
   - 下载与Chrome版本匹配的驱动
   - 将chromedriver.exe放在项目目录中

3. 或者将chromedriver.exe添加到系统PATH中
""")
            
            # 成功初始化后的设置
            try:
                # 隐藏自动化特征
                self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
            except:
                pass
            
            # 设置窗口大小
            self.driver.set_window_size(1366, 768)
            
            # 设置等待对象
            self.wait = WebDriverWait(self.driver, 10)
            
            self.logger.info("Chrome浏览器初始化成功")
            return True
            
        except Exception as e:
            self.logger.error(f"Chrome初始化失败: {e}")
            return False
    
    def open_url(self, url: str, timeout: int = 30) -> bool:
        """打开指定URL"""
        try:
            if not self.driver:
                raise Exception("浏览器未初始化")
            
            self.driver.get(url)
            time.sleep(3)  # 等待页面开始加载
            
            self.logger.info(f"成功打开URL: {url}")
            return True
            
        except Exception as e:
            self.logger.error(f"打开URL失败 {url}: {e}")
            return False
    
    def wait_for_element(self, selector: str, by: By = By.CSS_SELECTOR, timeout: int = 30):
        """等待元素出现"""
        try:
            wait = WebDriverWait(self.driver, timeout)
            element = wait.until(EC.presence_of_element_located((by, selector)))
            return element
        except TimeoutException:
            self.logger.error(f"等待元素超时: {selector}")
            return None
    
    def wait_for_clickable(self, selector: str, by: By = By.CSS_SELECTOR, timeout: int = 30):
        """等待元素可点击"""
        try:
            wait = WebDriverWait(self.driver, timeout)
            element = wait.until(EC.element_to_be_clickable((by, selector)))
            return element
        except TimeoutException:
            self.logger.error(f"等待元素可点击超时: {selector}")
            return None
    
    def find_element_safe(self, selector: str, by: By = By.CSS_SELECTOR):
        """安全查找元素"""
        try:
            return self.driver.find_element(by, selector)
        except NoSuchElementException:
            return None
    
    def find_elements_safe(self, selector: str, by: By = By.CSS_SELECTOR):
        """安全查找多个元素"""
        try:
            return self.driver.find_elements(by, selector)
        except Exception:
            return []
    
    def click_element(self, selector: str, by: By = By.CSS_SELECTOR, timeout: int = 30) -> bool:
        """点击元素"""
        try:
            element = self.wait_for_clickable(selector, by, timeout)
            if element:
                element.click()
                self.logger.info(f"成功点击元素: {selector}")
                return True
            return False
        except Exception as e:
            self.logger.error(f"点击元素失败 {selector}: {e}")
            return False
    
    def input_text(self, selector: str, text: str, by: By = By.CSS_SELECTOR, 
                   clear: bool = True, timeout: int = 30) -> bool:
        """输入文字"""
        try:
            element = self.wait_for_element(selector, by, timeout)
            if element:
                if clear:
                    element.clear()
                element.send_keys(text)
                self.logger.info(f"成功输入文字到元素: {selector}")
                return True
            return False
        except Exception as e:
            self.logger.error(f"输入文字失败 {selector}: {e}")
            return False
    
    def upload_file(self, selector: str, file_path: str, by: By = By.CSS_SELECTOR, 
                    timeout: int = 30) -> bool:
        """上传文件"""
        try:
            if not os.path.exists(file_path):
                raise FileNotFoundError(f"文件不存在: {file_path}")
            
            abs_file_path = os.path.abspath(file_path)
            element = self.wait_for_element(selector, by, timeout)
            if element:
                element.send_keys(abs_file_path)
                self.logger.info(f"成功上传文件: {file_path}")
                return True
            return False
        except Exception as e:
            self.logger.error(f"上传文件失败 {file_path}: {e}")
            return False
    
    def execute_script(self, script: str, *args):
        """执行JavaScript脚本"""
        try:
            return self.driver.execute_script(script, *args)
        except Exception as e:
            self.logger.error(f"执行脚本失败: {e}")
            return None
    
    def take_screenshot(self, filename: str = None) -> str:
        """截屏"""
        try:
            if not filename:
                filename = f"screenshots/screenshot_{int(time.time())}.png"
            
            os.makedirs(os.path.dirname(filename), exist_ok=True)
            self.driver.save_screenshot(filename)
            self.logger.info(f"截屏保存: {filename}")
            return filename
        except Exception as e:
            self.logger.error(f"截屏失败: {e}")
            return None
    
    def get_current_url(self) -> str:
        """获取当前URL"""
        try:
            return self.driver.current_url if self.driver else ""
        except Exception:
            return ""
    
    def open_url_in_new_tab(self, url: str, timeout: int = 30) -> bool:
        """在新标签页中打开URL"""
        try:
            if not self.driver:
                raise Exception("浏览器未初始化")
            
            # 使用JavaScript在新标签页中打开URL
            self.driver.execute_script(f"window.open('{url}', '_blank');")
            time.sleep(2)
            
            # 切换到新标签页
            if len(self.driver.window_handles) > 1:
                self.driver.switch_to.window(self.driver.window_handles[-1])
                time.sleep(3)
                
                self.logger.info(f"在新标签页中成功打开URL: {url}")
                return True
            else:
                self.logger.error("未能创建新标签页")
                return False
            
        except Exception as e:
            self.logger.error(f"在新标签页中打开URL失败 {url}: {e}")
            return False
    
    def get_current_tab_count(self) -> int:
        """获取当前标签页数量"""
        try:
            return len(self.driver.window_handles) if self.driver else 0
        except Exception:
            return 0
    
    def switch_to_tab(self, tab_index: int) -> bool:
        """切换到指定标签页"""
        try:
            if 0 <= tab_index < len(self.driver.window_handles):
                self.driver.switch_to.window(self.driver.window_handles[tab_index])
                self.logger.info(f"切换到标签页 {tab_index}")
                return True
            return False
        except Exception as e:
            self.logger.error(f"切换标签页失败: {e}")
            return False
    
    def close_current_tab(self):
        """关闭当前标签页"""
        try:
            if len(self.driver.window_handles) > 1:
                self.driver.close()
                # 切换到最后一个标签页
                self.driver.switch_to.window(self.driver.window_handles[-1])
                self.logger.info("已关闭当前标签页")
            else:
                self.logger.warning("只有一个标签页，不能关闭")
        except Exception as e:
            self.logger.error(f"关闭标签页失败: {e}")
    
    def close_all_tabs_except_first(self):
        """关闭除第一个标签页外的所有标签页"""
        try:
            while len(self.driver.window_handles) > 1:
                # 切换到最后一个标签页并关闭
                self.driver.switch_to.window(self.driver.window_handles[-1])
                self.driver.close()
            
            # 切换回第一个标签页
            if len(self.driver.window_handles) > 0:
                self.driver.switch_to.window(self.driver.window_handles[0])
                
            self.logger.info("已关闭所有额外标签页")
        except Exception as e:
            self.logger.error(f"关闭标签页失败: {e}")
    
    def wait_for_tab_load(self, timeout: int = 30) -> bool:
        """等待当前标签页加载完成"""
        try:
            # 等待页面加载完成
            WebDriverWait(self.driver, timeout).until(
                lambda driver: driver.execute_script("return document.readyState") == "complete"
            )
            return True
        except Exception as e:
            self.logger.error(f"等待标签页加载失败: {e}")
            return False
    
    def quit(self):
        """关闭浏览器"""
        try:
            if self.driver:
                self.driver.quit()
                self.driver = None
                self.wait = None
                self.logger.info("浏览器已关闭")
        except Exception as e:
            self.logger.error(f"关闭浏览器失败: {e}")
    
    def __del__(self):
        """析构函数，确保浏览器被关闭"""
        self.quit()