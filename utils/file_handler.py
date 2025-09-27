import os
import mimetypes
from typing import List, Tuple
from PIL import Image
import subprocess

class FileHandler:
    """文件处理工具类"""
    
    # 支持的视频格式
    VIDEO_EXTENSIONS = ['.mp4', '.avi', '.mov', '.mkv', '.webm', '.flv', '.wmv', '.m4v']
    
    # 支持的图片格式
    IMAGE_EXTENSIONS = ['.jpg', '.jpeg', '.png', '.gif', '.webp', '.bmp', '.tiff']
    
    @staticmethod
    def is_video_file(file_path: str) -> bool:
        """检查是否为视频文件"""
        ext = os.path.splitext(file_path)[1].lower()
        return ext in FileHandler.VIDEO_EXTENSIONS
    
    @staticmethod
    def is_image_file(file_path: str) -> bool:
        """检查是否为图片文件"""
        ext = os.path.splitext(file_path)[1].lower()
        return ext in FileHandler.IMAGE_EXTENSIONS
    
    @staticmethod
    def is_supported_file(file_path: str) -> bool:
        """检查是否为支持的文件格式"""
        return FileHandler.is_video_file(file_path) or FileHandler.is_image_file(file_path)
    
    @staticmethod
    def get_file_type(file_path: str) -> str:
        """获取文件类型"""
        if FileHandler.is_video_file(file_path):
            return 'video'
        elif FileHandler.is_image_file(file_path):
            return 'image'
        else:
            return 'unknown'
    
    @staticmethod
    def get_file_size_mb(file_path: str) -> float:
        """获取文件大小（MB）"""
        try:
            size_bytes = os.path.getsize(file_path)
            return size_bytes / (1024 * 1024)
        except:
            return 0
    
    @staticmethod
    def get_image_dimensions(file_path: str) -> Tuple[int, int]:
        """获取图片尺寸"""
        try:
            with Image.open(file_path) as img:
                return img.size
        except:
            return (0, 0)
    
    @staticmethod
    def get_video_duration(file_path: str) -> float:
        """获取视频时长（秒）"""
        try:
            # 使用ffprobe获取视频信息
            cmd = [
                'ffprobe',
                '-v', 'quiet',
                '-print_format', 'json',
                '-show_format',
                file_path
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            if result.returncode == 0:
                import json
                data = json.loads(result.stdout)
                duration = float(data['format']['duration'])
                return duration
        except:
            pass
        
        return 0
    
    @staticmethod
    def validate_file_for_platform(file_path: str, platform: str) -> Tuple[bool, str]:
        """验证文件是否适合指定平台"""
        if not os.path.exists(file_path):
            return False, "文件不存在"
        
        file_type = FileHandler.get_file_type(file_path)
        file_size_mb = FileHandler.get_file_size_mb(file_path)
        
        if platform.lower() == 'youtube':
            # YouTube规则
            if file_type == 'video':
                if file_size_mb > 256 * 1024:  # 256GB
                    return False, "视频文件过大（最大256GB）"
                
                duration = FileHandler.get_video_duration(file_path)
                if duration > 12 * 3600:  # 12小时
                    return False, "视频时长过长（最大12小时）"
            
            elif file_type == 'image':
                return False, "YouTube不支持图片上传"
            
            else:
                return False, "不支持的文件格式"
        
        elif platform.lower() == 'tiktok':
            # TikTok规则
            if file_type == 'video':
                if file_size_mb > 4 * 1024:  # 4GB
                    return False, "视频文件过大（最大4GB）"
                
                duration = FileHandler.get_video_duration(file_path)
                if duration > 10 * 60:  # 10分钟
                    return False, "视频时长过长（最大10分钟）"
                    
                # 检查分辨率
                width, height = FileHandler.get_image_dimensions(file_path)
                if width > 0 and height > 0:
                    aspect_ratio = width / height
                    if aspect_ratio < 0.5 or aspect_ratio > 2:
                        return False, "视频宽高比不符合要求（推荐9:16或16:9）"
            
            elif file_type == 'image':
                return False, "TikTok主要支持视频内容"
            
            else:
                return False, "不支持的文件格式"
        
        return True, "文件验证通过"
    
    @staticmethod
    def get_thumbnail_from_video(video_path: str, output_path: str = None, time_offset: float = 1.0) -> str:
        """从视频提取缩略图"""
        try:
            if not output_path:
                base_name = os.path.splitext(os.path.basename(video_path))[0]
                output_path = f"{base_name}_thumbnail.jpg"
            
            cmd = [
                'ffmpeg',
                '-i', video_path,
                '-ss', str(time_offset),
                '-vframes', '1',
                '-y',  # 覆盖输出文件
                output_path
            ]
            
            result = subprocess.run(cmd, capture_output=True, timeout=30)
            if result.returncode == 0 and os.path.exists(output_path):
                return output_path
        except:
            pass
        
        return ""
    
    @staticmethod
    def compress_image(image_path: str, output_path: str = None, quality: int = 85, max_size: Tuple[int, int] = (1920, 1080)) -> str:
        """压缩图片"""
        try:
            if not output_path:
                base_name = os.path.splitext(image_path)[0]
                output_path = f"{base_name}_compressed.jpg"
            
            with Image.open(image_path) as img:
                # 转换为RGB（如果需要）
                if img.mode in ('RGBA', 'LA', 'P'):
                    img = img.convert('RGB')
                
                # 调整尺寸
                img.thumbnail(max_size, Image.Resampling.LANCZOS)
                
                # 保存压缩后的图片
                img.save(output_path, 'JPEG', quality=quality, optimize=True)
                
                return output_path
        except Exception as e:
            print(f"图片压缩失败: {e}")
            return ""
    
    @staticmethod
    def get_supported_extensions_for_platform(platform: str) -> List[str]:
        """获取平台支持的文件扩展名"""
        if platform.lower() == 'youtube':
            return FileHandler.VIDEO_EXTENSIONS
        elif platform.lower() == 'tiktok':
            return FileHandler.VIDEO_EXTENSIONS
        else:
            return FileHandler.VIDEO_EXTENSIONS + FileHandler.IMAGE_EXTENSIONS
