from abc import ABC, abstractmethod
from typing import Dict, Any, List
from .content_model import ContentModel, PublishResult, PlatformInfo

class IPlatform(ABC):
    """平台适配器抽象接口"""
    
    def __init__(self, name: str, config: Dict[str, Any], browser_manager):
        self.name = name
        self.config = config
        self.browser_manager = browser_manager
        self.enabled = config.get('enabled', False)
    
    @abstractmethod
    def validate_connection(self) -> bool:
        """验证平台连接状态"""
        pass
    
    @abstractmethod
    def publish_content(self, content: ContentModel) -> PublishResult:
        """发布内容到平台"""
        pass
    
    @abstractmethod
    def get_platform_info(self) -> PlatformInfo:
        """获取平台基本信息"""
        pass
    
    def get_required_fields(self) -> List[str]:
        """获取该平台必需的字段"""
        return ['title', 'media_files']
    
    def get_supported_file_types(self) -> List[str]:
        """获取支持的文件类型"""
        return ['mp4', 'avi', 'mov', 'jpg', 'png']
    
    def prepare_content(self, content: ContentModel) -> ContentModel:
        """预处理内容数据（可被子类重写）"""
        return content
    
    def get_upload_url(self) -> str:
        """获取上传URL"""
        return self.config.get('upload_url', '')
    
    def get_selector(self, element_name: str) -> str:
        """获取页面元素选择器"""
        selectors = self.config.get('selectors', {})
        return selectors.get(element_name, '')
    
    def get_wait_timeout(self) -> int:
        """获取等待超时时间"""
        return self.config.get('wait_timeout', 30)

class PlatformFactory:
    """平台工厂类"""
    
    @staticmethod
    def create_platform(platform_type: str, config: Dict[str, Any], browser_manager) -> IPlatform:
        """创建平台实例"""
        if platform_type.lower() == 'youtube':
            from platforms.youtube_adapter import YouTubeAdapter
            return YouTubeAdapter(platform_type, config, browser_manager)
        elif platform_type.lower() == 'tiktok':
            raise ValueError(f"不支持的平台类型: {platform_type}")
        else:
            raise ValueError(f"不支持的平台类型: {platform_type}")
    
    @staticmethod
    def get_supported_platforms() -> List[str]:
        """获取支持的平台列表"""
        return ['youtube', 'tiktok']