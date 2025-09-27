import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from tkinterdnd2 import DND_FILES, TkinterDnD
import os
from PIL import Image, ImageTk

class FileDropWidget(tk.Frame):
    """文件拖拽组件"""
    
    def __init__(self, parent, callback=None, **kwargs):
        super().__init__(parent, **kwargs)
        self.callback = callback
        self.files = []
        
        self.setup_ui()
        self.configure_drag_drop()
    
    def setup_ui(self):
        """设置UI"""
        # 主容器
        self.configure(relief=tk.RAISED, borderwidth=2, bg='lightgray')
        
        # 拖拽区域
        self.drop_frame = tk.Frame(self, bg='white', relief=tk.SUNKEN, borderwidth=2)
        self.drop_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # 提示标签
        self.hint_label = tk.Label(
            self.drop_frame,
            text="拖拽文件到此处\n或点击选择文件\n\n支持: MP4, AVI, MOV, JPG, PNG",
            bg='white',
            fg='gray',
            font=('Arial', 12),
            justify=tk.CENTER
        )
        self.hint_label.pack(expand=True)
        
        # 文件列表框架
        self.files_frame = tk.Frame(self)
        self.files_frame.pack(fill=tk.X, padx=5, pady=5)
        
        # 文件列表
        self.files_listbox = tk.Listbox(
            self.files_frame,
            height=4,
            selectmode=tk.SINGLE
        )
        self.files_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # 滚动条
        scrollbar = ttk.Scrollbar(self.files_frame, orient=tk.VERTICAL)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.files_listbox.config(yscrollcommand=scrollbar.set)
        scrollbar.config(command=self.files_listbox.yview)
        
        # 按钮框架
        self.buttons_frame = tk.Frame(self)
        self.buttons_frame.pack(fill=tk.X, padx=5, pady=5)
        
        # 添加文件按钮
        self.add_button = ttk.Button(
            self.buttons_frame,
            text="选择文件",
            command=self.select_files
        )
        self.add_button.pack(side=tk.LEFT, padx=(0, 5))
        
        # 移除文件按钮
        self.remove_button = ttk.Button(
            self.buttons_frame,
            text="移除选中",
            command=self.remove_selected_file
        )
        self.remove_button.pack(side=tk.LEFT, padx=(0, 5))
        
        # 清空按钮
        self.clear_button = ttk.Button(
            self.buttons_frame,
            text="清空全部",
            command=self.clear_all_files
        )
        self.clear_button.pack(side=tk.LEFT)
        
        # 绑定点击事件
        self.drop_frame.bind("<Button-1>", lambda e: self.select_files())
        self.hint_label.bind("<Button-1>", lambda e: self.select_files())
    
    def configure_drag_drop(self):
        """配置拖拽功能"""
        self.drop_frame.drop_target_register(DND_FILES)
        self.drop_frame.dnd_bind('<<Drop>>', self.on_drop)
        
        # 拖拽悬停效果
        self.drop_frame.dnd_bind('<<DragEnter>>', self.on_drag_enter)
        self.drop_frame.dnd_bind('<<DragLeave>>', self.on_drag_leave)
    
    def on_drop(self, event):
        """处理文件拖拽"""
        files = self.tk.splitlist(event.data)
        valid_files = []
        
        for file_path in files:
            if os.path.isfile(file_path):
                if self.is_supported_file(file_path):
                    valid_files.append(file_path)
                else:
                    messagebox.showwarning(
                        "不支持的文件",
                        f"文件格式不支持: {os.path.basename(file_path)}"
                    )
        
        if valid_files:
            self.add_files(valid_files)
        
        # 恢复正常样式
        self.drop_frame.configure(bg='white')
    
    def on_drag_enter(self, event):
        """拖拽进入时的视觉反馈"""
        self.drop_frame.configure(bg='lightblue')
    
    def on_drag_leave(self, event):
        """拖拽离开时恢复样式"""
        self.drop_frame.configure(bg='white')
    
    def is_supported_file(self, file_path):
        """检查文件是否支持"""
        supported_extensions = [
            '.mp4', '.avi', '.mov', '.mkv', '.webm', '.flv', '.wmv',
            '.jpg', '.jpeg', '.png', '.gif', '.webp', '.bmp'
        ]
        
        file_ext = os.path.splitext(file_path)[1].lower()
        return file_ext in supported_extensions
    
    def select_files(self):
        """通过对话框选择文件"""
        filetypes = [
            ("视频文件", "*.mp4 *.avi *.mov *.mkv *.webm *.flv *.wmv"),
            ("图片文件", "*.jpg *.jpeg *.png *.gif *.webp *.bmp"),
            ("所有文件", "*.*")
        ]
        
        files = filedialog.askopenfilenames(
            title="选择要上传的文件",
            filetypes=filetypes
        )
        
        if files:
            valid_files = []
            for file_path in files:
                if self.is_supported_file(file_path):
                    valid_files.append(file_path)
                else:
                    messagebox.showwarning(
                        "不支持的文件",
                        f"文件格式不支持: {os.path.basename(file_path)}"
                    )
            
            if valid_files:
                self.add_files(valid_files)
    
    def add_files(self, file_paths):
        """添加文件到列表"""
        for file_path in file_paths:
            if file_path not in self.files:
                self.files.append(file_path)
                filename = os.path.basename(file_path)
                file_size = self.get_file_size_str(file_path)
                display_text = f"{filename} ({file_size})"
                self.files_listbox.insert(tk.END, display_text)
        
        self.update_hint_visibility()
        
        # 调用回调函数
        if self.callback:
            self.callback(self.files)
    
    def remove_selected_file(self):
        """移除选中的文件"""
        selection = self.files_listbox.curselection()
        if selection:
            index = selection[0]
            self.files_listbox.delete(index)
            self.files.pop(index)
            
            self.update_hint_visibility()
            
            # 调用回调函数
            if self.callback:
                self.callback(self.files)
    
    def clear_all_files(self):
        """清空所有文件"""
        self.files.clear()
        self.files_listbox.delete(0, tk.END)
        self.update_hint_visibility()
        
        # 调用回调函数
        if self.callback:
            self.callback(self.files)
    
    def get_files(self):
        """获取文件列表"""
        return self.files.copy()
    
    def update_hint_visibility(self):
        """更新提示文字的显示"""
        if self.files:
            self.hint_label.pack_forget()
        else:
            self.hint_label.pack(expand=True)
    
    def get_file_size_str(self, file_path):
        """获取文件大小字符串"""
        try:
            size = os.path.getsize(file_path)
            if size < 1024:
                return f"{size} B"
            elif size < 1024 * 1024:
                return f"{size / 1024:.1f} KB"
            elif size < 1024 * 1024 * 1024:
                return f"{size / (1024 * 1024):.1f} MB"
            else:
                return f"{size / (1024 * 1024 * 1024):.1f} GB"
        except:
            return "未知大小"