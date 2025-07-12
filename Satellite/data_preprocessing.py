from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
                             QLabel, QFileDialog, QComboBox, QTableWidget,
                             QTableWidgetItem, QProgressBar, QFrame, QSpinBox,
                             QGroupBox, QTextEdit, QMessageBox, QTabWidget,
                             QCheckBox, QDoubleSpinBox, QRadioButton, QButtonGroup,
                             QScrollArea, QSizePolicy, QSplitter, QApplication)
from PyQt5.QtCore import Qt, QThread, pyqtSignal, QTimer
from PyQt5.QtGui import QFont, QPalette, QColor
import pandas as pd
import numpy as np
import matplotlib

# 设置全局字体为支持中文的字体
matplotlib.rcParams['font.family'] = ['Microsoft YaHei', 'SimHei', 'sans-serif']
matplotlib.rcParams['axes.unicode_minus'] = False
from pathlib import Path
import logging
import os
import matplotlib.pyplot as plt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
import time

# 尝试导入遥感图像处理库
try:
    import rasterio
    from rasterio.enums import Resampling

    RASTERIO_AVAILABLE = True
except ImportError:
    RASTERIO_AVAILABLE = False
    print("警告: rasterio不可用，将使用备选方案加载图像")

try:
    from osgeo import gdal

    GDAL_AVAILABLE = True
except ImportError:
    GDAL_AVAILABLE = False
    print("警告: GDAL不可用")

try:
    from PIL import Image

    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False
    print("警告: PIL不可用")

# 导入科学计算库
try:
    from scipy import ndimage, stats
    from skimage import filters, morphology, segmentation, exposure, restoration

    SCIPY_AVAILABLE = True
except ImportError:
    SCIPY_AVAILABLE = False
    print("警告: scipy/skimage不可用，部分处理功能将受限")

# 导入动态指标管理系统
try:
    from dynamic_metrics_system import get_metrics_manager, record_processing_start, record_processing_success, \
        record_processing_error

    METRICS_AVAILABLE = True
except ImportError:
    METRICS_AVAILABLE = False
    print("警告: 动态指标管理系统不可用")

logger = logging.getLogger(__name__)


class ResponsiveStyleManager:
    """响应式样式管理器"""

    def __init__(self):
        self.screen_info = self.get_screen_info()
        self.sizes = self.calculate_sizes()
        self.colors = self.get_colors()

    def get_screen_info(self):
        """获取屏幕信息"""
        app = QApplication.instance()
        if app:
            screen = app.primaryScreen()
            geometry = screen.geometry()
            return {
                'width': geometry.width(),
                'height': geometry.height(),
                'dpi': screen.logicalDotsPerInch()
            }
        return {'width': 1920, 'height': 1080, 'dpi': 96}

    def calculate_sizes(self):
        """计算响应式尺寸"""
        base_scale = min(self.screen_info['width'] / 1920, self.screen_info['height'] / 1080)
        dpi_scale = self.screen_info['dpi'] / 96
        scale = max(0.8, min(1.5, base_scale * dpi_scale))

        return {
            'base_font': max(10, int(12 * scale)),
            'small_font': max(9, int(10 * scale)),
            'large_font': max(12, int(14 * scale)),
            'title_font': max(14, int(16 * scale)),
            'spacing': max(6, int(8 * scale)),
            'margin': max(8, int(12 * scale)),
            'padding': max(4, int(6 * scale)),
            'button_height': max(28, int(32 * scale)),
            'border_radius': max(4, int(6 * scale)),
            'icon_size': max(16, int(20 * scale))
        }

    def get_colors(self):
        """获取颜色配置"""
        return {
            'primary': '#1976D2',
            'primary_light': '#42A5F5',
            'primary_dark': '#1565C0',
            'secondary': '#26A69A',
            'accent': '#FF6B35',
            'background': '#F5F7FA',
            'surface': '#FFFFFF',
            'surface_alt': '#FAFBFC',
            'surface_hover': '#F8F9FA',
            'text_primary': '#212529',
            'text_secondary': '#495057',
            'text_muted': '#6C757D',
            'border': '#DEE2E6',
            'border_light': '#E9ECEF',
            'success': '#28A745',
            'success_light': '#D4EDDA',
            'warning': '#FFC107',
            'warning_light': '#FFF3CD',
            'danger': '#DC3545',
            'danger_light': '#F8D7DA',
            'info': '#17A2B8',
            'info_light': '#D1ECF1'
        }

    def get_widget_style(self, widget_type):
        """获取组件样式"""
        styles = {
            'groupbox': f"""
                QGroupBox {{
                    font-size: {self.sizes['large_font']}px;
                    font-weight: 600;
                    color: {self.colors['text_primary']};
                    border: 1px solid {self.colors['border']};
                    border-radius: {self.sizes['border_radius']}px;
                    margin-top: {self.sizes['spacing'] * 2}px;
                    padding: {self.sizes['margin']}px;
                    background-color: {self.colors['surface']};
                    box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
                }}
                QGroupBox::title {{
                    subcontrol-origin: margin;
                    left: {self.sizes['margin']}px;
                    padding: 0 {self.sizes['padding']}px;
                    color: {self.colors['primary']};
                    background-color: {self.colors['surface']};
                    border-radius: {self.sizes['border_radius'] // 2}px;
                }}
            """,
            'button_primary': f"""
                QPushButton {{
                    background-color: {self.colors['primary']};
                    color: white;
                    border: none;
                    border-radius: {self.sizes['border_radius']}px;
                    padding: {self.sizes['padding']}px {self.sizes['padding'] * 2}px;
                    font-size: {self.sizes['base_font']}px;
                    font-weight: 500;
                    min-height: {self.sizes['button_height']}px;
                }}
                QPushButton:hover {{
                    background-color: {self.colors['primary_light']};
                    box-shadow: 0 2px 4px rgba(0, 0, 0, 0.2);
                }}
                QPushButton:pressed {{
                    background-color: {self.colors['primary_dark']};
                }}
                QPushButton:disabled {{
                    background-color: {self.colors['border']};
                    color: {self.colors['text_muted']};
                }}
            """,
            'button_success': f"""
                QPushButton {{
                    background-color: {self.colors['success']};
                    color: white;
                    border: none;
                    border-radius: {self.sizes['border_radius']}px;
                    padding: {self.sizes['padding']}px {self.sizes['padding'] * 2}px;
                    font-size: {self.sizes['base_font']}px;
                    font-weight: 500;
                    min-height: {self.sizes['button_height']}px;
                }}
                QPushButton:hover {{
                    background-color: #218838;
                    box-shadow: 0 2px 4px rgba(0, 0, 0, 0.2);
                }}
                QPushButton:pressed {{
                    background-color: #1e7e34;
                }}
                QPushButton:disabled {{
                    background-color: {self.colors['border']};
                    color: {self.colors['text_muted']};
                }}
            """,
            'button_warning': f"""
                QPushButton {{
                    background-color: {self.colors['warning']};
                    color: #212529;
                    border: none;
                    border-radius: {self.sizes['border_radius']}px;
                    padding: {self.sizes['padding']}px {self.sizes['padding'] * 2}px;
                    font-size: {self.sizes['base_font']}px;
                    font-weight: 500;
                    min-height: {self.sizes['button_height']}px;
                }}
                QPushButton:hover {{
                    background-color: #e0a800;
                    box-shadow: 0 2px 4px rgba(0, 0, 0, 0.2);
                }}
                QPushButton:pressed {{
                    background-color: #d39e00;
                }}
                QPushButton:disabled {{
                    background-color: {self.colors['border']};
                    color: {self.colors['text_muted']};
                }}
            """,
            'button_secondary': f"""
                QPushButton {{
                    background-color: {self.colors['surface']};
                    color: {self.colors['text_primary']};
                    border: 1px solid {self.colors['border']};
                    border-radius: {self.sizes['border_radius']}px;
                    padding: {self.sizes['padding']}px {self.sizes['padding'] * 2}px;
                    font-size: {self.sizes['base_font']}px;
                    font-weight: 500;
                    min-height: {self.sizes['button_height']}px;
                }}
                QPushButton:hover {{
                    background-color: {self.colors['surface_hover']};
                    border-color: {self.colors['text_secondary']};
                    box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
                }}
                QPushButton:pressed {{
                    background-color: {self.colors['border_light']};
                }}
                QPushButton:disabled {{
                    background-color: {self.colors['surface_alt']};
                    color: {self.colors['text_muted']};
                    border-color: {self.colors['border_light']};
                }}
            """,
            'input': f"""
                QComboBox, QLineEdit, QTextEdit, QSpinBox, QDoubleSpinBox {{
                    border: 1px solid {self.colors['border']};
                    border-radius: {self.sizes['border_radius']}px;
                    padding: {self.sizes['padding']}px;
                    background-color: {self.colors['surface']};
                    font-size: {self.sizes['base_font']}px;
                    color: {self.colors['text_primary']};
                    min-height: {self.sizes['button_height'] - 8}px;
                }}
                QComboBox:focus, QLineEdit:focus, QTextEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus {{
                    border-color: {self.colors['primary']};
                    box-shadow: 0 0 0 2px {self.colors['primary']}33;
                }}
                QComboBox:hover, QLineEdit:hover, QTextEdit:hover, QSpinBox:hover, QDoubleSpinBox:hover {{
                    border-color: {self.colors['text_secondary']};
                }}
                QComboBox::drop-down {{
                    border: none;
                    width: {self.sizes['icon_size'] + 4}px;
                    subcontrol-origin: padding;
                    subcontrol-position: top right;
                }}
                QComboBox::down-arrow {{
                    image: none;
                    border-left: 4px solid transparent;
                    border-right: 4px solid transparent;
                    border-top: 6px solid {self.colors['text_secondary']};
                    margin-right: {self.sizes['padding']}px;
                }}
                QSpinBox::up-button, QSpinBox::down-button, QDoubleSpinBox::up-button, QDoubleSpinBox::down-button {{
                    border: none;
                    background: transparent;
                    width: {self.sizes['icon_size']}px;
                }}
                QSpinBox::up-arrow, QDoubleSpinBox::up-arrow {{
                    image: none;
                    border-left: 4px solid transparent;
                    border-right: 4px solid transparent;
                    border-bottom: 4px solid {self.colors['text_secondary']};
                }}
                QSpinBox::down-arrow, QDoubleSpinBox::down-arrow {{
                    image: none;
                    border-left: 4px solid transparent;
                    border-right: 4px solid transparent;
                    border-top: 4px solid {self.colors['text_secondary']};
                }}
            """,
            'checkbox': f"""
                QCheckBox {{
                    font-size: {self.sizes['base_font']}px;
                    color: {self.colors['text_primary']};
                    spacing: {self.sizes['spacing']}px;
                }}
                QCheckBox::indicator {{
                    width: {self.sizes['icon_size']}px;
                    height: {self.sizes['icon_size']}px;
                    border-radius: 3px;
                }}
                QCheckBox::indicator:unchecked {{
                    background-color: {self.colors['surface']};
                    border: 2px solid {self.colors['border']};
                }}
                QCheckBox::indicator:checked {{
                    background-color: {self.colors['primary']};
                    border: 2px solid {self.colors['primary']};
                }}
                QCheckBox::indicator:hover {{
                    border-color: {self.colors['primary']};
                }}
                QCheckBox::indicator:checked:hover {{
                    background-color: {self.colors['primary_light']};
                    border-color: {self.colors['primary_light']};
                }}
            """,
            'progress_bar': f"""
                QProgressBar {{
                    border: 1px solid {self.colors['border']};
                    border-radius: {self.sizes['border_radius']}px;
                    text-align: center;
                    font-size: {self.sizes['small_font']}px;
                    height: {self.sizes['button_height'] // 2}px;
                    background-color: {self.colors['surface_alt']};
                    color: {self.colors['text_primary']};
                }}
                QProgressBar::chunk {{
                    background-color: {self.colors['success']};
                    border-radius: {self.sizes['border_radius'] - 1}px;
                }}
            """,
            'label_info': f"""
                QLabel {{
                    color: {self.colors['text_primary']};
                    font-size: {self.sizes['base_font']}px;
                    padding: {self.sizes['padding']}px;
                    background-color: {self.colors['surface']};
                    border: 1px solid {self.colors['border']};
                    border-radius: {self.sizes['border_radius']}px;
                }}
            """,
            'label_title': f"""
                QLabel {{
                    font-size: {self.sizes['title_font']}px;
                    font-weight: 700;
                    color: {self.colors['primary']};
                    padding: {self.sizes['margin']}px;
                    background-color: {self.colors['surface']};
                    border-radius: {self.sizes['border_radius']}px;
                    border: 1px solid {self.colors['border']};
                }}
            """,
            'status_success': f"""
                QLabel {{
                    color: {self.colors['success']};
                    font-weight: 600;
                    font-size: {self.sizes['base_font']}px;
                    padding: {self.sizes['padding']}px;
                    background-color: {self.colors['success_light']};
                    border-radius: {self.sizes['border_radius']}px;
                    border: 1px solid {self.colors['success']};
                }}
            """,
            'status_error': f"""
                QLabel {{
                    color: {self.colors['danger']};
                    font-weight: 600;
                    font-size: {self.sizes['base_font']}px;
                    padding: {self.sizes['padding']}px;
                    background-color: {self.colors['danger_light']};
                    border-radius: {self.sizes['border_radius']}px;
                    border: 1px solid {self.colors['danger']};
                }}
            """,
            'status_warning': f"""
                QLabel {{
                    color: {self.colors['warning']};
                    font-weight: 600;
                    font-size: {self.sizes['base_font']}px;
                    padding: {self.sizes['padding']}px;
                    background-color: {self.colors['warning_light']};
                    border-radius: {self.sizes['border_radius']}px;
                    border: 1px solid {self.colors['warning']};
                }}
            """,
            'status_info': f"""
                QLabel {{
                    color: {self.colors['info']};
                    font-weight: 600;
                    font-size: {self.sizes['base_font']}px;
                    padding: {self.sizes['padding']}px;
                    background-color: {self.colors['info_light']};
                    border-radius: {self.sizes['border_radius']}px;
                    border: 1px solid {self.colors['info']};
                }}
            """
        }
        return styles.get(widget_type, "")

    def get_panel_style(self, panel_type='default'):
        """获取面板样式"""
        if panel_type == 'left':
            return f"""
                QWidget {{
                    background-color: {self.colors['surface_alt']};
                    border-right: 1px solid {self.colors['border']};
                    border-radius: {self.sizes['border_radius']}px;
                }}
            """
        elif panel_type == 'right':
            return f"""
                QWidget {{
                    background-color: {self.colors['surface']};
                    border: 1px solid {self.colors['border']};
                    border-radius: {self.sizes['border_radius']}px;
                }}
            """
        else:
            return f"""
                QWidget {{
                    background-color: {self.colors['surface']};
                    border-radius: {self.sizes['border_radius']}px;
                }}
            """


class DataProcessingWorker(QThread):
    """数据处理工作线程 - 改进的取消机制"""
    progress = pyqtSignal(int)
    status_update = pyqtSignal(str)
    finished = pyqtSignal(str, object)
    error = pyqtSignal(str)

    def __init__(self, file_path, params, raster_data=None):
        super().__init__()
        self.file_path = file_path
        self.params = params
        self.raster_data = raster_data
        self.processed_data = None
        self.start_time = None
        self._is_cancelled = False  # 添加取消标志

    def cancel(self):
        """设置取消标志"""
        self._is_cancelled = True
        self.status_update.emit("正在取消处理...")

    def is_cancelled(self):
        """检查是否被取消"""
        return self._is_cancelled

    def run(self):
        self.start_time = time.time()
        self._is_cancelled = False  # 重置取消标志

        if METRICS_AVAILABLE:
            record_processing_start('data_processing', 'processing', {
                'file_path': self.file_path,
                'params': self.params
            })

        try:
            # 检查取消状态
            if self.is_cancelled():
                self.status_update.emit("处理已取消")
                return

            # 如果已经有栅格数据，直接使用
            if self.raster_data is not None:
                raster_data = self.raster_data
                metadata = self.params.get('metadata', {})
            else:
                # 否则从文件读取
                self.status_update.emit("正在读取文件...")
                self.progress.emit(5)
                if self.is_cancelled():
                    return
                raster_data, metadata = self.load_raster_data()
                self.progress.emit(10)

            # 检查取消状态
            if self.is_cancelled():
                self.status_update.emit("处理已取消")
                return

            # 存储原始数据
            original_data = raster_data.copy()

            # 处理数据
            processed_data = self.process_raster_data(raster_data)

            # 最终检查取消状态
            if self.is_cancelled():
                self.status_update.emit("处理已取消")
                return

            # 存储结果
            self.processed_data = {
                'original': original_data,
                'processed': processed_data,
                'metadata': metadata
            }

            processing_time = time.time() - self.start_time if self.start_time else 0

            if METRICS_AVAILABLE:
                record_processing_success('data_processing', 'processing', {
                    'file_path': self.file_path,
                    'file_size': os.path.getsize(self.file_path) if os.path.exists(self.file_path) else 0,
                    'processing_params': self.params,
                    'output_bands': processed_data.shape[0] if processed_data.ndim > 2 else 1
                }, processing_time)

            # 确保进度条显示100%
            self.progress.emit(100)
            self.status_update.emit("处理完成！")

            self.finished.emit("遥感数据处理完成", self.processed_data)

        except Exception as e:
            if not self.is_cancelled():  # 只有在没有取消的情况下才报告错误
                if METRICS_AVAILABLE:
                    record_processing_error('data_processing', 'processing', str(e), {
                        'file_path': self.file_path,
                        'params': self.params
                    })
                self.error.emit(f"处理过程中发生错误: {str(e)}")

    def process_raster_data(self, raster_data):
        """处理栅格数据 - 添加取消检查"""
        processed = raster_data.copy()

        try:
            # 1. 大气校正
            if self.is_cancelled():
                return processed

            atm_correction = self.params.get("atmospheric_correction", "Sen2Cor")
            self.status_update.emit(f"正在进行{atm_correction}大气校正...")
            self.progress.emit(20)

            if atm_correction == "Sen2Cor":
                processed = self._dark_object_subtraction(processed)
            elif atm_correction == "6S":
                processed = self._simplified_6s_correction(processed)
            elif atm_correction == "Acolite":
                processed = self._acolite_style_correction(processed)

            self.progress.emit(40)

            # 2. 云检测与掩膜
            if self.is_cancelled():
                return processed

            cloud_threshold = self.params.get("cloud_threshold", 0)
            if cloud_threshold > 0:
                self.status_update.emit("正在进行云检测...")
                self.progress.emit(50)
                cloud_mask = self._detect_clouds(processed, threshold=cloud_threshold / 100.0)

                # 添加取消检查
                if self.is_cancelled():
                    return processed

                for i in range(processed.shape[0]):
                    processed[i][cloud_mask] = np.nan
                    if self.params.get("cloud_fill", False):
                        processed[i] = self._fill_cloud_gaps(processed[i], cloud_mask)

                    # 在每个波段处理后检查取消状态
                    if self.is_cancelled():
                        return processed

                self.progress.emit(60)
            else:
                self.progress.emit(60)

            # 3. 水体提取
            if self.is_cancelled():
                return processed

            if self.params.get("extract_water", False) and processed.shape[0] >= 2:
                self.status_update.emit("正在提取水体...")
                self.progress.emit(70)

                # 使用NDWI或MNDWI进行水体提取
                if processed.shape[0] >= 5:
                    # MNDWI = (Green - SWIR) / (Green + SWIR)
                    green_band = processed[1]
                    swir_band = processed[4]
                    denominator = green_band + swir_band
                    mask = denominator != 0

                    mndwi = np.zeros_like(green_band)
                    mndwi[mask] = (green_band[mask] - swir_band[mask]) / denominator[mask]
                    water_mask = mndwi > 0.2
                else:
                    # NDWI = (Green - NIR) / (Green + NIR)
                    green_band = processed[1] if processed.shape[0] > 1 else processed[0]
                    nir_band = processed[3] if processed.shape[0] > 3 else processed[0]
                    denominator = green_band + nir_band
                    mask = denominator != 0

                    ndwi = np.zeros_like(green_band)
                    ndwi[mask] = (green_band[mask] - nir_band[mask]) / denominator[mask]
                    water_mask = ndwi > 0.1

                self.progress.emit(85)
            else:
                self.progress.emit(85)

            # 4. 异常值去除
            if self.is_cancelled():
                return processed

            if self.params.get("remove_anomalies", False):
                self.status_update.emit("正在去除异常值...")
                self.progress.emit(90)
                for i in range(processed.shape[0]):
                    if self.is_cancelled():
                        return processed
                    processed[i] = self._remove_anomalies(processed[i])
                self.progress.emit(95)
            else:
                self.progress.emit(95)

            # 5. 完成处理
            if not self.is_cancelled():
                self.status_update.emit("正在完成处理...")
                self.progress.emit(100)
                time.sleep(0.1)  # 确保进度条能够显示100%

            return processed

        except Exception as e:
            if not self.is_cancelled():
                logger.error(f"处理过程中发生错误: {str(e)}")
            return raster_data

    # 其他方法保持不变...
    def _dark_object_subtraction(self, data):
        """暗目标法大气校正"""
        corrected = data.copy()
        for i in range(data.shape[0]):
            if self.is_cancelled():
                return corrected
            band = data[i]
            dark_val = np.percentile(band[band > 0], 1)
            corrected[i] = np.maximum(0, band - dark_val)
        return corrected

    def _simplified_6s_correction(self, data):
        """简化的6S大气校正"""
        corrected = data.copy()
        coeffs = [
            {'gain': 1.2, 'offset': 0.04},  # 蓝波段
            {'gain': 1.15, 'offset': 0.02},  # 绿波段
            {'gain': 1.1, 'offset': 0.01},  # 红波段
            {'gain': 1.05, 'offset': 0.005},  # 近红外波段
        ]

        for i in range(min(data.shape[0], len(coeffs))):
            if self.is_cancelled():
                return corrected
            band = data[i]
            gain = coeffs[i]['gain']
            offset = coeffs[i]['offset']
            corrected[i] = np.maximum(0, (band - offset) / gain)

        return corrected

    def _acolite_style_correction(self, data):
        """Acolite风格的大气校正"""
        corrected = data.copy()

        if data.shape[0] >= 4:
            nir_band = data[3]
            dark_pixels = nir_band < np.percentile(nir_band, 10)

            for i in range(3):
                if self.is_cancelled():
                    return corrected
                band = data[i]
                if np.any(dark_pixels):
                    atm_contrib = np.median(band[dark_pixels])
                else:
                    atm_contrib = np.percentile(band, 1)

                corrected[i] = np.maximum(0, band - atm_contrib)

                if corrected[i].max() > 0:
                    corrected[i] = corrected[i] / corrected[i].max() * band.max()

        return corrected

    def _detect_clouds(self, data, threshold=0.2):
        """云检测"""
        if self.is_cancelled():
            return np.zeros(data.shape[1:], dtype=bool)

        if data.shape[0] < 3:
            return data[0] > (np.percentile(data[0], 100 - threshold * 100))

        # 亮度特征
        brightness = np.mean(data[:3], axis=0)
        brightness_thresh = np.percentile(brightness, 100 - threshold * 100)
        bright_mask = brightness > brightness_thresh

        # 纹理特征
        if SCIPY_AVAILABLE and not self.is_cancelled():
            from scipy import ndimage
            texture = ndimage.generic_filter(brightness, np.var, size=5)
            texture_thresh = np.percentile(texture, 70)
            texture_mask = texture > texture_thresh

            # 结合特征
            cloud_mask = bright_mask | texture_mask

            if not self.is_cancelled():
                # 形态学操作
                cloud_mask = ndimage.binary_closing(cloud_mask, structure=np.ones((5, 5)))
                cloud_mask = ndimage.binary_opening(cloud_mask, structure=np.ones((3, 3)))
        else:
            cloud_mask = bright_mask

        return cloud_mask

    def _fill_cloud_gaps(self, band_data, cloud_mask):
        """填充云区域"""
        if self.is_cancelled():
            return band_data

        filled_data = band_data.copy()
        filled_data[cloud_mask] = np.nan

        if SCIPY_AVAILABLE and not self.is_cancelled():
            from scipy import ndimage

            # 使用最近邻插值填充
            indices = ndimage.distance_transform_edt(
                cloud_mask, return_distances=False, return_indices=True
            )
            filled_data = band_data[tuple(indices)]
        else:
            # 简单的均值填充
            mean_val = np.nanmean(filled_data)
            filled_data[np.isnan(filled_data)] = mean_val

        return filled_data

    def _remove_anomalies(self, band_data):
        """去除异常值"""
        if self.is_cancelled():
            return band_data

        cleaned_data = band_data.copy()

        if SCIPY_AVAILABLE and not self.is_cancelled():
            from scipy import ndimage

            # 局部统计
            local_mean = ndimage.uniform_filter(band_data, size=5)
            local_sqr_mean = ndimage.uniform_filter(band_data ** 2, size=5)
            local_std = np.sqrt(np.maximum(0, local_sqr_mean - local_mean ** 2))

            if self.is_cancelled():
                return cleaned_data

            # 异常值检测
            z_score = np.abs((band_data - local_mean) / (local_std + 1e-6))
            anomaly_mask = z_score > 3.0

            # 用局部中值替代
            local_median = ndimage.median_filter(band_data, size=5)
            cleaned_data[anomaly_mask] = local_median[anomaly_mask]
        else:
            # 简单的百分位截断
            p1, p99 = np.percentile(band_data, [1, 99])
            cleaned_data = np.clip(band_data, p1, p99)

        return cleaned_data


# 在 DataPreprocessingTab 类中修改相关方法：

class DataPreprocessingTab(QWidget):
    """遥感数据预处理主界面 - 改进版"""

    def __init__(self):
        super().__init__()
        self.data = None
        self.processed_data = None
        self.raster_data = None
        self.original_profile = None
        self.file_metadata = {}
        self.worker = None  # 添加worker引用

        # 初始化样式管理器
        self.style_manager = ResponsiveStyleManager()

        # 连接到指标管理系统
        self.metrics_manager = None
        if METRICS_AVAILABLE:
            self.metrics_manager = get_metrics_manager()

        self.initUI()

    def processData(self):
        """处理数据 - 改进版"""
        if self.raster_data is None:
            QMessageBox.warning(self, "警告", "请先导入数据")
            return

        # 获取参数
        params = {
            "atmospheric_correction": self.atm_correction.currentText(),
            "cloud_threshold": self.cloud_threshold.value(),
            "extract_water": self.extract_water.isChecked(),
            "remove_anomalies": self.remove_anomalies.isChecked(),
            "cloud_fill": self.cloud_fill.isChecked() if hasattr(self, 'cloud_fill') else False,
            "metadata": self.file_metadata
        }

        # 创建处理线程
        self.worker = DataProcessingWorker(
            self.file_path_label.toolTip(),
            params,
            self.raster_data
        )
        self.worker.progress.connect(self.updateProgress)
        self.worker.status_update.connect(lambda msg: self.updateStatus(msg, "info"))
        self.worker.finished.connect(self.processingFinished)
        self.worker.error.connect(self.processingError)
        self.worker.start()

        # 更新UI
        self.process_btn.setEnabled(False)
        self.cancel_btn.setEnabled(True)
        self.progress_bar.setValue(0)
        self.updateStatus("开始处理...", "info")

    def cancelProcessing(self):
        """取消处理 - 改进版"""
        if self.worker and self.worker.isRunning():
            # 使用协作式取消
            self.worker.cancel()
            self.updateStatus("正在取消...", "warning")

            # 设置超时时间等待线程正常结束
            if self.worker.wait(3000):  # 等待3秒
                self.updateStatus("已取消", "warning")
            else:
                # 如果3秒后还没结束，强制终止
                self.worker.terminate()
                self.worker.wait()
                self.updateStatus("强制取消", "warning")

            # 重置UI状态
            self.process_btn.setEnabled(True)
            self.cancel_btn.setEnabled(False)
            self.progress_bar.setValue(0)

    def processingFinished(self, message, processed_data):
        """处理完成 - 改进版"""
        if self.worker and self.worker.is_cancelled():
            # 如果是取消状态，不执行完成逻辑
            return

        self.processed_data = processed_data
        self.process_btn.setEnabled(True)
        self.cancel_btn.setEnabled(False)
        self.export_btn.setEnabled(True)

        # 确保进度条显示100%
        self.progress_bar.setValue(100)
        self.updateStatus("处理完成", "success")

        # 自动切换到对比视图
        if self.view_mode.currentText() == "单视图":
            self.view_mode.setCurrentText("对比视图")
        else:
            self.updatePreview()

        QMessageBox.information(self, "完成", message)

    def processingError(self, error_message):
        """处理错误 - 改进版"""
        if self.worker and self.worker.is_cancelled():
            # 如果是取消状态，不显示错误信息
            return

        self.process_btn.setEnabled(True)
        self.cancel_btn.setEnabled(False)
        self.progress_bar.setValue(0)
        self.updateStatus("处理失败", "error")
        QMessageBox.warning(self, "错误", error_message)

    def updatePreviewMode(self):
        """更新预览模式 - 确保功能正常"""
        current_mode = self.view_mode.currentText()

        # 根据当前模式和数据状态调整
        if current_mode == "对比视图" and self.processed_data is None:
            # 如果选择对比视图但没有处理数据，提示用户
            self.updateStatus("需要先处理数据才能使用对比视图", "warning")
            # 自动切换回单视图
            self.view_mode.setCurrentText("单视图")
            return

        # 更新预览
        self.updatePreview()

        # 根据视图模式给出状态提示
        if current_mode == "单视图":
            self.updateStatus("单视图模式", "info")
        elif current_mode == "对比视图":
            self.updateStatus("对比视图模式", "info")
        elif current_mode == "多波段视图":
            self.updateStatus("多波段视图模式", "info")

    def cleanup(self):
        """清理资源 - 改进版"""
        if self.worker and self.worker.isRunning():
            self.worker.cancel()
            if not self.worker.wait(2000):  # 等待2秒
                self.worker.terminate()
                self.worker.wait()


class DataPreprocessingTab(QWidget):
    """遥感数据预处理主界面"""

    def __init__(self):
        super().__init__()
        self.data = None
        self.processed_data = None
        self.raster_data = None
        self.original_profile = None
        self.file_metadata = {}

        # 初始化样式管理器
        self.style_manager = ResponsiveStyleManager()

        # 连接到指标管理系统
        self.metrics_manager = None
        if METRICS_AVAILABLE:
            self.metrics_manager = get_metrics_manager()

        self.initUI()

    def initUI(self):
        """初始化界面"""
        # 主布局
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # 创建主分割器（左右分割）
        self.main_splitter = QSplitter(Qt.Horizontal)
        self.main_splitter.setChildrenCollapsible(False)

        # 左侧控制面板
        left_panel = self.createLeftPanel()
        self.main_splitter.addWidget(left_panel)

        # 右侧预览面板
        right_panel = self.createRightPanel()
        self.main_splitter.addWidget(right_panel)

        # 设置分割比例（左:右 = 2:3）
        self.main_splitter.setSizes([400, 600])

        # 添加到主布局
        main_layout.addWidget(self.main_splitter)

    def createLeftPanel(self):
        """创建左侧控制面板"""
        # 创建滚动区域
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setFrameShape(QFrame.NoFrame)
        scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        # 内容容器
        content_widget = QWidget()
        content_widget.setObjectName("leftPanel")
        content_widget.setStyleSheet(self.style_manager.get_panel_style('left'))

        # 内容布局
        content_layout = QVBoxLayout(content_widget)
        content_layout.setContentsMargins(self.style_manager.sizes['margin'],
                                          self.style_manager.sizes['margin'],
                                          self.style_manager.sizes['margin'],
                                          self.style_manager.sizes['margin'])
        content_layout.setSpacing(self.style_manager.sizes['spacing'] * 2)

        # 添加标题
        title = QLabel("遥感数据预处理")
        title.setStyleSheet(self.style_manager.get_widget_style('label_title'))
        title.setAlignment(Qt.AlignCenter)
        content_layout.addWidget(title)

        # 添加各个功能区域
        content_layout.addWidget(self.createImportSection())
        content_layout.addWidget(self.createParameterSection())
        content_layout.addWidget(self.createControlSection())
        content_layout.addWidget(self.createExportSection())

        # 添加弹性空间
        content_layout.addStretch()

        # 设置滚动区域的内容
        scroll_area.setWidget(content_widget)

        return scroll_area

    def createRightPanel(self):
        """创建右侧预览面板"""
        panel = QWidget()
        panel.setObjectName("rightPanel")
        panel.setStyleSheet(self.style_manager.get_panel_style('right'))

        layout = QVBoxLayout(panel)
        layout.setContentsMargins(self.style_manager.sizes['margin'],
                                  self.style_manager.sizes['margin'],
                                  self.style_manager.sizes['margin'],
                                  self.style_manager.sizes['margin'])
        layout.setSpacing(self.style_manager.sizes['spacing'] * 2)

        # 预览标题栏
        title_layout = QHBoxLayout()

        preview_title = QLabel("数据预览")
        preview_title.setStyleSheet(f"""
            QLabel {{
                font-size: {self.style_manager.sizes['large_font']}px;
                font-weight: 600;
                color: {self.style_manager.colors['text_primary']};
            }}
        """)
        title_layout.addWidget(preview_title)

        # 视图模式选择
        self.view_mode = QComboBox()
        self.view_mode.addItems(["单视图", "对比视图", "多波段视图"])
        self.view_mode.currentIndexChanged.connect(self.updatePreviewMode)
        self.view_mode.setStyleSheet(self.style_manager.get_widget_style('input'))
        title_layout.addStretch()
        title_layout.addWidget(QLabel("视图模式:"))
        title_layout.addWidget(self.view_mode)

        layout.addLayout(title_layout)

        # 预览画布
        self.figure = Figure(figsize=(12, 8))
        self.canvas = FigureCanvas(self.figure)
        self.canvas.setStyleSheet(f"""
            background-color: {self.style_manager.colors['surface_alt']};
            border: 1px solid {self.style_manager.colors['border']};
            border-radius: {self.style_manager.sizes['border_radius']}px;
        """)

        # 初始化占位图
        self.figure.text(0.5, 0.5, '请导入TIF文件以显示预览',
                         fontsize=self.style_manager.sizes['base_font'], ha='center', va='center',
                         color=self.style_manager.colors['text_muted'], style='italic')
        self.canvas.draw()

        layout.addWidget(self.canvas)

        # 图像信息栏
        info_layout = QHBoxLayout()
        self.image_info_label = QLabel("等待导入数据...")
        self.image_info_label.setStyleSheet(self.style_manager.get_widget_style('label_info'))
        info_layout.addWidget(self.image_info_label)
        info_layout.addStretch()

        layout.addLayout(info_layout)

        return panel

    def createImportSection(self):
        """创建数据导入区域"""
        group = QGroupBox("数据导入")
        group.setStyleSheet(self.style_manager.get_widget_style('groupbox'))

        layout = QVBoxLayout(group)
        layout.setSpacing(self.style_manager.sizes['spacing'])

        # 文件选择
        file_layout = QHBoxLayout()
        file_layout.setSpacing(self.style_manager.sizes['spacing'])

        self.file_path_label = QLabel("未选择文件")
        self.file_path_label.setStyleSheet(self.style_manager.get_widget_style('label_info'))
        self.file_path_label.setWordWrap(True)

        self.import_btn = QPushButton("选择文件")
        self.import_btn.setStyleSheet(self.style_manager.get_widget_style('button_primary'))
        self.import_btn.clicked.connect(self.importData)

        file_layout.addWidget(self.file_path_label, 1)
        file_layout.addWidget(self.import_btn)
        layout.addLayout(file_layout)

        # 文件信息
        self.file_info = QTextEdit()
        self.file_info.setMaximumHeight(100)
        self.file_info.setReadOnly(True)
        self.file_info.setPlaceholderText("文件信息将在此显示...")
        self.file_info.setStyleSheet(self.style_manager.get_widget_style('input'))
        layout.addWidget(self.file_info)

        return group

    def createParameterSection(self):
        """创建参数设置区域"""
        group = QGroupBox("处理参数")
        group.setStyleSheet(self.style_manager.get_widget_style('groupbox'))

        layout = QVBoxLayout(group)
        layout.setSpacing(self.style_manager.sizes['spacing'])

        # 大气校正
        atm_layout = QHBoxLayout()
        atm_label = QLabel("大气校正:")
        atm_label.setFixedWidth(80)
        self.atm_correction = QComboBox()
        self.atm_correction.addItems(["Sen2Cor", "6S", "Acolite"])
        self.atm_correction.setStyleSheet(self.style_manager.get_widget_style('input'))
        atm_layout.addWidget(atm_label)
        atm_layout.addWidget(self.atm_correction)
        layout.addLayout(atm_layout)

        # 云量阈值
        cloud_layout = QHBoxLayout()
        cloud_label = QLabel("云量阈值:")
        cloud_label.setFixedWidth(80)
        self.cloud_threshold = QSpinBox()
        self.cloud_threshold.setRange(0, 100)
        self.cloud_threshold.setValue(20)
        self.cloud_threshold.setSuffix(" %")
        self.cloud_threshold.setStyleSheet(self.style_manager.get_widget_style('input'))
        cloud_layout.addWidget(cloud_label)
        cloud_layout.addWidget(self.cloud_threshold)
        layout.addLayout(cloud_layout)

        # 处理选项
        self.extract_water = QCheckBox("提取水体 (MNDWI)")
        self.extract_water.setChecked(True)
        self.extract_water.setStyleSheet(self.style_manager.get_widget_style('checkbox'))
        layout.addWidget(self.extract_water)

        self.remove_anomalies = QCheckBox("去除异常值 (AVW)")
        self.remove_anomalies.setChecked(True)
        self.remove_anomalies.setStyleSheet(self.style_manager.get_widget_style('checkbox'))
        layout.addWidget(self.remove_anomalies)

        # 高级选项（可折叠）
        advanced_btn = QPushButton("高级选项 ▼")
        advanced_btn.setStyleSheet(f"""
            QPushButton {{
                text-align: left;
                padding: {self.style_manager.sizes['padding']}px;
                border: none;
                color: {self.style_manager.colors['primary']};
                font-weight: bold;
                font-size: {self.style_manager.sizes['base_font']}px;
            }}
            QPushButton:hover {{
                color: {self.style_manager.colors['primary_light']};
            }}
        """)
        advanced_btn.clicked.connect(self.toggleAdvancedOptions)
        layout.addWidget(advanced_btn)

        # 高级选项容器
        self.advanced_widget = QWidget()
        self.advanced_widget.setVisible(False)
        advanced_layout = QVBoxLayout(self.advanced_widget)
        advanced_layout.setContentsMargins(self.style_manager.sizes['margin'], 0, 0, 0)

        self.cloud_fill = QCheckBox("填充云区域")
        self.cloud_fill.setStyleSheet(self.style_manager.get_widget_style('checkbox'))
        advanced_layout.addWidget(self.cloud_fill)

        layout.addWidget(self.advanced_widget)

        return group

    def createControlSection(self):
        """创建处理控制区域"""
        group = QGroupBox("处理控制")
        group.setStyleSheet(self.style_manager.get_widget_style('groupbox'))

        layout = QVBoxLayout(group)
        layout.setSpacing(self.style_manager.sizes['spacing'])

        # 进度条
        self.progress_bar = QProgressBar()
        self.progress_bar.setStyleSheet(self.style_manager.get_widget_style('progress_bar'))
        layout.addWidget(self.progress_bar)

        # 状态标签
        self.status_label = QLabel("就绪")
        self.status_label.setAlignment(Qt.AlignCenter)
        self.status_label.setStyleSheet(self.style_manager.get_widget_style('status_success'))
        layout.addWidget(self.status_label)

        # 控制按钮
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(self.style_manager.sizes['spacing'])

        self.process_btn = QPushButton("开始处理")
        self.process_btn.setStyleSheet(self.style_manager.get_widget_style('button_success'))
        self.process_btn.clicked.connect(self.processData)
        self.process_btn.setEnabled(False)

        self.cancel_btn = QPushButton("取消")
        self.cancel_btn.setStyleSheet(self.style_manager.get_widget_style('button_secondary'))
        self.cancel_btn.clicked.connect(self.cancelProcessing)
        self.cancel_btn.setEnabled(False)

        btn_layout.addWidget(self.process_btn)
        btn_layout.addWidget(self.cancel_btn)
        layout.addLayout(btn_layout)

        return group

    def createExportSection(self):
        """创建导出区域"""
        group = QGroupBox("数据导出")
        group.setStyleSheet(self.style_manager.get_widget_style('groupbox'))

        layout = QVBoxLayout(group)
        layout.setSpacing(self.style_manager.sizes['spacing'])

        # 导出格式
        format_layout = QHBoxLayout()
        format_label = QLabel("格式:")
        format_label.setFixedWidth(80)
        self.export_format = QComboBox()
        self.export_format.addItems(["GeoTIFF", "COG (Cloud Optimized)"])
        self.export_format.setStyleSheet(self.style_manager.get_widget_style('input'))
        format_layout.addWidget(format_label)
        format_layout.addWidget(self.export_format)
        layout.addLayout(format_layout)

        # 压缩选项
        compress_layout = QHBoxLayout()
        compress_label = QLabel("压缩:")
        compress_label.setFixedWidth(80)
        self.compression = QComboBox()
        self.compression.addItems(["LZW", "DEFLATE", "无压缩"])
        self.compression.setStyleSheet(self.style_manager.get_widget_style('input'))
        compress_layout.addWidget(compress_label)
        compress_layout.addWidget(self.compression)
        layout.addLayout(compress_layout)

        # 导出按钮
        self.export_btn = QPushButton("导出结果")
        self.export_btn.setStyleSheet(self.style_manager.get_widget_style('button_primary'))
        self.export_btn.clicked.connect(self.exportData)
        self.export_btn.setEnabled(False)
        layout.addWidget(self.export_btn)

        return group

    def importData(self):
        """导入数据"""
        file_name, _ = QFileDialog.getOpenFileName(
            self,
            "选择遥感数据文件",
            "",
            "TIF文件 (*.tif *.tiff);;所有文件 (*.*)"
        )

        if file_name:
            try:
                if METRICS_AVAILABLE:
                    record_processing_start('data_processing', 'import', {})

                # 更新界面
                self.file_path_label.setText(os.path.basename(file_name))
                self.file_path_label.setToolTip(file_name)

                # 加载文件信息
                file_info = Path(file_name)
                info_text = f"文件名: {file_info.name}\n"
                info_text += f"大小: {file_info.stat().st_size / (1024 * 1024):.2f} MB\n"

                # 加载图像数据
                self.loadImageData(file_name)

                # 更新文件信息
                if self.raster_data is not None:
                    if len(self.raster_data.shape) == 3:
                        bands, height, width = self.raster_data.shape
                        info_text += f"尺寸: {width} × {height} 像素\n"
                        info_text += f"波段: {bands}\n"
                    elif len(self.raster_data.shape) == 2:
                        height, width = self.raster_data.shape
                        info_text += f"尺寸: {width} × {height} 像素\n"
                        info_text += f"波段: 1\n"

                    # 更新图像信息标签
                    self.image_info_label.setText(f"图像: {width}×{height}, {bands if 'bands' in locals() else 1}波段")

                self.file_info.setText(info_text)

                # 更新预览
                self.updatePreview()

                # 启用处理按钮
                self.process_btn.setEnabled(True)
                self.updateStatus("就绪", "success")

                if METRICS_AVAILABLE:
                    record_processing_success('data_processing', 'import', {
                        'file_path': file_name,
                        'file_size': file_info.stat().st_size
                    })

            except Exception as e:
                self.updateStatus(f"导入失败: {str(e)}", "error")
                QMessageBox.warning(self, "错误", f"导入数据失败: {str(e)}")
                logger.error(f"导入数据失败: {str(e)}")

                if METRICS_AVAILABLE:
                    record_processing_error('data_processing', 'import', str(e), {})

    def loadImageData(self, file_path):
        """加载图像数据"""
        try:
            if RASTERIO_AVAILABLE:
                import rasterio
                with rasterio.open(file_path) as src:
                    self.raster_data = src.read()
                    self.original_profile = src.profile.copy()
                    self.file_metadata = {
                        'crs': str(src.crs),
                        'transform': src.transform,
                        'bounds': src.bounds
                    }
            elif GDAL_AVAILABLE:
                from osgeo import gdal
                ds = gdal.Open(file_path)
                if ds:
                    bands = []
                    for i in range(1, ds.RasterCount + 1):
                        bands.append(ds.GetRasterBand(i).ReadAsArray())
                    self.raster_data = np.array(bands)
                    self.original_profile = {
                        'width': ds.RasterXSize,
                        'height': ds.RasterYSize,
                        'count': ds.RasterCount,
                        'transform': ds.GetGeoTransform(),
                        'crs': ds.GetProjection()
                    }
                    ds = None
            else:
                # 使用PIL作为后备
                from PIL import Image
                img = Image.open(file_path)
                img_array = np.array(img)
                if len(img_array.shape) == 3:
                    self.raster_data = np.transpose(img_array, (2, 0, 1))
                else:
                    self.raster_data = np.expand_dims(img_array, axis=0)
                self.original_profile = {
                    'width': img.width,
                    'height': img.height,
                    'count': self.raster_data.shape[0]
                }
        except Exception as e:
            raise Exception(f"无法加载图像: {str(e)}")

    def updatePreview(self):
        """更新预览"""
        if self.raster_data is None:
            return

        self.figure.clear()

        try:
            view_mode = self.view_mode.currentText()

            if view_mode == "单视图" or self.processed_data is None:
                # 显示单个图像
                ax = self.figure.add_subplot(111)
                data = self.processed_data['processed'] if self.processed_data else self.raster_data
                self.displayImage(ax, data, "当前数据")

            elif view_mode == "对比视图" and self.processed_data is not None:
                # 显示对比
                ax1 = self.figure.add_subplot(121)
                ax2 = self.figure.add_subplot(122)
                self.displayImage(ax1, self.raster_data, "原始数据")
                self.displayImage(ax2, self.processed_data['processed'], "处理后数据")

            elif view_mode == "多波段视图":
                # 显示多个波段
                data = self.processed_data['processed'] if self.processed_data else self.raster_data
                n_bands = min(data.shape[0], 6)  # 最多显示6个波段

                rows = 2
                cols = (n_bands + 1) // 2

                for i in range(n_bands):
                    ax = self.figure.add_subplot(rows, cols, i + 1)
                    self.displayBand(ax, data[i], f"波段 {i + 1}")

            self.figure.tight_layout()
            self.canvas.draw()

        except Exception as e:
            logger.error(f"更新预览失败: {str(e)}")
            self.figure.clear()
            ax = self.figure.add_subplot(111)
            ax.text(0.5, 0.5, f'预览失败: {str(e)}',
                    ha='center', va='center', color='red',
                    transform=ax.transAxes)
            self.canvas.draw()

    def displayImage(self, ax, image_data, title):
        """显示图像"""
        try:
            if len(image_data.shape) == 3 and image_data.shape[0] >= 3:
                # RGB合成
                rgb = np.zeros((image_data.shape[1], image_data.shape[2], 3))
                for i in range(3):
                    band = image_data[i]
                    # 百分位拉伸
                    p2, p98 = np.percentile(band[band > 0], [2, 98])
                    rgb[:, :, i] = np.clip((band - p2) / (p98 - p2), 0, 1)
                ax.imshow(rgb)
            else:
                # 单波段
                band = image_data[0] if len(image_data.shape) == 3 else image_data
                # 百分位拉伸
                valid = band > 0
                if np.any(valid):
                    p2, p98 = np.percentile(band[valid], [2, 98])
                    band_stretched = np.clip((band - p2) / (p98 - p2), 0, 1)
                else:
                    band_stretched = band
                im = ax.imshow(band_stretched, cmap='viridis')
                self.figure.colorbar(im, ax=ax, fraction=0.046, pad=0.04)

            ax.set_title(title, fontsize=self.style_manager.sizes['base_font'], fontweight='bold')
            ax.axis('off')

        except Exception as e:
            ax.text(0.5, 0.5, f'显示错误: {str(e)}',
                    ha='center', va='center', color='red',
                    transform=ax.transAxes)
            ax.set_title(title)

    def displayBand(self, ax, band_data, title):
        """显示单个波段"""
        try:
            # 百分位拉伸
            valid = band_data > 0
            if np.any(valid):
                p2, p98 = np.percentile(band_data[valid], [2, 98])
                band_stretched = np.clip((band_data - p2) / (p98 - p2), 0, 1)
            else:
                band_stretched = band_data

            im = ax.imshow(band_stretched, cmap='gray')
            ax.set_title(title, fontsize=self.style_manager.sizes['small_font'])
            ax.axis('off')

        except Exception as e:
            ax.text(0.5, 0.5, f'错误: {str(e)}',
                    ha='center', va='center', color='red',
                    transform=ax.transAxes, fontsize=self.style_manager.sizes['small_font'])

    def updatePreviewMode(self):
        """更新预览模式"""
        self.updatePreview()

    def toggleAdvancedOptions(self):
        """切换高级选项显示"""
        sender = self.sender()
        if self.advanced_widget.isVisible():
            self.advanced_widget.setVisible(False)
            sender.setText("高级选项 ▼")
        else:
            self.advanced_widget.setVisible(True)
            sender.setText("高级选项 ▲")

    def processData(self):
        """处理数据"""
        if self.raster_data is None:
            QMessageBox.warning(self, "警告", "请先导入数据")
            return

        # 获取参数
        params = {
            "atmospheric_correction": self.atm_correction.currentText(),
            "cloud_threshold": self.cloud_threshold.value(),
            "extract_water": self.extract_water.isChecked(),
            "remove_anomalies": self.remove_anomalies.isChecked(),
            "cloud_fill": self.cloud_fill.isChecked() if hasattr(self, 'cloud_fill') else False,
            "metadata": self.file_metadata
        }

        # 创建处理线程
        self.worker = DataProcessingWorker(
            self.file_path_label.toolTip(),
            params,
            self.raster_data
        )
        self.worker.progress.connect(self.updateProgress)
        self.worker.status_update.connect(lambda msg: self.updateStatus(msg, "info"))
        self.worker.finished.connect(self.processingFinished)
        self.worker.error.connect(self.processingError)
        self.worker.start()

        # 更新UI
        self.process_btn.setEnabled(False)
        self.cancel_btn.setEnabled(True)
        self.progress_bar.setValue(0)  # 确保从0开始
        self.updateStatus("开始处理...", "info")

    def updateProgress(self, value):
        """更新进度"""
        self.progress_bar.setValue(value)

    def updateStatus(self, message, status_type="info"):
        """更新状态"""
        self.status_label.setText(message)

        if status_type == "success":
            self.status_label.setStyleSheet(self.style_manager.get_widget_style('status_success'))
        elif status_type == "error":
            self.status_label.setStyleSheet(self.style_manager.get_widget_style('status_error'))
        elif status_type == "warning":
            self.status_label.setStyleSheet(self.style_manager.get_widget_style('status_warning'))
        else:  # info
            self.status_label.setStyleSheet(self.style_manager.get_widget_style('status_info'))

    def processingFinished(self, message, processed_data):
        """处理完成"""
        self.processed_data = processed_data
        self.process_btn.setEnabled(True)
        self.cancel_btn.setEnabled(False)
        self.export_btn.setEnabled(True)

        # 确保进度条显示100%
        self.progress_bar.setValue(100)
        self.updateStatus("处理完成", "success")

        # 更新预览
        if self.view_mode.currentText() == "单视图":
            self.view_mode.setCurrentText("对比视图")
        else:
            self.updatePreview()

        QMessageBox.information(self, "完成", message)

    def processingError(self, error_message):
        """处理错误"""
        self.process_btn.setEnabled(True)
        self.cancel_btn.setEnabled(False)
        self.progress_bar.setValue(0)  # 重置进度条
        self.updateStatus("处理失败", "error")
        QMessageBox.warning(self, "错误", error_message)

    def cancelProcessing(self):
        """取消处理"""
        if hasattr(self, 'worker') and self.worker.isRunning():
            self.worker.terminate()
            self.worker.wait()
            self.process_btn.setEnabled(True)
            self.cancel_btn.setEnabled(False)
            self.progress_bar.setValue(0)  # 重置进度条
            self.updateStatus("已取消", "warning")

    def exportData(self):
        """导出数据"""
        if self.processed_data is None:
            QMessageBox.warning(self, "警告", "没有可导出的数据")
            return

        try:
            # 获取保存路径
            original_path = Path(self.file_path_label.toolTip())
            suggested_name = f"{original_path.stem}_processed.tif"

            file_name, _ = QFileDialog.getSaveFileName(
                self,
                "导出处理结果",
                str(original_path.parent / suggested_name),
                "TIF文件 (*.tif)"
            )

            if file_name:
                if METRICS_AVAILABLE:
                    record_processing_start('data_processing', 'export', {})

                # 导出数据
                self.saveProcessedData(file_name)

                if METRICS_AVAILABLE:
                    record_processing_success('data_processing', 'export', {
                        'output_file': file_name
                    })

                QMessageBox.information(self, "完成", f"数据已导出到:\n{file_name}")

        except Exception as e:
            if METRICS_AVAILABLE:
                record_processing_error('data_processing', 'export', str(e), {})
            QMessageBox.warning(self, "错误", f"导出失败: {str(e)}")

    def saveProcessedData(self, file_path):
        """保存处理后的数据"""
        processed_data = self.processed_data['processed']

        if RASTERIO_AVAILABLE:
            import rasterio
            profile = self.original_profile.copy()

            # 更新压缩设置
            compress = self.compression.currentText()
            if compress != "无压缩":
                profile.update(compress=compress)

            # 写入文件
            with rasterio.open(file_path, 'w', **profile) as dst:
                for i in range(processed_data.shape[0]):
                    dst.write(processed_data[i], i + 1)

        elif GDAL_AVAILABLE:
            from osgeo import gdal
            driver = gdal.GetDriverByName('GTiff')

            # 创建选项
            options = []
            compress = self.compression.currentText()
            if compress != "无压缩":
                options.append(f"COMPRESS={compress}")

            # 创建数据集
            dst_ds = driver.Create(
                file_path,
                processed_data.shape[2],
                processed_data.shape[1],
                processed_data.shape[0],
                gdal.GDT_Float32,
                options
            )

            # 设置地理参考
            if 'transform' in self.original_profile:
                dst_ds.SetGeoTransform(self.original_profile['transform'])
            if 'crs' in self.original_profile:
                dst_ds.SetProjection(self.original_profile['crs'])

            # 写入波段
            for i in range(processed_data.shape[0]):
                dst_ds.GetRasterBand(i + 1).WriteArray(processed_data[i])

            dst_ds = None

        else:
            raise Exception("缺少必要的库来保存GeoTIFF文件")

    def cleanup(self):
        """清理资源"""
        if hasattr(self, 'worker') and self.worker.isRunning():
            self.worker.terminate()
            self.worker.wait()


# 测试代码
if __name__ == "__main__":
    import sys

    app = QApplication(sys.argv)

    # 设置应用样式
    app.setStyle("Fusion")

    # 创建主窗口
    window = DataPreprocessingTab()
    window.setWindowTitle("遥感数据预处理 - 响应式字体版本")
    window.resize(1200, 800)
    window.show()

    sys.exit(app.exec_())