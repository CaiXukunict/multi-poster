from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
from datetime import datetime
import os

@dataclass
class MediaFile:
    """媒体文件模型"""
    file_path: str
    file_type: str = ""
    file_size: int = 0
    file_name: str = ""
    duration: Optional[float] = None
    resolution: Optional[str] = None
    
    def __post_init__(self):
        if not os.path.exists(self.file_path):
            raise FileNotFoundError(f"文件不存在: {self.file_path}")
        
        # 自动设置文件信息
        self.file_name = os.path.basename(self.file_path)
        self.file_size = os.path.getsize(self.file_path)
        
        # 根据文件扩展名确定类型
        ext = os.path.splitext(self.file_path)[1].lower()
        if ext in ['.mp4', '.avi', '.mov', '.mkv', '.webm', '.flv', '.wmv', '.m4v']:
            self.file_type = 'video'
        elif ext in ['.jpg', '.jpeg', '.png', '.gif', '.webp', '.bmp', '.tiff']:
            self.file_type = 'image'
        else:
            self.file_type = 'unknown'
    
    @property
    def is_video(self) -> bool:
        return self.file_type == 'video'
    
    @property
    def is_image(self) -> bool:
        return self.file_type == 'image'

@dataclass
class ContentModel:
    """内容发布模型"""
    title: str
    description: str = ""
    media_files: List[MediaFile] = field(default_factory=list)
    tags: List[str] = field(default_factory=list)
    visibility: str = "public"  # public, private, unlisted, friends
    schedule_time: Optional[datetime] = None
    thumbnail_path: Optional[str] = None
    
    # 平台特定数据
    platform_specific: Dict[str, Any] = field(default_factory=dict)
    
    def add_media_file(self, file_path: str) -> bool:
        """添加媒体文件"""
        try:
            media_file = MediaFile(file_path=file_path)
            self.media_files.append(media_file)
            return True
        except Exception as e:
            print(f"添加文件失败: {e}")
            return False
    
    def remove_media_file(self, index: int) -> bool:
        """移除媒体文件"""
        try:
            if 0 <= index < len(self.media_files):
                self.media_files.pop(index)
                return True
            return False
        except Exception:
            return False
    
    def clear_media_files(self):
        """清空所有媒体文件"""
        self.media_files.clear()
    
    @property
    def has_media(self) -> bool:
        return len(self.media_files) > 0
    
    @property
    def primary_media(self) -> Optional[MediaFile]:
        """获取主要媒体文件（第一个）"""
        return self.media_files[0] if self.media_files else None
    
    def validate(self) -> List[str]:
        """验证内容有效性"""
        errors = []
        
        if not self.title.strip():
            errors.append("标题不能为空")
        
        if not self.media_files:
            errors.append("至少需要一个媒体文件")
        
        for i, media in enumerate(self.media_files):
            if not os.path.exists(media.file_path):
                errors.append(f"文件 {i+1} 不存在: {media.file_name}")
        
        return errors

@dataclass
class PublishResult:
    """发布结果模型"""
    success: bool
    platform: str
    content_url: Optional[str] = None
    error_message: Optional[str] = None
    published_at: Optional[datetime] = None
    retry_count: int = 0
    
    def __post_init__(self):
        if self.success and self.published_at is None:
            self.published_at = datetime.now()

@dataclass
class PlatformInfo:
    """平台信息模型"""
    name: str
    display_name: str
    enabled: bool
    connected: bool = False
    last_check: Optional[datetime] = None
    
    def update_connection_status(self, connected: bool):
        """更新连接状态"""
        self.connected = connected
        self.last_check = datetime.now()