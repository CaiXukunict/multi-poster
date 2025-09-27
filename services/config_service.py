import os
from typing import Dict, Any
import logging

class ConfigService:
    """配置服务类 - 简化版本"""
    
    def __init__(self, config_path: str = "config/platforms.yaml"):
        self.config_path = config_path
        self.logger = logging.getLogger(__name__)
        
        # 简化的默认配置
        self.config = {
            'platforms': {
                'youtube': {
                    'name': 'YouTube',
                    'enabled': True,
                    'upload_url': 'https://studio.youtube.com/channel/*/videos/upload',
                    'login_check_url': 'https://studio.youtube.com',
                    'wait_timeout': 30
                },
                'tiktok': {
                    'name': 'TikTok',
                    'enabled': True,
                    'upload_url': 'https://www.tiktok.com/creator-center/upload',
                    'login_check_url': 'https://www.tiktok.com/creator-center',
                    'wait_timeout': 30
                }
            },
            'settings': {
                'default_visibility': 'public',
                'auto_retry': True,
                'retry_count': 3,
                'retry_delay': 5
            }
        }
    
    def load_config(self):
        """加载配置文件"""
        try:
            # 简化版本：使用默认配置
            self.logger.info("使用默认配置")
        except Exception as e:
            self.logger.error(f"加载配置文件失败: {e}")
    
    def save_config(self):
        """保存配置文件"""
        try:
            # 确保目录存在
            os.makedirs(os.path.dirname(self.config_path), exist_ok=True)
            self.logger.info("配置已保存（简化版本）")
        except Exception as e:
            self.logger.error(f"保存配置文件失败: {e}")
    
    def get_platforms_config(self) -> Dict[str, Any]:
        """获取平台配置"""
        return self.config.get('platforms', {})
    
    def get_platform_config(self, platform_name: str) -> Dict[str, Any]:
        """获取单个平台配置"""
        platforms = self.get_platforms_config()
        return platforms.get(platform_name, {})
    
    def get_settings(self) -> Dict[str, Any]:
        """获取应用设置"""
        return self.config.get('settings', {})
    
    def get_setting(self, key: str, default=None):
        """获取单个设置值"""
        settings = self.get_settings()
        return settings.get(key, default)
    
    def update_platform_config(self, platform_name: str, config: Dict[str, Any]):
        """更新平台配置"""
        if 'platforms' not in self.config:
            self.config['platforms'] = {}
        
        self.config['platforms'][platform_name] = config
        self.save_config()
    
    def update_setting(self, key: str, value: Any):
        """更新设置值"""
        if 'settings' not in self.config:
            self.config['settings'] = {}
        
        self.config['settings'][key] = value
        self.save_config()
    
    def enable_platform(self, platform_name: str, enabled: bool = True):
        """启用/禁用平台"""
        platform_config = self.get_platform_config(platform_name)
        if platform_config:
            platform_config['enabled'] = enabled
            self.update_platform_config(platform_name, platform_config)
    
    def is_platform_enabled(self, platform_name: str) -> bool:
        """检查平台是否启用"""
        platform_config = self.get_platform_config(platform_name)
        return platform_config.get('enabled', False)
    
    def get_default_visibility(self) -> str:
        """获取默认可见性设置"""
        return self.get_setting('default_visibility', 'public')
    
    def get_retry_settings(self) -> Dict[str, Any]:
        """获取重试设置"""
        return {
            'auto_retry': self.get_setting('auto_retry', True),
            'retry_count': self.get_setting('retry_count', 3),
            'retry_delay': self.get_setting('retry_delay', 5)
        }