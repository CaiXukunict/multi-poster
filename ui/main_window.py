import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
from tkinterdnd2 import TkinterDnD
from ui.components.file_drop import FileDropWidget
from ui.components.platform_selector import PlatformSelectorWidget
from services.publish_service import PublishService
from core.content_model import ContentModel
import threading
import logging
import os

class MainWindow:
    """主窗口类"""
    
    def __init__(self):
        # 创建主窗口
        self.root = TkinterDnD.Tk()
        self.root.title("多平台内容发布工具")
        self.root.geometry("900x750")
        self.root.minsize(700, 600)
        
        # 设置窗口样式
        self.set_window_style()
        
        # 初始化服务
        self.publish_service = PublishService()
        self.logger = logging.getLogger(__name__)
        
        # 设置UI
        self.setup_ui()
        self.setup_logging()
        
        # 初始化浏览器
        self.initialize_browser()
    
    def set_window_style(self):
        """设置窗口样式"""
        # 配置ttk样式
        style = ttk.Style()
        
        # 设置主题
        try:
            # 尝试使用现代主题
            available_themes = style.theme_names()
            if 'clam' in available_themes:
                style.theme_use('clam')
            elif 'vista' in available_themes:
                style.theme_use('vista')
            elif 'xpnative' in available_themes:
                style.theme_use('xpnative')
        except:
            pass
        
        # 自定义按钮样式
        style.configure("Accent.TButton", foreground="white", background="#007ACC")
        style.map("Accent.TButton", 
                 background=[('active', '#005A9F'), ('pressed', '#004B87')])
        
    def setup_ui(self):
        """设置用户界面"""
        # 创建主框架
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # 配置网格权重
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        
        # 左侧区域
        left_frame = ttk.Frame(main_frame)
        left_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), padx=(0, 10))
        
        # 右侧区域
        right_frame = ttk.Frame(main_frame)
        right_frame.grid(row=0, column=1, sticky=(tk.W, tk.E, tk.N, tk.S))
        right_frame.rowconfigure(2, weight=1)
        
        # 1. 文件拖拽区域
        self.setup_file_area(left_frame)
        
        # 2. 平台选择区域
        self.setup_platform_area(left_frame)
        
        # 3. 内容编辑区域
        self.setup_content_area(right_frame)
        
        # 4. 发布控制区域
        self.setup_publish_area(right_frame)
        
        # 5. 日志显示区域
        self.setup_log_area(right_frame)
        
        # 状态栏
        self.setup_status_bar()
    
    def setup_file_area(self, parent):
        """设置文件区域"""
        file_label = ttk.Label(parent, text="文件上传", font=('Arial', 12, 'bold'))
        file_label.pack(anchor=tk.W, pady=(0, 5))
        
        self.file_drop = FileDropWidget(
            parent,
            callback=self.on_files_changed,
            height=150
        )
        self.file_drop.pack(fill=tk.X, pady=(0, 20))
    
    def setup_platform_area(self, parent):
        """设置平台选择区域"""
        available_platforms = self.publish_service.get_available_platforms()
        
        self.platform_selector = PlatformSelectorWidget(
            parent,
            platforms=available_platforms,
            callback=self.on_platform_selection_changed
        )
        self.platform_selector.pack(fill=tk.X, pady=(0, 20))
        
        # 设置连接检查回调
        self.platform_selector.set_connection_check_callback(self.check_platform_connections)
    
    def setup_content_area(self, parent):
        """设置内容编辑区域"""
        content_label = ttk.Label(parent, text="内容编辑", font=('Arial', 12, 'bold'))
        content_label.pack(anchor=tk.W, pady=(0, 5))
        
        # 标题输入
        title_frame = ttk.Frame(parent)
        title_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(title_frame, text="标题:").pack(anchor=tk.W)
        self.title_entry = ttk.Entry(title_frame, font=('Arial', 11))
        self.title_entry.pack(fill=tk.X, pady=(2, 0))
        
        # 描述输入
        desc_frame = ttk.Frame(parent)
        desc_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(desc_frame, text="描述:").pack(anchor=tk.W)
        self.description_text = scrolledtext.ScrolledText(
            desc_frame,
            height=6,
            font=('Arial', 10),
            wrap=tk.WORD
        )
        self.description_text.pack(fill=tk.X, pady=(2, 0))
        
        # 标签输入
        tags_frame = ttk.Frame(parent)
        tags_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(tags_frame, text="标签 (用逗号分隔):").pack(anchor=tk.W)
        self.tags_entry = ttk.Entry(tags_frame, font=('Arial', 10))
        self.tags_entry.pack(fill=tk.X, pady=(2, 0))
        
        # 可见性设置
        visibility_frame = ttk.Frame(parent)
        visibility_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(visibility_frame, text="可见性:").pack(anchor=tk.W)
        self.visibility_var = tk.StringVar(value="public")
        visibility_combo = ttk.Combobox(
            visibility_frame,
            textvariable=self.visibility_var,
            values=["public", "private", "unlisted"],
            state="readonly"
        )
        visibility_combo.pack(anchor=tk.W, pady=(2, 0))
    
    def setup_publish_area(self, parent):
        """设置发布控制区域"""
        publish_frame = ttk.Frame(parent)
        publish_frame.pack(fill=tk.X, pady=(0, 10))
        
        # 发布按钮
        self.publish_button = ttk.Button(
            publish_frame,
            text="开始发布",
            command=self.start_publish,
            style="Accent.TButton"
        )
        self.publish_button.pack(side=tk.LEFT, padx=(0, 10))
        
        # 进度条
        self.progress_var = tk.StringVar(value="就绪")
        self.progress_label = ttk.Label(publish_frame, textvariable=self.progress_var)
        self.progress_label.pack(side=tk.LEFT)
    
    def setup_log_area(self, parent):
        """设置日志显示区域"""
        log_label = ttk.Label(parent, text="发布日志", font=('Arial', 12, 'bold'))
        log_label.pack(anchor=tk.W, pady=(10, 5))
        
        # 日志文本框
        self.log_text = scrolledtext.ScrolledText(
            parent,
            height=12,
            font=('Consolas', 9),
            state=tk.DISABLED
        )
        self.log_text.pack(fill=tk.BOTH, expand=True)
        
        # 日志控制按钮
        log_buttons_frame = ttk.Frame(parent)
        log_buttons_frame.pack(fill=tk.X, pady=(5, 0))
        
        ttk.Button(
            log_buttons_frame,
            text="清空日志",
            command=self.clear_log
        ).pack(side=tk.LEFT, padx=(0, 5))
        
        ttk.Button(
            log_buttons_frame,
            text="截屏调试",
            command=self.take_debug_screenshot
        ).pack(side=tk.LEFT)
    
    def setup_status_bar(self):
        """设置状态栏"""
        self.status_frame = ttk.Frame(self.root)
        self.status_frame.grid(row=1, column=0, sticky=(tk.W, tk.E), padx=10, pady=(0, 5))
        
        self.status_var = tk.StringVar(value="就绪")
        self.status_label = ttk.Label(self.status_frame, textvariable=self.status_var)
        self.status_label.pack(side=tk.LEFT)
        
        # 浏览器状态指示器
        self.browser_status_var = tk.StringVar(value="浏览器: 未初始化")
        self.browser_status_label = ttk.Label(
            self.status_frame,
            textvariable=self.browser_status_var,
            foreground="red"
        )
        self.browser_status_label.pack(side=tk.RIGHT)
    
    def setup_logging(self):
        """设置日志"""
        # 创建自定义日志处理器
        class TextWidgetHandler(logging.Handler):
            def __init__(self, text_widget):
                super().__init__()
                self.text_widget = text_widget
            
            def emit(self, record):
                msg = self.format(record)
                def append():
                    self.text_widget.config(state=tk.NORMAL)
                    self.text_widget.insert(tk.END, msg + '\n')
                    self.text_widget.see(tk.END)
                    self.text_widget.config(state=tk.DISABLED)
                
                # 在主线程中执行UI更新
                self.text_widget.after(0, append)
        
        # 配置日志
        handler = TextWidgetHandler(self.log_text)
        handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))
        
        # 为整个应用设置日志级别
        logging.basicConfig(level=logging.INFO, handlers=[handler])
    
    def initialize_browser(self):
        """初始化浏览器"""
        def init_browser():
            try:
                self.update_status("正在初始化浏览器...")
                success = self.publish_service.initialize_browser()
                
                if success:
                    self.update_browser_status("浏览器: 已连接", "green")
                    self.update_status("浏览器初始化成功")
                    self.logger.info("浏览器初始化成功")
                else:
                    self.update_browser_status("浏览器: 初始化失败", "red")
                    self.update_status("浏览器初始化失败")
                    self.logger.error("浏览器初始化失败")
            except Exception as e:
                self.update_browser_status("浏览器: 初始化失败", "red")
                self.update_status(f"浏览器初始化失败: {e}")
                self.logger.error(f"浏览器初始化失败: {e}")
        
        # 在后台线程中初始化浏览器
        thread = threading.Thread(target=init_browser)
        thread.daemon = True
        thread.start()
    
    def on_files_changed(self, files):
        """文件改变时的回调"""
        if files:
            self.update_status(f"已选择 {len(files)} 个文件")
            self.logger.info(f"已选择文件: {[os.path.basename(f) for f in files]}")
        else:
            self.update_status("未选择文件")
    
    def on_platform_selection_changed(self, selected_platforms):
        """平台选择改变时的回调"""
        if selected_platforms:
            self.update_status(f"已选择平台: {', '.join(selected_platforms)}")
        else:
            self.update_status("未选择平台")
    
    def check_platform_connections(self):
        """检查平台连接"""
        def check_connections():
            try:
                self.update_status("检查平台连接中...")
                connections = self.publish_service.validate_platform_connections()
                
                # 更新UI
                self.platform_selector.update_all_status(connections)
                
                connected_count = sum(connections.values())
                total_count = len(connections)
                
                self.update_status(f"连接检查完成: {connected_count}/{total_count} 平台已连接")
                
                # 记录日志
                for platform, connected in connections.items():
                    if connected:
                        self.logger.info(f"{platform} 连接成功")
                    else:
                        self.logger.warning(f"{platform} 连接失败，请在浏览器中登录")
                        
            except Exception as e:
                self.update_status(f"连接检查失败: {e}")
                self.logger.error(f"连接检查失败: {e}")
        
        # 在后台线程中执行
        thread = threading.Thread(target=check_connections)
        thread.daemon = True
        thread.start()
    
    def start_publish(self):
        """开始发布"""
        try:
            # 验证输入
            if not self.validate_inputs():
                return
            
            # 获取内容数据
            content = self.get_content_model()
            selected_platforms = self.platform_selector.get_selected_platforms()
            
            # 禁用发布按钮
            self.publish_button.config(state=tk.DISABLED, text="发布中...")
            
            # 清空之前的日志
            self.clear_log()
            
            self.logger.info("开始发布内容...")
            self.logger.info(f"目标平台: {', '.join(selected_platforms)}")
            
            # 异步发布
            self.publish_service.publish_content_async(
                content=content,
                target_platforms=selected_platforms,
                progress_callback=self.on_publish_progress,
                completion_callback=self.on_publish_complete
            )
            
        except Exception as e:
            self.logger.error(f"发布启动失败: {e}")
            messagebox.showerror("错误", f"发布启动失败: {e}")
            self.publish_button.config(state=tk.NORMAL, text="开始发布")
    
    def validate_inputs(self) -> bool:
        """验证输入"""
        # 检查文件
        files = self.file_drop.get_files()
        if not files:
            messagebox.showerror("错误", "请至少选择一个文件")
            return False
        
        # 检查标题
        title = self.title_entry.get().strip()
        if not title:
            messagebox.showerror("错误", "请输入标题")
            return False
        
        # 检查平台选择
        selected_platforms = self.platform_selector.get_selected_platforms()
        if not selected_platforms:
            messagebox.showerror("错误", "请至少选择一个发布平台")
            return False
        
        return True
    
    def get_content_model(self) -> ContentModel:
        """获取内容模型"""
        # 获取标签列表
        tags_text = self.tags_entry.get().strip()
        tags = [tag.strip() for tag in tags_text.split(',') if tag.strip()] if tags_text else []
        
        # 创建内容模型
        content = ContentModel(
            title=self.title_entry.get().strip(),
            description=self.description_text.get('1.0', tk.END).strip(),
            tags=tags,
            visibility=self.visibility_var.get()
        )
        
        # 添加文件
        files = self.file_drop.get_files()
        for file_path in files:
            content.add_media_file(file_path)
        
        return content
    
    def on_publish_progress(self, platform: str, status: str):
        """发布进度回调"""
        def update_ui():
            self.progress_var.set(f"{platform}: {status}")
            self.logger.info(f"{platform}: {status}")
        
        # 在主线程中更新UI
        self.root.after(0, update_ui)
    
    def on_publish_complete(self, results):
        """发布完成回调"""
        def update_ui():
            self.publish_button.config(state=tk.NORMAL, text="开始发布")
            
            # 统计结果
            successful = [p for p, r in results.items() if r.success]
            failed = [p for p, r in results.items() if not r.success]
            
            self.progress_var.set("发布完成")
            
            # 记录详细结果
            self.logger.info("=" * 50)
            self.logger.info("发布结果汇总:")
            
            if successful:
                self.logger.info(f"成功发布到: {', '.join(successful)}")
                for platform in successful:
                    result = results[platform]
                    if result.content_url:
                        self.logger.info(f"  {platform}: {result.content_url}")
            
            if failed:
                self.logger.error(f"发布失败: {', '.join(failed)}")
                for platform in failed:
                    result = results[platform]
                    self.logger.error(f"  {platform}: {result.error_message}")
            
            self.logger.info("=" * 50)
            
            # 显示结果对话框
            if successful and not failed:
                messagebox.showinfo("成功", f"内容已成功发布到所有选中平台！\n\n成功: {', '.join(successful)}")
            elif successful and failed:
                messagebox.showwarning(
                    "部分成功", 
                    f"部分平台发布成功。\n\n成功: {', '.join(successful)}\n失败: {', '.join(failed)}\n\n请查看日志了解详情。"
                )
            else:
                messagebox.showerror("失败", f"所有平台发布失败。\n\n失败: {', '.join(failed)}\n\n请查看日志了解详情。")
        
        # 在主线程中更新UI
        self.root.after(0, update_ui)
    
    def clear_log(self):
        """清空日志"""
        self.log_text.config(state=tk.NORMAL)
        self.log_text.delete('1.0', tk.END)
        self.log_text.config(state=tk.DISABLED)
    
    def take_debug_screenshot(self):
        """截屏调试"""
        try:
            filename = self.publish_service.take_screenshot()
            if filename:
                self.logger.info(f"截屏已保存: {filename}")
                self.update_status(f"截屏已保存: {filename}")
                messagebox.showinfo("截屏完成", f"截屏已保存至: {filename}")
            else:
                self.logger.error("截屏失败")
                messagebox.showerror("错误", "截屏失败，请检查浏览器状态")
        except Exception as e:
            self.logger.error(f"截屏失败: {e}")
            messagebox.showerror("错误", f"截屏失败: {e}")
    
    def update_status(self, message: str):
        """更新状态栏"""
        def update():
            self.status_var.set(message)
        self.root.after(0, update)
    
    def update_browser_status(self, message: str, color: str = "black"):
        """更新浏览器状态"""
        def update():
            self.browser_status_var.set(message)
            self.browser_status_label.config(foreground=color)
        self.root.after(0, update)
    
    def create_menu(self):
        """创建菜单栏"""
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        
        # 文件菜单
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="文件", menu=file_menu)
        file_menu.add_command(label="清空内容", command=self.clear_all_content)
        file_menu.add_separator()
        file_menu.add_command(label="退出", command=self.on_closing)
        
        # 工具菜单
        tools_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="工具", menu=tools_menu)
        tools_menu.add_command(label="检查平台连接", command=self.check_platform_connections)
        tools_menu.add_command(label="截屏调试", command=self.take_debug_screenshot)
        tools_menu.add_command(label="刷新浏览器", command=self.refresh_browser)
        tools_menu.add_separator()
        tools_menu.add_command(label="清空日志", command=self.clear_log)
        
        # 帮助菜单
        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="帮助", menu=help_menu)
        help_menu.add_command(label="使用帮助", command=self.show_help)
        help_menu.add_command(label="关于", command=self.show_about)
    
    def clear_all_content(self):
        """清空所有内容"""
        result = messagebox.askyesno("确认清空", "确定要清空所有输入内容吗？")
        if result:
            # 清空文件
            self.file_drop.clear_all_files()
            
            # 清空输入框
            self.title_entry.delete(0, tk.END)
            self.description_text.delete('1.0', tk.END)
            self.tags_entry.delete(0, tk.END)
            
            # 重置可见性
            self.visibility_var.set("public")
            
            # 重置平台选择
            self.platform_selector.select_all()
            
            self.logger.info("已清空所有内容")
            self.update_status("已清空所有内容")
    
    def refresh_browser(self):
        """刷新浏览器"""
        try:
            self.publish_service.refresh_browser()
            self.logger.info("浏览器已刷新")
            self.update_status("浏览器已刷新")
        except Exception as e:
            self.logger.error(f"刷新浏览器失败: {e}")
            messagebox.showerror("错误", f"刷新浏览器失败: {e}")
    
    def show_about(self):
        """显示关于对话框"""
        about_text = """多平台内容发布工具 v1.0

功能特性：
• 支持YouTube和TikTok双平台发布
• 文件拖拽上传，支持视频和图片
• 浏览器自动化操作，无需API
• 实时发布进度监控
• 详细的日志记录和错误处理

技术栈：
• Python + Tkinter (界面)
• Selenium (浏览器自动化)
• ChromeDriver (浏览器驱动)

使用说明：
1. 确保已登录YouTube和TikTok账户
2. 拖拽文件到上传区域
3. 填写标题、描述等信息
4. 选择发布平台
5. 点击开始发布

注意事项：
• 首次使用需要手动登录各平台账户
• 确保网络连接稳定
• 遵守各平台的内容政策
"""
        
        messagebox.showinfo("关于", about_text)
    
    def show_help(self):
        """显示帮助对话框"""
        help_text = """使用帮助

常见问题：

Q: 浏览器初始化失败？
A: 请确保Chrome浏览器已安装并更新到最新版本

Q: 平台连接失败？
A: 请手动在Chrome中登录对应平台，然后点击"检查连接"

Q: 文件上传失败？
A: 请检查文件格式和大小是否符合平台要求

Q: 发布卡住了？
A: 可以使用"截屏调试"查看浏览器状态，或重启软件

平台限制：
• YouTube: 视频文件，最大256GB，12小时内
• TikTok: 视频文件，最大4GB，10分钟内

技术支持：
• 查看日志窗口了解详细错误信息
• 使用截屏功能保存问题现场
• 检查网络连接和账户登录状态
"""
        
        messagebox.showinfo("帮助", help_text)
    
    def setup_keyboard_shortcuts(self):
        """设置键盘快捷键"""
        self.root.bind('<Control-q>', lambda e: self.on_closing())
        self.root.bind('<Control-l>', lambda e: self.clear_log())
        self.root.bind('<Control-r>', lambda e: self.refresh_browser())
        self.root.bind('<F1>', lambda e: self.show_help())
        self.root.bind('<F5>', lambda e: self.check_platform_connections())
        self.root.bind('<F12>', lambda e: self.take_debug_screenshot())
    
    def center_window(self):
        """居中显示窗口"""
        self.root.update_idletasks()
        
        # 获取窗口尺寸
        window_width = self.root.winfo_width()
        window_height = self.root.winfo_height()
        
        # 获取屏幕尺寸
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        
        # 计算居中位置
        x = (screen_width - window_width) // 2
        y = (screen_height - window_height) // 2
        
        # 设置窗口位置
        self.root.geometry(f"{window_width}x{window_height}+{x}+{y}")
    
    def on_closing(self):
        """窗口关闭事件"""
        try:
            self.logger.info("正在关闭应用...")
            
            # 确认是否正在发布
            if self.publish_service.is_publishing:
                result = messagebox.askyesno(
                    "确认退出", 
                    "正在发布内容，确定要退出吗？\n\n退出可能会导致发布失败。",
                    icon='warning'
                )
                if not result:
                    return
            
            # 关闭浏览器
            self.publish_service.close_browser()
            self.logger.info("应用程序已退出")
            
            # 销毁窗口
            self.root.destroy()
            
        except Exception as e:
            self.logger.error(f"关闭时出错: {e}")
            self.root.destroy()
    
    def run(self):
        """运行应用"""
        # 创建菜单
        self.create_menu()
        
        # 设置快捷键
        self.setup_keyboard_shortcuts()
        
        # 设置窗口关闭事件
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        
        # 设置窗口图标（如果有的话）
        try:
            # self.root.iconbitmap("icon.ico")  # 如果有图标文件
            pass
        except:
            pass
        
        # 居中显示窗口
        self.center_window()
        
        # 启动主循环
        self.root.mainloop()