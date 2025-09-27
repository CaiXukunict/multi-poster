import tkinter as tk
from tkinter import ttk, messagebox
from typing import List, Callable, Dict

class PlatformSelectorWidget(tk.Frame):
    """平台选择组件"""
    
    def __init__(self, parent, platforms: List[str], callback: Callable = None, **kwargs):
        super().__init__(parent, **kwargs)
        self.platforms = platforms
        self.callback = callback
        self.platform_vars = {}
        self.status_labels = {}
        
        self.setup_ui()
    
    def setup_ui(self):
        """设置UI"""
        # 标题
        title_label = tk.Label(
            self,
            text="选择发布平台",
            font=('Arial', 12, 'bold')
        )
        title_label.pack(anchor=tk.W, pady=(0, 10))
        
        # 平台选择框架
        self.platforms_frame = tk.Frame(self)
        self.platforms_frame.pack(fill=tk.X)
        
        # 为每个平台创建复选框
        for platform in self.platforms:
            self.create_platform_checkbox(platform)
        
        # 操作按钮框架
        buttons_frame = tk.Frame(self)
        buttons_frame.pack(fill=tk.X, pady=(10, 0))
        
        # 全选按钮
        self.select_all_btn = ttk.Button(
            buttons_frame,
            text="全选",
            command=self.select_all
        )
        self.select_all_btn.pack(side=tk.LEFT, padx=(0, 5))
        
        # 全不选按钮
        self.deselect_all_btn = ttk.Button(
            buttons_frame,
            text="全不选",
            command=self.deselect_all
        )
        self.deselect_all_btn.pack(side=tk.LEFT, padx=(0, 5))
        
        # 检查连接按钮
        self.check_connections_btn = ttk.Button(
            buttons_frame,
            text="检查连接",
            command=self.check_connections
        )
        self.check_connections_btn.pack(side=tk.LEFT)
    
    def create_platform_checkbox(self, platform: str):
        """为平台创建复选框"""
        # 平台框架
        platform_frame = tk.Frame(self.platforms_frame)
        platform_frame.pack(fill=tk.X, pady=2)
        
        # 复选框变量
        var = tk.BooleanVar()
        var.set(True)  # 默认选中
        self.platform_vars[platform] = var
        
        # 复选框
        checkbox = tk.Checkbutton(
            platform_frame,
            text=platform.title(),
            variable=var,
            font=('Arial', 11),
            command=self.on_selection_change
        )
        checkbox.pack(side=tk.LEFT)
        
        # 状态标签
        status_label = tk.Label(
            platform_frame,
            text="未检查",
            fg="gray",
            font=('Arial', 9)
        )
        status_label.pack(side=tk.RIGHT)
        self.status_labels[platform] = status_label
    
    def on_selection_change(self):
        """选择改变时的回调"""
        if self.callback:
            selected = self.get_selected_platforms()
            self.callback(selected)
    
    def get_selected_platforms(self) -> List[str]:
        """获取选中的平台"""
        selected = []
        for platform, var in self.platform_vars.items():
            if var.get():
                selected.append(platform)
        return selected
    
    def set_selected_platforms(self, platforms: List[str]):
        """设置选中的平台"""
        for platform, var in self.platform_vars.items():
            var.set(platform in platforms)
        self.on_selection_change()
    
    def select_all(self):
        """全选"""
        for var in self.platform_vars.values():
            var.set(True)
        self.on_selection_change()
    
    def deselect_all(self):
        """全不选"""
        for var in self.platform_vars.values():
            var.set(False)
        self.on_selection_change()
    
    def update_platform_status(self, platform: str, connected: bool, message: str = ""):
        """更新平台连接状态"""
        if platform in self.status_labels:
            if connected:
                self.status_labels[platform].config(text="已连接", fg="green")
            else:
                self.status_labels[platform].config(
                    text=f"未连接{': ' + message if message else ''}",
                    fg="red"
                )
    
    def update_all_status(self, status_dict: Dict[str, bool]):
        """批量更新平台状态"""
        for platform, connected in status_dict.items():
            self.update_platform_status(platform, connected)
    
    def check_connections(self):
        """检查连接状态"""
        # 这里需要与发布服务交互
        # 暂时显示检查中状态
        for platform in self.platforms:
            self.status_labels[platform].config(text="检查中...", fg="orange")
        
        # 触发连接检查回调
        if hasattr(self, 'connection_check_callback') and self.connection_check_callback:
            self.connection_check_callback()
    
    def set_connection_check_callback(self, callback: Callable):
        """设置连接检查回调"""
        self.connection_check_callback = callback
    
    def enable_platform(self, platform: str, enabled: bool = True):
        """启用/禁用平台"""
        if platform in self.platform_vars:
            # 找到对应的复选框并设置状态
            for widget in self.platforms_frame.winfo_children():
                for child in widget.winfo_children():
                    if isinstance(child, tk.Checkbutton) and platform.title() in child.cget('text'):
                        if enabled:
                            child.config(state=tk.NORMAL)
                        else:
                            child.config(state=tk.DISABLED)
                            self.platform_vars[platform].set(False)
                        break
    
    def get_platform_count(self) -> int:
        """获取平台总数"""
        return len(self.platforms)
    
    def get_selected_count(self) -> int:
        """获取选中平台数量"""
        return len(self.get_selected_platforms())
    
    def has_selection(self) -> bool:
        """是否有选中的平台"""
        return self.get_selected_count() > 0