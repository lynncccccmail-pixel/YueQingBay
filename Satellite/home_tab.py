"""
enhanced_home_tab.py - 现代化主页标签页设计

采用更美观的设计风格，包括：
- 现代化的卡片设计
- 优雅的动画效果
- 更好的颜色搭配
- 响应式布局
"""

from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel,
                             QPushButton, QFrame, QScrollArea, QGridLayout,
                             QGroupBox, QProgressBar, QTextEdit, QSizePolicy,
                             QSpacerItem, QApplication, QTabWidget, QMenu, QAction,
                             QTableWidget, QTableWidgetItem, QHeaderView,
                             QSplitter, QListWidget, QListWidgetItem, QGraphicsDropShadowEffect)
from PyQt5.QtCore import Qt, QTimer, QDateTime, QPropertyAnimation, QEasingCurve, QRect, pyqtSignal, QSize, QParallelAnimationGroup
from PyQt5.QtGui import QFont, QPixmap, QPainter, QColor, QLinearGradient, QBrush, QPen, QCursor, QPalette
import logging
import datetime
import json

# 导入指标管理器
try:
    from dynamic_metrics_system import get_metrics_manager, MetricsManager
    METRICS_AVAILABLE = True
except ImportError:
    # 如果无法导入，创建一个简化版本
    class DummyMetricsManager:
        def get_metrics(self, module=None):
            return {
                'data_processing': {'success_count': 0, 'error_count': 0},
                'super_resolution': {'success_count': 0, 'error_count': 0},
                'water_quality': {'success_count': 0, 'error_count': 0},
                'satellite': {'successful_passes': 0, 'missed_passes': 0}
            }
        def get_summary_stats(self):
            return {'total_operations': 0, 'total_errors': 0, 'success_rate': 100.0}
        def get_recent_activity(self, limit=10):
            return []
        def reset_metrics(self, module=None):
            pass

    def get_metrics_manager():
        return DummyMetricsManager()

    METRICS_AVAILABLE = False

logger = logging.getLogger(__name__)


class SimpleMetricCard(QFrame):
    """简洁的指标卡片"""
    clicked = pyqtSignal(str)
    refresh_requested = pyqtSignal(str)

    def __init__(self, title, icon="📊", module_id=None):
        super().__init__()
        self.title = title
        self.icon = icon
        self.module_id = module_id
        self.value = 0
        self.trend = "stable"
        self.setupUI()

    def setupUI(self):
        self.setFixedSize(280, 120)
        self.setCursor(QCursor(Qt.PointingHandCursor))

        # 设置阴影效果
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(15)
        shadow.setColor(QColor(0, 0, 0, 30))
        shadow.setOffset(0, 3)
        self.setGraphicsEffect(shadow)

        # 设置样式
        self.setStyleSheet("""
            SimpleMetricCard {
                background-color: white;
                border-radius: 12px;
                border: 1px solid #e0e0e0;
            }
            SimpleMetricCard:hover {
                border-color: #2196F3;
            }
        """)

        # 主布局
        layout = QHBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)

        # 左侧图标
        icon_container = QFrame()
        icon_container.setFixedSize(50, 50)
        icon_container.setStyleSheet("""
            QFrame {
                background-color: #f5f5f5;
                border-radius: 12px;
            }
        """)
        icon_layout = QVBoxLayout(icon_container)
        icon_layout.setContentsMargins(0, 0, 0, 0)

        self.icon_label = QLabel(self.icon)
        self.icon_label.setAlignment(Qt.AlignCenter)
        self.icon_label.setStyleSheet("font-size: 24px;")
        icon_layout.addWidget(self.icon_label)

        layout.addWidget(icon_container)

        # 中间内容
        content_layout = QVBoxLayout()
        content_layout.setSpacing(5)

        # 标题
        self.title_label = QLabel(self.title)
        self.title_label.setStyleSheet("""
            QLabel {
                color: #666;
                font-size: 13px;
                font-weight: 600;
            }
        """)
        content_layout.addWidget(self.title_label)

        # 数值行
        value_row = QHBoxLayout()
        value_row.setSpacing(8)

        self.value_label = QLabel("0")
        self.value_label.setStyleSheet("""
            QLabel {
                color: #2c3e50;
                font-size: 28px;
                font-weight: 700;
            }
        """)
        value_row.addWidget(self.value_label)

        self.trend_label = QLabel("")
        self.trend_label.setStyleSheet("font-size: 16px; margin-top: 4px;")
        value_row.addWidget(self.trend_label)
        value_row.addStretch()

        content_layout.addLayout(value_row)

        # 详情
        self.details_label = QLabel("暂无数据")
        self.details_label.setStyleSheet("""
            QLabel {
                color: #999;
                font-size: 11px;
            }
        """)
        content_layout.addWidget(self.details_label)

        layout.addLayout(content_layout)
        layout.addStretch()

        # 右侧刷新按钮
        self.refresh_btn = QPushButton("🔄")
        self.refresh_btn.setFixedSize(32, 32)
        self.refresh_btn.setStyleSheet("""
            QPushButton {
                background-color: #f5f5f5;
                border: none;
                border-radius: 16px;
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: #e0e0e0;
            }
            QPushButton:pressed {
                background-color: #d0d0d0;
            }
        """)
        self.refresh_btn.clicked.connect(self.refreshData)
        layout.addWidget(self.refresh_btn)

    def enterEvent(self, event):
        """鼠标进入时的效果"""
        shadow = self.graphicsEffect()
        if shadow:
            shadow.setBlurRadius(20)
            shadow.setOffset(0, 5)
        super().enterEvent(event)

    def leaveEvent(self, event):
        """鼠标离开时的效果"""
        shadow = self.graphicsEffect()
        if shadow:
            shadow.setBlurRadius(15)
            shadow.setOffset(0, 3)
        super().leaveEvent(event)

    def refreshData(self):
        """刷新数据"""
        if self.module_id:
            self.refresh_requested.emit(self.module_id)

            # 按钮反馈动画
            self.refresh_btn.setStyleSheet("""
                QPushButton {
                    background-color: #2196F3;
                    border: none;
                    border-radius: 16px;
                    font-size: 14px;
                    color: white;
                }
            """)
            QTimer.singleShot(300, lambda: self.refresh_btn.setStyleSheet("""
                QPushButton {
                    background-color: #f5f5f5;
                    border: none;
                    border-radius: 16px;
                    font-size: 14px;
                }
                QPushButton:hover {
                    background-color: #e0e0e0;
                }
            """))

    def updateData(self, new_value, success_count=0, error_count=0, last_update=None, animate=True):
        """更新卡片数据"""
        old_value = self.value
        self.value = new_value

        # 更新趋势
        if new_value > old_value:
            self.trend_label.setText("↗")
            self.trend_label.setStyleSheet("font-size: 16px; margin-top: 4px; color: #4CAF50;")
        elif new_value < old_value:
            self.trend_label.setText("↘")
            self.trend_label.setStyleSheet("font-size: 16px; margin-top: 4px; color: #F44336;")
        else:
            self.trend_label.setText("→")
            self.trend_label.setStyleSheet("font-size: 16px; margin-top: 4px; color: #999;")

        # 动画更新数值
        if animate and old_value != new_value:
            self.value_label.setStyleSheet("""
                QLabel {
                    color: #2196F3;
                    font-size: 32px;
                    font-weight: 700;
                }
            """)
            QTimer.singleShot(300, lambda: self.value_label.setStyleSheet("""
                QLabel {
                    color: #2c3e50;
                    font-size: 28px;
                    font-weight: 700;
                }
            """))

        self.value_label.setText(str(new_value))

        # 更新详情
        total = success_count + error_count
        if total > 0:
            success_rate = (success_count / total) * 100
            self.details_label.setText(f"成功率: {success_rate:.1f}%")
        else:
            self.details_label.setText("暂无操作")

    def mousePressEvent(self, event):
        """处理点击事件"""
        if event.button() == Qt.LeftButton and self.module_id:
            self.clicked.emit(self.module_id)
        super().mousePressEvent(event)


class ModernFeatureCard(QFrame):
    """现代化功能卡片"""
    clicked = pyqtSignal(str)

    def __init__(self, title, description, icon="🚀", color="#00BCD4", module_id=None):
        super().__init__()
        self.title = title
        self.description = description
        self.icon = icon
        self.color = color
        self.module_id = module_id
        self.setupUI()

    def setupUI(self):
        self.setFixedSize(380, 200)
        self.setCursor(QCursor(Qt.PointingHandCursor))

        # 阴影效果
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(20)
        shadow.setColor(QColor(0, 0, 0, 40))
        shadow.setOffset(0, 5)
        self.setGraphicsEffect(shadow)

        self.setStyleSheet("""
            ModernFeatureCard {
                background-color: white;
                border-radius: 16px;
                border: 1px solid #f0f0f0;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.setSpacing(20)

        # 顶部：图标和标题
        top_layout = QHBoxLayout()

        # 图标背景
        icon_bg = QFrame()
        icon_bg.setFixedSize(70, 70)
        icon_bg.setStyleSheet(f"""
            QFrame {{
                background: qlineargradient(x1: 0, y1: 0, x2: 1, y2: 1,
                    stop: 0 {self.color}20,
                    stop: 1 {self.color}40);
                border-radius: 20px;
            }}
        """)

        icon_layout = QVBoxLayout(icon_bg)
        icon_layout.setContentsMargins(0, 0, 0, 0)

        icon_label = QLabel(self.icon)
        icon_label.setAlignment(Qt.AlignCenter)
        icon_label.setStyleSheet(f"font-size: 32px; color: {self.color};")
        icon_layout.addWidget(icon_label)

        top_layout.addWidget(icon_bg)

        # 标题和状态
        title_layout = QVBoxLayout()
        title_layout.setSpacing(5)

        title_label = QLabel(self.title)
        title_label.setStyleSheet("""
            QLabel {
                font-size: 18px;
                font-weight: 700;
                color: #2c3e50;
            }
        """)
        title_layout.addWidget(title_label)

        # 状态指示器
        status_layout = QHBoxLayout()
        status_dot = QLabel("●")
        status_dot.setStyleSheet("color: #4CAF50; font-size: 10px;")
        status_text = QLabel("运行正常")
        status_text.setStyleSheet("color: #4CAF50; font-size: 12px;")
        status_layout.addWidget(status_dot)
        status_layout.addWidget(status_text)
        status_layout.addStretch()
        title_layout.addLayout(status_layout)

        top_layout.addLayout(title_layout)
        top_layout.addStretch()

        layout.addLayout(top_layout)

        # 描述
        desc_label = QLabel(self.description)
        desc_label.setWordWrap(True)
        desc_label.setStyleSheet("""
            QLabel {
                font-size: 14px;
                color: #7f8c8d;
                line-height: 1.6;
            }
        """)
        layout.addWidget(desc_label)

        layout.addStretch()

    def enterEvent(self, event):
        """鼠标进入效果"""
        self.setStyleSheet(f"""
            ModernFeatureCard {{
                background-color: white;
                border-radius: 16px;
                border: 2px solid {self.color};
            }}
        """)
        shadow = self.graphicsEffect()
        if shadow:
            shadow.setBlurRadius(30)
            shadow.setOffset(0, 10)
        super().enterEvent(event)

    def leaveEvent(self, event):
        """鼠标离开效果"""
        self.setStyleSheet("""
            ModernFeatureCard {
                background-color: white;
                border-radius: 16px;
                border: 1px solid #f0f0f0;
            }
        """)
        shadow = self.graphicsEffect()
        if shadow:
            shadow.setBlurRadius(20)
            shadow.setOffset(0, 5)
        super().leaveEvent(event)

    def mousePressEvent(self, event):
        """处理点击事件"""
        if event.button() == Qt.LeftButton and self.module_id:
            self.clicked.emit(self.module_id)
        super().mousePressEvent(event)


class ModernSystemStatus(QFrame):
    """现代化系统状态组件"""

    def __init__(self):
        super().__init__()
        self.start_time = datetime.datetime.now()
        self.setupUI()
        self.setupTimer()

    def setupUI(self):
        # 阴影效果
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(20)
        shadow.setColor(QColor(0, 0, 0, 40))
        shadow.setOffset(0, 5)
        self.setGraphicsEffect(shadow)

        self.setStyleSheet("""
            QFrame {
                background-color: white;
                border-radius: 16px;
                border: 1px solid #f0f0f0;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(25, 25, 25, 25)
        layout.setSpacing(20)

        # 标题
        title = QLabel("💻 系统状态")
        title.setStyleSheet("""
            QLabel {
                font-size: 20px;
                font-weight: 700;
                color: #2c3e50;
            }
        """)
        layout.addWidget(title)

        # 状态项
        self.status_items = []

        # 系统状态
        self.system_status = self.createStatusItem("状态", "✅ 运行正常", "#4CAF50")
        layout.addWidget(self.system_status)

        # 运行时间
        self.uptime = self.createStatusItem("运行时间", "刚启动", "#2196F3")
        layout.addWidget(self.uptime)

        # 成功率进度条
        success_layout = QVBoxLayout()
        success_title = QLabel("成功率")
        success_title.setStyleSheet("font-size: 14px; color: #7f8c8d;")
        success_layout.addWidget(success_title)

        self.success_bar = QProgressBar()
        self.success_bar.setRange(0, 100)
        self.success_bar.setValue(100)
        self.success_bar.setTextVisible(True)
        self.success_bar.setStyleSheet("""
            QProgressBar {
                border: none;
                border-radius: 10px;
                background-color: #ecf0f1;
                height: 20px;
                text-align: center;
                font-weight: 600;
            }
            QProgressBar::chunk {
                background: qlineargradient(x1: 0, y1: 0, x2: 1, y2: 0,
                    stop: 0 #4CAF50,
                    stop: 1 #81C784);
                border-radius: 10px;
            }
        """)
        success_layout.addWidget(self.success_bar)
        layout.addLayout(success_layout)

        # 总操作数
        self.total_ops = self.createStatusItem("总操作数", "0", "#FF9800")
        layout.addWidget(self.total_ops)

        layout.addStretch()

    def createStatusItem(self, label, value, color):
        """创建状态项"""
        container = QWidget()
        layout = QHBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)

        label_widget = QLabel(label + ":")
        label_widget.setStyleSheet("font-size: 14px; color: #7f8c8d;")
        layout.addWidget(label_widget)

        value_widget = QLabel(value)
        value_widget.setStyleSheet(f"font-size: 14px; color: {color}; font-weight: 600;")
        value_widget.setObjectName(f"{label}_value")
        layout.addWidget(value_widget)
        layout.addStretch()

        return container

    def setupTimer(self):
        """设置定时器"""
        self.timer = QTimer()
        self.timer.timeout.connect(self.updateStatus)
        self.timer.start(5000)

    def updateStatus(self):
        """更新状态"""
        try:
            # 更新运行时间
            uptime = datetime.datetime.now() - self.start_time
            hours = int(uptime.total_seconds() // 3600)
            minutes = int((uptime.total_seconds() % 3600) // 60)
            self.uptime.findChild(QLabel, "运行时间_value").setText(f"{hours}小时{minutes}分钟")

            if METRICS_AVAILABLE:
                metrics_manager = get_metrics_manager()
                summary = metrics_manager.get_summary_stats()

                # 更新总操作数
                total_ops = summary.get('total_operations', 0)
                self.total_ops.findChild(QLabel, "总操作数_value").setText(str(total_ops))

                # 更新成功率
                success_rate = summary.get('success_rate', 100.0)
                self.success_bar.setValue(int(success_rate))

                # 根据成功率调整颜色
                if success_rate >= 95:
                    bar_color = "#4CAF50"
                elif success_rate >= 80:
                    bar_color = "#FF9800"
                else:
                    bar_color = "#F44336"

                self.success_bar.setStyleSheet(f"""
                    QProgressBar {{
                        border: none;
                        border-radius: 10px;
                        background-color: #ecf0f1;
                        height: 20px;
                        text-align: center;
                        font-weight: 600;
                    }}
                    QProgressBar::chunk {{
                        background: {bar_color};
                        border-radius: 10px;
                    }}
                """)

        except Exception as e:
            logger.error(f"更新状态失败: {str(e)}")


class ModernActivityMonitor(QFrame):
    """现代化活动监控组件"""

    def __init__(self):
        super().__init__()
        self.setupUI()

    def setupUI(self):
        # 阴影效果
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(20)
        shadow.setColor(QColor(0, 0, 0, 40))
        shadow.setOffset(0, 5)
        self.setGraphicsEffect(shadow)

        self.setStyleSheet("""
            QFrame {
                background-color: white;
                border-radius: 16px;
                border: 1px solid #f0f0f0;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(25, 25, 25, 25)
        layout.setSpacing(20)

        # 标题
        title_layout = QHBoxLayout()
        title = QLabel("📊 实时活动")
        title.setStyleSheet("""
            QLabel {
                font-size: 20px;
                font-weight: 700;
                color: #2c3e50;
            }
        """)
        title_layout.addWidget(title)

        # 刷新按钮
        refresh_btn = QPushButton("刷新")
        refresh_btn.clicked.connect(self.refreshActivity)
        refresh_btn.setStyleSheet("""
            QPushButton {
                background-color: #ecf0f1;
                border: none;
                border-radius: 8px;
                padding: 8px 16px;
                font-size: 12px;
                font-weight: 600;
                color: #2c3e50;
            }
            QPushButton:hover {
                background-color: #d5dbdb;
            }
        """)
        title_layout.addWidget(refresh_btn)
        title_layout.addStretch()

        layout.addLayout(title_layout)

        # 活动列表
        self.activity_list = QListWidget()
        self.activity_list.setStyleSheet("""
            QListWidget {
                border: none;
                background-color: #f8f9fa;
                border-radius: 12px;
                padding: 10px;
            }
            QListWidget::item {
                background-color: white;
                border: 1px solid #e9ecef;
                border-radius: 8px;
                padding: 12px;
                margin-bottom: 8px;
                color: #2c3e50;
            }
            QListWidget::item:hover {
                border-color: #2196F3;
                background-color: #f8f9ff;
            }
        """)
        layout.addWidget(self.activity_list)

        # 初始化
        self.refreshActivity()

    def refreshActivity(self):
        """刷新活动记录"""
        try:
            self.activity_list.clear()

            if METRICS_AVAILABLE:
                metrics_manager = get_metrics_manager()
                activities = metrics_manager.get_recent_activity(10)

                if not activities:
                    item = QListWidgetItem("🔍 暂无活动记录")
                    self.activity_list.addItem(item)
                    return

                for activity in activities:
                    timestamp = activity['timestamp']
                    module = activity['module']
                    operation = activity['operation']
                    status = activity['status']

                    # 格式化时间
                    try:
                        dt = datetime.datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
                        time_str = dt.strftime("%H:%M:%S")
                    except:
                        time_str = "未知时间"

                    # 状态图标
                    status_icon = "✅" if status == 'success' else "❌"

                    # 模块名称映射
                    module_names = {
                        'data_processing': '数据处理',
                        'super_resolution': '超分辨率',
                        'water_quality': '水质反演',
                        'satellite': '卫星调度'
                    }
                    module_name = module_names.get(module, module)

                    text = f"{status_icon} {time_str} - {module_name} {operation}"
                    item = QListWidgetItem(text)
                    self.activity_list.addItem(item)
            else:
                item = QListWidgetItem("⚠️ 指标系统不可用")
                self.activity_list.addItem(item)

        except Exception as e:
            logger.error(f"刷新活动记录失败: {str(e)}")


class EnhancedHomeTab(QWidget):
    """现代化主页标签页"""

    def __init__(self):
        super().__init__()
        if METRICS_AVAILABLE:
            self.metrics_manager = get_metrics_manager()
        else:
            self.metrics_manager = None

        self.setupUI()
        self.setupTimer()
        self.updateAllMetrics()

    def setupUI(self):
        """设置用户界面"""
        # 设置背景色
        self.setStyleSheet("background-color: #f5f7fa;")

        # 主滚动区域
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll_area.setStyleSheet("""
            QScrollArea {
                border: none;
                background-color: transparent;
            }
            QScrollBar:vertical {
                background-color: #e0e0e0;
                width: 10px;
                border-radius: 5px;
            }
            QScrollBar::handle:vertical {
                background-color: #bdbdbd;
                border-radius: 5px;
                min-height: 30px;
            }
            QScrollBar::handle:vertical:hover {
                background-color: #9e9e9e;
            }
        """)

        # 滚动内容
        scroll_content = QWidget()
        scroll_layout = QVBoxLayout(scroll_content)
        scroll_layout.setContentsMargins(30, 30, 30, 30)
        scroll_layout.setSpacing(30)

        # 创建欢迎横幅
        welcome_banner = self.createModernBanner()
        scroll_layout.addWidget(welcome_banner)

        # 指标卡片区域
        metrics_section = self.createMetricsSection()
        scroll_layout.addWidget(metrics_section)

        # 主内容区域 - 水平布局
        content_layout = QHBoxLayout()
        content_layout.setSpacing(30)

        # 左侧：功能模块
        features_section = self.createFeaturesSection()
        content_layout.addWidget(features_section, 2)

        # 右侧：状态监控
        monitor_layout = QVBoxLayout()
        monitor_layout.setSpacing(20)

        self.system_status = ModernSystemStatus()
        monitor_layout.addWidget(self.system_status)

        self.activity_monitor = ModernActivityMonitor()
        monitor_layout.addWidget(self.activity_monitor)

        monitor_widget = QWidget()
        monitor_widget.setLayout(monitor_layout)
        content_layout.addWidget(monitor_widget, 1)

        scroll_layout.addLayout(content_layout)
        scroll_layout.addStretch()

        scroll_area.setWidget(scroll_content)

        # 主布局
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.addWidget(scroll_area)

    def createModernBanner(self):
        """创建现代化欢迎横幅"""
        banner = QFrame()
        banner.setFixedHeight(150)
        banner.setStyleSheet("""
            QFrame {
                background-color: #2c3e50;
                border-radius: 16px;
            }
        """)

        # 阴影效果
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(20)
        shadow.setColor(QColor(0, 0, 0, 40))
        shadow.setOffset(0, 5)
        banner.setGraphicsEffect(shadow)

        layout = QVBoxLayout(banner)
        layout.setContentsMargins(40, 30, 40, 30)
        layout.setSpacing(15)

        # 标题
        title = QLabel(" 海湾水质遥感监测系统")
        title.setStyleSheet("""
            QLabel {
                color: white;
                font-size: 30px;
                font-weight: 700;
            }
        """)
        layout.addWidget(title)


        # 状态信息
        self.status_label = QLabel("🟢 系统运行正常 | 实时监控中...")
        self.status_label.setStyleSheet("""
            QLabel {
                color: rgba(255, 255, 255, 0.7);
                font-size: 14px;
            }
        """)
        layout.addWidget(self.status_label)
        layout.addStretch()

        return banner

    def createMetricsSection(self):
        """创建指标卡片区域"""
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(20)

        # 标题
        title = QLabel(" 实时数据监控")
        title.setStyleSheet("""
            QLabel {
                font-size: 24px;
                font-weight: 700;
                color: #2c3e50;
            }
        """)
        layout.addWidget(title)

        # 指标卡片水平布局 - 一行四个
        cards_layout = QHBoxLayout()
        cards_layout.setSpacing(15)

        # 创建指标卡片
        self.metric_cards = []

        cards_data = [
            ("数据处理", "📊", "data_processing"),
            ("超分辨率", "🔍", "super_resolution"),
            ("水质反演", "💧", "water_quality"),
            ("卫星调度", "🛰️", "satellite")
        ]

        for title, icon, module_id in cards_data:
            card = SimpleMetricCard(title, icon, module_id)
            card.clicked.connect(self.onMetricCardClicked)
            card.refresh_requested.connect(self.refreshSpecificMetric)
            self.metric_cards.append(card)
            cards_layout.addWidget(card)

        layout.addLayout(cards_layout)

        return container

    def createFeaturesSection(self):
        """创建功能模块区域"""
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(20)

        # 标题
        title = QLabel(" 核心功能模块")
        title.setStyleSheet("""
            QLabel {
                font-size: 24px;
                font-weight: 700;
                color: #2c3e50;
            }
        """)
        layout.addWidget(title)

        # 功能卡片 - 使用网格布局实现2x2排列
        cards_container = QWidget()
        grid_layout = QGridLayout(cards_container)
        grid_layout.setSpacing(15)  # 减小间距，让布局更紧凑
        grid_layout.setContentsMargins(0, 0, 0, 0)

        features_data = [
            {
                'title': '遥感数据预处理',
                'description': '支持多种遥感数据格式，提供专业的数据清洗和预处理功能',
                'icon': '🎯',
                'color': '#2196F3',
                'module_id': 'preprocessing'
            },
            {
                'title': '超分辨率重建',
                'description': '基于深度学习的图像增强技术，显著提升影像空间分辨率',
                'icon': '🔬',
                'color': '#2196F3',
                'module_id': 'super_resolution'
            },
            {
                'title': '水质参数反演',
                'description': '集成多种反演模型，精准分析水体叶绿素、悬浮物等关键参数',
                'icon': '🌊',
                'color': '#2196F3',
                'module_id': 'water_quality'
            },
            {
                'title': '卫星在线调度',
                'description': '实时追踪卫星轨道，智能规划观测任务，优化数据采集效率',
                'icon': '📡',
                'color': '#2196F3',
                'module_id': 'satellite'
            }
        ]

        # 将卡片添加到网格布局中，每行2个
        for i, feature in enumerate(features_data):
            card = ModernFeatureCard(
                feature['title'],
                feature['description'],
                feature['icon'],
                feature['color'],
                feature['module_id']
            )
            card.clicked.connect(self.onFeatureCardClicked)

            # 计算行列位置
            row = i // 2
            col = i % 2
            grid_layout.addWidget(card, row, col)

        layout.addWidget(cards_container)

        return container

    def setupTimer(self):
        """设置定时器"""
        self.update_timer = QTimer()
        self.update_timer.timeout.connect(self.updateAllMetrics)
        self.update_timer.start(10000)  # 每10秒更新一次

    def updateAllMetrics(self):
        """更新所有指标"""
        try:
            if not self.metrics_manager:
                return

            all_metrics = self.metrics_manager.get_metrics()

            # 更新各个指标卡片
            metrics_mapping = [
                ('data_processing', 0),
                ('super_resolution', 1),
                ('water_quality', 2),
                ('satellite', 3)
            ]

            for module_name, index in metrics_mapping:
                if index < len(self.metric_cards):
                    metrics = all_metrics.get(module_name, {})
                    success_count = metrics.get('success_count', 0) or metrics.get('successful_passes', 0)
                    error_count = metrics.get('error_count', 0) or metrics.get('missed_passes', 0)
                    last_update = (metrics.get('last_processing_time') or
                                 metrics.get('last_enhancement_time') or
                                 metrics.get('last_inversion_time') or
                                 metrics.get('last_prediction_time'))

                    self.metric_cards[index].updateData(
                        success_count, success_count, error_count, last_update
                    )

            # 更新状态标签
            summary = self.metrics_manager.get_summary_stats()
            total_ops = summary.get('total_operations', 0)
            success_rate = summary.get('success_rate', 100.0)

            status_text = f"🟢 系统运行正常 | 已处理 {total_ops} 项任务 | 成功率: {success_rate:.1f}%"
            self.status_label.setText(status_text)

        except Exception as e:
            logger.error(f"更新指标失败: {str(e)}")

    def refreshSpecificMetric(self, module_id):
        """刷新特定指标"""
        try:
            if self.metrics_manager:
                metrics_data = self.metrics_manager.get_metrics(module_id)

                # 找到对应的卡片并更新
                module_index_map = {
                    'data_processing': 0,
                    'super_resolution': 1,
                    'water_quality': 2,
                    'satellite': 3
                }

                if module_id in module_index_map:
                    index = module_index_map[module_id]
                    if index < len(self.metric_cards):
                        metrics = metrics_data
                        success_count = metrics.get('success_count', 0) or metrics.get('successful_passes', 0)
                        error_count = metrics.get('error_count', 0) or metrics.get('missed_passes', 0)

                        self.metric_cards[index].updateData(
                            success_count, success_count, error_count
                        )

                # 刷新活动监控
                self.activity_monitor.refreshActivity()

        except Exception as e:
            logger.error(f"刷新指标失败: {str(e)}")

    def onMetricCardClicked(self, module_id):
        """处理指标卡片点击"""
        self.switchToModule(module_id)

    def onFeatureCardClicked(self, module_id):
        """处理功能卡片点击"""
        self.switchToModule(module_id)

    def switchToModule(self, module_id):
        """切换到指定模块"""
        try:
            main_window = self.findMainWindow()
            if main_window and hasattr(main_window, 'central_widget'):
                tab_widget = main_window.central_widget

                tab_mapping = {
                    'preprocessing': 1,
                    'data_processing': 1,
                    'super_resolution': 2,
                    'water_quality': 3,
                    'satellite': 4
                }

                if module_id in tab_mapping:
                    tab_index = tab_mapping[module_id]
                    tab_widget.setCurrentIndex(tab_index)

        except Exception as e:
            logger.error(f"切换模块失败: {str(e)}")

    def findMainWindow(self):
        """查找主窗口"""
        parent = self.parent()
        while parent:
            if hasattr(parent, 'central_widget'):
                return parent
            parent = parent.parent()
        return None

    def cleanup(self):
        """清理资源"""
        try:
            if hasattr(self, 'update_timer'):
                self.update_timer.stop()
            if hasattr(self, 'system_status') and hasattr(self.system_status, 'timer'):
                self.system_status.timer.stop()
        except Exception as e:
            logger.error(f"清理资源失败: {str(e)}")


# 向后兼容
class HomeTab(EnhancedHomeTab):
    """向后兼容的主页标签页类"""
    pass