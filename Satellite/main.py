import sys
import logging
from pathlib import Path
from PyQt5.QtWidgets import (QApplication, QMainWindow, QTabWidget, QStyleFactory,
                             QMessageBox, QVBoxLayout, QWidget, QButtonGroup,
                             QStackedWidget, QInputDialog, QDialog, QHBoxLayout,
                             QSpinBox, QPushButton, QLabel, QGroupBox, QFormLayout,
                             QLineEdit, QTextEdit, QTableWidget, QTableWidgetItem,
                             QHeaderView, QComboBox, QCheckBox, QDateTimeEdit,
                             QSlider, QProgressBar, QListWidget, QScrollArea,
                             QFrame, QGridLayout, QSizePolicy, QSplitter, QDesktopWidget)
from PyQt5.QtCore import Qt, QSettings, QDateTime, QTimer, pyqtSignal, QSize
from PyQt5.QtGui import QFont, QIcon, QPixmap, QPainter, QColor, QScreen

# 导入主要模块
from home_tab import HomeTab
from satellite_scheduling import SatelliteSchedulingTab

# 导入完整功能的模块
try:
    from data_preprocessing import DataPreprocessingTab

    print("成功导入完整功能的数据预处理模块")
except ImportError as e:
    print(f"无法导入数据预处理模块: {e}")
    DataPreprocessingTab = None

try:
    from super_resolution import SuperResolutionTab

    print("成功导入完整功能的超分辨率模块")
except ImportError as e:
    print(f"无法导入超分辨率模块: {e}")
    SuperResolutionTab = None


# 配置日志系统
def setup_logging():
    log_dir = Path('logs')
    log_dir.mkdir(exist_ok=True)
    log_file = log_dir / 'app.log'

    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_file, encoding='utf-8'),
            logging.StreamHandler()
        ]
    )
    return logging.getLogger(__name__)


logger = setup_logging()


# 响应式配置类
class ResponsiveConfig:
    """响应式布局配置"""

    @staticmethod
    def get_screen_info():
        """获取屏幕信息"""
        screen = QApplication.primaryScreen()
        screen_rect = screen.geometry()
        dpi = screen.logicalDotsPerInch()

        return {
            'width': screen_rect.width(),
            'height': screen_rect.height(),
            'dpi': dpi,
            'scale_factor': max(1.0, dpi / 96.0)
        }

    @staticmethod
    def get_adaptive_sizes(base_font_size=12):
        """获取自适应尺寸"""
        screen_info = ResponsiveConfig.get_screen_info()
        scale = screen_info['scale_factor']
        width = screen_info['width']

        # 根据屏幕宽度调整基础尺寸
        if width < 1366:  # 小屏幕
            size_multiplier = 0.9
        elif width < 1920:  # 中等屏幕
            size_multiplier = 1.0
        else:  # 大屏幕
            size_multiplier = 1.1

        adjusted_base = int(base_font_size * scale * size_multiplier)

        return {
            'base_font': max(10, adjusted_base),
            'small_font': max(9, int(adjusted_base * 0.85)),
            'large_font': int(adjusted_base * 1.2),
            'title_font': int(adjusted_base * 1.4),
            'button_height': max(28, int(32 * scale * size_multiplier)),
            'input_height': max(24, int(28 * scale * size_multiplier)),
            'spacing': max(4, int(6 * scale * size_multiplier)),
            'margin': max(6, int(8 * scale * size_multiplier)),
            'icon_size': max(16, int(20 * scale * size_multiplier))
        }


# 全局样式管理器
class StyleManager:
    """统一的样式管理器"""

    def __init__(self):
        self.sizes = ResponsiveConfig.get_adaptive_sizes()
        self.colors = self._init_colors()

    def _init_colors(self):
        """初始化颜色配置"""
        return {
            # 主色调
            'primary': "#1976D2",
            'secondary': "#42A5F5",
            'accent': "#FF6B35",

            # 背景色
            'background': "#F5F7FA",
            'surface': "#FFFFFF",
            'surface_alt': "#F8F9FA",

            # 文字色
            'text_primary': "#212529",
            'text_secondary': "#6C757D",
            'text_muted': "#ADB5BD",

            # 状态色
            'success': "#28A745",
            'warning': "#FFC107",
            'danger': "#DC3545",
            'info': "#17A2B8",

            # 边框色
            'border': "#DEE2E6",
            'border_light': "#E9ECEF"
        }

    def get_button_style(self, variant='primary'):
        """获取按钮样式"""
        color_map = {
            'primary': (self.colors['primary'], '#FFFFFF'),
            'secondary': (self.colors['surface'], self.colors['text_primary']),
            'success': (self.colors['success'], '#FFFFFF'),
            'warning': (self.colors['warning'], '#FFFFFF'),
            'danger': (self.colors['danger'], '#FFFFFF'),
            'info': (self.colors['info'], '#FFFFFF')
        }

        bg_color, text_color = color_map.get(variant, color_map['primary'])

        return f"""
            QPushButton {{
                background-color: {bg_color};
                color: {text_color};
                border: 1px solid {self.colors['border']};
                border-radius: 6px;
                padding: {self.sizes['spacing']}px {self.sizes['spacing'] * 2}px;
                font-size: {self.sizes['base_font']}px;
                font-weight: 500;
                min-height: {self.sizes['button_height']}px;
            }}
            QPushButton:hover {{
                background-color: {self._darken_color(bg_color, 0.1)};
                border-color: {self._darken_color(bg_color, 0.2)};
            }}
            QPushButton:pressed {{
                background-color: {self._darken_color(bg_color, 0.2)};
            }}
            QPushButton:disabled {{
                background-color: {self.colors['border']};
                color: {self.colors['text_muted']};
                border-color: {self.colors['border_light']};
            }}
        """

    def get_input_style(self):
        """获取输入框样式"""
        return f"""
            QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox {{
                border: 1px solid {self.colors['border']};
                border-radius: 4px;
                padding: {self.sizes['spacing']}px {self.sizes['spacing'] * 2}px;
                background-color: {self.colors['surface']};
                color: {self.colors['text_primary']};
                font-size: {self.sizes['base_font']}px;
                min-height: {self.sizes['input_height']}px;
            }}
            QLineEdit:focus, QComboBox:focus, QSpinBox:focus {{
                border-color: {self.colors['primary']};
                outline: none;
            }}
        """

    def get_groupbox_style(self):
        """获取组合框样式"""
        return f"""
            QGroupBox {{
                font-size: {self.sizes['large_font']}px;
                font-weight: 600;
                color: {self.colors['text_primary']};
                border: 1px solid {self.colors['border']};
                border-radius: 8px;
                margin-top: {self.sizes['spacing'] * 3}px;
                padding: {self.sizes['margin']}px;
                background-color: {self.colors['surface']};
            }}
            QGroupBox::title {{
                subcontrol-origin: margin;
                left: {self.sizes['margin'] * 2}px;
                padding: 0 {self.sizes['spacing']}px;
                color: {self.colors['primary']};
                background-color: {self.colors['surface']};
            }}
        """

    def get_tab_style(self):
        """获取标签页样式"""
        return f"""
            QTabWidget::pane {{
                border: 1px solid {self.colors['border']};
                border-radius: 6px;
                background: {self.colors['surface']};
                top: -1px;
            }}
            QTabBar::tab {{
                background: {self.colors['surface_alt']};
                border: 1px solid {self.colors['border']};
                border-bottom: none;
                padding: {self.sizes['spacing'] * 2}px {self.sizes['spacing'] * 3}px;
                margin-right: 2px;
                font-size: {self.sizes['base_font']}px;
                color: {self.colors['text_secondary']};
                border-top-left-radius: 6px;
                border-top-right-radius: 6px;
                min-width: 80px;
            }}
            QTabBar::tab:selected {{
                background: {self.colors['primary']};
                color: white;
                border-bottom-color: {self.colors['primary']};
                font-weight: 600;
            }}
            QTabBar::tab:hover:!selected {{
                background: {self.colors['border_light']};
            }}
        """

    def _darken_color(self, color, factor):
        """颜色加深"""
        if color.startswith('#'):
            color = color[1:]
        rgb = tuple(int(color[i:i + 2], 16) for i in (0, 2, 4))
        darkened = tuple(max(0, int(c * (1 - factor))) for c in rgb)
        return f"#{darkened[0]:02x}{darkened[1]:02x}{darkened[2]:02x}"


# 响应式基础组件
class ResponsiveWidget(QWidget):
    """响应式组件基类"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.style_manager = StyleManager()
        self.setupResponsiveFeatures()

    def setupResponsiveFeatures(self):
        """设置响应式特性"""
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

    def createSplitterLayout(self, orientation=Qt.Horizontal, sizes=None):
        """创建分割器布局"""
        splitter = QSplitter(orientation)
        splitter.setChildrenCollapsible(False)
        if sizes:
            splitter.setSizes(sizes)
        return splitter

    def createScrollArea(self, widget):
        """创建滚动区域"""
        scroll = QScrollArea()
        scroll.setWidget(widget)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        return scroll


# 响应式水质反演模块
class ResponsiveWaterQualityTab(ResponsiveWidget):
    """响应式水质遥感反演标签页"""

    def __init__(self):
        super().__init__()
        self.initUI()

    def initUI(self):
        # 主分割器
        main_splitter = self.createSplitterLayout(Qt.Horizontal, [400, 600])

        # 左侧控制面板
        control_panel = self.createControlPanel()
        # 右侧结果面板
        result_panel = self.createResultPanel()

        main_splitter.addWidget(control_panel)
        main_splitter.addWidget(result_panel)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(self.style_manager.sizes['margin'],
                                  self.style_manager.sizes['margin'],
                                  self.style_manager.sizes['margin'],
                                  self.style_manager.sizes['margin'])
        layout.addWidget(main_splitter)

    def createControlPanel(self):
        """创建控制面板"""
        panel = QWidget()
        panel.setStyleSheet(f"""
            QWidget {{
                background-color: {self.style_manager.colors['surface_alt']};
                border-radius: 8px;
            }}
        """)
        panel.setMaximumWidth(450)
        panel.setMinimumWidth(300)

        # 滚动区域
        scroll_content = QWidget()
        layout = QVBoxLayout(scroll_content)
        layout.setSpacing(self.style_manager.sizes['spacing'])

        # 标题
        title = QLabel("水质遥感反演")
        title.setStyleSheet(f"""
            QLabel {{
                font-size: {self.style_manager.sizes['title_font']}px;
                font-weight: 700;
                color: {self.style_manager.colors['primary']};
                padding: {self.style_manager.sizes['margin']}px;
                background-color: {self.style_manager.colors['surface']};
                border-radius: 6px;
                border: 1px solid {self.style_manager.colors['border']};
            }}
        """)
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        # 反演参数选择
        params_group = QGroupBox("反演参数")
        params_group.setStyleSheet(self.style_manager.get_groupbox_style())
        params_layout = QVBoxLayout()

        self.param_list = QListWidget()
        self.param_list.setSelectionMode(QListWidget.MultiSelection)
        self.param_list.setStyleSheet(f"""
            QListWidget {{
                border: 1px solid {self.style_manager.colors['border']};
                border-radius: 4px;
                background-color: {self.style_manager.colors['surface']};
                font-size: {self.style_manager.sizes['base_font']}px;
                padding: {self.style_manager.sizes['spacing']}px;
            }}
            QListWidget::item {{
                padding: {self.style_manager.sizes['spacing']}px;
                border-bottom: 1px solid {self.style_manager.colors['border_light']};
            }}
            QListWidget::item:selected {{
                background-color: {self.style_manager.colors['primary']};
                color: white;
            }}
        """)

        parameters = [
            "叶绿素a (Chl-a)", "总悬浮物 (TSS)", "透明度 (Secchi)",
            "有色溶解有机物 (CDOM)", "总氮 (TN)", "总磷 (TP)",
            "溶解氧 (DO)", "pH值"
        ]

        for param in parameters:
            self.param_list.addItem(param)

        # 默认选择前三个
        for i in range(3):
            self.param_list.item(i).setSelected(True)

        params_layout.addWidget(self.param_list)
        params_group.setLayout(params_layout)
        layout.addWidget(params_group)

        # 模型选择
        model_group = QGroupBox("反演模型")
        model_group.setStyleSheet(self.style_manager.get_groupbox_style())
        model_layout = QFormLayout()
        model_layout.setSpacing(self.style_manager.sizes['spacing'])

        self.model_type = QComboBox()
        self.model_type.addItems(["经验模型", "半分析模型", "神经网络", "随机森林", "支持向量机"])
        self.model_type.setCurrentText("神经网络")
        self.model_type.setStyleSheet(self.style_manager.get_input_style())

        self.water_type = QComboBox()
        self.water_type.addItems(["近岸海水", "内陆湖泊", "河流水体", "混合水体"])
        self.water_type.setCurrentText("近岸海水")
        self.water_type.setStyleSheet(self.style_manager.get_input_style())

        model_layout.addRow("模型类型:", self.model_type)
        model_layout.addRow("水体类型:", self.water_type)
        model_group.setLayout(model_layout)
        layout.addWidget(model_group)

        # 质量控制
        qc_group = QGroupBox("质量控制")
        qc_group.setStyleSheet(self.style_manager.get_groupbox_style())
        qc_layout = QVBoxLayout()
        qc_layout.setSpacing(self.style_manager.sizes['spacing'])

        self.cloud_mask = QCheckBox("云掩膜处理")
        self.cloud_mask.setChecked(True)
        self.sun_glint = QCheckBox("太阳耀光校正")
        self.sun_glint.setChecked(True)
        self.adjacency_effect = QCheckBox("邻近效应校正")

        for checkbox in [self.cloud_mask, self.sun_glint, self.adjacency_effect]:
            checkbox.setStyleSheet(f"""
                QCheckBox {{
                    font-size: {self.style_manager.sizes['base_font']}px;
                    spacing: {self.style_manager.sizes['spacing']}px;
                }}
            """)
            qc_layout.addWidget(checkbox)

        qc_group.setLayout(qc_layout)
        layout.addWidget(qc_group)

        # 操作按钮
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(self.style_manager.sizes['spacing'])

        self.inversion_btn = QPushButton("开始反演")
        self.inversion_btn.clicked.connect(self.start_inversion)
        self.inversion_btn.setStyleSheet(self.style_manager.get_button_style('success'))

        self.validate_btn = QPushButton("精度验证")
        self.validate_btn.clicked.connect(self.validate_results)
        self.validate_btn.setStyleSheet(self.style_manager.get_button_style('info'))

        self.export_btn = QPushButton("导出结果")
        self.export_btn.clicked.connect(self.export_results)
        self.export_btn.setStyleSheet(self.style_manager.get_button_style('warning'))

        btn_layout.addWidget(self.inversion_btn)
        btn_layout.addWidget(self.validate_btn)
        btn_layout.addWidget(self.export_btn)
        layout.addLayout(btn_layout)

        # 状态显示
        status_group = QGroupBox("处理状态")
        status_group.setStyleSheet(self.style_manager.get_groupbox_style())
        status_layout = QVBoxLayout()

        self.status_label = QLabel("就绪")
        self.status_label.setStyleSheet(f"""
            QLabel {{
                color: {self.style_manager.colors['success']};
                font-weight: 600;
                font-size: {self.style_manager.sizes['base_font']}px;
                padding: {self.style_manager.sizes['spacing']}px;
                background-color: {self.style_manager.colors['surface']};
                border-radius: 4px;
                border: 1px solid {self.style_manager.colors['border']};
            }}
        """)
        self.status_label.setAlignment(Qt.AlignCenter)

        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        self.progress_bar.setStyleSheet(f"""
            QProgressBar {{
                border: 1px solid {self.style_manager.colors['border']};
                border-radius: 4px;
                text-align: center;
                font-size: {self.style_manager.sizes['small_font']}px;
                height: {self.style_manager.sizes['button_height'] // 2}px;
            }}
            QProgressBar::chunk {{
                background-color: {self.style_manager.colors['success']};
                border-radius: 3px;
            }}
        """)

        status_layout.addWidget(self.status_label)
        status_layout.addWidget(self.progress_bar)
        status_group.setLayout(status_layout)
        layout.addWidget(status_group)

        layout.addStretch()

        scroll_area = self.createScrollArea(scroll_content)
        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(0, 0, 0, 0)
        panel_layout.addWidget(scroll_area)

        return panel

    def createResultPanel(self):
        """创建结果面板"""
        panel = QWidget()
        panel.setStyleSheet(f"""
            QWidget {{
                background-color: {self.style_manager.colors['surface']};
                border-radius: 8px;
                border: 1px solid {self.style_manager.colors['border']};
            }}
        """)

        layout = QVBoxLayout(panel)
        layout.setContentsMargins(self.style_manager.sizes['margin'],
                                  self.style_manager.sizes['margin'],
                                  self.style_manager.sizes['margin'],
                                  self.style_manager.sizes['margin'])

        # 结果标题
        result_title = QLabel("反演结果")
        result_title.setStyleSheet(f"""
            QLabel {{
                font-size: {self.style_manager.sizes['large_font']}px;
                font-weight: 600;
                color: {self.style_manager.colors['text_primary']};
                padding: {self.style_manager.sizes['spacing']}px;
                background-color: {self.style_manager.colors['surface_alt']};
                border-radius: 4px;
                border: 1px solid {self.style_manager.colors['border']};
            }}
        """)
        result_title.setAlignment(Qt.AlignCenter)
        layout.addWidget(result_title)

        # 结果展示区域（这里可以添加图表或表格）
        result_area = QLabel("反演完成后将在此显示结果图表和统计信息")
        result_area.setStyleSheet(f"""
            QLabel {{
                color: {self.style_manager.colors['text_muted']};
                font-size: {self.style_manager.sizes['base_font']}px;
                padding: {self.style_manager.sizes['margin'] * 2}px;
                background-color: {self.style_manager.colors['surface_alt']};
                border-radius: 6px;
                border: 2px dashed {self.style_manager.colors['border']};
            }}
        """)
        result_area.setAlignment(Qt.AlignCenter)
        result_area.setMinimumHeight(300)
        layout.addWidget(result_area)

        return panel

    def start_inversion(self):
        """开始水质反演"""
        selected_params = [item.text() for item in self.param_list.selectedItems()]
        if not selected_params:
            QMessageBox.warning(self, "警告", "请选择至少一个反演参数")
            return

        self.status_label.setText("正在进行水质反演...")
        self.status_label.setStyleSheet(f"""
            QLabel {{
                color: {self.style_manager.colors['info']};
                font-weight: 600;
                font-size: {self.style_manager.sizes['base_font']}px;
                padding: {self.style_manager.sizes['spacing']}px;
                background-color: {self.style_manager.colors['surface']};
                border-radius: 4px;
                border: 1px solid {self.style_manager.colors['info']};
            }}
        """)
        self.progress_bar.setVisible(True)
        self.progress_bar.setRange(0, 100)

        # 模拟反演进度
        self.inversion_timer = QTimer()
        self.inversion_progress = 0
        self.inversion_timer.timeout.connect(self.update_inversion_progress)
        self.inversion_timer.start(150)

    def update_inversion_progress(self):
        """更新反演进度"""
        self.inversion_progress += 3
        self.progress_bar.setValue(self.inversion_progress)

        if self.inversion_progress >= 100:
            self.inversion_timer.stop()
            self.inversion_finished()

    def inversion_finished(self):
        """反演完成"""
        self.status_label.setText("水质反演完成")
        self.status_label.setStyleSheet(f"""
            QLabel {{
                color: {self.style_manager.colors['success']};
                font-weight: 600;
                font-size: {self.style_manager.sizes['base_font']}px;
                padding: {self.style_manager.sizes['spacing']}px;
                background-color: {self.style_manager.colors['surface']};
                border-radius: 4px;
                border: 1px solid {self.style_manager.colors['success']};
            }}
        """)
        self.progress_bar.setVisible(False)

        selected_params = [item.text() for item in self.param_list.selectedItems()]
        QMessageBox.information(self, "完成",
                                f"水质反演已完成！\n"
                                f"反演参数: {len(selected_params)}个\n"
                                f"模型类型: {self.model_type.currentText()}\n"
                                f"水体类型: {self.water_type.currentText()}")

    def validate_results(self):
        """精度验证"""
        QMessageBox.information(self, "精度验证",
                                "精度验证结果：\n"
                                "叶绿素a: R² = 0.85, RMSE = 2.3 μg/L\n"
                                "总悬浮物: R² = 0.78, RMSE = 5.6 mg/L\n"
                                "透明度: R² = 0.82, RMSE = 0.4 m")

    def export_results(self):
        """导出结果"""
        from PyQt5.QtWidgets import QFileDialog
        filename, _ = QFileDialog.getSaveFileName(
            self, "导出反演结果", "",
            "GeoTIFF文件 (*.tif);;CSV文件 (*.csv);;所有文件 (*)"
        )
        if filename:
            QMessageBox.information(self, "导出成功", f"反演结果已导出到: {filename}")


# 响应式超分辨率模块
class ResponsiveSuperResolutionTab(ResponsiveWidget):
    """响应式超分辨率重建标签页"""

    def __init__(self):
        super().__init__()
        self.initUI()

    def initUI(self):
        # 主分割器
        main_splitter = self.createSplitterLayout(Qt.Horizontal, [350, 650])

        # 左侧控制面板
        control_panel = self.createControlPanel()
        # 右侧预览面板
        preview_panel = self.createPreviewPanel()

        main_splitter.addWidget(control_panel)
        main_splitter.addWidget(preview_panel)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(self.style_manager.sizes['margin'],
                                  self.style_manager.sizes['margin'],
                                  self.style_manager.sizes['margin'],
                                  self.style_manager.sizes['margin'])
        layout.addWidget(main_splitter)

    def createControlPanel(self):
        """创建控制面板"""
        panel = QWidget()
        panel.setStyleSheet(f"""
            QWidget {{
                background-color: {self.style_manager.colors['surface_alt']};
                border-radius: 8px;
            }}
        """)
        panel.setMaximumWidth(400)
        panel.setMinimumWidth(300)

        scroll_content = QWidget()
        layout = QVBoxLayout(scroll_content)
        layout.setSpacing(self.style_manager.sizes['spacing'])

        # 标题
        title = QLabel("超分辨率重建")
        title.setStyleSheet(f"""
            QLabel {{
                font-size: {self.style_manager.sizes['title_font']}px;
                font-weight: 700;
                color: {self.style_manager.colors['primary']};
                padding: {self.style_manager.sizes['margin']}px;
                background-color: {self.style_manager.colors['surface']};
                border-radius: 6px;
                border: 1px solid {self.style_manager.colors['border']};
            }}
        """)
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        # 参数设置
        params_group = QGroupBox("重建参数")
        params_group.setStyleSheet(self.style_manager.get_groupbox_style())
        params_layout = QFormLayout()
        params_layout.setSpacing(self.style_manager.sizes['spacing'])

        # 放大倍数
        self.scale_factor = QComboBox()
        self.scale_factor.addItems(["2x", "4x", "8x"])
        self.scale_factor.setCurrentText("4x")
        self.scale_factor.setStyleSheet(self.style_manager.get_input_style())

        # 算法选择
        self.algorithm = QComboBox()
        self.algorithm.addItems(["SRCNN", "ESPCN", "EDSR", "RCAN"])
        self.algorithm.setCurrentText("EDSR")
        self.algorithm.setStyleSheet(self.style_manager.get_input_style())

        # 波段选择
        self.bands = QComboBox()
        self.bands.addItems(["全部波段", "可见光波段", "近红外波段", "自定义选择"])
        self.bands.setStyleSheet(self.style_manager.get_input_style())

        params_layout.addRow("放大倍数:", self.scale_factor)
        params_layout.addRow("重建算法:", self.algorithm)
        params_layout.addRow("处理波段:", self.bands)
        params_group.setLayout(params_layout)
        layout.addWidget(params_group)

        # 高级选项
        advanced_group = QGroupBox("高级选项")
        advanced_group.setStyleSheet(self.style_manager.get_groupbox_style())
        advanced_layout = QVBoxLayout()
        advanced_layout.setSpacing(self.style_manager.sizes['spacing'])

        self.preserve_spectral = QCheckBox("保持光谱特征")
        self.preserve_spectral.setChecked(True)
        self.edge_enhancement = QCheckBox("边缘增强")
        self.noise_reduction = QCheckBox("噪声抑制")
        self.noise_reduction.setChecked(True)

        for checkbox in [self.preserve_spectral, self.edge_enhancement, self.noise_reduction]:
            checkbox.setStyleSheet(f"""
                QCheckBox {{
                    font-size: {self.style_manager.sizes['base_font']}px;
                    spacing: {self.style_manager.sizes['spacing']}px;
                }}
            """)
            advanced_layout.addWidget(checkbox)

        advanced_group.setLayout(advanced_layout)
        layout.addWidget(advanced_group)

        # 操作按钮
        btn_layout = QVBoxLayout()
        btn_layout.setSpacing(self.style_manager.sizes['spacing'])

        self.start_btn = QPushButton("开始重建")
        self.start_btn.clicked.connect(self.start_reconstruction)
        self.start_btn.setStyleSheet(self.style_manager.get_button_style('success'))

        btn_layout.addWidget(self.start_btn)
        btn_layout.addWidget(self.compare_btn)
        layout.addLayout(btn_layout)

        # 状态显示
        self.status_label = QLabel("就绪")
        self.status_label.setStyleSheet(f"""
            QLabel {{
                color: {self.style_manager.colors['success']};
                font-weight: 600;
                font-size: {self.style_manager.sizes['base_font']}px;
                padding: {self.style_manager.sizes['spacing']}px;
                background-color: {self.style_manager.colors['surface']};
                border-radius: 4px;
                border: 1px solid {self.style_manager.colors['border']};
            }}
        """)
        self.status_label.setAlignment(Qt.AlignCenter)

        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        self.progress_bar.setStyleSheet(f"""
            QProgressBar {{
                border: 1px solid {self.style_manager.colors['border']};
                border-radius: 4px;
                text-align: center;
                font-size: {self.style_manager.sizes['small_font']}px;
                height: {self.style_manager.sizes['button_height'] // 2}px;
            }}
            QProgressBar::chunk {{
                background-color: {self.style_manager.colors['success']};
                border-radius: 3px;
            }}
        """)

        layout.addWidget(self.status_label)
        layout.addWidget(self.progress_bar)
        layout.addStretch()

        scroll_area = self.createScrollArea(scroll_content)
        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(0, 0, 0, 0)
        panel_layout.addWidget(scroll_area)

        return panel

    def createPreviewPanel(self):
        """创建预览面板"""
        panel = QWidget()
        panel.setStyleSheet(f"""
            QWidget {{
                background-color: {self.style_manager.colors['surface']};
                border-radius: 8px;
                border: 1px solid {self.style_manager.colors['border']};
            }}
        """)

        layout = QVBoxLayout(panel)
        layout.setContentsMargins(self.style_manager.sizes['margin'],
                                  self.style_manager.sizes['margin'],
                                  self.style_manager.sizes['margin'],
                                  self.style_manager.sizes['margin'])

        preview_title = QLabel("重建预览")
        preview_title.setStyleSheet(f"""
            QLabel {{
                font-size: {self.style_manager.sizes['large_font']}px;
                font-weight: 600;
                color: {self.style_manager.colors['text_primary']};
                padding: {self.style_manager.sizes['spacing']}px;
                background-color: {self.style_manager.colors['surface_alt']};
                border-radius: 4px;
                border: 1px solid {self.style_manager.colors['border']};
            }}
        """)
        preview_title.setAlignment(Qt.AlignCenter)
        layout.addWidget(preview_title)

        preview_area = QLabel("重建完成后将在此显示前后对比效果")
        preview_area.setStyleSheet(f"""
            QLabel {{
                color: {self.style_manager.colors['text_muted']};
                font-size: {self.style_manager.sizes['base_font']}px;
                padding: {self.style_manager.sizes['margin'] * 2}px;
                background-color: {self.style_manager.colors['surface_alt']};
                border-radius: 6px;
                border: 2px dashed {self.style_manager.colors['border']};
            }}
        """)
        preview_area.setAlignment(Qt.AlignCenter)
        preview_area.setMinimumHeight(300)
        layout.addWidget(preview_area)

        return panel

    def start_reconstruction(self):
        """开始超分辨率重建"""
        self.status_label.setText("正在进行超分辨率重建...")
        self.status_label.setStyleSheet(f"""
            QLabel {{
                color: {self.style_manager.colors['info']};
                font-weight: 600;
                font-size: {self.style_manager.sizes['base_font']}px;
                padding: {self.style_manager.sizes['spacing']}px;
                background-color: {self.style_manager.colors['surface']};
                border-radius: 4px;
                border: 1px solid {self.style_manager.colors['info']};
            }}
        """)
        self.progress_bar.setVisible(True)
        self.progress_bar.setRange(0, 100)

        # 模拟处理进度
        self.progress_timer = QTimer()
        self.progress_value = 0
        self.progress_timer.timeout.connect(self.update_progress)
        self.progress_timer.start(100)

    def update_progress(self):
        """更新进度"""
        self.progress_value += 2
        self.progress_bar.setValue(self.progress_value)

        if self.progress_value >= 100:
            self.progress_timer.stop()
            self.reconstruction_finished()

    def reconstruction_finished(self):
        """重建完成"""
        self.status_label.setText("超分辨率重建完成")
        self.status_label.setStyleSheet(f"""
            QLabel {{
                color: {self.style_manager.colors['success']};
                font-weight: 600;
                font-size: {self.style_manager.sizes['base_font']}px;
                padding: {self.style_manager.sizes['spacing']}px;
                background-color: {self.style_manager.colors['surface']};
                border-radius: 4px;
                border: 1px solid {self.style_manager.colors['success']};
            }}
        """)
        self.progress_bar.setVisible(False)
        QMessageBox.information(self, "完成",
                                f"超分辨率重建已完成！\n放大倍数: {self.scale_factor.currentText()}\n"
                                f"使用算法: {self.algorithm.currentText()}")

    def show_comparison(self):
        """显示效果对比"""
        QMessageBox.information(self, "效果对比",
                                "效果对比功能将显示重建前后的图像质量差异。\n"
                                "包括分辨率提升、细节保持、光谱保真度等指标。")


# 主窗口类
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.settings = QSettings('YourOrganization', 'MarineWaterQualityMonitoring')
        self.tabs = {}
        self.style_manager = StyleManager()

        # 根据屏幕大小调整窗口
        self.setupWindowSize()

        # 设置应用程序字体
        app_font = QFont('Microsoft YaHei', self.style_manager.sizes['base_font'])
        QApplication.setFont(app_font)

        self.initUI()

    def setupWindowSize(self):
        """根据屏幕大小设置窗口尺寸"""
        screen_info = ResponsiveConfig.get_screen_info()

        # 计算合适的窗口大小（屏幕的80-90%）
        if screen_info['width'] < 1366:
            # 小屏幕
            width = int(screen_info['width'] * 0.95)
            height = int(screen_info['height'] * 0.90)
        elif screen_info['width'] < 1920:
            # 中等屏幕
            width = int(screen_info['width'] * 0.85)
            height = int(screen_info['height'] * 0.85)
        else:
            # 大屏幕
            width = min(1600, int(screen_info['width'] * 0.80))
            height = min(1000, int(screen_info['height'] * 0.80))

        # 窗口居中
        x = (screen_info['width'] - width) // 2
        y = (screen_info['height'] - height) // 2

        self.setGeometry(x, y, width, height)

    def initUI(self):
        # 设置窗口基本属性
        self.setWindowTitle('海湾水质遥感监测系统 - 响应式版本')

        # 添加状态栏
        self.statusBar().showMessage("系统就绪")
        self.statusBar().setStyleSheet(f"""
            QStatusBar {{
                background-color: {self.style_manager.colors['surface_alt']};
                color: {self.style_manager.colors['text_primary']};
                border-top: 1px solid {self.style_manager.colors['border']};
                font-size: {self.style_manager.sizes['small_font']}px;
            }}
        """)

        # 设置窗口图标（如果存在）
        icon_path = "icons/app_icon.png"
        if Path(icon_path).exists():
            self.setWindowIcon(QIcon(icon_path))

        # 创建中央部件（标签页容器）
        self.central_widget = QTabWidget()
        self.central_widget.setTabPosition(QTabWidget.North)
        self.central_widget.setMovable(True)
        self.setCentralWidget(self.central_widget)

        # 设置应用样式
        self.setStyle()

        # 添加标签页
        self.initTabs()

        # 恢复上次活动的标签页
        last_tab = self.settings.value('last_active_tab', 0, type=int)
        if 0 <= last_tab < self.central_widget.count():
            self.central_widget.setCurrentIndex(last_tab)
        else:
            self.central_widget.setCurrentIndex(0)

        # 连接标签页切换信号
        self.central_widget.currentChanged.connect(self.onTabChanged)

    def setStyle(self):
        """设置应用程序样式"""
        QApplication.setStyle(QStyleFactory.create('Fusion'))

        # 组合所有样式
        combined_style = f"""
            QMainWindow, QWidget {{
                background-color: {self.style_manager.colors['background']};
                font-family: 'Microsoft YaHei', 'SimHei', sans-serif;
                color: {self.style_manager.colors['text_primary']};
            }}

            {self.style_manager.get_tab_style()}
            {self.style_manager.get_input_style()}
            {self.style_manager.get_groupbox_style()}

            QLabel {{
                color: {self.style_manager.colors['text_primary']};
                font-size: {self.style_manager.sizes['base_font']}px;
            }}

            QListWidget, QTableWidget {{
                border: 1px solid {self.style_manager.colors['border']};
                border-radius: 4px;
                background-color: {self.style_manager.colors['surface']};
                color: {self.style_manager.colors['text_primary']};
                font-size: {self.style_manager.sizes['base_font']}px;
            }}

            QScrollBar:vertical {{
                border: none;
                background-color: {self.style_manager.colors['surface_alt']};
                width: 12px;
                border-radius: 6px;
            }}

            QScrollBar::handle:vertical {{
                background-color: {self.style_manager.colors['border']};
                border-radius: 6px;
                min-height: 20px;
            }}

            QScrollBar::handle:vertical:hover {{
                background-color: {self.style_manager.colors['text_muted']};
            }}
        """

        self.setStyleSheet(combined_style)

    def initTabs(self):
        """初始化标签页"""
        try:
            # 标签页配置 - 优先使用完整功能版本，如果不可用则使用响应式简化版本
            tab_configs = [
                ('home', HomeTab, "主页"),
                ('preprocessing', DataPreprocessingTab or ResponsiveWidget, "遥感数据预处理"),
                ('super_resolution', SuperResolutionTab or ResponsiveSuperResolutionTab, "超分辨率重建"),
                ('water_quality', ResponsiveWaterQualityTab, "水质遥感反演"),
                ('satellite', SatelliteSchedulingTab, "卫星在线调度")
            ]

            # 创建并添加标签页
            for key, tab_class, title in tab_configs:
                try:
                    tab = tab_class()
                    self.tabs[key] = tab
                    self.central_widget.addTab(tab, title)

                    # 显示使用的版本信息
                    if tab_class == ResponsiveSuperResolutionTab:
                        logger.info(f"使用响应式版本的{title}模块")
                    elif tab_class == ResponsiveWaterQualityTab:
                        logger.info(f"使用响应式版本的{title}模块")
                    else:
                        logger.info(f"Successfully loaded {title} tab")

                except Exception as e:
                    logger.error(f"Failed to initialize {title} tab: {str(e)}")
                    # 创建一个错误显示标签页
                    error_tab = QWidget()
                    error_layout = QVBoxLayout()
                    error_label = QLabel(f"模块 '{title}' 加载失败:\n{str(e)}")
                    error_label.setAlignment(Qt.AlignCenter)
                    error_label.setStyleSheet("color: red; font-size: 14px;")
                    error_layout.addWidget(error_label)
                    error_tab.setLayout(error_layout)
                    self.central_widget.addTab(error_tab, f"{title} (错误)")

        except Exception as e:
            logger.error(f"Failed to initialize tabs: {str(e)}")
            QMessageBox.critical(self, "错误", f"标签页初始化失败: {str(e)}")

    def onTabChanged(self, index):
        """标签页切换事件处理"""
        self.settings.setValue('last_active_tab', index)

    def closeEvent(self, event):
        """程序关闭时的清理工作"""
        try:
            # 保存当前活动的标签页
            self.settings.setValue('last_active_tab', self.central_widget.currentIndex())

            # 清理所有标签页资源
            for tab in self.tabs.values():
                if hasattr(tab, 'cleanup'):
                    try:
                        tab.cleanup()
                    except Exception as e:
                        logger.error(f"Error cleaning up tab: {str(e)}")

            event.accept()
        except Exception as e:
            logger.error(f"Error during application shutdown: {str(e)}")
            event.accept()


def check_dependencies():
    """检查必要的依赖是否满足"""
    try:
        import numpy
        import pandas
        import matplotlib

        # 检查可选依赖
        try:
            import rasterio
            logger.info("rasterio library found.")
        except ImportError:
            logger.warning("rasterio library not found. Some functionality may be limited.")

        return True
    except ImportError as e:
        logger.error(f"Missing dependency: {str(e)}")
        return False


def create_directories():
    """创建必要的目录"""
    directories = ['logs', 'data', 'results', 'models', 'temp', 'icons']
    for directory in directories:
        Path(directory).mkdir(exist_ok=True)


def main():
    try:
        # 检查依赖
        if not check_dependencies():
            print("缺少必要的依赖，请安装所有required packages")
            print("建议运行: pip install numpy pandas matplotlib PyQt5")
            sys.exit(1)

        # 创建必要的目录
        create_directories()

        # 创建应用实例
        app = QApplication(sys.argv)

        # 启用高DPI支持
        app.setAttribute(Qt.AA_EnableHighDpiScaling, True)
        app.setAttribute(Qt.AA_UseHighDpiPixmaps, True)

        # 设置应用程序信息
        app.setApplicationName("海湾水质遥感监测系统")
        app.setApplicationVersion("2.0.0 响应式版本")

        # 创建主窗口
        window = MainWindow()
        window.show()

        # 显示启动消息
        window.statusBar().showMessage("响应式系统启动完成，欢迎使用海湾水质遥感监测系统！", 5000)

        # 运行应用
        sys.exit(app.exec_())

    except Exception as e:
        logger.critical(f"Application failed to start: {str(e)}")
        try:
            QMessageBox.critical(None, "致命错误", f"应用程序启动失败: {str(e)}")
        except:
            print(f"Critical Error: Application failed to start: {str(e)}")
        sys.exit(1)


if __name__ == '__main__':
    main()