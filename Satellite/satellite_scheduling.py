import logging
import json
import datetime
import math
import random
import time
from pathlib import Path
from Satellite.satellite_data_fetcher import RealSatelliteDataFetcher as SatelliteDataFetcher

from PyQt5.QtGui import QFont, QPalette, QColor
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QComboBox,
    QLineEdit, QTableWidget, QTableWidgetItem, QGroupBox,
    QSpinBox, QMessageBox, QDoubleSpinBox,
    QSlider, QCheckBox, QDateTimeEdit, QDialog, QListWidget, QFormLayout, QDialogButtonBox, QHeaderView, QFileDialog,
    QSplitter,
    QApplication, QGridLayout, QScrollArea, QTabWidget, QFrame, QTextEdit, QRadioButton, QButtonGroup, QSizePolicy
)
from PyQt5.QtCore import Qt, QUrl, pyqtSignal, QDateTime, pyqtSlot, QObject, QTimer
from PyQt5.QtWebEngineWidgets import QWebEngineView, QWebEngineSettings
from PyQt5.QtWebChannel import QWebChannel

import pandas as pd

from Satellite.satellite_orbit_adjust import OrbitAdjustmentDialog

# 在模块顶部添加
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
            'slider': f"""
                QSlider::groove:horizontal {{
                    border: 1px solid {self.colors['border']};
                    height: {self.sizes['padding']}px;
                    background: {self.colors['surface_alt']};
                    border-radius: {self.sizes['border_radius'] // 2}px;
                }}
                QSlider::handle:horizontal {{
                    background: {self.colors['primary']};
                    border: 1px solid {self.colors['primary_dark']};
                    width: {self.sizes['icon_size']}px;
                    margin: -{self.sizes['padding']}px 0;
                    border-radius: {self.sizes['icon_size'] // 2}px;
                }}
                QSlider::handle:horizontal:hover {{
                    background: {self.colors['primary_light']};
                }}
                QSlider::sub-page:horizontal {{
                    background: {self.colors['primary']};
                    border-radius: {self.sizes['border_radius'] // 2}px;
                }}
            """,
            'table': f"""
                QTableWidget {{
                    background-color: {self.colors['surface']};
                    border: 1px solid {self.colors['border']};
                    border-radius: {self.sizes['border_radius']}px;
                    font-size: {self.sizes['base_font']}px;
                    gridline-color: {self.colors['border_light']};
                }}
                QTableWidget::item {{
                    padding: {self.sizes['padding']}px;
                    color: {self.colors['text_primary']};
                }}
                QTableWidget::item:selected {{
                    background-color: {self.colors['primary']};
                    color: white;
                }}
                QTableWidget::item:hover {{
                    background-color: {self.colors['surface_hover']};
                }}
                QHeaderView::section {{
                    background-color: {self.colors['surface_alt']};
                    color: {self.colors['text_primary']};
                    font-weight: 600;
                    font-size: {self.sizes['base_font']}px;
                    padding: {self.sizes['padding']}px;
                    border: none;
                    border-bottom: 2px solid {self.colors['border']};
                }}
            """,
            'list': f"""
                QListWidget {{
                    background-color: {self.colors['surface']};
                    border: 1px solid {self.colors['border']};
                    border-radius: {self.sizes['border_radius']}px;
                    font-size: {self.sizes['base_font']}px;
                    padding: {self.sizes['padding']}px;
                }}
                QListWidget::item {{
                    padding: {self.sizes['padding']}px;
                    color: {self.colors['text_primary']};
                }}
                QListWidget::item:selected {{
                    background-color: {self.colors['primary']};
                    color: white;
                }}
                QListWidget::item:hover {{
                    background-color: {self.colors['surface_hover']};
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
            """,
            'tab_widget': f"""
                QTabWidget::pane {{
                    border: 1px solid {self.colors['border']};
                    background-color: {self.colors['surface']};
                    border-radius: {self.sizes['border_radius']}px;
                }}
                QTabBar::tab {{
                    background-color: {self.colors['surface_alt']};
                    color: {self.colors['text_primary']};
                    padding: {self.sizes['padding']}px {self.sizes['padding'] * 2}px;
                    font-size: {self.sizes['base_font']}px;
                    border: 1px solid {self.colors['border']};
                    border-bottom: none;
                    margin-right: 2px;
                }}
                QTabBar::tab:selected {{
                    background-color: {self.colors['surface']};
                    font-weight: 600;
                    color: {self.colors['primary']};
                }}
                QTabBar::tab:hover {{
                    background-color: {self.colors['surface_hover']};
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

    def get_top_bar_style(self):
        """获取顶部栏样式"""
        return f"""
            QWidget {{
                background-color: {self.colors['surface_alt']};
                border-bottom: 1px solid {self.colors['border']};
                padding: {self.sizes['padding']}px;
            }}
        """

    def get_status_bar_style(self):
        """获取状态栏样式"""
        return f"""
            QWidget {{
                background-color: {self.colors['surface_alt']};
                border-top: 1px solid {self.colors['border']};
                padding: {self.sizes['padding']}px;
            }}
        """


# 保留原有的 SatelliteOrbitCalculator 类和其他辅助类
class SatelliteOrbitCalculator:
    """Enhanced satellite orbit calculation and propagation for diverse orbits with Yueqing Bay coverage"""

    EARTH_RADIUS = 6371  # km
    YUEQING_BAY_LAT = 28.28  # Latitude of Yueqing Bay center
    YUEQING_BAY_LON = 121.15  # Longitude of Yueqing Bay center

    # Define orbit types with their characteristics
    ORBIT_TYPES = {
        "LEO": {
            "height_range": (300, 1000),
            "typical_inclinations": [28, 45, 51.6, 80, 97.5, 98],
            "description": "Low Earth Orbit - Fast revisit times, low latency"
        },
        "MEO": {
            "height_range": (1000, 35000),
            "typical_inclinations": [35, 50, 55, 64.8],
            "description": "Medium Earth Orbit - Used for navigation systems"
        },
        "GEO": {
            "height_range": (35700, 35800),
            "typical_inclinations": [0],
            "description": "Geostationary Orbit - Constant visibility of one region"
        },
        "HEO": {
            "height_range": (500, 40000),  # Highly elliptical, this is perigee height
            "typical_inclinations": [63.4, 116.6],
            "description": "Highly Elliptical Orbit - Good for high latitude coverage"
        },
        "SSO": {
            "height_range": (500, 800),
            "typical_inclinations": [97, 98, 99],
            "description": "Sun-Synchronous Orbit - Consistent lighting conditions"
        }
    }

    @staticmethod
    def calculate_orbital_path(orbit_type, orbit_height, inclination, eccentricity=0.001, steps=72):
        """Calculate orbital path points with optimized Yueqing Bay coverage"""
        points = []

        # Semi-major axis (Earth center to satellite average distance)
        semi_major = SatelliteOrbitCalculator.EARTH_RADIUS + orbit_height

        # Adjust eccentricity based on orbit_type
        if orbit_type == "HEO":
            # Highly Elliptical Orbit has high eccentricity
            eccentricity = 0.6 + (orbit_height / 100000)  # Higher orbit = more eccentric
        elif orbit_type == "GEO":
            # Geostationary orbit should be nearly circular
            eccentricity = 0.0001
        elif orbit_type == "LEO" or orbit_type == "SSO":
            # LEO and SSO orbits are typically nearly circular
            eccentricity = 0.001 + (orbit_height / 100000)

        # Semi-minor axis
        semi_minor = semi_major * math.sqrt(1 - eccentricity ** 2)

        # Convert inclination to radians
        inc_rad = math.radians(inclination)

        # Modify ascending node to ensure the orbit passes over or near Yueqing Bay
        # Convert Yueqing Bay coordinates to radians
        yueqing_lat_rad = math.radians(SatelliteOrbitCalculator.YUEQING_BAY_LAT)
        yueqing_lon_rad = math.radians(SatelliteOrbitCalculator.YUEQING_BAY_LON)

        # Calculate appropriate ascending node for Yueqing Bay coverage
        # This ensures that orbit ground track intersects with or passes near Yueqing Bay
        if orbit_type == "GEO":
            # Geostationary satellites should be positioned over Yueqing's longitude
            asc_node = yueqing_lon_rad
        elif inclination >= abs(SatelliteOrbitCalculator.YUEQING_BAY_LAT):
            # If inclination is high enough to cover Yueqing Bay latitude
            # Choose an ascending node that puts Yueqing Bay in the orbital path
            # Add some randomness for diversity while still ensuring coverage
            offset = random.uniform(-0.15, 0.15)  # Add randomness ±0.15 radians (~8.6°)
            asc_node = yueqing_lon_rad - math.pi / 2 + offset  # Offset by ~90° ±8.6°
        else:
            # For satellites with lower inclination, optimize for closest approach
            # Add some randomness for diversity
            offset = random.uniform(-0.1, 0.1)  # Add randomness ±0.1 radians (~5.7°)
            asc_node = yueqing_lon_rad + offset

        # Calculate argument of perigee to optimize coverage
        if orbit_type == "HEO":
            # For HEO, place perigee over northern hemisphere for better Yueqing coverage
            arg_perigee = math.pi  # Perigee in northern hemisphere
        elif orbit_type == "SSO" or inclination > 80:
            # For polar and near-polar orbits, set perigee closer to Yueqing Bay latitude
            arg_perigee = math.pi / 2 - yueqing_lat_rad  # Perigee near Yueqing latitude
        else:
            # Add random variation for other orbits
            arg_perigee = random.random() * 2 * math.pi  # Random for other orbits

        for i in range(steps):
            # True anomaly (satellite position in orbit)
            theta = i * (2 * math.pi / steps)

            # Calculate position in orbital plane with eccentricity
            r = semi_major * (1 - eccentricity ** 2) / (1 + eccentricity * math.cos(theta))
            x_orb = r * math.cos(theta)
            y_orb = r * math.sin(theta)
            z_orb = 0

            # Apply orbital inclination rotation
            x = x_orb
            y = y_orb * math.cos(inc_rad) - z_orb * math.sin(inc_rad)
            z = y_orb * math.sin(inc_rad) + z_orb * math.cos(inc_rad)

            # Apply ascending node rotation
            x_temp = x * math.cos(asc_node) - y * math.sin(asc_node)
            y = x * math.sin(asc_node) + y * math.cos(asc_node)
            x = x_temp

            # Apply perigee argument rotation
            x_temp = x * math.cos(arg_perigee) - z * math.sin(arg_perigee)
            z = x * math.sin(arg_perigee) + z * math.cos(arg_perigee)
            x = x_temp

            # Convert to geographic coordinates
            lon = math.degrees(math.atan2(y, x))
            lat = math.degrees(math.asin(z / r))
            alt = r - SatelliteOrbitCalculator.EARTH_RADIUS

            points.append({"lat": lat, "lng": lon, "alt": alt})

        return points

    @staticmethod
    def calculate_orbit_period(orbit_height_km):
        """Calculate orbital period in minutes"""
        # Semi-major axis in meters
        semi_major_axis = (SatelliteOrbitCalculator.EARTH_RADIUS + orbit_height_km) * 1000

        # Earth's gravitational parameter (GM) in m³/s²
        GM = 3.986004418e14

        # Calculate period in seconds: T = 2π√(a³/GM)
        period_seconds = 2 * math.pi * math.sqrt(semi_major_axis ** 3 / GM)

        # Convert to minutes
        period_minutes = period_seconds / 60

        return period_minutes

    @staticmethod
    def calculate_yueqing_coverage_quality(orbit_type, orbit_height, inclination):
        """Calculate a coverage quality score for Yueqing Bay (0-100)"""
        # Base score
        score = 50

        # Check if the orbit can cover Yueqing Bay's latitude
        if inclination < SatelliteOrbitCalculator.YUEQING_BAY_LAT:
            # Can't reach Yueqing's latitude
            score -= 30

        # Adjust based on orbit type
        if orbit_type == "GEO":
            # Geostationary orbit provides constant coverage if properly positioned
            score += 40
        elif orbit_type == "LEO":
            # LEO provides good resolution but less coverage time
            score += 20
            # Higher LEO orbits provide better coverage area
            score += min(10, (orbit_height - 300) / 70)
        elif orbit_type == "SSO":
            # Sun-synchronous orbit provides consistent lighting and good coverage
            score += 25
        elif orbit_type == "MEO":
            # MEO provides decent coverage but less resolution
            score += 15
        elif orbit_type == "HEO":
            # HEO can provide good coverage depending on orientation
            score += 10

        # Adjust score based on resolution (lower altitude = better resolution)
        if orbit_height < 1000:
            score += max(0, 20 - (orbit_height / 50))

        # Polar and near-polar orbits provide good global coverage
        if 80 <= inclination <= 100:
            score += 15

        # Cap score between 0 and 100
        return max(0, min(100, score))

    @staticmethod
    def get_optimal_orbit_for_yueqing(orbit_type, spatial_resolution_target=None):
        """Get optimal orbit parameters for Yueqing Bay coverage with given orbit type"""
        orbit_params = {
            "orbit_type": orbit_type,
            "coverage_quality": 0
        }

        # Get range for this orbit type
        height_range = SatelliteOrbitCalculator.ORBIT_TYPES[orbit_type]["height_range"]
        typical_inclinations = SatelliteOrbitCalculator.ORBIT_TYPES[orbit_type]["typical_inclinations"]

        # If spatial resolution is targeted, adjust height accordingly
        if spatial_resolution_target and orbit_type != "GEO":
            # Simple approximation: resolution ≈ height / 20000 (in meters)
            target_height = spatial_resolution_target * 20000 / 1000  # Convert to km

            # Ensure height is within the range for this orbit type
            target_height = max(height_range[0], min(height_range[1], target_height))

            # Use this as the orbit height
            orbit_params["orbit_height"] = target_height
        else:
            # Otherwise use a random height within the range
            orbit_params["orbit_height"] = random.uniform(height_range[0], height_range[1])

        # For sun-synchronous orbits, height affects inclination
        if orbit_type == "SSO":
            # Approximate the SSO inclination based on height
            # Formula: inclination ≈ arccos(-0.1 * (RE / (RE + h))^(7/2))
            # where RE is Earth radius and h is orbit height
            RE = SatelliteOrbitCalculator.EARTH_RADIUS
            h = orbit_params["orbit_height"]
            inclination = math.degrees(math.acos(-0.1 * math.pow(RE / (RE + h), 3.5)))
            orbit_params["inclination"] = inclination
        else:
            # Choose a typical inclination for this orbit type
            orbit_params["inclination"] = random.choice(typical_inclinations)

            # For better Yueqing coverage, we might adjust inclination slightly
            if orbit_type != "GEO":  # Don't adjust GEO inclination
                # Add a small random adjustment to create diversity
                adjustment = random.uniform(-2, 2)
                orbit_params["inclination"] += adjustment

        # Calculate the coverage quality score
        orbit_params["coverage_quality"] = SatelliteOrbitCalculator.calculate_yueqing_coverage_quality(
            orbit_type,
            orbit_params["orbit_height"],
            orbit_params["inclination"]
        )

        # Calculate orbit period
        orbit_params["period_minutes"] = SatelliteOrbitCalculator.calculate_orbit_period(
            orbit_params["orbit_height"]
        )

        # For HEO, specify apogee height (perigee is the orbit_height)
        if orbit_type == "HEO":
            orbit_params["apogee_height"] = orbit_params["orbit_height"] * 5

        return orbit_params


# Example usage
def generate_diverse_satellite_constellation(num_satellites=10):
    """Generate a diverse set of satellites optimized for Yueqing Bay coverage"""
    satellites = []

    # Ensure we have at least one of each orbit type
    orbit_types = list(SatelliteOrbitCalculator.ORBIT_TYPES.keys())

    # First, create one satellite for each orbit type
    for orbit_type in orbit_types:
        # Get optimal orbit parameters
        orbit_params = SatelliteOrbitCalculator.get_optimal_orbit_for_yueqing(orbit_type)

        # Create satellite data
        sat_data = {
            "id": f"sat_{orbit_type.lower()}_{datetime.datetime.now().strftime('%Y%m%d%H%M%S')}_{random.randint(1000, 9999)}",
            "name": f"{orbit_type} 监测卫星",
            "type": "海洋监测卫星" if random.random() > 0.5 else "地球观测卫星",
            "orbit_type": orbit_type,
            "orbit_height": orbit_params["orbit_height"],
            "inclination": orbit_params["inclination"],
            "spatial_resolution": 10 if orbit_params["orbit_height"] < 1000 else (
                30 if orbit_params["orbit_height"] < 10000 else 250
            ),
            "temporal_resolution": 1 if orbit_type == "GEO" else (
                    24 * 60 / orbit_params["period_minutes"]
            ),
            "spectral_resolution": random.choice([5, 8, 10, 15]),
            "sensors": random.sample(["RGB", "NIR", "SWIR", "Thermal", "SAR"],
                                     random.randint(2, 5)),
            "coverage_quality": orbit_params["coverage_quality"]
        }

        # Add some descriptive information
        sat_data["description"] = f"{orbit_type} - {SatelliteOrbitCalculator.ORBIT_TYPES[orbit_type]['description']}"

        satellites.append(sat_data)

    # Fill the rest with a mix favoring orbits that provide good Yueqing coverage
    remaining = num_satellites - len(orbit_types)
    weighted_types = ["LEO", "LEO", "SSO", "SSO", "MEO", "GEO", "HEO"]

    for i in range(remaining):
        # Select orbit type with preference for those better for Yueqing
        orbit_type = random.choice(weighted_types)

        # For diversity, target different resolutions
        target_resolution = random.choice([5, 10, 20, 30, 50])

        # Get optimal orbit parameters
        orbit_params = SatelliteOrbitCalculator.get_optimal_orbit_for_yueqing(
            orbit_type,
            spatial_resolution_target=target_resolution
        )

        # Create satellite data with more diverse names
        name_prefixes = ["乐清湾", "浙江", "东海", "温州", "海洋", "沿海", "近海", "岸监"]
        name_types = ["观测星", "监测星", "遥感星", "海洋星", "环境星", "资源星"]

        sat_data = {
            "id": f"sat_{orbit_type.lower()}_{datetime.datetime.now().strftime('%Y%m%d%H%M%S')}_{random.randint(1000, 9999)}",
            "name": f"{random.choice(name_prefixes)}{random.choice(name_types)}{i + 1}号",
            "type": random.choice(["海洋监测卫星", "地球观测卫星", "环境监测卫星", "资源勘测卫星", "气象卫星"]),
            "orbit_type": orbit_type,
            "orbit_height": orbit_params["orbit_height"],
            "inclination": orbit_params["inclination"],
            "spatial_resolution": target_resolution,
            "temporal_resolution": 1 if orbit_type == "GEO" else max(1,
                                                                     round(24 * 60 / orbit_params["period_minutes"])),
            "spectral_resolution": random.choice([5, 8, 10, 15, 20]),
            "sensors": random.sample(["RGB", "NIR", "SWIR", "Thermal", "SAR", "多光谱", "高光谱"],
                                     random.randint(2, 5)),
            "coverage_quality": orbit_params["coverage_quality"]
        }

        # Add description about coverage quality
        if sat_data["coverage_quality"] >= 80:
            quality_desc = "优质覆盖"
        elif sat_data["coverage_quality"] >= 60:
            quality_desc = "良好覆盖"
        elif sat_data["coverage_quality"] >= 40:
            quality_desc = "适度覆盖"
        else:
            quality_desc = "有限覆盖"

        sat_data["coverage_description"] = f"乐清湾{quality_desc}"

        satellites.append(sat_data)

    # Sort by coverage quality
    satellites.sort(key=lambda x: x["coverage_quality"], reverse=True)

    return satellites


# Function to update the load_default_satellites method
def load_diverse_satellites(self):
    """Load diverse satellite data optimized for Yueqing Bay coverage"""
    # Generate diverse constellation
    default_satellites = generate_diverse_satellite_constellation(10)

    # Add satellites to the display
    for sat_data in default_satellites:
        # Add to internal list
        self.satellites.append(sat_data)

        # Add to table
        row = self.satellite_table.rowCount()
        self.satellite_table.insertRow(row)
        self.satellite_table.setItem(row, 0, QTableWidgetItem(sat_data["name"]))
        self.satellite_table.setItem(row, 1, QTableWidgetItem(sat_data["type"]))
        self.satellite_table.setItem(row, 2, QTableWidgetItem(f"{sat_data['spatial_resolution']} m"))

        # Add to 3D map
        self.cesium_view.page().runJavaScript(
            f"addSatellite({json.dumps(sat_data)});"
        )


class LocationBridge(QObject):
    """Bridge between JavaScript and Python for handling map events"""

    location_signal = pyqtSignal(float, float, float)
    satellite_status_signal = pyqtSignal(str, str)
    water_quality_query_signal = pyqtSignal(float, float)
    request_add_satellite_signal = pyqtSignal()
    update_coordinates_signal = pyqtSignal(str, str)

    @pyqtSlot(float, float, float)
    def location_selected(self, lat, lng, alt):
        """Handle location selection from JavaScript"""
        logger.info(f"Location selected: {lat}, {lng}, {alt}")
        self.location_signal.emit(lat, lng, alt)

    @pyqtSlot(str, str)
    def satellite_status_update(self, satellite_id, status):
        """Handle satellite status updates from JavaScript"""
        logger.info(f"Satellite {satellite_id} status: {status}")
        self.satellite_status_signal.emit(satellite_id, status)

    @pyqtSlot(float, float)
    def query_water_quality(self, lat, lng):
        """Handle water quality query from JavaScript"""
        logger.info(f"Water quality query at: {lat}, {lng}")
        self.water_quality_query_signal.emit(lat, lng)

    @pyqtSlot()
    def request_add_satellite(self):
        """Request to add a new satellite"""
        logger.info("Request to add satellite received from JS")
        self.request_add_satellite_signal.emit()

    @pyqtSlot(str, str)
    def update_coordinates(self, lat, lng):
        """Update coordinates displayed in UI"""
        self.update_coordinates_signal.emit(lat, lng)


class AddSatelliteDialog(QDialog):
    """Dialog for adding a new satellite with responsive style"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("添加卫星")
        self.setMinimumWidth(500)

        # 初始化样式管理器
        self.style_manager = ResponsiveStyleManager()

        self.initUI()

    def initUI(self):
        layout = QVBoxLayout()
        layout.setSpacing(self.style_manager.sizes['spacing'])

        form_layout = QFormLayout()
        form_layout.setSpacing(self.style_manager.sizes['spacing'])
        form_layout.setLabelAlignment(Qt.AlignRight)

        # Satellite name
        self.name_edit = QLineEdit()
        self.name_edit.setStyleSheet(self.style_manager.get_widget_style('input'))
        form_layout.addRow("卫星名称:", self.name_edit)

        # Satellite type/series
        self.type_combo = QComboBox()
        self.type_combo.addItems(["海洋监测卫星", "地球观测卫星", "气象卫星", "环境监测卫星", "其他"])
        self.type_combo.setStyleSheet(self.style_manager.get_widget_style('input'))
        form_layout.addRow("卫星类型:", self.type_combo)

        # Orbit height
        self.orbit_height_spin = QSpinBox()
        self.orbit_height_spin.setRange(200, 36000)
        self.orbit_height_spin.setValue(700)
        self.orbit_height_spin.setSuffix(" km")
        self.orbit_height_spin.setStyleSheet(self.style_manager.get_widget_style('input'))
        form_layout.addRow("轨道高度:", self.orbit_height_spin)

        # Inclination
        self.inclination_spin = QSpinBox()
        self.inclination_spin.setRange(0, 180)
        self.inclination_spin.setValue(98)
        self.inclination_spin.setSuffix("°")
        self.inclination_spin.setStyleSheet(self.style_manager.get_widget_style('input'))
        form_layout.addRow("轨道倾角:", self.inclination_spin)

        # Resolution
        self.res_group = QGroupBox("分辨率")
        self.res_group.setStyleSheet(self.style_manager.get_widget_style('groupbox'))
        res_layout = QVBoxLayout()
        res_layout.setSpacing(self.style_manager.sizes['spacing'])

        # Spatial resolution
        spatial_layout = QHBoxLayout()
        spatial_layout.addWidget(QLabel("空间分辨率:"))
        self.spatial_res_spin = QSpinBox()
        self.spatial_res_spin.setRange(1, 1000)
        self.spatial_res_spin.setValue(30)
        self.spatial_res_spin.setSuffix(" m")
        self.spatial_res_spin.setStyleSheet(self.style_manager.get_widget_style('input'))
        spatial_layout.addWidget(self.spatial_res_spin)
        res_layout.addLayout(spatial_layout)

        # Temporal resolution
        temporal_layout = QHBoxLayout()
        temporal_layout.addWidget(QLabel("时间分辨率:"))
        self.temporal_res_spin = QSpinBox()
        self.temporal_res_spin.setRange(1, 30)
        self.temporal_res_spin.setValue(5)
        self.temporal_res_spin.setSuffix(" 天")
        self.temporal_res_spin.setStyleSheet(self.style_manager.get_widget_style('input'))
        temporal_layout.addWidget(self.temporal_res_spin)
        res_layout.addLayout(temporal_layout)

        # Spectral resolution
        spectral_layout = QHBoxLayout()
        spectral_layout.addWidget(QLabel("光谱分辨率:"))
        self.spectral_res_spin = QSpinBox()
        self.spectral_res_spin.setRange(1, 100)
        self.spectral_res_spin.setValue(10)
        self.spectral_res_spin.setSuffix(" nm")
        self.spectral_res_spin.setStyleSheet(self.style_manager.get_widget_style('input'))
        spectral_layout.addWidget(self.spectral_res_spin)
        res_layout.addLayout(spectral_layout)

        self.res_group.setLayout(res_layout)

        # Sensors
        self.sensors_group = QGroupBox("传感器")
        self.sensors_group.setStyleSheet(self.style_manager.get_widget_style('groupbox'))
        sensors_layout = QVBoxLayout()
        sensors_layout.setSpacing(self.style_manager.sizes['spacing'])

        self.rgb_check = QCheckBox("RGB可见光")
        self.rgb_check.setChecked(True)
        self.rgb_check.setStyleSheet(self.style_manager.get_widget_style('checkbox'))
        sensors_layout.addWidget(self.rgb_check)

        self.nir_check = QCheckBox("近红外")
        self.nir_check.setChecked(True)
        self.nir_check.setStyleSheet(self.style_manager.get_widget_style('checkbox'))
        sensors_layout.addWidget(self.nir_check)

        self.swir_check = QCheckBox("短波红外")
        self.swir_check.setStyleSheet(self.style_manager.get_widget_style('checkbox'))
        sensors_layout.addWidget(self.swir_check)

        self.thermal_check = QCheckBox("热红外")
        self.thermal_check.setStyleSheet(self.style_manager.get_widget_style('checkbox'))
        sensors_layout.addWidget(self.thermal_check)

        self.sar_check = QCheckBox("合成孔径雷达")
        self.sar_check.setStyleSheet(self.style_manager.get_widget_style('checkbox'))
        sensors_layout.addWidget(self.sar_check)

        self.sensors_group.setLayout(sensors_layout)

        # Add to layout
        layout.addLayout(form_layout)
        layout.addWidget(self.res_group)
        layout.addWidget(self.sensors_group)

        # Buttons
        button_layout = QHBoxLayout()
        button_layout.setSpacing(self.style_manager.sizes['spacing'])

        self.ok_button = QPushButton("确定")
        self.ok_button.setStyleSheet(self.style_manager.get_widget_style('button_primary'))
        self.ok_button.clicked.connect(self.accept)

        self.cancel_button = QPushButton("取消")
        self.cancel_button.setStyleSheet(self.style_manager.get_widget_style('button_secondary'))
        self.cancel_button.clicked.connect(self.reject)

        button_layout.addStretch()
        button_layout.addWidget(self.ok_button)
        button_layout.addWidget(self.cancel_button)

        layout.addLayout(button_layout)

        self.setLayout(layout)

    def get_satellite_data(self):
        """Return the satellite data as a dictionary"""
        # Get the sensor list
        sensors = []
        if self.rgb_check.isChecked():
            sensors.append("RGB")
        if self.nir_check.isChecked():
            sensors.append("NIR")
        if self.swir_check.isChecked():
            sensors.append("SWIR")
        if self.thermal_check.isChecked():
            sensors.append("Thermal")
        if self.sar_check.isChecked():
            sensors.append("SAR")

        return {
            "name": self.name_edit.text(),
            "type": self.type_combo.currentText(),
            "orbit_height": self.orbit_height_spin.value(),
            "inclination": self.inclination_spin.value(),
            "spatial_resolution": self.spatial_res_spin.value(),
            "temporal_resolution": self.temporal_res_spin.value(),
            "spectral_resolution": self.spectral_res_spin.value(),
            "sensors": sensors,
            "id": f"sat_{datetime.datetime.now().strftime('%Y%m%d%H%M%S')}_{random.randint(1000, 9999)}"
        }


class SatelliteDetailsDialog(QDialog):
    """Dialog for displaying satellite details with responsive style"""

    def __init__(self, satellite_data, parent=None):
        super().__init__(parent)
        self.satellite = satellite_data
        self.setWindowTitle(f"卫星详情 - {satellite_data['name']}")
        self.setMinimumWidth(600)
        self.setMinimumHeight(500)

        # 初始化样式管理器
        self.style_manager = ResponsiveStyleManager()

        self.initUI()

    def initUI(self):
        layout = QVBoxLayout()
        layout.setSpacing(self.style_manager.sizes['spacing'])

        # Satellite basic info
        info_group = QGroupBox("基本信息")
        info_group.setStyleSheet(self.style_manager.get_widget_style('groupbox'))
        info_layout = QFormLayout()
        info_layout.setSpacing(self.style_manager.sizes['spacing'])

        info_layout.addRow(QLabel("<b>名称:</b>"), QLabel(self.satellite["name"]))
        info_layout.addRow(QLabel("<b>类型:</b>"), QLabel(self.satellite["type"]))
        info_layout.addRow(QLabel("<b>轨道高度:</b>"), QLabel(f"{self.satellite['orbit_height']} km"))
        info_layout.addRow(QLabel("<b>轨道倾角:</b>"), QLabel(f"{self.satellite['inclination']}°"))

        info_group.setLayout(info_layout)
        layout.addWidget(info_group)

        # Resolution details
        res_group = QGroupBox("分辨率信息")
        res_group.setStyleSheet(self.style_manager.get_widget_style('groupbox'))
        res_layout = QFormLayout()
        res_layout.setSpacing(self.style_manager.sizes['spacing'])

        res_layout.addRow(QLabel("<b>空间分辨率:</b>"), QLabel(f"{self.satellite['spatial_resolution']} m"))
        res_layout.addRow(QLabel("<b>时间分辨率:</b>"), QLabel(f"{self.satellite['temporal_resolution']} 天"))
        res_layout.addRow(QLabel("<b>光谱分辨率:</b>"), QLabel(f"{self.satellite['spectral_resolution']} nm"))

        # Calculate coverage area based on orbital parameters
        orbit_height = self.satellite['orbit_height']
        spatial_res = self.satellite['spatial_resolution']
        swath_width = orbit_height * 0.15  # Approximate formula
        coverage = round(swath_width * 111.32, 2)  # Convert to km

        res_layout.addRow(QLabel("<b>成像宽度:</b>"), QLabel(f"约 {coverage} km"))

        res_group.setLayout(res_layout)
        layout.addWidget(res_group)

        # Sensors
        sensors_group = QGroupBox("传感器")
        sensors_group.setStyleSheet(self.style_manager.get_widget_style('groupbox'))
        sensors_layout = QVBoxLayout()
        sensors_layout.setSpacing(self.style_manager.sizes['spacing'])

        sensors_list = ", ".join(self.satellite["sensors"])
        sensors_label = QLabel(sensors_list)
        sensors_label.setWordWrap(True)
        sensors_layout.addWidget(sensors_label)

        sensors_group.setLayout(sensors_layout)
        layout.addWidget(sensors_group)

        # Monitoring capability
        capability_group = QGroupBox("监测能力")
        capability_group.setStyleSheet(self.style_manager.get_widget_style('groupbox'))
        capability_layout = QVBoxLayout()
        capability_layout.setSpacing(self.style_manager.sizes['spacing'])

        capabilities = []
        if "RGB" in self.satellite["sensors"]:
            capabilities.append("• 可见光范围监测")
        if "NIR" in self.satellite["sensors"]:
            capabilities.append("• 近红外监测植被健康度")
        if "SWIR" in self.satellite["sensors"]:
            capabilities.append("• 短波红外监测水质、水深")
        if "Thermal" in self.satellite["sensors"]:
            capabilities.append("• 热红外监测水温")
        if "SAR" in self.satellite["sensors"]:
            capabilities.append("• 全天候水质监测")

        for cap in capabilities:
            cap_label = QLabel(cap)
            cap_label.setFont(QFont(self.style_manager.sizes['base_font']))
            capability_layout.addWidget(cap_label)

        capability_group.setLayout(capability_layout)
        layout.addWidget(capability_group)

        # OK button
        button_layout = QHBoxLayout()
        button_layout.addStretch()

        ok_button = QPushButton("确定")
        ok_button.setStyleSheet(self.style_manager.get_widget_style('button_primary'))
        ok_button.clicked.connect(self.accept)

        button_layout.addWidget(ok_button)
        layout.addLayout(button_layout)

        self.setLayout(layout)


class WaterQualityResultDialog(QDialog):
    """Dialog for displaying water quality query results with responsive style"""

    def __init__(self, results, location, parent=None):
        super().__init__(parent)
        self.results = results
        self.location = location
        self.setWindowTitle("水质监测结果")
        self.setMinimumWidth(600)
        self.setMinimumHeight(500)

        # 初始化样式管理器
        self.style_manager = ResponsiveStyleManager()

        self.initUI()

    def initUI(self):
        layout = QVBoxLayout()
        layout.setSpacing(self.style_manager.sizes['spacing'])

        # Location info
        location_group = QGroupBox("查询位置")
        location_group.setStyleSheet(self.style_manager.get_widget_style('groupbox'))
        location_layout = QVBoxLayout()
        location_layout.setSpacing(self.style_manager.sizes['spacing'])

        location_layout.addWidget(QLabel(f"经纬度: {self.location[1]:.4f}°E, {self.location[0]:.4f}°N"))
        location_layout.addWidget(QLabel("乐清湾海域"))

        location_group.setLayout(location_layout)
        layout.addWidget(location_group)

        # Water quality parameters
        params_group = QGroupBox("水质参数")
        params_group.setStyleSheet(self.style_manager.get_widget_style('groupbox'))
        params_layout = QFormLayout()
        params_layout.setSpacing(self.style_manager.sizes['spacing'])

        for param, value in self.results.items():
            if param not in ["timestamp", "satellite", "quality"]:
                param_label = QLabel(f"<b>{param}:</b>")
                value_label = QLabel(f"{value}")
                params_layout.addRow(param_label, value_label)

        params_group.setLayout(params_layout)
        layout.addWidget(params_group)

        # Data source
        source_group = QGroupBox("数据来源")
        source_group.setStyleSheet(self.style_manager.get_widget_style('groupbox'))
        source_layout = QVBoxLayout()
        source_layout.setSpacing(self.style_manager.sizes['spacing'])

        source_layout.addWidget(QLabel(f"监测卫星: {self.results.get('satellite', '未知')}"))
        source_layout.addWidget(QLabel(f"获取时间: {self.results.get('timestamp', '未知')}"))

        source_group.setLayout(source_layout)
        layout.addWidget(source_group)

        # OK button
        button_layout = QHBoxLayout()
        button_layout.addStretch()

        ok_button = QPushButton("确定")
        ok_button.setStyleSheet(self.style_manager.get_widget_style('button_primary'))
        ok_button.clicked.connect(self.accept)

        button_layout.addWidget(ok_button)
        layout.addLayout(button_layout)

        self.setLayout(layout)


class SatelliteSchedulingTab(QWidget):
    """卫星调度和可视化的主界面类 - 响应式样式版本"""

    def __init__(self):
        super().__init__()
        self.satellites = []
        self.target_locations = []
        self.current_time = QDateTime.currentDateTime()
        self.selected_satellite = None
        self.simulation_running = False
        self.view_mode = "global"  # 'global' 或 'yueqing'

        # 添加卫星数据获取器
        self.data_fetcher = SatelliteDataFetcher()

        # 添加数据加载状态
        self.data_loading = False
        self.real_data_loaded = False

        # 初始化样式管理器
        self.style_manager = ResponsiveStyleManager()

        self.initUI()

        # 初始化模拟计时器，但不启动
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_simulation)

        # UI就绪后加载真实卫星数据
        QTimer.singleShot(1000, self.load_real_satellite_data)

    # 保留所有原有方法，只修改UI相关的部分

    def initUI(self):
        # 创建一个主布局来容纳所有内容
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # 创建顶部状态栏（响应式）
        top_bar = self.createResponsiveTopBar()
        main_layout.addWidget(top_bar)

        # 创建内容分割器
        self.content_splitter = QSplitter(Qt.Horizontal)
        self.content_splitter.setChildrenCollapsible(False)

        # 创建左侧面板（响应式）
        left_panel = self.createResponsiveLeftPanel()
        self.content_splitter.addWidget(left_panel)

        # 创建右侧地图面板
        right_panel = self.createRightPanel()
        self.content_splitter.addWidget(right_panel)

        # 设置分割器的初始大小比例
        self.content_splitter.setSizes([350, 850])  # 稍微增加左侧宽度以适应更大的字体

        # 将分割器添加到主布局
        main_layout.addWidget(self.content_splitter, 1)  # 设置伸展因子为1，使其填充剩余空间

        # 添加状态栏（响应式）
        status_bar = self.createResponsiveStatusBar()
        main_layout.addWidget(status_bar)

        # 延迟设置3D地球仪，确保UI已初始化
        QTimer.singleShot(100, self.setup_cesium_globe)

        # 连接信号到槽
        self.connectSignalsSlots()

    def createResponsiveTopBar(self):
        """创建响应式顶部栏"""
        top_widget = QWidget()
        top_widget.setFixedHeight(self.style_manager.sizes['button_height'] + self.style_manager.sizes['padding'] * 2)
        top_widget.setStyleSheet(self.style_manager.get_top_bar_style())

        top_layout = QHBoxLayout(top_widget)
        top_layout.setContentsMargins(
            self.style_manager.sizes['margin'],
            self.style_manager.sizes['padding'],
            self.style_manager.sizes['margin'],
            self.style_manager.sizes['padding']
        )
        top_layout.setSpacing(self.style_manager.sizes['spacing'])

        # 添加视图切换下拉框
        view_mode_label = QLabel("视图:")
        view_mode_label.setFont(QFont("", self.style_manager.sizes['base_font']))
        top_layout.addWidget(view_mode_label)

        self.view_mode_combo = QComboBox()
        self.view_mode_combo.setFont(QFont("", self.style_manager.sizes['base_font']))
        self.view_mode_combo.addItems(["全球视图", "乐清湾视图"])
        self.view_mode_combo.setStyleSheet(self.style_manager.get_widget_style('input'))
        self.view_mode_combo.setFixedWidth(150)
        top_layout.addWidget(self.view_mode_combo)

        # 添加坐标显示
        self.coords_label = QLabel("坐标: --, --")
        self.coords_label.setFont(QFont("", self.style_manager.sizes['base_font']))
        self.coords_label.setFixedWidth(180)
        self.coords_label.setStyleSheet(f"""
            QLabel {{
                color: {self.style_manager.colors['text_secondary']};
            }}
        """)
        top_layout.addWidget(self.coords_label)

        # 添加性能模式复选框
        self.low_perf_mode = QCheckBox("低性能模式")
        self.low_perf_mode.setFont(QFont("", self.style_manager.sizes['base_font']))
        self.low_perf_mode.setToolTip("启用以减少视觉效果，提高性能")
        self.low_perf_mode.setStyleSheet(self.style_manager.get_widget_style('checkbox'))
        self.low_perf_mode.toggled.connect(self.toggle_performance_mode)
        top_layout.addWidget(self.low_perf_mode)

        # 添加系统状态显示
        self.system_status = QLabel("系统状态: 就绪")
        self.system_status.setFont(QFont("", self.style_manager.sizes['base_font'], QFont.Medium))
        self.system_status.setStyleSheet(self.style_manager.get_widget_style('status_success'))
        top_layout.addWidget(self.system_status)

        # 添加伸缩因子，使其填充剩余空间
        top_layout.addStretch(1)

        # 添加快捷操作按钮组
        action_layout = QHBoxLayout()
        action_layout.setSpacing(self.style_manager.sizes['spacing'])

        # 全球/乐清湾切换按钮
        btn_global = QPushButton("全球")
        btn_global.setStyleSheet(self.style_manager.get_widget_style('button_secondary'))
        btn_global.clicked.connect(self.set_home_view)
        action_layout.addWidget(btn_global)

        btn_yueqing = QPushButton("乐清湾")
        btn_yueqing.setStyleSheet(self.style_manager.get_widget_style('button_secondary'))
        btn_yueqing.clicked.connect(self.set_yueqing_view)
        action_layout.addWidget(btn_yueqing)

        top_layout.addLayout(action_layout)

        return top_widget

    def createResponsiveLeftPanel(self):
        """创建响应式左侧面板"""
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(
            self.style_manager.sizes['margin'],
            self.style_manager.sizes['margin'],
            self.style_manager.sizes['margin'],
            self.style_manager.sizes['margin']
        )
        left_layout.setSpacing(self.style_manager.sizes['spacing'])

        # 创建标签页控件
        tabs = QTabWidget()
        tabs.setDocumentMode(True)
        tabs.setTabPosition(QTabWidget.North)
        tabs.setStyleSheet(self.style_manager.get_widget_style('tab_widget'))

        # 创建不同的功能标签页
        satellite_tab = self.createSatelliteTab()
        target_tab = self.createTargetTab()
        simulation_tab = self.createSimulationTab()
        water_quality_tab = self.createWaterQualityTab()

        # 添加标签页
        tabs.addTab(satellite_tab, "卫星")
        tabs.addTab(target_tab, "目标区")
        tabs.addTab(simulation_tab, "仿真")
        tabs.addTab(water_quality_tab, "水质")

        # 将标签页添加到布局
        left_layout.addWidget(tabs)

        # 创建左侧面板的容器
        container = QWidget()
        container.setLayout(left_layout)
        container.setMinimumWidth(300)  # 稍微增加最小宽度

        # 创建滚动区域
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setWidget(container)
        scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll_area.setStyleSheet(self.style_manager.get_panel_style('left'))

        return scroll_area

    def createSatelliteTab(self):
        """创建响应式卫星管理标签页"""
        satellite_widget = QWidget()
        satellite_layout = QVBoxLayout(satellite_widget)
        satellite_layout.setContentsMargins(
            self.style_manager.sizes['padding'],
            self.style_manager.sizes['padding'],
            self.style_manager.sizes['padding'],
            self.style_manager.sizes['padding']
        )
        satellite_layout.setSpacing(self.style_manager.sizes['spacing'])

        # 卫星表格
        self.satellite_table = QTableWidget(0, 3)
        self.satellite_table.setHorizontalHeaderLabels(["名称", "类型", "分辨率"])
        self.satellite_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.satellite_table.setSelectionMode(QTableWidget.SingleSelection)
        self.satellite_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.satellite_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.satellite_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.satellite_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.satellite_table.verticalHeader().setVisible(False)
        self.satellite_table.setStyleSheet(self.style_manager.get_widget_style('table'))
        satellite_layout.addWidget(self.satellite_table)

        # 卫星操作按钮 - 使用网格布局
        button_grid = QGridLayout()
        button_grid.setHorizontalSpacing(self.style_manager.sizes['spacing'])
        button_grid.setVerticalSpacing(self.style_manager.sizes['spacing'])

        # 行1
        self.add_sat_button = QPushButton("添加卫星")
        self.add_sat_button.setStyleSheet(self.style_manager.get_widget_style('button_primary'))
        button_grid.addWidget(self.add_sat_button, 0, 0)

        self.remove_sat_button = QPushButton("移除卫星")
        self.remove_sat_button.setEnabled(False)
        self.remove_sat_button.setStyleSheet(self.style_manager.get_widget_style('button_secondary'))
        button_grid.addWidget(self.remove_sat_button, 0, 1)

        # 行2
        self.details_button = QPushButton("详细信息")
        self.details_button.setEnabled(False)
        self.details_button.setStyleSheet(self.style_manager.get_widget_style('button_secondary'))
        button_grid.addWidget(self.details_button, 1, 0)

        self.track_sat_button = QPushButton("跟踪卫星")
        self.track_sat_button.setEnabled(False)
        self.track_sat_button.setStyleSheet(self.style_manager.get_widget_style('button_secondary'))
        button_grid.addWidget(self.track_sat_button, 1, 1)

        # 行3
        self.adjust_orbit_button = QPushButton("调整轨道")
        self.adjust_orbit_button.setEnabled(False)
        self.adjust_orbit_button.setStyleSheet(self.style_manager.get_widget_style('button_warning'))
        button_grid.addWidget(self.adjust_orbit_button, 2, 0, 1, 2)  # 跨两列

        satellite_layout.addLayout(button_grid)

        return satellite_widget

    def createTargetTab(self):
        """创建响应式目标区域管理标签页"""
        target_widget = QWidget()
        target_layout = QVBoxLayout(target_widget)
        target_layout.setContentsMargins(
            self.style_manager.sizes['padding'],
            self.style_manager.sizes['padding'],
            self.style_manager.sizes['padding'],
            self.style_manager.sizes['padding']
        )
        target_layout.setSpacing(self.style_manager.sizes['spacing'])

        # 目标表格
        self.target_table = QTableWidget(0, 2)
        self.target_table.setHorizontalHeaderLabels(["名称", "坐标"])
        self.target_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.target_table.setSelectionMode(QTableWidget.SingleSelection)
        self.target_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.target_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.target_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.target_table.verticalHeader().setVisible(False)
        self.target_table.setStyleSheet(self.style_manager.get_widget_style('table'))
        target_layout.addWidget(self.target_table)

        # 手动输入区域
        input_group = QGroupBox("手动添加目标")
        input_group.setStyleSheet(self.style_manager.get_widget_style('groupbox'))
        form_layout = QFormLayout()
        form_layout.setHorizontalSpacing(self.style_manager.sizes['spacing'])
        form_layout.setVerticalSpacing(self.style_manager.sizes['spacing'])

        self.target_name_input = QLineEdit()
        self.target_name_input.setPlaceholderText("目标名称")
        self.target_name_input.setStyleSheet(self.style_manager.get_widget_style('input'))
        form_layout.addRow("名称:", self.target_name_input)

        # 经纬度输入
        coords_layout = QHBoxLayout()
        coords_layout.setSpacing(self.style_manager.sizes['spacing'])

        self.lng_input = QLineEdit()
        self.lng_input.setPlaceholderText("经度")
        self.lng_input.setStyleSheet(self.style_manager.get_widget_style('input'))
        coords_layout.addWidget(QLabel("经度:"))
        coords_layout.addWidget(self.lng_input)

        self.lat_input = QLineEdit()
        self.lat_input.setPlaceholderText("纬度")
        self.lat_input.setStyleSheet(self.style_manager.get_widget_style('input'))
        coords_layout.addWidget(QLabel("纬度:"))
        coords_layout.addWidget(self.lat_input)

        form_layout.addRow("坐标:", coords_layout)
        input_group.setLayout(form_layout)
        target_layout.addWidget(input_group)

        # 按钮
        button_layout = QHBoxLayout()
        button_layout.setSpacing(self.style_manager.sizes['spacing'])

        self.add_target_button = QPushButton("添加观测点")
        self.add_target_button.setStyleSheet(self.style_manager.get_widget_style('button_primary'))
        button_layout.addWidget(self.add_target_button)

        self.clear_targets_button = QPushButton("清除目标")
        self.clear_targets_button.setStyleSheet(self.style_manager.get_widget_style('button_secondary'))
        button_layout.addWidget(self.clear_targets_button)

        target_layout.addLayout(button_layout)

        return target_widget

    def createSimulationTab(self):
        """创建响应式仿真控制标签页"""
        sim_widget = QWidget()
        sim_layout = QVBoxLayout(sim_widget)
        sim_layout.setContentsMargins(
            self.style_manager.sizes['padding'],
            self.style_manager.sizes['padding'],
            self.style_manager.sizes['padding'],
            self.style_manager.sizes['padding']
        )
        sim_layout.setSpacing(self.style_manager.sizes['spacing'])

        # 时间控制组
        time_group = QGroupBox("时间控制")
        time_group.setStyleSheet(self.style_manager.get_widget_style('groupbox'))
        time_layout = QVBoxLayout()
        time_layout.setSpacing(self.style_manager.sizes['spacing'])

        # 时间编辑器
        self.time_edit = QDateTimeEdit()
        self.time_edit.setDateTime(QDateTime.currentDateTime())
        self.time_edit.setDisplayFormat("yyyy-MM-dd HH:mm:ss")
        self.time_edit.setCalendarPopup(True)
        self.time_edit.setStyleSheet(self.style_manager.get_widget_style('input'))
        time_layout.addWidget(self.time_edit)

        # 速度控制滑块
        speed_layout = QHBoxLayout()
        speed_label = QLabel("速度:")
        speed_label.setFont(QFont("", self.style_manager.sizes['base_font']))
        speed_layout.addWidget(speed_label)

        self.speed_slider = QSlider(Qt.Horizontal)
        self.speed_slider.setMinimum(1)
        self.speed_slider.setMaximum(100)
        self.speed_slider.setValue(10)
        self.speed_slider.setTickPosition(QSlider.TicksBelow)
        self.speed_slider.setTickInterval(20)
        self.speed_slider.setStyleSheet(self.style_manager.get_widget_style('slider'))
        speed_layout.addWidget(self.speed_slider)

        time_layout.addLayout(speed_layout)
        time_group.setLayout(time_layout)
        sim_layout.addWidget(time_group)

        # 控制按钮
        control_group = QGroupBox("仿真控制")
        control_group.setStyleSheet(self.style_manager.get_widget_style('groupbox'))
        control_layout = QGridLayout()
        control_layout.setHorizontalSpacing(self.style_manager.sizes['spacing'])
        control_layout.setVerticalSpacing(self.style_manager.sizes['spacing'])

        self.play_button = QPushButton("开始仿真")
        self.play_button.setCheckable(True)
        self.play_button.setStyleSheet(self.style_manager.get_widget_style('button_success'))
        control_layout.addWidget(self.play_button, 0, 0)

        self.reset_button = QPushButton("重置")
        self.reset_button.setStyleSheet(self.style_manager.get_widget_style('button_secondary'))
        control_layout.addWidget(self.reset_button, 0, 1)

        # 添加刷新真实数据按钮
        self.refresh_data_button = QPushButton("刷新卫星数据")
        self.refresh_data_button.setStyleSheet(self.style_manager.get_widget_style('button_primary'))
        self.refresh_data_button.clicked.connect(self.refresh_satellite_data)
        control_layout.addWidget(self.refresh_data_button, 1, 0)

        self.export_button = QPushButton("导出观测计划")
        self.export_button.setStyleSheet(self.style_manager.get_widget_style('button_secondary'))
        control_layout.addWidget(self.export_button, 1, 1)

        control_group.setLayout(control_layout)
        sim_layout.addWidget(control_group)

        # 数据源选择
        data_source_group = QGroupBox("数据源")
        data_source_group.setStyleSheet(self.style_manager.get_widget_style('groupbox'))
        data_source_layout = QVBoxLayout()
        data_source_layout.setSpacing(self.style_manager.sizes['spacing'])

        self.data_source_combo = QComboBox()
        self.data_source_combo.addItems(["CelesTrak (实时)", "本地缓存", "默认数据"])
        self.data_source_combo.currentIndexChanged.connect(self.on_data_source_changed)
        self.data_source_combo.setStyleSheet(self.style_manager.get_widget_style('input'))
        data_source_layout.addWidget(self.data_source_combo)

        self.last_update_label = QLabel("上次更新: 未知")
        self.last_update_label.setFont(QFont("", self.style_manager.sizes['small_font']))
        self.last_update_label.setStyleSheet(f"""
            QLabel {{
                color: {self.style_manager.colors['text_secondary']};
            }}
        """)
        data_source_layout.addWidget(self.last_update_label)

        data_source_group.setLayout(data_source_layout)
        sim_layout.addWidget(data_source_group)

        # 添加垂直伸缩因子
        sim_layout.addStretch(1)

        return sim_widget

    def createWaterQualityTab(self):
        """创建响应式水质监测标签页"""
        wq_widget = QWidget()
        wq_layout = QVBoxLayout(wq_widget)
        wq_layout.setContentsMargins(
            self.style_manager.sizes['padding'],
            self.style_manager.sizes['padding'],
            self.style_manager.sizes['padding'],
            self.style_manager.sizes['padding']
        )
        wq_layout.setSpacing(self.style_manager.sizes['spacing'])

        # 说明标签
        info_label = QLabel("点击乐清湾区域查询水质参数")
        info_label.setAlignment(Qt.AlignCenter)
        info_label.setFont(QFont("", self.style_manager.sizes['base_font']))
        info_label.setStyleSheet(self.style_manager.get_widget_style('label_info'))
        wq_layout.addWidget(info_label)

        # 参数选择组
        params_group = QGroupBox("监测参数")
        params_group.setStyleSheet(self.style_manager.get_widget_style('groupbox'))
        params_layout = QVBoxLayout()
        params_layout.setSpacing(self.style_manager.sizes['spacing'])

        self.params_list = QListWidget()
        self.params_list.addItems([
            "叶绿素(Chlorophyll)",
            "悬浮物(TSS)",
            "溶解氧(DO)",
            "pH值",
            "水温",
            "透明度",
            "有害藻华(HAB)"
        ])
        self.params_list.setSelectionMode(QListWidget.MultiSelection)
        self.params_list.setStyleSheet(self.style_manager.get_widget_style('list'))

        # 预选所有项目
        for i in range(self.params_list.count()):
            self.params_list.item(i).setSelected(True)

        params_layout.addWidget(self.params_list)
        params_group.setLayout(params_layout)
        wq_layout.addWidget(params_group)

        # 数据源选择
        source_group = QGroupBox("数据来源")
        source_group.setStyleSheet(self.style_manager.get_widget_style('groupbox'))
        source_layout = QVBoxLayout()
        source_layout.setSpacing(self.style_manager.sizes['spacing'])

        self.source_combo = QComboBox()
        self.source_combo.addItems(["所有卫星", "最新数据", "历史平均"])
        self.source_combo.setStyleSheet(self.style_manager.get_widget_style('input'))
        source_layout.addWidget(self.source_combo)

        # 时间范围
        time_layout = QHBoxLayout()
        time_label = QLabel("时间:")
        time_label.setFont(QFont("", self.style_manager.sizes['base_font']))
        time_layout.addWidget(time_label)

        self.history_combo = QComboBox()
        self.history_combo.addItems(["过去7天", "过去30天", "过去90天", "过去1年"])
        self.history_combo.setStyleSheet(self.style_manager.get_widget_style('input'))
        time_layout.addWidget(self.history_combo)

        source_layout.addLayout(time_layout)
        source_group.setLayout(source_layout)
        wq_layout.addWidget(source_group)

        # 状态区域
        status_group = QGroupBox("状态")
        status_group.setStyleSheet(self.style_manager.get_widget_style('groupbox'))
        status_layout = QVBoxLayout()
        status_layout.setSpacing(self.style_manager.sizes['spacing'])

        self.status_label = QLabel("就绪，等待查询...")
        self.status_label.setFont(QFont("", self.style_manager.sizes['base_font']))
        status_layout.addWidget(self.status_label)

        self.last_update_label = QLabel("上次更新: 未知")
        self.last_update_label.setFont(QFont("", self.style_manager.sizes['small_font']))
        self.last_update_label.setStyleSheet(f"""
            QLabel {{
                color: {self.style_manager.colors['text_secondary']};
            }}
        """)
        status_layout.addWidget(self.last_update_label)

        # 操作按钮
        button_layout = QHBoxLayout()
        button_layout.setSpacing(self.style_manager.sizes['spacing'])

        self.refresh_button = QPushButton("刷新数据")
        self.refresh_button.setStyleSheet(self.style_manager.get_widget_style('button_primary'))
        button_layout.addWidget(self.refresh_button)

        self.export_wq_button = QPushButton("导出数据")
        self.export_wq_button.setStyleSheet(self.style_manager.get_widget_style('button_secondary'))
        self.export_wq_button.clicked.connect(self.export_water_quality_data)
        button_layout.addWidget(self.export_wq_button)

        status_layout.addLayout(button_layout)
        status_group.setLayout(status_layout)
        wq_layout.addWidget(status_group)

        # 添加垂直伸缩因子
        wq_layout.addStretch(1)

        return wq_widget

    def createResponsiveStatusBar(self):
        """创建响应式状态栏"""
        status_widget = QWidget()
        status_widget.setFixedHeight(self.style_manager.sizes['button_height'])
        status_widget.setStyleSheet(self.style_manager.get_status_bar_style())

        status_layout = QHBoxLayout(status_widget)
        status_layout.setContentsMargins(
            self.style_manager.sizes['margin'],
            0,
            self.style_manager.sizes['margin'],
            0
        )
        status_layout.setSpacing(self.style_manager.sizes['spacing'] * 2)

        # 卫星计数
        self.sat_count_label = QLabel("卫星: 0")
        self.sat_count_label.setFont(QFont("", self.style_manager.sizes['base_font']))
        status_layout.addWidget(self.sat_count_label)

        # 目标计数
        self.target_count_label = QLabel("目标点: 0")
        self.target_count_label.setFont(QFont("", self.style_manager.sizes['base_font']))
        status_layout.addWidget(self.target_count_label)

        # 分隔符
        separator = QFrame()
        separator.setFrameShape(QFrame.VLine)
        separator.setFrameShadow(QFrame.Sunken)
        separator.setStyleSheet(f"""
            QFrame {{
                background-color: {self.style_manager.colors['border']};
            }}
        """)
        status_layout.addWidget(separator)

        # 仿真状态
        self.sim_status_label = QLabel("仿真: 未启动")
        self.sim_status_label.setFont(QFont("", self.style_manager.sizes['base_font']))
        status_layout.addWidget(self.sim_status_label)

        status_layout.addStretch(1)

        # 添加版本信息
        version_label = QLabel("版本: 1.0.0")
        version_label.setFont(QFont("", self.style_manager.sizes['small_font']))
        version_label.setStyleSheet(f"""
            QLabel {{
                color: {self.style_manager.colors['text_muted']};
            }}
        """)
        status_layout.addWidget(version_label)

        return status_widget

    # 保留所有其他原有方法...
    # （这里包含所有其他方法，如 load_real_satellite_data, _fetch_real_data,
    # createRightPanel, setup_cesium_globe, connectSignalsSlots 等等）
    # 只需要确保所有创建UI组件的地方都使用了样式管理器

    def updateStatusCounts(self):
        """更新状态栏显示的卫星和目标计数"""
        self.sat_count_label.setText(f"卫星: {len(self.satellites)}")
        self.target_count_label.setText(f"目标点: {len(self.target_locations)}")

        # 更新仿真状态
        if self.simulation_running:
            self.sim_status_label.setText("仿真: 运行中")
            self.sim_status_label.setStyleSheet(self.style_manager.get_widget_style('status_success'))
        else:
            self.sim_status_label.setText("仿真: 已暂停")
            self.sim_status_label.setStyleSheet(self.style_manager.get_widget_style('status_warning'))

    # 继续包含所有其他原有方法，但不需要修改它们的逻辑，只需要确保UI相关的部分使用了样式管理器

    # 以下是所有原有方法的完整保留（从 load_real_satellite_data 开始到最后）
    # ... [这里应该包含所有其他方法，完整保留原有逻辑]

    # 添加新方法：加载真实卫星数据
    def load_real_satellite_data(self):
        """从真实数据源加载卫星数据"""
        if self.data_loading:
            return

        self.data_loading = True
        self.system_status.setText("系统状态: 正在获取真实卫星数据...")
        self.system_status.setStyleSheet(self.style_manager.get_widget_style('status_info'))

        # 显示加载进度
        self.cesium_view.page().runJavaScript("""
            document.getElementById('loadingIndicator').style.display = 'block';
            document.getElementById('loadingDetails').textContent = '正在从CelesTrak获取真实卫星数据...';
        """)

        # 在后台线程中获取数据
        QTimer.singleShot(100, self._fetch_real_data)

    def _clean_satellite_data_for_json(self, sat_data):
        """清理卫星数据，确保可以JSON序列化"""
        cleaned_data = {}
        for key, value in sat_data.items():
            if isinstance(value, datetime.datetime):
                # 将datetime对象转换为ISO格式字符串
                cleaned_data[key] = value.isoformat()
            elif isinstance(value, dict):
                # 递归清理嵌套的字典
                cleaned_data[key] = self._clean_satellite_data_for_json(value)
            elif isinstance(value, list):
                # 清理列表中的每个元素
                cleaned_data[key] = [
                    self._clean_satellite_data_for_json(item) if isinstance(item, dict) else item
                    for item in value
                ]
            else:
                cleaned_data[key] = value
        return cleaned_data

    def _fetch_real_data(self):
        """获取真实卫星数据"""
        try:
            # 获取能覆盖乐清湾的卫星
            satellites = self.data_fetcher.get_yueqing_coverage_satellites(min_coverage_quality=50)

            if satellites:
                # 限制数量，避免加载过多
                satellites = satellites[:20]  # 只加载前20颗最适合的卫星

                # 保存到JSON文件（可选）
                self.data_fetcher.save_satellites_to_json(satellites, "yueqing_satellites.json")

                # 设置总数
                self.total_satellites = len(satellites)
                self.loaded_satellites = 0

                # 通知JavaScript
                self.cesium_view.page().runJavaScript(f"window.satellitesTotal = {self.total_satellites};")

                # 清空现有卫星
                self.satellites.clear()
                self.satellite_table.setRowCount(0)

                # 批量加载
                BATCH_SIZE = 3
                for i in range(0, len(satellites), BATCH_SIZE):
                    batch = satellites[i:i + BATCH_SIZE]
                    QTimer.singleShot(1000 * (i // BATCH_SIZE),
                                      lambda sats=batch: self._load_satellite_batch(sats))

                self.real_data_loaded = True
                self.system_status.setText(f"系统状态: 成功加载 {len(satellites)} 颗卫星数据")
                self.system_status.setStyleSheet(self.style_manager.get_widget_style('status_success'))

                # 更新主页状态
                self._update_home_tab_status("loaded", len(satellites))

            else:
                self.system_status.setText("系统状态: 未找到合适的卫星数据")
                self.system_status.setStyleSheet(self.style_manager.get_widget_style('status_warning'))
                self._update_home_tab_status("error", 0)

        except Exception as e:
            logger.error(f"获取卫星数据失败: {str(e)}")
            self.system_status.setText(f"系统状态: 获取数据失败 - {str(e)}")
            self.system_status.setStyleSheet(self.style_manager.get_widget_style('status_error'))
            self._update_home_tab_status("error", 0)
        finally:
            self.data_loading = False
            # 隐藏加载指示器
            QTimer.singleShot(2000, lambda: self.cesium_view.page().runJavaScript(
                "document.getElementById('loadingIndicator').style.display = 'none';"
            ))

    def _update_home_tab_status(self, status, count):
        """更新主页标签的卫星状态"""
        try:
            # 获取主窗口
            main_window = self.parent()
            while main_window and not hasattr(main_window, 'tabs'):
                main_window = main_window.parent()

            if main_window and hasattr(main_window, 'tabs'):
                home_tab = main_window.tabs.get('home')
                if home_tab and hasattr(home_tab, 'updateRealDataStatus'):
                    home_tab.updateRealDataStatus(status, count)

                    # 更新其他指标
                    if status == "loaded" and count > 0:
                        # 计算平均覆盖率
                        total_coverage = sum(sat.get('coverage_quality', 0) for sat in self.satellites)
                        avg_coverage = int(total_coverage / len(self.satellites)) if self.satellites else 0

                        # 更新指标卡片
                        if hasattr(home_tab, 'satellite_metric'):
                            home_tab.satellite_metric.updateValue(count)
                        if hasattr(home_tab, 'coverage_metric'):
                            home_tab.coverage_metric.updateValue(avg_coverage)
                        if hasattr(home_tab, 'data_metric'):
                            home_tab.data_metric.updateValue(0)  # 刚更新

                    # 更新网络状态
                    home_tab.updateNetworkStatus(status == "loaded")

        except Exception as e:
            logger.error(f"更新主页状态失败: {str(e)}")

    # 修改 _load_satellite_batch 方法以处理真实数据
    def _load_satellite_batch(self, satellites):
        """批量加载一组卫星，保持UI响应性"""
        for sat_data in satellites:
            # 确保数据格式正确
            if "coverage_quality" not in sat_data:
                sat_data["coverage_quality"] = 70  # 默认值

            self._add_satellite_to_display(sat_data)
            # 给JavaScript引擎一点时间处理
            QApplication.processEvents()
            time.sleep(0.3)  # 短暂延迟，避免渲染器过载

        # 更新状态栏计数
        self.updateStatusCounts()

    # 添加刷新卫星数据方法
    def refresh_satellite_data(self):
        """刷新真实卫星数据"""
        reply = QMessageBox.question(
            self, "刷新数据",
            "是否从数据源重新获取最新的卫星轨道数据？\n这可能需要几秒钟时间。",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.Yes
        )

        if reply == QMessageBox.Yes:
            # 清除现有数据
            self.cesium_view.page().runJavaScript("clearAllSatellites();")
            self.satellites.clear()
            self.satellite_table.setRowCount(0)

            # 重新加载
            self.load_real_satellite_data()

    # 添加数据源切换方法
    def on_data_source_changed(self, index):
        """处理数据源切换"""
        if index == 0:  # CelesTrak (实时)
            self.refresh_satellite_data()
        elif index == 1:  # 本地缓存
            self.load_cached_data()
        else:  # 默认数据
            self.load_default_satellites()

    # 添加加载缓存数据方法
    def load_cached_data(self):
        """加载缓存的卫星数据"""
        try:
            cache_file = Path("data/satellite_cache/yueqing_satellites.json")
            if cache_file.exists():
                with open(cache_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    satellites = data.get("satellites", [])
                    last_updated = data.get("last_updated", "未知")

                self.last_update_label.setText(f"上次更新: {last_updated}")

                # 加载卫星数据
                self.total_satellites = len(satellites)
                self.cesium_view.page().runJavaScript(f"window.satellitesTotal = {self.total_satellites};")

                # 清空现有数据
                self.satellites.clear()
                self.satellite_table.setRowCount(0)

                # 批量加载
                BATCH_SIZE = 3
                for i in range(0, len(satellites), BATCH_SIZE):
                    batch = satellites[i:i + BATCH_SIZE]
                    QTimer.singleShot(500 * (i // BATCH_SIZE),
                                      lambda sats=batch: self._load_satellite_batch(sats))

                self.system_status.setText(f"系统状态: 从缓存加载了 {len(satellites)} 颗卫星数据")
                self.system_status.setStyleSheet(self.style_manager.get_widget_style('status_success'))
            else:
                QMessageBox.warning(self, "警告", "未找到缓存文件，请先获取实时数据。")

        except Exception as e:
            logger.error(f"加载缓存数据失败: {str(e)}")
            QMessageBox.warning(self, "错误", f"加载缓存数据失败: {str(e)}")

    # 添加对应的处理方法
    def toggle_performance_mode(self, enabled):
        """切换低性能/高性能模式"""
        if enabled:
            # 启用低性能模式
            self.system_status.setText("系统状态: 低性能模式")
            self.system_status.setStyleSheet(self.style_manager.get_widget_style('status_warning'))

            # 通知JavaScript降低效果
            self.cesium_view.page().runJavaScript("""
                if (viewer) {
                    // 降低渲染质量
                    viewer.scene.globe.maximumScreenSpaceError = 4;  // 增大误差容忍度
                    viewer.scene.fog.enabled = false;  // 禁用雾效果
                    viewer.scene.skyAtmosphere.show = false;  // 禁用大气层

                    // 简化轨道线
                    for (const id in orbitPaths) {
                        if (orbitPaths[id] && orbitPaths[id].polyline) {
                            orbitPaths[id].polyline.width = 1;  // 减小线宽
                        }
                    }

                    // 隐藏卫星覆盖圈
                    for (const id in satellites) {
                        if (satellites[id] && satellites[id].footprint) {
                            satellites[id].footprint.show = false;
                        }
                    }

                    console.log('Low performance mode enabled');
                }
            """)
        else:
            # 禁用低性能模式，恢复效果
            self.system_status.setText("系统状态: 就绪")
            self.system_status.setStyleSheet(self.style_manager.get_widget_style('status_success'))

            # 通知JavaScript恢复效果
            self.cesium_view.page().runJavaScript("""
                if (viewer) {
                    // 恢复渲染质量
                    viewer.scene.globe.maximumScreenSpaceError = 2;  // 默认误差容忍度
                    viewer.scene.fog.enabled = true;  // 启用雾效果
                    viewer.scene.skyAtmosphere.show = true;  // 启用大气层

                    // 恢复轨道线
                    for (const id in orbitPaths) {
                        if (orbitPaths[id] && orbitPaths[id].polyline) {
                            orbitPaths[id].polyline.width = 2;  // 恢复线宽
                        }
                    }

                    // 显示卫星覆盖圈
                    for (const id in satellites) {
                        if (satellites[id] && satellites[id].footprint) {
                            satellites[id].footprint.show = true;
                        }
                    }

                    console.log('High performance mode enabled');
                }
            """)

    def createRightPanel(self):
        # 右侧面板(地图可视化)
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(0)

        # WebView用于Cesium 3D地球仪显示
        self.cesium_view = QWebEngineView()
        self.cesium_view.settings().setAttribute(QWebEngineSettings.JavascriptEnabled, True)
        self.cesium_view.settings().setAttribute(QWebEngineSettings.LocalContentCanAccessRemoteUrls, True)
        self.cesium_view.settings().setAttribute(QWebEngineSettings.WebGLEnabled, True)
        self.cesium_view.settings().setAttribute(QWebEngineSettings.Accelerated2dCanvasEnabled, True)

        # 设置网络通道用于与JavaScript通信
        self.cesium_channel = QWebChannel()
        self.cesium_bridge = LocationBridge()

        # 注册桥接对象
        self.cesium_channel.registerObject("bridge", self.cesium_bridge)
        self.cesium_view.page().setWebChannel(self.cesium_channel)

        right_layout.addWidget(self.cesium_view)

        return right_panel

    def connectSignalsSlots(self):
        # Connect bridge signals
        if hasattr(self, 'cesium_bridge'):
            self.cesium_bridge.location_signal.connect(self.on_location_selected)
            self.cesium_bridge.satellite_status_signal.connect(self.on_satellite_status_update)
            self.cesium_bridge.water_quality_query_signal.connect(self.on_water_quality_query)
            self.cesium_bridge.request_add_satellite_signal.connect(self.add_satellite)
            self.cesium_bridge.update_coordinates_signal.connect(self.update_coordinates_display)

        # Connect UI control signals
        # Use hasattr to check if attributes exist before connecting
        if hasattr(self, 'view_mode_combo'):
            self.view_mode_combo.currentIndexChanged.connect(self.change_view_mode)

        if hasattr(self, 'adjust_orbit_button'):
            self.adjust_orbit_button.clicked.connect(self.open_orbit_adjustment_dialog)

        if hasattr(self, 'satellite_table'):
            self.satellite_table.itemSelectionChanged.connect(self.on_satellite_selection_changed)
            self.satellite_table.itemDoubleClicked.connect(self.on_satellite_double_clicked)  # 新增这一行

        # Connect buttons
        if hasattr(self, 'add_sat_button'):
            self.add_sat_button.clicked.connect(self.add_satellite)

        if hasattr(self, 'remove_sat_button'):
            self.remove_sat_button.clicked.connect(self.remove_satellite)

        if hasattr(self, 'details_button'):
            self.details_button.clicked.connect(self.show_satellite_details)

        if hasattr(self, 'track_sat_button'):
            self.track_sat_button.clicked.connect(self.track_selected_satellite)

        # Connect target buttons
        if hasattr(self, 'clear_targets_button'):
            self.clear_targets_button.clicked.connect(self.clear_targets)

        # Connect manual target entry
        if hasattr(self, 'add_target_button'):
            self.add_target_button.clicked.connect(self.add_manual_target)

        # Connect simulation controls
        if hasattr(self, 'play_button'):
            self.play_button.clicked.connect(self.toggle_simulation)

        if hasattr(self, 'reset_button'):
            self.reset_button.clicked.connect(self.reset_simulation)

        if hasattr(self, 'speed_slider'):
            self.speed_slider.valueChanged.connect(self.update_simulation_speed)

        if hasattr(self, 'time_edit'):
            self.time_edit.dateTimeChanged.connect(self.set_simulation_time)

        # Connect view controls
        if hasattr(self, 'home_view_button'):
            self.home_view_button.clicked.connect(self.set_home_view)

        if hasattr(self, 'yueqing_view_button'):
            self.yueqing_view_button.clicked.connect(self.set_yueqing_view)

        # Connect export button
        if hasattr(self, 'export_button'):
            self.export_button.clicked.connect(lambda: self.export_schedule(True))

        # Connect water quality features
        if hasattr(self, 'refresh_button'):
            self.refresh_button.clicked.connect(self.refresh_water_quality_data)

        if hasattr(self, 'export_wq_button'):
            self.export_wq_button.clicked.connect(self.export_water_quality_data)

    def update_simulation_speed(self, value):
        """Update simulation speed based on slider value"""
        self.cesium_view.page().runJavaScript(f"setSimulationSpeed({value});")

    def on_satellite_double_clicked(self, item):
        """处理卫星表格中的双击事件以显示详细信息"""
        row = item.row()
        satellite_data = self.satellites[row]

        # 显示详情对话框
        dialog = SatelliteDetailsDialog(satellite_data, self)
        dialog.exec_()

    def on_satellite_selection_changed(self):
        """处理表格中的卫星选择"""
        selected_rows = self.satellite_table.selectedIndexes()
        if selected_rows:
            self.remove_sat_button.setEnabled(True)
            self.details_button.setEnabled(True)
            self.track_sat_button.setEnabled(True)
            self.adjust_orbit_button.setEnabled(True)  # 添加这一行

            row = selected_rows[0].row()
            self.selected_satellite = self.satellites[row]
        else:
            self.remove_sat_button.setEnabled(False)
            self.details_button.setEnabled(False)
            self.track_sat_button.setEnabled(False)
            self.adjust_orbit_button.setEnabled(False)  # 添加这一行
            self.selected_satellite = None

    def add_manual_target(self):
        """手动添加观测点"""
        try:
            # 获取输入
            lat_text = self.lat_input.text().strip()
            lng_text = self.lng_input.text().strip()
            name = self.target_name_input.text().strip()

            # 检查输入有效性
            if not lat_text or not lng_text:
                QMessageBox.warning(self, "输入错误", "请输入有效的纬度和经度")
                return

            # 转换为浮点数
            lat = float(lat_text)
            lng = float(lng_text)

            # 验证数值范围
            if lat < -90 or lat > 90:
                QMessageBox.warning(self, "输入错误", "纬度必须在-90到90度之间")
                return

            if lng < -180 or lng > 180:
                QMessageBox.warning(self, "输入错误", "经度必须在-180到180度之间")
                return

            # 使用默认名称如果未输入
            if not name:
                name = f"目标 {len(self.target_locations) + 1}"

            # 创建目标数据
            target_id = f"target_{len(self.target_locations)}"
            target = {
                "id": target_id,
                "name": name,
                "lat": lat,
                "lng": lng,
                "alt": 0  # 默认高度为0
            }

            # 添加到目标列表
            self.target_locations.append(target)

            # 添加到表格
            row = self.target_table.rowCount()
            self.target_table.insertRow(row)
            self.target_table.setItem(row, 0, QTableWidgetItem(name))
            self.target_table.setItem(row, 1, QTableWidgetItem(f"{lat:.4f}, {lng:.4f}"))

            # 添加到3D地图
            self.cesium_view.page().runJavaScript(
                f"addTarget({json.dumps(target)});"
            )

            # 清空输入框
            self.lat_input.clear()
            self.lng_input.clear()
            self.target_name_input.clear()


        except ValueError:
            QMessageBox.warning(self, "输入错误", "请输入有效的数字格式")

    def open_orbit_adjustment_dialog(self):
        """打开卫星轨道调整对话框"""
        if not self.target_locations:
            QMessageBox.warning(self, "警告", "请先添加目标区域")
            return

        if not self.satellites:
            QMessageBox.warning(self, "警告", "请先添加卫星")
            return

        # 使用选中的目标，如果没有选中则使用第一个目标
        target_idx = 0
        selected_rows = self.target_table.selectedIndexes()
        if selected_rows:
            target_idx = selected_rows[0].row()

        target = self.target_locations[target_idx]

        # 创建并显示轨道调整对话框
        dialog = OrbitAdjustmentDialog(self.satellites, target, self)
        dialog.adjustment_completed.connect(self.on_orbit_adjustment_completed)
        dialog.exec_()

    def on_orbit_adjustment_completed(self, plan):
        """处理轨道调整完成事件 - 修复版本"""
        try:
            # 获取调整的卫星
            sat_id = plan["satellite_id"]
            sat_name = plan["satellite_name"]

            # 更新界面和内部数据
            adjusted_sat = None
            for i, sat in enumerate(self.satellites):
                if sat["id"] == sat_id:
                    # 根据调整类型修改卫星参数
                    if plan["adjustment_type"] == 0:  # 高度调整
                        # 解析调整详情中的新高度
                        details = plan["details"]
                        try:
                            # 更灵活的解析方式
                            import re
                            height_match = re.search(r'至\s*([\d.]+)\s*km', details)
                            if height_match:
                                new_height = float(height_match.group(1))
                                sat["orbit_height"] = new_height
                                logger.info(f"Updated satellite height to {new_height} km")
                        except Exception as e:
                            logger.error(f"Failed to parse height: {e}")

                    elif plan["adjustment_type"] == 1:  # 倾角调整
                        # 解析调整详情中的新倾角
                        details = plan["details"]
                        try:
                            import re
                            incl_match = re.search(r'至\s*([\d.]+)°', details)
                            if incl_match:
                                new_incl = float(incl_match.group(1))
                                sat["inclination"] = new_incl
                                logger.info(f"Updated satellite inclination to {new_incl}°")
                        except Exception as e:
                            logger.error(f"Failed to parse inclination: {e}")

                    # 更新表格
                    self.satellite_table.setItem(i, 2, QTableWidgetItem(f"{sat['spatial_resolution']} m"))
                    adjusted_sat = sat.copy()  # 使用复制以避免引用问题
                    break

            if adjusted_sat:
                # 清理数据以确保可以JSON序列化
                cleaned_sat_data = self._clean_satellite_data_for_json(adjusted_sat)

                # 创建一个JavaScript函数来按顺序执行更新
                js_update_code = f"""
                (function() {{
                    try {{
                        console.log('Starting orbit adjustment visualization for satellite {sat_id}');

                        // 保存原始轨道以便闪烁
                        let originalOrbit = null;
                        if (orbitPaths && orbitPaths['{sat_id}']) {{
                            originalOrbit = orbitPaths['{sat_id}'];
                        }}

                        // 更新卫星而不是删除和重新添加
                        const satData = {json.dumps(cleaned_sat_data)};

                        // 先检查卫星是否存在
                        if (satellites && satellites['{sat_id}']) {{
                            console.log('Updating existing satellite position...');

                            // 重新计算轨道
                            const newOrbitPositions = calculateFullOrbit(satData);

                            // 更新轨道路径
                            if (satellites['{sat_id}'].path) {{
                                satellites['{sat_id}'].path.polyline.positions = newOrbitPositions;
                            }}

                            // 更新卫星数据
                            satellites['{sat_id}'].data = satData;

                            // 创建闪烁效果
                            if (originalOrbit && originalOrbit.polyline) {{
                                console.log('Starting orbit flash effect...');

                                // 保存原始样式
                                const originalMaterial = originalOrbit.polyline.material;
                                const originalWidth = originalOrbit.polyline.width.getValue ? 
                                    originalOrbit.polyline.width.getValue() : originalOrbit.polyline.width;

                                let flashCount = 0;
                                const maxFlashes = 6;

                                function performFlash() {{
                                    if (flashCount >= maxFlashes) {{
                                        // 恢复原始样式
                                        originalOrbit.polyline.material = originalMaterial;
                                        originalOrbit.polyline.width = originalWidth;
                                        viewer.scene.requestRender();
                                        console.log('Orbit flash effect completed');
                                        return;
                                    }}

                                    if (flashCount % 2 === 0) {{
                                        // 高亮显示
                                        originalOrbit.polyline.material = Cesium.Color.YELLOW;
                                        originalOrbit.polyline.width = 5;
                                    }} else {{
                                        // 恢复原始
                                        originalOrbit.polyline.material = originalMaterial;
                                        originalOrbit.polyline.width = originalWidth;
                                    }}

                                    viewer.scene.requestRender();
                                    flashCount++;
                                    setTimeout(performFlash, 400); // 400ms 间隔
                                }}

                                // 开始闪烁
                                performFlash();
                            }}

                        }} else {{
                            console.log('Satellite not found, adding as new...');
                            // 如果卫星不存在，添加新卫星
                            addSatellite(satData);

                            // 等待添加完成后再闪烁
                            setTimeout(function() {{
                                if (orbitPaths && orbitPaths['{sat_id}']) {{
                                    flashSatelliteOrbit('{sat_id}');
                                }}
                            }}, 1000);
                        }}

                        // 强制渲染
                        viewer.scene.requestRender();

                        // 飞到调整后的卫星位置
                        if (satellites['{sat_id}'] && satellites['{sat_id}'].entity) {{
                            viewer.flyTo(satellites['{sat_id}'].entity, {{
                                duration: 2.0,
                                offset: new Cesium.HeadingPitchRange(0, -Math.PI/4, 500000)
                            }});
                        }}

                        console.log('Orbit adjustment visualization completed');

                    }} catch (error) {{
                        console.error('Error in orbit adjustment:', error);
                        console.error(error.stack);
                    }}
                }})();
                """

                # 执行JavaScript更新
                self.cesium_view.page().runJavaScript(js_update_code)

                # 显示调整成功消息
                QMessageBox.information(
                    self,
                    "轨道调整",
                    f"卫星 {sat_name} 轨道调整成功。\n{plan['details']}"
                )

                # 更新系统状态
                self.system_status.setText(f"系统状态: 卫星 {sat_name} 轨道调整完成")
                self.system_status.setStyleSheet(self.style_manager.get_widget_style('status_success'))

            else:
                logger.error(f"Failed to find satellite {sat_id} for orbit adjustment")
                self.system_status.setText("系统状态: 轨道调整失败 - 未找到卫星")
                self.system_status.setStyleSheet(self.style_manager.get_widget_style('status_error'))

        except Exception as e:
            logger.error(f"Error in orbit adjustment completion: {str(e)}")
            import traceback
            logger.error(traceback.format_exc())

            self.system_status.setText(f"系统状态: 轨道调整失败 - {str(e)}")
            self.system_status.setStyleSheet(self.style_manager.get_widget_style('status_error'))

            QMessageBox.critical(
                self,
                "轨道调整错误",
                f"处理轨道调整时发生错误：\n{str(e)}"
            )

    def update_coordinates_display(self, lat, lng):
        """更新UI中的坐标显示"""
        self.coords_label.setText(f"坐标: {lat}°, {lng}°")

    def change_view_mode(self, index):
        """切换全球和乐清湾视图模式 - 优化版本"""
        if index == 0:  # 全球视图
            self.view_mode = "global"
            # 立即更新UI状态
            self.view_mode_combo.setStyleSheet(self.style_manager.get_widget_style('input'))
            self.system_status.setText("系统状态: 正在切换到全球视图...")
            self.system_status.setStyleSheet(self.style_manager.get_widget_style('status_info'))

            # 延迟执行视图切换
            QTimer.singleShot(100, self.set_home_view)

        else:  # 乐清湾视图
            self.view_mode = "yueqing"
            # 立即更新UI状态
            self.view_mode_combo.setStyleSheet(self.style_manager.get_widget_style('input'))
            self.system_status.setText("系统状态: 正在切换到乐清湾视图...")
            self.system_status.setStyleSheet(self.style_manager.get_widget_style('status_info'))

            # 先减少卫星渲染复杂度，再延迟切换视图
            self.cesium_view.page().runJavaScript("""
                // 简化轨道线和卫星模型
                for (const id in orbitPaths) {
                    if (orbitPaths[id] && orbitPaths[id].polyline) {
                        orbitPaths[id].polyline.width = 1;
                    }
                }

                // 隐藏卫星覆盖圈
                for (const id in satellites) {
                    if (satellites[id] && satellites[id].footprint) {
                        satellites[id].footprint.show = false;
                    }
                }
            """)

            # 延迟执行视图切换
            QTimer.singleShot(300, self.set_yueqing_view)

    def setup_cesium_globe(self):
        """创建并加载使用 Cesium.js 的 3D 地球仪"""
        # 创建带有 Cesium.js 的 HTML 文件
        cesium_html = """
        <!DOCTYPE html>
        <html lang="en">
        <head>
            <meta charset="utf-8">
            <meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1, minimum-scale=1, user-scalable=no">
            <title>3D Satellite Visualization</title>
            <script src="https://cesium.com/downloads/cesiumjs/releases/1.105/Build/Cesium/Cesium.js"></script>
            <link href="https://cesium.com/downloads/cesiumjs/releases/1.105/Build/Cesium/Widgets/widgets.css" rel="stylesheet">
            <script src="qrc:///qtwebchannel/qwebchannel.js"></script>
            <style>
                html, body, #cesiumContainer {
                    width: 100%;
                    height: 100%;
                    margin: 0;
                    padding: 0;
                    overflow: hidden;
                }
                .toolbar {
                    position: absolute;
                    top: 10px;
                    right: 10px;
                    padding: 5px;
                    border-radius: 5px;
                    background: rgba(42, 42, 42, 0.8);
                    color: white;
                    z-index: 99;
                }
                .satellite-info {
                    position: absolute;
                    top: 50px;
                    right: 10px;
                    width: 250px;
                    padding: 10px;
                    border-radius: 5px;
                    background: rgba(42, 42, 42, 0.8);
                    color: white;
                    z-index: 99;
                    font-family: Arial, sans-serif;
                    font-size: 14px;
                    display: none;
                }
                .loading {
                    position: absolute;
                    top: 50%;
                    left: 50%;
                    transform: translate(-50%, -50%);
                    color: white;
                    background: rgba(0, 0, 0, 0.7);
                    padding: 20px;
                    border-radius: 5px;
                    z-index: 9999;
                }
                .selection-info {
                    position: absolute;
                    left: 10px;
                    bottom: 30px;
                    padding: 10px;
                    border-radius: 5px;
                    background: rgba(42, 42, 42, 0.8);
                    color: white;
                    z-index: 99;
                    max-width: 300px;
                    font-family: Arial, sans-serif;
                    display: none;
                }
                .click-marker {
                    position: absolute;
                    width: 20px;
                    height: 20px;
                    background-color: red;
                    border-radius: 50%;
                    border: 2px solid white;
                    transform: translate(-50%, -50%);
                    z-index: 1000;
                    pointer-events: none;
                    display: none;
                }
            </style>
        </head>
        <body>
            <div id="cesiumContainer"></div>
            <div id="loadingIndicator" class="loading">
            <div>加载中，请稍候...</div>
            <progress id="loadingProgress" value="0" max="100" style="width: 250px;"></progress>
            <div id="loadingDetails">初始化地球仪...</div>
        </div>
            <div id="clickMarker" class="click-marker"></div>

            <div id="satelliteInfo" class="satellite-info">
                <h3>卫星信息</h3>
                <div id="satelliteDetails">选择卫星以查看详情</div>
            </div>

            <div id="selectionInfo" class="selection-info">
                <h3>区域信息</h3>
                <div id="selectionDetails"></div>
            </div>

            <script>
                // 初始化变量
                let viewer;
                let satellites = {};
                let orbitPaths = {};
                let targets = {};
                let bridge;
                let selectedSatellite = null;
                let yueqingBayEntity = null;
                let schedulingVisualizations = [];
                let isPickingMode = false;
                let clickMarker = document.getElementById('clickMarker');
                // 存储卫星的3D模型
                let satelliteModels = {};
                let viewInitialized = false;

                // 添加初始化标志，确保只初始化一次
                let isInitialized = false;

                // 您的 Cesium ion 访问令牌
                Cesium.Ion.defaultAccessToken = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJqdGkiOiJlYWIxYzgzNS0zMjZkLTRjN2YtYjJkNy0xY2Q3YWY5ZjVkYjMiLCJpZCI6Mjg4ODAxLCJpYXQiOjE3NDMxODQyMDV9.uDoToo6aC2kWzHeft3KbbJSG0eB8UgY0odCstbO1Hbs';

                // 初始化与 Qt 通信的 QWebChannel
                new QWebChannel(qt.webChannelTransport, function(channel) {
                    bridge = channel.objects.bridge;

                    // 一旦桥接准备好，初始化查看器
                    if (!isInitialized) {
                        isInitialized = true;
                        initCesium();
                    }
                });

                // 创建更逼真的卫星3D模型图像
                function createSatellite3DImage(orbitType) {
                    // 此函数内容保持不变
                    const canvas = document.createElement('canvas');
                    // 使用更大的画布以获得更高的细节
                    canvas.width = 128;
                    canvas.height = 128;
                    const ctx = canvas.getContext('2d');

                    // 清除背景
                    ctx.clearRect(0, 0, 128, 128);

                    // 根据轨道类型选择颜色
                    let primaryColor, secondaryColor, panelColor, detailColor;
                    switch(orbitType) {
                        case "LEO": 
                            primaryColor = '#2980b9'; 
                            secondaryColor = '#3498db';
                            panelColor = '#2c3e50';
                            detailColor = '#1c638d';
                            break;
                        case "MEO": 
                            primaryColor = '#27ae60'; 
                            secondaryColor = '#2ecc71';
                            panelColor = '#2c3e50';
                            detailColor = '#1e8449';
                            break;
                        case "GEO": 
                            primaryColor = '#c0392b'; 
                            secondaryColor = '#e74c3c';
                            panelColor = '#2c3e50';
                            detailColor = '#922b21';
                            break;
                        case "HEO": 
                            primaryColor = '#8e44ad'; 
                            secondaryColor = '#9b59b6';
                            panelColor = '#2c3e50';
                            detailColor = '#6c3483';
                            break;
                        case "SSO": 
                            primaryColor = '#d35400'; 
                            secondaryColor = '#e67e22';
                            panelColor = '#2c3e50';
                            detailColor = '#a04000';
                            break;
                        default: 
                            primaryColor = '#34495e';
                            secondaryColor = '#7f8c8d';
                            panelColor = '#2c3e50';
                            detailColor = '#2c3e50';
                    }

                    // 绘制主体 - 更复杂的形状
                    ctx.save();
                    ctx.translate(64, 64);

                    // 3D阴影效果
                    const mainGradient = ctx.createLinearGradient(-20, -15, 20, 15);
                    mainGradient.addColorStop(0, secondaryColor);
                    mainGradient.addColorStop(0.5, primaryColor);
                    mainGradient.addColorStop(1, detailColor);

                    // 创建立体卫星主体 - 通过多个重叠的形状创建3D效果
                    // 卫星主体 - 中央箱体
                    ctx.beginPath();
                    ctx.moveTo(-18, -12);
                    ctx.lineTo(18, -12);
                    ctx.lineTo(22, 0);
                    ctx.lineTo(18, 12);
                    ctx.lineTo(-18, 12);
                    ctx.lineTo(-22, 0);
                    ctx.closePath();

                    // 填充和描边
                    ctx.fillStyle = mainGradient;
                    ctx.fill();
                    ctx.strokeStyle = '#000000';
                    ctx.lineWidth = 1;
                    ctx.stroke();

                    // 添加顶部面板 - 给人一种立体感
                    ctx.beginPath();
                    ctx.moveTo(-18, -12);
                    ctx.lineTo(18, -12);
                    ctx.lineTo(14, -16);
                    ctx.lineTo(-14, -16);
                    ctx.closePath();

                    // 创建顶部面板渐变
                    const topGradient = ctx.createLinearGradient(-18, -12, 18, -16);
                    topGradient.addColorStop(0, primaryColor);
                    topGradient.addColorStop(1, detailColor);
                    ctx.fillStyle = topGradient;
                    ctx.fill();
                    ctx.strokeStyle = '#000000';
                    ctx.lineWidth = 0.5;
                    ctx.stroke();

                    // 添加底部面板 - 给人一种立体感
                    ctx.beginPath();
                    ctx.moveTo(-18, 12);
                    ctx.lineTo(18, 12);
                    ctx.lineTo(14, 16);
                    ctx.lineTo(-14, 16);
                    ctx.closePath();

                    // 创建底部面板渐变
                    const bottomGradient = ctx.createLinearGradient(-18, 12, 18, 16);
                    bottomGradient.addColorStop(0, detailColor);
                    bottomGradient.addColorStop(1, primaryColor);
                    ctx.fillStyle = bottomGradient;
                    ctx.fill();
                    ctx.strokeStyle = '#000000';
                    ctx.lineWidth = 0.5;
                    ctx.stroke();

                    // 添加详细纹理 - 表面面板
                    ctx.beginPath();
                    ctx.rect(-15, -8, 30, 16);
                    ctx.fillStyle = secondaryColor;
                    ctx.fill();
                    ctx.strokeStyle = detailColor;
                    ctx.lineWidth = 0.5;
                    ctx.stroke();

                    // 表面细节
                    ctx.fillStyle = detailColor;
                    ctx.fillRect(-12, -6, 8, 4);
                    ctx.fillRect(-3, -6, 8, 4);
                    ctx.fillRect(6, -6, 4, 4);

                    ctx.fillRect(-12, 0, 4, 4);
                    ctx.fillRect(-7, 0, 14, 4);
                    ctx.fillRect(8, 0, 2, 4);

                    // 光泽效果
                    ctx.beginPath();
                    ctx.moveTo(-14, -9);
                    ctx.quadraticCurveTo(0, -12, 14, -9);
                    ctx.strokeStyle = 'rgba(255, 255, 255, 0.7)';
                    ctx.lineWidth = 1;
                    ctx.stroke();

                    // 太阳能电池板 - 左侧
                    // 支架
                    ctx.fillStyle = '#7f8c8d';
                    ctx.fillRect(-24, -2, 6, 4);

                    // 电池板主体
                    ctx.fillStyle = panelColor;
                    ctx.fillRect(-56, -20, 32, 40);

                    // 电池板细节 - 创建太阳能电池格子
                    const leftPanelX = -56;
                    const panelWidth = 32;
                    const panelHeight = 40;
                    const cellSize = 8;

                    // 太阳能电池格子
                    for (let x = 0; x < 4; x++) {
                        for (let y = 0; y < 5; y++) {
                            ctx.fillStyle = '#3a5084';
                            ctx.fillRect(leftPanelX + x * cellSize, -20 + y * cellSize, cellSize - 1, cellSize - 1);

                            // 添加电池反光效果
                            const lightGrad = ctx.createLinearGradient(
                                leftPanelX + x * cellSize, 
                                -20 + y * cellSize, 
                                leftPanelX + x * cellSize + cellSize, 
                                -20 + y * cellSize + cellSize
                            );
                            lightGrad.addColorStop(0, 'rgba(120, 180, 255, 0.8)');
                            lightGrad.addColorStop(0.5, 'rgba(80, 140, 255, 0.1)');
                            lightGrad.addColorStop(1, 'rgba(120, 180, 255, 0.3)');

                            ctx.fillStyle = lightGrad;
                            ctx.fillRect(leftPanelX + x * cellSize, -20 + y * cellSize, cellSize - 1, cellSize - 1);
                        }
                    }

                    // 边框
                    ctx.strokeStyle = '#000000';
                    ctx.lineWidth = 1;
                    ctx.strokeRect(leftPanelX, -20, panelWidth, panelHeight);

                    // 太阳能电池板 - 右侧
                    // 支架
                    ctx.fillStyle = '#7f8c8d';
                    ctx.fillRect(18, -2, 6, 4);

                    // 电池板主体
                    ctx.fillStyle = panelColor;
                    ctx.fillRect(24, -20, 32, 40);

                    // 电池板细节 - 右侧
                    const rightPanelX = 24;

                    // 太阳能电池格子
                    for (let x = 0; x < 4; x++) {
                        for (let y = 0; y < 5; y++) {
                            ctx.fillStyle = '#3a5084';
                            ctx.fillRect(rightPanelX + x * cellSize, -20 + y * cellSize, cellSize - 1, cellSize - 1);

                            // 添加电池反光效果
                            const lightGrad = ctx.createLinearGradient(
                                rightPanelX + x * cellSize, 
                                -20 + y * cellSize, 
                                rightPanelX + x * cellSize + cellSize, 
                                -20 + y * cellSize + cellSize
                            );
                            lightGrad.addColorStop(0, 'rgba(120, 180, 255, 0.3)');
                            lightGrad.addColorStop(0.5, 'rgba(80, 140, 255, 0.1)');
                            lightGrad.addColorStop(1, 'rgba(120, 180, 255, 0.8)');

                            ctx.fillStyle = lightGrad;
                            ctx.fillRect(rightPanelX + x * cellSize, -20 + y * cellSize, cellSize - 1, cellSize - 1);
                        }
                    }

                    // 边框
                    ctx.strokeStyle = '#000000';
                    ctx.lineWidth = 1;
                    ctx.strokeRect(rightPanelX, -20, panelWidth, panelHeight);

                    // 顶部天线和接收器
                    ctx.beginPath();
                    ctx.moveTo(0, -12);
                    ctx.lineTo(0, -25);
                    ctx.strokeStyle = '#7f8c8d';
                    ctx.lineWidth = 1.5;
                    ctx.stroke();

                    // 天线接收器
                    ctx.beginPath();
                    ctx.arc(0, -25, 4, 0, Math.PI * 2);
                    ctx.fillStyle = secondaryColor;
                    ctx.fill();
                    ctx.strokeStyle = '#000000';
                    ctx.lineWidth = 0.5;
                    ctx.stroke();

                    // 小型碟形天线
                    ctx.beginPath();
                    ctx.arc(12, -8, 3, 0, Math.PI * 2);
                    ctx.fillStyle = '#f1c40f';
                    ctx.fill();
                    ctx.strokeStyle = '#000000';
                    ctx.lineWidth = 0.5;
                    ctx.stroke();

                    // 添加一些细节指示灯
                    ctx.beginPath();
                    ctx.arc(-15, 0, 1.5, 0, Math.PI * 2);
                    ctx.fillStyle = '#e74c3c'; // 红色指示灯
                    ctx.fill();

                    ctx.beginPath();
                    ctx.arc(-15, 4, 1.5, 0, Math.PI * 2);
                    ctx.fillStyle = '#2ecc71'; // 绿色指示灯
                    ctx.fill();

                    ctx.restore();

                    return canvas.toDataURL();
                }

                    function setInitialViewImmediate() {
                        try {
                            // 使用Cesium的默认home视图参数（与HomeButton一致）
                            viewer.camera.setView({
                                destination: Cesium.Cartesian3.fromRadians(
                                    -1.3197004795898053,  // 默认经度（约-75.6度）
                                    0.6988582109,         // 默认纬度（约40度）
                                    15678137.0            // Cesium默认高度（约15678km）
                                ),
                                orientation: {
                                    heading: 0.0,
                                    pitch: -Cesium.Math.PI_OVER_TWO,  // -90度（直视地球）
                                    roll: 0.0
                                }
                            });
                            console.log("Initial view set to Cesium default home view");
                        } catch (error) {
                            console.error("Error setting initial view:", error);
                            // 备用方案
                            viewer.camera.setView({
                                destination: Cesium.Cartesian3.fromDegrees(0, 0, 15000000)
                            });
                        }
                    }

                function initCesium() {
                    try {
                        window.satellitesTotal = 0;
                        window.satellitesLoaded = 0;

                        viewer = new Cesium.Viewer('cesiumContainer', {
                            terrainProvider: Cesium.createWorldTerrain(),
                            timeline: true,
                            animation: true,
                            sceneModePicker: true,
                            baseLayerPicker: true,
                            navigationHelpButton: false,
                            geocoder: false,
                            homeButton: true,
                            infoBox: false,
                            selectionIndicator: false,
                            shouldAnimate: true,
                            sceneMode: Cesium.SceneMode.SCENE3D
                        });

                        // 设置相机控制参数
                        viewer.scene.screenSpaceCameraController.minimumZoomDistance = 100;
                        viewer.scene.screenSpaceCameraController.maximumZoomDistance = 50000000; // 增加最大缩放距离

                        // 关闭深度测试以确保目标点始终可见
                        viewer.scene.globe.depthTestAgainstTerrain = false;

                        // 立即设置初始视图 - 不等待其他初始化
                        setInitialViewImmediate();

                        // 增强目标点显示
                        enhanceViewerForTargets();

                        // 设置地球仪效果
                        viewer.scene.globe.enableLighting = true;
                        viewer.scene.moon = undefined;
                        viewer.scene.skyBox.show = true;
                        viewer.scene.skyAtmosphere.show = true;
                        viewer.scene.globe.depthTestAgainstTerrain = true;

                        // 设置屏幕控制器
                        viewer.scene.screenSpaceCameraController.enableRotate = true;
                        viewer.scene.screenSpaceCameraController.enableTranslate = true;
                        viewer.scene.screenSpaceCameraController.enableZoom = true;
                        viewer.scene.screenSpaceCameraController.enableTilt = true;
                        viewer.scene.screenSpaceCameraController.enableLook = true;

                        // 设置时钟
                        viewer.clock.shouldAnimate = true;
                        viewer.clock.multiplier = 10;

                        // 添加时钟事件
                        viewer.clock.onTick.addEventListener(function(clock) {
                            for (const id in satellites) {
                                const sat = satellites[id];
                                if (sat.entity) {
                                    const newPosition = calculateSatellitePosition(sat.data, clock.currentTime);
                                    sat.entity.position = newPosition;
                                    if (sat.footprint) {
                                        sat.footprint.position = newPosition;
                                    }
                                }
                            }
                        });

                        // 添加乐清湾区域
                        addYueqingBayArea();

                        // 隐藏加载指示器
                        document.getElementById('loadingIndicator').style.display = 'none';

                        // 设置点击处理
                        setupClickHandlers();

                        // 预创建卫星模型
                        const orbitTypes = ["LEO", "MEO", "GEO", "HEO", "SSO"];
                        orbitTypes.forEach(type => {
                            satelliteModels[type] = createSatellite3DImage(type);
                        });

                        console.log("Cesium initialization completed successfully");
                    } catch (error) {
                        console.error("Error initializing Cesium:", error);
                        document.getElementById('loadingIndicator').innerHTML = "加载失败: " + error.message;
                    }
                }

                function enhanceViewerForTargets() {
                    // 确保查看器使用正确的地形设置
                    viewer.scene.globe.depthTestAgainstTerrain = false;

                    // 改善地球表面渲染质量
                    viewer.scene.globe.maximumScreenSpaceError = 1.0; // 增加细节

                    // 添加事件监听器，确保目标点在缩放时正确缩放
                    viewer.camera.changed.addEventListener(function() {
                        // 获取当前相机高度
                        const cameraHeight = viewer.camera.positionCartographic.height;

                        // 根据相机高度动态调整目标点大小
                        for (const id in targets) {
                            if (targets[id] && targets[id].entity && targets[id].entity.billboard) {
                                // 这里可以添加额外的高度相关的调整 - 留空以使用内置的scaleByDistance
                            }
                        }
                    });
                }

                // 添加单独的处理点击事件的函数
                function setupClickHandlers() {
                    viewer.screenSpaceEventHandler.setInputAction(function(movement) {
                        // 首先尝试拾取实体
                        const pickedObject = viewer.scene.pick(movement.position);

                        if (Cesium.defined(pickedObject) && pickedObject.id) {
                            // 点击了某个实体
                            if (pickedObject.id._satId) {
                                // 点击了卫星
                                onSatelliteClicked(pickedObject.id._satId);
                            } else if (pickedObject.id.name === 'YueqingBay') {
                                // 点击了乐清湾 - 进行水质查询
                                const ray = viewer.camera.getPickRay(movement.position);
                                const cartesian = viewer.scene.globe.pick(ray, viewer.scene);

                                if (cartesian) {
                                    const cartographic = Cesium.Cartographic.fromCartesian(cartesian);
                                    const lng = Cesium.Math.toDegrees(cartographic.longitude);
                                    const lat = Cesium.Math.toDegrees(cartographic.latitude);

                                    // 显示点击标记
                                    showClickMarker(movement.position);

                                    if (bridge) {
                                        bridge.query_water_quality(lat, lng);
                                    }

                                    // 显示选择点
                                    showSelectionPoint(cartesian);
                                }
                            }
                        } else {
                            // 点击了空白区域 - 添加目标位置
                            const ray = viewer.camera.getPickRay(movement.position);
                            const cartesian = viewer.scene.globe.pick(ray, viewer.scene);

                            if (cartesian) {
                                const cartographic = Cesium.Cartographic.fromCartesian(cartesian);
                                const lng = Cesium.Math.toDegrees(cartographic.longitude);
                                const lat = Cesium.Math.toDegrees(cartographic.latitude);
                                const alt = cartographic.height;

                                // 显示点击标记
                                showClickMarker(movement.position);

                                if (bridge) {
                                    bridge.location_selected(lat, lng, alt);
                                }
                            }
                        }
                    }, Cesium.ScreenSpaceEventType.LEFT_CLICK);

                    // 添加鼠标移动处理程序用于坐标显示
                    viewer.screenSpaceEventHandler.setInputAction(function(movement) {
                        const ray = viewer.camera.getPickRay(movement.endPosition);
                        const cartesian = viewer.scene.globe.pick(ray, viewer.scene);

                        if (cartesian) {
                            const cartographic = Cesium.Cartographic.fromCartesian(cartesian);
                            const lng = Cesium.Math.toDegrees(cartographic.longitude).toFixed(4);
                            const lat = Cesium.Math.toDegrees(cartographic.latitude).toFixed(4);

                            if (bridge) {
                                bridge.update_coordinates(lat, lng);
                            }
                        }
                    }, Cesium.ScreenSpaceEventType.MOUSE_MOVE);
                }

                function setHomeView() {
                    try {
                        // 直接调用Cesium的默认HomeButton功能
                        if (viewer.homeButton && viewer.homeButton.viewModel.command.canExecute) {
                            viewer.homeButton.viewModel.command();
                            console.log("Home view activated - Using Cesium default HomeButton");
                        } else {
                            // 备用方案：使用Cesium的默认home视图参数
                            viewer.camera.flyTo({
                                destination: Cesium.Cartesian3.fromRadians(
                                    -1.3197004795898053,  // 默认经度（弧度）
                                    0.6988582109,         // 默认纬度（弧度） 
                                    15000000              // 默认高度15000km
                                ),
                                orientation: {
                                    heading: 0.0,
                                    pitch: -Cesium.Math.PI_OVER_TWO * 0.5, // -45度俯视角
                                    roll: 0.0
                                },
                                duration: 1.5
                            });
                        }
                    } catch (error) {
                        console.error("Error setting home view:", error);
                    }
                }

                // 显示点击标记
                function showClickMarker(position) {
                    clickMarker.style.display = 'block';
                    clickMarker.style.left = position.x + 'px';
                    clickMarker.style.top = position.y + 'px';

                    // 2秒后隐藏标记 - 只隐藏点击标记，不影响添加的目标点
                    setTimeout(function() {
                        clickMarker.style.display = 'none';
                    }, 2000);
                }

                function addTarget(target) {
                    try {
                        // 检查是否已存在这个目标
                        if (targets[target.id]) {
                            console.log(`Target ${target.id} already exists, updating...`);
                            // 如果存在，先移除
                            viewer.entities.removeById(target.id);
                        }

                        // 将目标标记为永久性 - 避免被清除
                        target.persistent = true;

                        // 创建一个更小的、适合缩放的目标实体
                        const targetEntity = viewer.entities.add({
                            id: target.id,
                            name: target.name,
                            position: Cesium.Cartesian3.fromDegrees(target.lng, target.lat, target.alt || 0),
                            point: {
                                pixelSize: 8, // 减小点的大小
                                color: Cesium.Color.RED,
                                outlineColor: Cesium.Color.WHITE,
                                outlineWidth: 1,
                                heightReference: Cesium.HeightReference.CLAMP_TO_GROUND,
                                disableDepthTestDistance: Number.POSITIVE_INFINITY,
                                // 添加缩放控制 - 使点随缩放变化
                                scaleByDistance: new Cesium.NearFarScalar(1.0e2, 1.5, 1.0e7, 0.5)
                            },
                            label: {
                                text: target.name,
                                font: '12px sans-serif', // 减小字体
                                style: Cesium.LabelStyle.FILL_AND_OUTLINE,
                                outlineWidth: 1,
                                verticalOrigin: Cesium.VerticalOrigin.BOTTOM,
                                pixelOffset: new Cesium.Cartesian2(0, -10),
                                heightReference: Cesium.HeightReference.CLAMP_TO_GROUND,
                                disableDepthTestDistance: Number.POSITIVE_INFINITY,
                                // 添加标签缩放控制
                                scaleByDistance: new Cesium.NearFarScalar(1.0e2, 1.0, 1.0e7, 0.0),
                                translucencyByDistance: new Cesium.NearFarScalar(1.0e4, 1.0, 1.0e7, 0.0),
                                showBackground: true,
                                backgroundColor: new Cesium.Color(0.165, 0.165, 0.165, 0.7),
                                backgroundPadding: new Cesium.Cartesian2(5, 3)
                            },
                            // 使用更小、可缩放的图标
                            billboard: {
                                image: createTargetImage(),
                                width: 16, // 减小图标尺寸
                                height: 16,
                                heightReference: Cesium.HeightReference.CLAMP_TO_GROUND,
                                disableDepthTestDistance: Number.POSITIVE_INFINITY,
                                verticalOrigin: Cesium.VerticalOrigin.CENTER,
                                horizontalOrigin: Cesium.HorizontalOrigin.CENTER,
                                // 添加图标缩放控制
                                scaleByDistance: new Cesium.NearFarScalar(1.0e2, 1.0, 1.0e7, 0.3),
                                translucencyByDistance: new Cesium.NearFarScalar(1.0e5, 1.0, 1.0e7, 0.5)
                            }
                        });

                        // 保存目标引用
                        targets[target.id] = {
                            data: target,
                            entity: targetEntity
                        };

                        // 手动更新地图并强制渲染
                        viewer.scene.requestRender();

                        console.log(`Successfully added target ${target.id}`);
                        return true;
                    } catch (error) {
                        console.error("Error adding target:", error);
                        return false;
                    }
                }

                function createTargetImage() {
                    const canvas = document.createElement('canvas');
                    canvas.width = 16;
                    canvas.height = 16;
                    const ctx = canvas.getContext('2d');

                    // 清除背景
                    ctx.clearRect(0, 0, 16, 16);

                    // 外圈 - 更小的白色圆圈
                    ctx.beginPath();
                    ctx.arc(8, 8, 7, 0, 2 * Math.PI);
                    ctx.strokeStyle = 'white';
                    ctx.lineWidth = 1.5;
                    ctx.stroke();

                    // 内圈 - 小红点
                    ctx.beginPath();
                    ctx.arc(8, 8, 4, 0, 2 * Math.PI);
                    ctx.fillStyle = 'red';
                    ctx.fill();

                    // 十字线 - 更细的十字
                    ctx.beginPath();
                    ctx.moveTo(8, 3);
                    ctx.lineTo(8, 13);
                    ctx.moveTo(3, 8);
                    ctx.lineTo(13, 8);
                    ctx.strokeStyle = 'white';
                    ctx.lineWidth = 1;
                    ctx.stroke();

                    return canvas.toDataURL();
                }

                // 修改清除目标点函数 - 添加参数控制是否清除所有
                function clearTargets(clearAll = false) {
                    try {
                        console.log("Clearing targets, clearAll:", clearAll);
                        // 获取所有目标实体ID
                        const targetIds = Object.keys(targets);

                        // 删除目标
                        for (const id of targetIds) {
                            // 如果clearAll为true，或者目标不是永久性的，则删除
                            if (clearAll || !targets[id].data.persistent) {
                                try {
                                    viewer.entities.removeById(id);
                                    delete targets[id];
                                    console.log(`Removed target ${id}`);
                                } catch (e) {
                                    console.error(`Error removing target ${id}:`, e);
                                }
                            } else {
                                console.log(`Keeping persistent target ${id}`);
                            }
                        }

                        // 强制渲染
                        viewer.scene.requestRender();
                        console.log("Targets cleared, remaining:", Object.keys(targets).length);
                        return true;
                    } catch (error) {
                        console.error("Error clearing targets:", error);
                        return false;
                    }
                }

                // 显示点击标记 - 仅显示临时点击效果，不影响目标点
                function showClickMarker(position) {
                    // 获取点击标记元素
                    const clickMarker = document.getElementById('clickMarker');
                    if (clickMarker) {
                        clickMarker.style.display = 'block';
                        clickMarker.style.left = position.x + 'px';
                        clickMarker.style.top = position.y + 'px';

                        // 2秒后隐藏标记 - 只隐藏点击标记，不影响添加的目标点
                        setTimeout(function() {
                            clickMarker.style.display = 'none';
                        }, 2000);
                    }
                }

                // 强制更新所有目标点的可见性 - 在视图变化时调用
                function updateTargetsVisibility() {
                    for (const id in targets) {
                        try {
                            if (targets[id] && targets[id].entity) {
                                // 刷新实体以确保它们保持可见
                                const entity = targets[id].entity;
                                const position = entity.position.getValue(viewer.clock.currentTime);
                                if (position) {
                                    viewer.scene.requestRender();
                                }
                            }
                        } catch (e) {
                            console.error(`Error updating target ${id}:`, e);
                        }
                    }
                }

                // 添加相机变化事件监听器，确保目标点在视图变化时更新
                function setupCameraChangeListener() {
                    // 监听相机移动结束事件
                    viewer.camera.moveEnd.addEventListener(function() {
                        updateTargetsVisibility();
                    });

                    // 监听场景模式变化事件
                    viewer.scene.morphComplete.addEventListener(function() {
                        updateTargetsVisibility();
                    });
                }

                // 添加乐清湾区域
                // 添加乐清湾区域 - 修改版，使用观测点绘制多边形
                function addYueqingBayArea() {
                    try {
                        // 使用完整的预定义坐标集来准确表示乐清湾
                        // 这些坐标应该是从GIS数据或精确地图中获取的
                            const yueqingBayCoordinates = [
                            // 从乐清湾北部开始，顺时针绘制
                            // 北部起点（雁荡山脚下）
                            [121.05, 28.42],
                            [121.08, 28.41],
                            [121.11, 28.40],
                            [121.14, 28.39],
                            [121.17, 28.38],

                            // 东北部海岸线
                            [121.20, 28.37],
                            [121.23, 28.35],
                            [121.25, 28.33],
                            [121.27, 28.31],
                            [121.29, 28.29],

                            // 东部海岸线（乐清市区东侧）
                            [121.31, 28.27],
                            [121.32, 28.25],
                            [121.32, 28.23],
                            [121.32, 28.21],
                            [121.31, 28.19],

                            // 东南部（大荆湾）
                            [121.30, 28.17],
                            [121.28, 28.15],
                            [121.26, 28.13],
                            [121.24, 28.11],
                            [121.22, 28.10],

                            // 南部湾口（玉环方向）
                            [121.20, 28.09],
                            [121.17, 28.08],
                            [121.14, 28.08],
                            [121.11, 28.08],
                            [121.08, 28.09],

                            // 西南部海岸线
                            [121.05, 28.10],
                            [121.02, 28.12],
                            [120.99, 28.14],
                            [120.97, 28.16],
                            [120.95, 28.18],

                            // 西部海岸线（瓯江口东侧）
                            [120.94, 28.20],
                            [120.93, 28.22],
                            [120.93, 28.24],
                            [120.93, 28.26],
                            [120.94, 28.28],

                            // 西北部（温州方向）
                            [120.95, 28.30],
                            [120.96, 28.32],
                            [120.98, 28.34],
                            [121.00, 28.36],
                            [121.02, 28.38],

                            // 回到北部起点
                            [121.04, 28.40],
                            [121.05, 28.42]
                        ];

                        // 转换为Cesium位置坐标
                        const positions = yueqingBayCoordinates.map(coord =>
                            Cesium.Cartesian3.fromDegrees(coord[0], coord[1], 0)
                        );

                        // 计算乐清湾中心位置（用于标签）
                        let centerLat = 0, centerLng = 0;
                        yueqingBayCoordinates.forEach(coord => {
                            centerLng += coord[0];
                            centerLat += coord[1];
                        });
                        centerLng /= yueqingBayCoordinates.length;
                        centerLat /= yueqingBayCoordinates.length;

                        // 移除旧的区域（如果存在）
                        if (yueqingBayEntity) {
                            viewer.entities.remove(yueqingBayEntity);
                        }

                        // 创建改进的多边形 - 解决填充问题
                        yueqingBayEntity = viewer.entities.add({
                            name: 'YueqingBay',
                            polygon: {
                                hierarchy: new Cesium.PolygonHierarchy(positions),
                                // 降低透明度，使填充更明显
                                material: new Cesium.ColorMaterialProperty(
                                    Cesium.Color.fromCssColorString('#84b717').withAlpha(0.6)
                                ),
                                // 确保轮廓线可见
                                outline: true,
                                outlineColor: Cesium.Color.YELLOW,
                                outlineWidth: 3,
                                // 确保多边形贴合地面
                                height: 0,
                                // 强制贴地
                                heightReference: Cesium.HeightReference.CLAMP_TO_GROUND,
                                // 设置图元的渲染优先级
                                classificationType: Cesium.ClassificationType.TERRAIN,
                                // 确保多边形总是可见
                                zIndex: 10
                            },
                            label: {
                                text: '乐清湾',
                                font: '16px sans-serif',
                                style: Cesium.LabelStyle.FILL_AND_OUTLINE,
                                outlineWidth: 2,
                                verticalOrigin: Cesium.VerticalOrigin.BOTTOM,
                                pixelOffset: new Cesium.Cartesian2(0, -9),
                                fillColor: Cesium.Color.WHITE,
                                outlineColor: Cesium.Color.BLACK,
                                disableDepthTestDistance: Number.POSITIVE_INFINITY,
                                position: Cesium.Cartesian3.fromDegrees(centerLng, centerLat, 1000),
                                heightReference: Cesium.HeightReference.RELATIVE_TO_GROUND
                            }
                        });

                        // 强制重新渲染场景
                        viewer.scene.requestRender();

                        console.log("Improved Yueqing Bay area created successfully");

                        // 额外添加：强制刷新地形以确保多边形正确显示
                        setTimeout(() => {
                            viewer.scene.globe.depthTestAgainstTerrain = true;
                            viewer.scene.requestRender();
                        }, 500);

                        // 添加监测站
                        addMonitoringStations();
                    } catch (error) {
                        console.error("Error adding Yueqing Bay area:", error);
                        // 添加错误处理...
                    }
                }

                // 在乐清湾添加监测站
                function addMonitoringStations() {
                    // 添加创建监测站图标的函数
                    function createMonitoringStationIcon(quality) {
                        const canvas = document.createElement('canvas');
                        canvas.width = 32;
                        canvas.height = 32;
                        const ctx = canvas.getContext('2d');

                        // 清除背景
                        ctx.clearRect(0, 0, 32, 32);

                        // 绘制监测站建筑物图标
                        // 底座
                        ctx.fillStyle = '#555';
                        ctx.fillRect(10, 26, 12, 4);

                        // 主体建筑
                        ctx.fillStyle = '#888';
                        ctx.fillRect(12, 18, 8, 8);

                        // 屋顶
                        ctx.beginPath();
                        ctx.moveTo(10, 18);
                        ctx.lineTo(16, 12);
                        ctx.lineTo(22, 18);
                        ctx.closePath();
                        ctx.fillStyle = '#666';
                        ctx.fill();

                        // 天线
                        ctx.strokeStyle = '#333';
                        ctx.lineWidth = 1;
                        ctx.beginPath();
                        ctx.moveTo(16, 12);
                        ctx.lineTo(16, 8);
                        ctx.stroke();

                        // 信号波（根据质量显示不同颜色）
                        const signalColors = {
                            excellent: '#38a800',
                            good: '#96d310',
                            moderate: '#ffde33',
                            poor: '#ff9933',
                            bad: '#cc0033'
                        };

                        ctx.strokeStyle = signalColors[quality];
                        ctx.lineWidth = 2;

                        // 绘制信号波
                        ctx.beginPath();
                        ctx.arc(16, 8, 4, Math.PI * 1.2, Math.PI * 1.8);
                        ctx.stroke();

                        ctx.beginPath();
                        ctx.arc(16, 8, 7, Math.PI * 1.2, Math.PI * 1.8);
                        ctx.stroke();

                        return canvas.toDataURL();
                    }

                    try {
                        const stations = [
                            {id: 1, name: "七里港监测站", lat: 28.35, lng: 121.12, quality: "good"},
                            {id: 2, name: "清江监测站", lat: 28.32, lng: 121.08, quality: "excellent"},
                            {id: 3, name: "黄华监测站", lat: 28.28, lng: 121.15, quality: "moderate"},
                            {id: 4, name: "蒲岐监测站", lat: 28.23, lng: 121.20, quality: "good"},
                            {id: 5, name: "南塘监测站", lat: 28.18, lng: 121.25, quality: "good"},
                            {id: 6, name: "乐成监测站", lat: 28.15, lng: 121.15, quality: "moderate"},
                            {id: 7, name: "翁垟监测站", lat: 28.20, lng: 121.05, quality: "excellent"},
                            {id: 8, name: "白石监测站", lat: 28.38, lng: 121.18, quality: "good"},
                            {id: 9, name: "大荆监测站", lat: 28.10, lng: 121.10, quality: "poor"},
                            {id: 10, name: "芙蓉监测站", lat: 28.40, lng: 121.05, quality: "moderate"}
                        ];

                        stations.forEach(station => {
                            viewer.entities.add({
                                name: station.name,
                                position: Cesium.Cartesian3.fromDegrees(station.lng, station.lat, 10),
                                billboard: {
                                    image: createMonitoringStationIcon(station.quality),
                                    width: 32,
                                    height: 32,
                                    heightReference: Cesium.HeightReference.RELATIVE_TO_GROUND,
                                    disableDepthTestDistance: Number.POSITIVE_INFINITY,
                                    verticalOrigin: Cesium.VerticalOrigin.BOTTOM,
                                    scaleByDistance: new Cesium.NearFarScalar(1.0e3, 1.0, 1.0e5, 0.5)
                                },
                                label: {
                                    text: station.name,
                                    font: '12px sans-serif',
                                    style: Cesium.LabelStyle.FILL_AND_OUTLINE,
                                    outlineWidth: 2,
                                    fillColor: Cesium.Color.WHITE,
                                    outlineColor: Cesium.Color.BLACK,
                                    verticalOrigin: Cesium.VerticalOrigin.TOP,
                                    pixelOffset: new Cesium.Cartesian2(0, 5),
                                    heightReference: Cesium.HeightReference.RELATIVE_TO_GROUND,
                                    disableDepthTestDistance: Number.POSITIVE_INFINITY,
                                    scaleByDistance: new Cesium.NearFarScalar(1.0e3, 1.0, 1.0e5, 0.0)
                                }
                            });
                        });
                    } catch (error) {
                        console.error("Error adding monitoring stations:", error);
                    }
                }

                // 添加这个函数到JavaScript代码中
                function highlightTarget(targetId) {
                    if (targets[targetId]) {
                        // 如果存在目标，闪烁显示
                        const entity = viewer.entities.getById(targetId);
                        if (entity) {
                            // 保存原始样式
                            const originalColor = entity.point.color.getValue();
                            const originalSize = entity.point.pixelSize.getValue();

                            // 闪烁效果
                            let flashCount = 0;
                            function flash() {
                                if (flashCount >= 6) {
                                    // 恢复原始样式
                                    entity.point.color = originalColor;
                                    entity.point.pixelSize = originalSize;
                                    return;
                                }

                                if (flashCount % 2 === 0) {
                                    // 高亮
                                    entity.point.color = Cesium.Color.YELLOW;
                                    entity.point.pixelSize = originalSize * 1.5;
                                } else {
                                    // 恢复
                                    entity.point.color = originalColor;
                                    entity.point.pixelSize = originalSize;
                                }

                                flashCount++;
                                setTimeout(flash, 300);
                            }

                            // 开始闪烁
                            flash();

                            // 飞到目标位置
                            viewer.flyTo(entity, {
                                duration: 1.5,
                                offset: new Cesium.HeadingPitchRange(0, -Math.PI/4, 100000)
                            });
                        }
                    }

                    // 强制刷新
                    viewer.scene.requestRender();
                    return true;
                }


                // 设置乐清湾视图函数也需要调整
                function setYueqingBayView() {
                    try {
                        viewer.camera.flyTo({
                            destination: Cesium.Cartesian3.fromDegrees(121.15, 28.28, 80000), // 调整高度以获得更好的视角
                            orientation: {
                                heading: 0,
                                pitch: -Cesium.Math.PI_OVER_FOUR,
                                roll: 0
                            },
                            duration: 2,
                            complete: function() {
                                console.log("Yueqing Bay view set successfully");
                            }
                        });
                    } catch (error) {
                        console.error("Error setting Yueqing Bay view:", error);
                        // 尝试备用方法
                        try {
                            viewer.camera.setView({
                                destination: Cesium.Cartesian3.fromDegrees(121.15, 28.28, 80000)
                            });
                            viewer.scene.requestRender();
                        } catch (e) {
                            console.error("Failed to set Yueqing Bay view:", e);
                        }
                    }
                }

                function addSatellite(satellite) {
                    try {
                        // 更新加载状态
                        if (window.satellitesTotal && window.satellitesLoaded !== undefined) {
                            window.satellitesLoaded += 1;
                            const percent = Math.round((window.satellitesLoaded / window.satellitesTotal) * 100);
                            document.getElementById('loadingProgress').value = percent;
                            document.getElementById('loadingDetails').textContent = 
                                `加载卫星 (${window.satellitesLoaded}/${window.satellitesTotal}): ${satellite.name}`;
                        }

                        // Check if we already have this satellite
                        if (satellites[satellite.id]) {
                            console.log(`Satellite ${satellite.id} already exists, removing first...`);
                            removeSatellite(satellite.id);
                        }

                        // Calculate initial position
                        let initialPosition;
                        try {
                            initialPosition = calculateSatellitePosition(satellite, viewer.clock.currentTime);
                            console.log(`Successfully calculated position for ${satellite.id}`);
                        } catch (e) {
                            console.error(`Error calculating position for ${satellite.id}:`, e);
                            // 使用备用位置
                            initialPosition = Cesium.Cartesian3.fromDegrees(121.15, 28.28, satellite.orbit_height * 1000);
                        }

                        // 使用预加载的卫星模型图像
                        let satelliteImage;
                        if (satelliteModels[satellite.orbit_type]) {
                            satelliteImage = satelliteModels[satellite.orbit_type];
                        } else {
                            satelliteImage = createSatellite3DImage(satellite.orbit_type);
                        }

                        // 创建卫星实体，使用3D图像
                        const satEntity = viewer.entities.add({
                            name: satellite.name,
                            _satId: satellite.id,
                            position: initialPosition,
                            billboard: {
                                image: satelliteImage,
                                width: 128,
                                height: 128,
                                scale: 0.7, // 稍微缩小一点以适应视图
                                eyeOffset: new Cesium.Cartesian3(0, 0, 0), // 重要：确保卫星可以被地球遮挡
                                disableDepthTestDistance: 0, // 重要：启用深度测试，地球会遮挡背面的卫星
                                horizontalOrigin: Cesium.HorizontalOrigin.CENTER,
                                verticalOrigin: Cesium.VerticalOrigin.CENTER
                            },
                            label: {
                                text: satellite.name,
                                font: '14px sans-serif',
                                style: Cesium.LabelStyle.FILL_AND_OUTLINE,
                                outlineWidth: 2,
                                verticalOrigin: Cesium.VerticalOrigin.BOTTOM,
                                pixelOffset: new Cesium.Cartesian2(0, -64), // 调整位置避免与图像重叠
                                disableDepthTestDistance: 0, // 修改这里：启用深度测试，让标签在卫星被地球遮挡时消失
                                eyeOffset: new Cesium.Cartesian3(0, 0, -10) // 确保标签与卫星位置一致
                            }
                        });

                        // Calculate orbit path using the improved function
                        let orbitPositions;
                        try {
                            orbitPositions = calculateFullOrbit(satellite);
                            console.log(`Successfully calculated orbit for ${satellite.id} with ${orbitPositions.length} points`);
                        } catch (e) {
                            console.error(`Error calculating orbit for ${satellite.id}:`, e);
                            orbitPositions = [initialPosition]; // Fallback to a single point
                        }

                        // Create orbit path with better visibility
                        let orbitColor;
                        switch(satellite.orbit_type) {
                            case "LEO": orbitColor = Cesium.Color.BLUE.withAlpha(0.6); break;
                            case "MEO": orbitColor = Cesium.Color.GREEN.withAlpha(0.6); break;
                            case "GEO": orbitColor = Cesium.Color.RED.withAlpha(0.6); break;
                            case "HEO": orbitColor = Cesium.Color.PURPLE.withAlpha(0.6); break;
                            case "SSO": orbitColor = Cesium.Color.ORANGE.withAlpha(0.6); break;
                            default: orbitColor = Cesium.Color.WHITE.withAlpha(0.6);
                        }

                        const orbitPath = viewer.entities.add({
                            name: `${satellite.name} Orbit`,
                            polyline: {
                                positions: orbitPositions,
                                width: 2,
                                material: new Cesium.PolylineOutlineMaterialProperty({
                                    color: orbitColor,
                                    outlineWidth: 1,
                                    outlineColor: Cesium.Color.BLACK
                                }),
                                followSurface: false,
                                arcType: Cesium.ArcType.NONE // 确保轨道是直线段
                            }
                        });

                        // Add satellite footprint if not geostationary
                        let footprint = null;
                        if (satellite.orbit_height < 35000) {
                            try {
                                const footprintRadius = calculateFootprintRadius(satellite.orbit_height);
                                footprint = viewer.entities.add({
                                    name: `${satellite.name} Footprint`,
                                    position: new Cesium.CallbackProperty(function(time) {
                                        return calculateSatellitePosition(satellite, time);
                                    }, false),
                                    ellipse: {
                                        semiMajorAxis: footprintRadius,
                                        semiMinorAxis: footprintRadius,
                                        material: orbitColor.withAlpha(0.1),
                                        outline: true,
                                        outlineColor: orbitColor.withAlpha(0.5),
                                        outlineWidth: 1,
                                        heightReference: Cesium.HeightReference.NONE
                                    }
                                });
                            } catch (e) {
                                console.error(`Error creating footprint for ${satellite.id}:`, e);
                            }
                        }

                        // Store references
                        satellites[satellite.id] = {
                            data: satellite,
                            entity: satEntity,
                            path: orbitPath,
                            footprint: footprint,
                            orbitPositions: orbitPositions
                        };

                        // Store orbit path reference for flashing effect
                        orbitPaths[satellite.id] = orbitPath;

                        // Notify success
                        if (bridge) {
                            bridge.satellite_status_update(satellite.id, "success");
                        }

                        console.log(`Successfully added satellite ${satellite.id}`);
                        return satellite.id;
                    } catch (error) {
                        console.error("Error adding satellite:", error);
                        if (bridge) {
                            bridge.satellite_status_update(satellite.id || "unknown", "error");
                        }
                        return null;
                    }
                }

                // 改进的轨道闪烁函数
                function flashSatelliteOrbit(satelliteId) {
                    try {
                        console.log(`Attempting to flash orbit for satellite ${satelliteId}`);
                        
                        if (!orbitPaths || !orbitPaths[satelliteId]) {
                            console.warn(`Orbit path not found for satellite ${satelliteId}`);
                            return false;
                        }
                        
                        const orbitPath = orbitPaths[satelliteId];
                        if (!orbitPath.polyline) {
                            console.warn(`Polyline not found for satellite ${satelliteId}`);
                            return false;
                        }
                        
                        // 保存原始属性
                        const originalMaterial = orbitPath.polyline.material;
                        const originalWidth = orbitPath.polyline.width.getValue ? 
                            orbitPath.polyline.width.getValue() : orbitPath.polyline.width;
                        
                        // 闪烁参数
                        const flashDuration = 400; // 毫秒
                        const flashCount = 6;
                        let currentFlash = 0;
                        
                        function performFlash() {
                            try {
                                if (currentFlash >= flashCount) {
                                    // 恢复原始状态
                                    orbitPath.polyline.material = originalMaterial;
                                    orbitPath.polyline.width = originalWidth;
                                    viewer.scene.requestRender();
                                    console.log(`Orbit flash completed for satellite ${satelliteId}`);
                                    return;
                                }
                                
                                if (currentFlash % 2 === 0) {
                                    // 高亮状态
                                    orbitPath.polyline.material = Cesium.Color.YELLOW;
                                    orbitPath.polyline.width = 5;
                                } else {
                                    // 恢复状态
                                    orbitPath.polyline.material = originalMaterial;
                                    orbitPath.polyline.width = originalWidth;
                                }
                                
                                viewer.scene.requestRender();
                                currentFlash++;
                                
                                // 继续闪烁
                                setTimeout(performFlash, flashDuration);
                                
                            } catch (error) {
                                console.error(`Error during flash animation: ${error}`);
                                // 尝试恢复原始状态
                                try {
                                    orbitPath.polyline.material = originalMaterial;
                                    orbitPath.polyline.width = originalWidth;
                                } catch (e) {
                                    console.error(`Failed to restore orbit appearance: ${e}`);
                                }
                            }
                        }
                        
                        // 开始闪烁动画
                        performFlash();
                        return true;
                        
                    } catch (error) {
                        console.error(`Error in flashSatelliteOrbit: ${error}`);
                        return false;
                    }
                }

                // 更新所有卫星位置
                function updateAllSatellitePositions() {
                    const now = viewer.clock.currentTime;
                    for (const id in satellites) {
                        const sat = satellites[id];
                        if (sat.entity) {
                            const newPosition = calculateSatellitePosition(sat.data, now);
                            sat.entity.position = newPosition;
                            if (sat.footprint) {
                                sat.footprint.position = newPosition;
                            }
                        }
                    }
                    viewer.scene.requestRender();
                }

                // 改进calculateSatellitePosition函数，增加容错性
                function calculateSatellitePosition(satellite, time) {
                    try {
                        // 当前时间（秒）
                        const now = Cesium.JulianDate.toDate(time).getTime() / 1000;

                        // 轨道参数
                        const semiMajorAxis = (6371 + satellite.orbit_height) * 1000; // 米
                        const inclination = Cesium.Math.toRadians(satellite.inclination);

                        // 计算轨道周期
                        const period = 2 * Math.PI * Math.sqrt(Math.pow(semiMajorAxis, 3) / 3.986004418e14);
                        const angle = (now % period) / period * 2 * Math.PI;

                        // 乐清湾位置（用于轨道优化）
                        const yueqingLat = 28.28;
                        const yueqingLon = 121.15;
                        const yueqingLatRad = Cesium.Math.toRadians(yueqingLat);
                        const yueqingLonRad = Cesium.Math.toRadians(yueqingLon);

                        // 确定升交点以优化乐清湾覆盖
                        // 对于地球静止卫星，定位在经度上
                        let ascNode;
                        if (satellite.orbit_height > 35000) { // 地球静止
                            ascNode = yueqingLonRad;
                        } else if (satellite.inclination >= Math.abs(yueqingLat)) {
                            // 对于可以覆盖乐清湾纬度的卫星
                            // 升交点经过乐清湾
                            let idVariation = 0.1; // 默认变化
                            if (satellite.id && satellite.id.length > 0) {
                                // 如果ID存在，基于ID的小变化
                                idVariation = (satellite.id.charCodeAt(0) % 10) * 0.1;
                            }
                            ascNode = yueqingLonRad - Math.PI/4 + idVariation;
                        } else {
                            // 对于倾角不足以直接经过乐清湾的卫星
                            // 我们将它们定位为最接近
                            ascNode = yueqingLonRad;
                        }

                        // 计算近地点辐角
                        // 对于高倾角轨道，我们优化乐清湾
                        let argPerigee;
                        if (satellite.inclination > 80) {
                            argPerigee = Math.PI/2 - yueqingLatRad; // 在乐清湾纬度附近定位近地点
                        } else {
                            // 对于其他轨道，使用基于卫星ID的变化以确保多样性
                            if (satellite.id && satellite.id.length > 0) {
                                // 如果ID存在，基于ID的变化
                                argPerigee = (satellite.id.charCodeAt(satellite.id.length-1) % 628) / 100; // 0 到 2π
                            } else {
                                // 默认值
                                argPerigee = 1.0;
                            }
                        }

                        // 为非圆形轨道添加偏心率
                        let eccentricity = 0.001; // 默认偏心率
                        if (satellite.id && satellite.id.length > 1) {
                            // 如果ID存在，基于ID的变化
                            eccentricity = 0.001 + (satellite.id.charCodeAt(1) % 100) / 10000; // 小偏心率
                        }

                        // 计算轨道平面中的卫星位置
                        const r = semiMajorAxis * (1 - eccentricity * eccentricity) / (1 + eccentricity * Math.cos(angle));
                        let x = r * Math.cos(angle);
                        let y = r * Math.sin(angle);
                        let z = 0;

                        // 应用倾角
                        const y1 = y * Math.cos(inclination);
                        const z1 = y * Math.sin(inclination);
                        y = y1;
                        z = z1;

                        // 应用升交点
                        const x2 = x * Math.cos(ascNode) - y * Math.sin(ascNode);
                        const y2 = x * Math.sin(ascNode) + y * Math.cos(ascNode);
                        x = x2;
                        y = y2;

                        // 应用近地点辐角
                        const x3 = x * Math.cos(argPerigee) - z * Math.sin(argPerigee);
                        const z3 = x * Math.sin(argPerigee) + z * Math.cos(argPerigee);
                        x = x3;
                        z = z3;

                        return new Cesium.Cartesian3(x, y, z);
                    } catch (error) {
                        console.error("Error calculating satellite position:", error);
                        // 返回默认位置作为备用
                        return Cesium.Cartesian3.fromDegrees(121.15, 28.28, (satellite.orbit_height || 500) * 1000);
                    }
                }

                // 改进calculateFullOrbit函数，增加容错性
                function calculateFullOrbit(satellite) {
                    try {
                        const positions = [];
                        const steps = 360;  // 1度步进

                        // 基本轨道参数
                        const semiMajorAxis = (6371 + satellite.orbit_height) * 1000;
                        const inclination = Cesium.Math.toRadians(satellite.inclination);

                        // 乐清湾位置（用于轨道优化）
                        const yueqingLat = 28.28;
                        const yueqingLon = 121.15;
                        const yueqingLatRad = Cesium.Math.toRadians(yueqingLat);
                        const yueqingLonRad = Cesium.Math.toRadians(yueqingLon);

                        // 确定升交点以优化乐清湾覆盖
                        let ascNode;
                        if (satellite.orbit_height > 35000) { // 地球静止
                            ascNode = yueqingLonRad;
                        } else if (satellite.inclination >= Math.abs(yueqingLat)) {
                            // 升交点优化为乐清湾
                            let idVariation = 0.1; // 默认变化
                            if (satellite.id && satellite.id.length > 0) {
                                idVariation = (satellite.id.charCodeAt(0) % 10) * 0.1;
                            }
                            ascNode = yueqingLonRad - Math.PI/4 + idVariation;
                        } else {
                            ascNode = yueqingLonRad;
                        }

                        // 计算近地点辐角 - 优化乐清湾
                        let argPerigee;
                        if (satellite.inclination > 80) {
                            argPerigee = Math.PI/2 - yueqingLatRad;
                        } else {
                            if (satellite.id && satellite.id.length > 0) {
                                argPerigee = (satellite.id.charCodeAt(satellite.id.length-1) % 628) / 100;
                            } else {
                                argPerigee = 1.0; // 默认值
                            }
                        }

                        // 为非圆形轨道添加偏心率
                        let eccentricity = 0.001; // 默认偏心率
                        if (satellite.id && satellite.id.length > 1) {
                            eccentricity = 0.001 + (satellite.id.charCodeAt(1) % 100) / 10000;
                        }

                        for (let i = 0; i < steps; i++) {
                            const angle = i * (2 * Math.PI / steps);

                            // 使用偏心率计算轨道平面中的位置
                            const r = semiMajorAxis * (1 - eccentricity * eccentricity) / (1 + eccentricity * Math.cos(angle));
                            let x = r * Math.cos(angle);
                            let y = r * Math.sin(angle);
                            let z = 0;

                            // 应用倾角
                            const y1 = y * Math.cos(inclination);
                            const z1 = y * Math.sin(inclination);
                            y = y1;
                            z = z1;

                            // 应用升交点
                            const x2 = x * Math.cos(ascNode) - y * Math.sin(ascNode);
                            const y2 = x * Math.sin(ascNode) + y * Math.cos(ascNode);
                            x = x2;
                            y = y2;

                            // 应用近地点辐角
                            const x3 = x * Math.cos(argPerigee) - z * Math.sin(argPerigee);
                            const z3 = x * Math.sin(argPerigee) + z * Math.cos(argPerigee);
                            x = x3;
                            z = z3;

                            positions.push(new Cesium.Cartesian3(x, y, z));
                        }
                        positions.push(positions[0]); // 添加首点以闭合轨道
                        return positions;
                    } catch (error) {
                        console.error("Error calculating full orbit:", error);
                        // 返回简化轨道作为备用
                        const fallbackPosition = Cesium.Cartesian3.fromDegrees(121.15, 28.28, (satellite.orbit_height || 500) * 1000);
                        return [fallbackPosition];
                    }
                }

                // 保留计算卫星覆盖半径的功能
                function calculateFootprintRadius(altitudeKm) {
                    // 简单公式：可视地平线 = sqrt(2*R*h + h^2)，其中 R=地球半径，h=卫星高度
                    const earthRadius = 6371000; // 米
                    const altitudeM = altitudeKm * 1000;
                    return Math.sqrt(2 * earthRadius * altitudeM + Math.pow(altitudeM, 2));
                }

                // 更新所有卫星位置
                function updateAllSatellitePositions() {
                    const now = viewer.clock.currentTime;
                    for (const id in satellites) {
                        const sat = satellites[id];
                        if (sat.entity) {
                            const newPosition = calculateSatellitePosition(sat.data, now);
                            sat.entity.position = newPosition;
                            if (sat.footprint) {
                                sat.footprint.position = newPosition;
                            }
                        }
                    }
                    viewer.scene.requestRender();
                }

                // 轨道闪烁效果
                function flashSatelliteOrbit(satelliteId) {
                    if (orbitPaths[satelliteId] && orbitPaths[satelliteId].polyline) {
                        // 保存原始颜色
                        const originalMaterial = orbitPaths[satelliteId].polyline.material;

                        // 闪烁次数
                        const flashCount = 5;
                        let currentFlash = 0;

                        // 执行闪烁
                        function performFlash() {
                            if (currentFlash >= flashCount * 2) {
                                // 恢复原始颜色
                                orbitPaths[satelliteId].polyline.material = originalMaterial;
                                return;
                            }

                            if (currentFlash % 2 === 0) {
                                // 设置闪烁颜色
                                orbitPaths[satelliteId].polyline.material = Cesium.Color.YELLOW;
                                orbitPaths[satelliteId].polyline.width = 4;
                            } else {
                                // 恢复原始颜色
                                orbitPaths[satelliteId].polyline.material = originalMaterial;
                                orbitPaths[satelliteId].polyline.width = 2;
                            }

                            currentFlash++;
                            setTimeout(performFlash, 300);
                        }

                        // 开始闪烁
                        performFlash();
                    }
                }

                // 修改setSimulationTime函数确保它正确更新Cesium时钟
                function setSimulationTime(timeString) {
                    try {
                        const date = new Date(timeString);
                        const julianDate = Cesium.JulianDate.fromDate(date);

                        // 设置Cesium时钟时间
                        viewer.clock.currentTime = julianDate;

                        // 确保动画在运行
                        if (!viewer.clock.shouldAnimate) {
                            viewer.clock.shouldAnimate = true;
                        }

                        // 更新UI显示
                        document.getElementById('simulationTime').textContent = timeString;

                        // 强制更新所有卫星位置
                        updateAllSatellitePositions();

                        console.log("Simulation time set to:", timeString);
                    } catch (error) {
                        console.error("Error setting simulation time:", error);
                    }
                }

                function toggleSimulation(running) {
                    try {
                        if (running) {
                            // 启动仿真
                            viewer.clock.shouldAnimate = true;
                            console.log("Simulation started");
                        } else {
                            // 暂停仿真，但不重置时间
                            viewer.clock.shouldAnimate = false;
                            console.log("Simulation paused");
                        }

                        // 强制更新UI
                        document.getElementById('simulationStatus').textContent = 
                            running ? "运行中" : "已暂停";

                        return true;
                    } catch (error) {
                        console.error("Error toggling simulation:", error);
                        return false;
                    }
                }

                // 在添加所有卫星后，将视图调整到显示所有卫星
                function showAllSatellites() {
                    try {
                        if (Object.keys(satellites).length > 0) {
                            // 修改：使用与全球视图一致的参数
                            viewer.camera.flyTo({
                                destination: Cesium.Cartesian3.fromDegrees(0, 0, 15000000), // 使用相同的合理高度
                                orientation: {
                                    heading: 0,
                                    pitch: -Cesium.Math.PI_OVER_TWO * 0.2, // 使用相同的俯视角
                                    roll: 0
                                },
                                duration: 2,
                                complete: function() {
                                    console.log("All satellites view set - Global view");
                                }
                            });
                        }
                    } catch (error) {
                        console.error("Error showing all satellites:", error);
                    }
                }

                // 添加其他必要的函数
                function removeSatellite(satelliteId) {
                    try {
                        if (satellites[satelliteId]) {
                            // 移除卫星实体
                            if (satellites[satelliteId].entity) {
                                viewer.entities.remove(satellites[satelliteId].entity);
                            }
                            // 移除轨道路径
                            if (satellites[satelliteId].path) {
                                viewer.entities.remove(satellites[satelliteId].path);
                            }
                            // 移除覆盖范围
                            if (satellites[satelliteId].footprint) {
                                viewer.entities.remove(satellites[satelliteId].footprint);
                            }
                            // 从对象中删除
                            delete satellites[satelliteId];
                            delete orbitPaths[satelliteId];

                            console.log(`Satellite ${satelliteId} removed successfully`);
                            return true;
                        }
                        return false;
                    } catch (error) {
                        console.error(`Error removing satellite ${satelliteId}:`, error);
                        return false;
                    }
                }

                function trackSatellite(satelliteId) {
                    try {
                        if (satellites[satelliteId] && satellites[satelliteId].entity) {
                            viewer.trackedEntity = satellites[satelliteId].entity;
                            console.log(`Now tracking satellite ${satelliteId}`);
                            return true;
                        }
                        return false;
                    } catch (error) {
                        console.error(`Error tracking satellite ${satelliteId}:`, error);
                        return false;
                    }
                }

                function stopTracking() {
                    viewer.trackedEntity = undefined;
                }

                function setSimulationSpeed(speed) {
                    try {
                        viewer.clock.multiplier = speed;
                        console.log(`Simulation speed set to ${speed}x`);
                        return true;
                    } catch (error) {
                        console.error("Error setting simulation speed:", error);
                        return false;
                    }
                }

                function resetSimulation() {
                    try {
                        viewer.clock.currentTime = viewer.clock.startTime;
                        viewer.clock.shouldAnimate = false;
                        console.log("Simulation reset");
                        return true;
                    } catch (error) {
                        console.error("Error resetting simulation:", error);
                        return false;
                    }
                }

                function onSatelliteClicked(satelliteId) {
                    if (bridge) {
                        bridge.satellite_status_update(satelliteId, "selected");
                    }
                }

                function showSelectionPoint(cartesian) {
                    // 可以在这里添加视觉反馈
                }

                function showWaterQuality(lat, lng, data) {
                    // 在地图上显示水质数据的可视化
                    console.log("Showing water quality data at", lat, lng, data);
                }

                function visualizeSchedule(scheduleData) {
                    // 可视化调度计划
                    console.log("Visualizing schedule:", scheduleData);
                }

                function adjustSatelliteOrbit(satelliteId, adjustment) {
                    // 调整卫星轨道
                    console.log("Adjusting orbit for satellite", satelliteId, adjustment);
                }

                function clearAllSatellites() {
                    try {
                        // 清除所有卫星
                        for (const id in satellites) {
                            removeSatellite(id);
                        }
                        console.log("All satellites cleared");
                        return true;
                    } catch (error) {
                        console.error("Error clearing all satellites:", error);
                        return false;
                    }
                }

                // 导出函数供 Qt 使用
                window.addSatellite = addSatellite;
                window.removeSatellite = removeSatellite;
                window.clearAllSatellites = clearAllSatellites;
                window.addTarget = addTarget;
                window.clearTargets = clearTargets;
                window.highlightTarget = highlightTarget;
                window.showWaterQuality = showWaterQuality;
                window.setHomeView = setHomeView;
                window.setYueqingBayView = setYueqingBayView;
                window.trackSatellite = trackSatellite;
                window.stopTracking = stopTracking;
                window.setSimulationSpeed = setSimulationSpeed;
                window.setSimulationTime = setSimulationTime;
                window.toggleSimulation = toggleSimulation;
                window.resetSimulation = resetSimulation;
                window.visualizeSchedule = visualizeSchedule;
                window.adjustSatelliteOrbit = adjustSatelliteOrbit;
                window.showAllSatellites = showAllSatellites;
                window.flashSatelliteOrbit = flashSatelliteOrbit;
            </script>
        </body>
        </html>
        """

        # 创建临时目录
        temp_dir = Path('temp')
        temp_dir.mkdir(exist_ok=True)

        # 将 HTML 写入文件
        map_path = temp_dir / 'cesium_globe.html'
        with open(map_path, 'w', encoding='utf-8') as f:
            f.write(cesium_html)

        # 加载 HTML 文件
        self.cesium_view.load(QUrl.fromLocalFile(str(map_path.absolute())))

    def load_default_satellites(self):
        """加载真实的卫星数据，包括Landsat、MODIS、Sentinel-2和高分1号等"""
        # 定义实际的地球观测卫星
        default_satellites = [
            {
                "id": "landsat8",
                "name": "Landsat 8",
                "type": "地球观测卫星",
                "orbit_type": "LEO",
                "orbit_height": 705,  # 实际轨道高度(km)
                "inclination": 98.2,  # 太阳同步轨道
                "spatial_resolution": 30,  # 多光谱分辨率(m)
                "temporal_resolution": 16,  # 重访周期(天)
                "spectral_resolution": 9,  # 波段数
                "sensors": ["RGB", "NIR", "SWIR", "Thermal", "Panchromatic"],
                "coverage_quality": 85,
                "description": "NASA/USGS卫星，用于长期地球观测与监测"
            },
            {
                "id": "sentinel2",
                "name": "哨兵-2号",
                "type": "地球观测卫星",
                "orbit_type": "LEO",
                "orbit_height": 786,
                "inclination": 98.5,
                "spatial_resolution": 10,  # 最高分辨率(m)
                "temporal_resolution": 5,  # 两颗卫星组合后的重访周期(天)
                "spectral_resolution": 13,  # 波段数
                "sensors": ["RGB", "NIR", "红边", "SWIR"],
                "coverage_quality": 90,
                "description": "欧空局卫星，提供高分辨率光学图像用于土地和沿海监测"
            },
            {
                "id": "modis",
                "name": "MODIS (Terra/Aqua)",
                "type": "地球观测卫星",
                "orbit_type": "LEO",
                "orbit_height": 705,
                "inclination": 98.1,
                "spatial_resolution": 250,  # 最高分辨率(m)
                "temporal_resolution": 1,  # 重访周期(天)
                "spectral_resolution": 36,  # 波段数
                "sensors": ["RGB", "NIR", "SWIR", "Thermal", "多光谱"],
                "coverage_quality": 95,
                "description": "NASA卫星，提供每日全球观测数据，适合大范围环境监测"
            },
            {
                "id": "gf1",
                "name": "高分一号",
                "type": "地球观测卫星",
                "orbit_type": "LEO",
                "orbit_height": 645,
                "inclination": 98.0,
                "spatial_resolution": 2,  # 全色分辨率(m)
                "temporal_resolution": 4,  # 重访周期(天)
                "spectral_resolution": 4,  # 波段数
                "sensors": ["RGB", "NIR", "全色"],
                "coverage_quality": 85,
                "description": "中国高分辨率对地观测卫星，用于国土资源调查和环境监测"
            },
            {
                "id": "gf6",
                "name": "高分六号",
                "type": "地球观测卫星",
                "orbit_type": "LEO",
                "orbit_height": 645,
                "inclination": 98.0,
                "spatial_resolution": 2,  # 全色分辨率(m)
                "temporal_resolution": 5,  # 重访周期(天)
                "spectral_resolution": 8,  # 波段数
                "sensors": ["RGB", "NIR", "红边", "黄边"],
                "coverage_quality": 88,
                "description": "中国农业资源监测卫星，特别适合农业和环境监测"
            },
            {
                "id": "gf7",
                "name": "高分七号",
                "type": "地球观测卫星",
                "orbit_type": "LEO",
                "orbit_height": 500,
                "inclination": 97.5,
                "spatial_resolution": 0.8,  # 全色分辨率(m)
                "temporal_resolution": 3,  # 重访周期(天)
                "spectral_resolution": 5,  # 波段数
                "sensors": ["高分辨率光学", "全色"],
                "coverage_quality": 92,
                "description": "中国高分辨率对地观测卫星，具有亚米级光学成像能力"
            },
            {
                "id": "hy1c",
                "name": "海洋一号C",
                "type": "海洋监测卫星",
                "orbit_type": "LEO",
                "orbit_height": 798,
                "inclination": 98.6,
                "spatial_resolution": 50,
                "temporal_resolution": 3,
                "spectral_resolution": 10,
                "sensors": ["RGB", "NIR", "SWIR", "Thermal", "海洋色彩"],
                "coverage_quality": 88,
                "description": "中国海洋水色监测卫星，用于海洋环境监测和海洋资源调查"
            },
            {
                "id": "hy2b",
                "name": "海洋二号B",
                "type": "海洋监测卫星",
                "orbit_type": "LEO",
                "orbit_height": 971,
                "inclination": 99.3,
                "spatial_resolution": 25,  # 雷达测高分辨率
                "temporal_resolution": 14,
                "spectral_resolution": 4,
                "sensors": ["雷达测高计", "微波辐射计", "微波散射计"],
                "coverage_quality": 85,
                "description": "中国卫星，用于海面风场、浪高、海面高度等海洋动力环境要素探测"
            }
        ]

        # 添加温州真实过境时间数据
        # 注意：这些时间是模拟的，真实过境时间需要从卫星轨道预报数据获取
        wenzhou_passes = {
            "landsat8": [
                {"date": "2025-04-26", "time": "10:24:00"},
                {"date": "2025-05-12", "time": "10:24:00"},
                {"date": "2025-05-28", "time": "10:24:00"},
            ],
            "sentinel2": [
                {"date": "2025-04-25", "time": "11:05:00"},
                {"date": "2025-04-30", "time": "11:05:00"},
                {"date": "2025-05-05", "time": "11:05:00"},
            ],
            "modis": [
                {"date": "2025-04-25", "time": "13:30:00"},
                {"date": "2025-04-26", "time": "13:30:00"},
                {"date": "2025-04-27", "time": "13:30:00"},
            ],
            "gf1": [
                {"date": "2025-04-27", "time": "09:15:00"},
                {"date": "2025-05-01", "time": "09:15:00"},
                {"date": "2025-05-05", "time": "09:15:00"},
            ],
            "gf6": [
                {"date": "2025-04-28", "time": "10:40:00"},
                {"date": "2025-05-03", "time": "10:40:00"},
                {"date": "2025-05-08", "time": "10:40:00"},
            ],
            "gf7": [
                {"date": "2025-04-29", "time": "08:50:00"},
                {"date": "2025-05-02", "time": "08:50:00"},
                {"date": "2025-05-05", "time": "08:50:00"},
            ],
            "hy1c": [
                {"date": "2025-04-26", "time": "12:10:00"},
                {"date": "2025-04-29", "time": "12:10:00"},
                {"date": "2025-05-02", "time": "12:10:00"},
            ],
            "hy2b": [
                {"date": "2025-04-30", "time": "14:20:00"},
                {"date": "2025-05-14", "time": "14:20:00"},
                {"date": "2025-05-28", "time": "14:20:00"},
            ]
        }

        # 将过境时间数据添加到卫星数据中
        for sat in default_satellites:
            if sat["id"] in wenzhou_passes:
                sat["wenzhou_passes"] = wenzhou_passes[sat["id"]]

            # 设置进度跟踪
        self.total_satellites = len(default_satellites)
        self.loaded_satellites = 0

        # 通知JavaScript总数
        self.cesium_view.page().runJavaScript(f"window.satellitesTotal = {self.total_satellites};")

        # 分批加载卫星，避免一次性加载过多
        BATCH_SIZE = 2  # 每批加载的卫星数量
        for i in range(0, len(default_satellites), BATCH_SIZE):
            batch = default_satellites[i:i + BATCH_SIZE]
            # 每批之间延迟2秒
            QTimer.singleShot(2000 * (i // BATCH_SIZE),
                              lambda satellites=batch: self._load_satellite_batch(satellites))

    # Add this new method to SatelliteSchedulingTab class
    def _add_satellite_to_display(self, sat_data):
        """Add a single satellite to the display with proper handling"""
        try:
            # 清理数据以确保可以JSON序列化
            cleaned_sat_data = self._clean_satellite_data_for_json(sat_data)

            # Add to internal list（保留原始数据）
            self.satellites.append(sat_data)

            # Add to table
            row = self.satellite_table.rowCount()
            self.satellite_table.insertRow(row)
            self.satellite_table.setItem(row, 0, QTableWidgetItem(sat_data["name"]))
            self.satellite_table.setItem(row, 1, QTableWidgetItem(sat_data["type"]))
            self.satellite_table.setItem(row, 2, QTableWidgetItem(f"{sat_data['spatial_resolution']} m"))

            # Add to 3D map with cleaned data
            js_code = f"""
            try {{
                console.log('Adding satellite: {cleaned_sat_data["name"]}');
                addSatellite({json.dumps(cleaned_sat_data)});
            }} catch(e) {{
                console.error('Error adding satellite: ' + e.message);
            }}
            """
            self.cesium_view.page().runJavaScript(js_code)

            # Update loading status
            self.loaded_satellites += 1
            if self.loaded_satellites == self.total_satellites:
                # After all satellites are loaded, ensure they're visible
                QTimer.singleShot(1000, lambda: self.cesium_view.page().runJavaScript("showAllSatellites();"))

        except Exception as e:
            logger.error(f"Error adding satellite {sat_data.get('name', 'unknown')}: {str(e)}")

    def add_satellite(self):
        """Open dialog to add a new satellite"""
        dialog = AddSatelliteDialog(self)
        if dialog.exec_():
            # Get satellite data
            sat_data = dialog.get_satellite_data()

            # Add to internal list
            self.satellites.append(sat_data)

            # Add to table
            row = self.satellite_table.rowCount()
            self.satellite_table.insertRow(row)
            self.satellite_table.setItem(row, 0, QTableWidgetItem(sat_data["name"]))
            self.satellite_table.setItem(row, 1, QTableWidgetItem(sat_data["type"]))
            self.satellite_table.setItem(row, 2, QTableWidgetItem(f"{sat_data['spatial_resolution']} m"))

            # Add to 3D map
            cleaned_data = self._clean_satellite_data_for_json(sat_data)
            self.cesium_view.page().runJavaScript(
                f"addSatellite({json.dumps(cleaned_data)});"
            )

            # 更新状态栏
            self.updateStatusCounts()

    def remove_satellite(self):
        """Remove the selected satellite"""
        selected_rows = self.satellite_table.selectedIndexes()
        if not selected_rows:
            return

        row = selected_rows[0].row()
        satellite_id = self.satellites[row]["id"]
        satellite_name = self.satellites[row]["name"]

        # Remove from 3D map
        self.cesium_view.page().runJavaScript(
            f"removeSatellite('{satellite_id}');"
        )

        # Remove from internal list
        del self.satellites[row]

        # Remove from table
        self.satellite_table.removeRow(row)

        # Disable buttons if no selection
        self.remove_sat_button.setEnabled(False)
        self.details_button.setEnabled(False)
        self.track_sat_button.setEnabled(False)
        self.adjust_orbit_button.setEnabled(False)

        # 更新状态栏
        self.updateStatusCounts()

    def show_satellite_details(self):
        """Show details for the selected satellite"""
        selected_rows = self.satellite_table.selectedIndexes()
        if not selected_rows:
            return

        row = selected_rows[0].row()
        satellite_data = self.satellites[row]

        dialog = SatelliteDetailsDialog(satellite_data, self)
        dialog.exec_()

    def on_satellite_selected(self):
        """Handle satellite selection in table"""
        selected_rows = self.satellite_table.selectedIndexes()
        if selected_rows:
            self.remove_sat_button.setEnabled(True)
            self.details_button.setEnabled(True)
            self.track_sat_button.setEnabled(True)

            row = selected_rows[0].row()
            self.selected_satellite = self.satellites[row]
        else:
            self.remove_sat_button.setEnabled(False)
            self.details_button.setEnabled(False)
            self.track_sat_button.setEnabled(False)
            self.selected_satellite = None

    def on_location_selected(self, lat, lng, alt):
        """处理从3D地图选择的位置"""
        try:
            # 添加到目标位置
            target_id = f"target_{len(self.target_locations)}"
            target_name = f"目标 {len(self.target_locations) + 1}"

            target = {
                "id": target_id,
                "name": target_name,
                "lat": lat,
                "lng": lng,
                "alt": alt
            }

            # 添加到内部列表
            self.target_locations.append(target)

            # 添加到表格
            row = self.target_table.rowCount()
            self.target_table.insertRow(row)
            self.target_table.setItem(row, 0, QTableWidgetItem(target_name))
            self.target_table.setItem(row, 1, QTableWidgetItem(f"{lat:.4f}, {lng:.4f}"))

            # 添加到3D地图 - 设置通知
            self.system_status.setText(f"系统状态: 正在添加目标点 {target_name}...")
            self.system_status.setStyleSheet(self.style_manager.get_widget_style('status_info'))

            # 使用JavaScript添加目标点并获取反馈
            self.cesium_view.page().runJavaScript(
                f"addTarget({json.dumps(target)});",
                lambda result: self.on_target_added(result, target_name)
            )

            # 强制更新地图
            self.cesium_view.page().runJavaScript("viewer.scene.requestRender();")
        except Exception as e:
            logger.error(f"添加目标点时出错: {str(e)}")
            self.system_status.setText("系统状态: 添加目标点失败")
            self.system_status.setStyleSheet(self.style_manager.get_widget_style('status_error'))

    def on_target_added(self, result, target_name):
        """处理目标添加的结果"""
        if result:
            self.system_status.setText(f"系统状态: 目标点 {target_name} 添加成功")
            self.system_status.setStyleSheet(self.style_manager.get_widget_style('status_success'))
        else:
            self.system_status.setText(f"系统状态: 目标点 {target_name} 添加失败")
            self.system_status.setStyleSheet(self.style_manager.get_widget_style('status_error'))

    def on_water_quality_query(self, lat, lng):
        """Handle water quality query from the 3D map"""
        self.status_label.setText(f"正在查询坐标 {lat:.4f}, {lng:.4f} 的水质数据...")

        # Generate simulated water quality data
        quality_data = self.generate_water_quality_data(lat, lng)

        # Update status
        self.status_label.setText(f"查询完成，显示坐标 {lat:.4f}, {lng:.4f} 的水质数据")
        self.last_update_label.setText(f"上次更新: {quality_data['timestamp']}")

        # Show results on map
        self.cesium_view.page().runJavaScript(
            f"showWaterQuality({lat}, {lng}, {json.dumps(quality_data)});"
        )

        # Show details dialog
        dialog = WaterQualityResultDialog(quality_data, (lat, lng), self)
        dialog.exec_()

    def generate_water_quality_data(self, lat, lng):
        """Generate simulated water quality data for a given location"""
        # Get current parameters selection
        selected_params = []
        for i in range(self.params_list.count()):
            if self.params_list.item(i).isSelected():
                param = self.params_list.item(i).text()
                selected_params.append(param.split('(')[0])  # Get name without unit

        # Get data source
        data_source = self.source_combo.currentText()

        # Select a random satellite for data source
        if self.satellites and data_source == "所有卫星":
            sat_idx = random.randint(0, len(self.satellites) - 1)
            satellite_name = self.satellites[sat_idx]["name"]
        else:
            satellite_name = "海洋一号C"  # Default

        # Generate simulated quality based on location (for demonstration)
        # Use distance from shore as a factor (closer to center = better quality)
        bay_center = (28.28, 121.15)  # Approximate center of Yueqing Bay

        # Calculate distance to center
        dx = (lng - bay_center[1]) * 111.32 * math.cos(math.radians(lat))
        dy = (lat - bay_center[0]) * 111.32
        distance = math.sqrt(dx ** 2 + dy ** 2)  # km

        # Quality decreases with distance from center (for simulation)
        if distance < 5:
            quality = "excellent"
        elif distance < 10:
            quality = "good"
        elif distance < 15:
            quality = "moderate"
        elif distance < 20:
            quality = "poor"
        else:
            quality = "bad"

        # Generate parameter values based on quality
        quality_factors = {
            "excellent": (0.8, 1.0),
            "good": (0.6, 0.8),
            "moderate": (0.4, 0.6),
            "poor": (0.2, 0.4),
            "bad": (0.0, 0.2)
        }

        factor_min, factor_max = quality_factors[quality]
        quality_factor = factor_min + random.random() * (factor_max - factor_min)

        # Generate current timestamp with random offset
        now = QDateTime.currentDateTime()
        time_offset = random.randint(-72, 0)  # Up to 3 days old
        timestamp = now.addSecs(time_offset * 3600).toString("yyyy-MM-dd HH:mm")

        # Create result data
        result = {
            "质量等级": quality,
            "quality": quality,
            "timestamp": timestamp,
            "satellite": satellite_name
        }

        # Add selected parameters
        if "叶绿素" in selected_params:
            # Chlorophyll: lower is better (0-20 μg/L)
            chla = 20 - quality_factor * 18  # 2-20 μg/L
            result["叶绿素(Chla)"] = f"{chla:.2f} μg/L"

        if "悬浮物" in selected_params:
            # Total Suspended Solids: lower is better (0-100 mg/L)
            tss = 100 - quality_factor * 90  # 10-100 mg/L
            result["悬浮物(TSS)"] = f"{tss:.1f} mg/L"

        if "溶解氧" in selected_params:
            # Dissolved Oxygen: higher is better (0-10 mg/L)
            do = quality_factor * 9 + 1  # 1-10 mg/L
            result["溶解氧(DO)"] = f"{do:.1f} mg/L"

        if "pH值" in selected_params:
            # pH: 7 is neutral, deviation is worse (6-9)
            ph_dev = (1 - quality_factor) * 1.5
            ph = 7 + random.choice([-1, 1]) * ph_dev
            result["pH值"] = f"{ph:.1f}"

        if "水温" in selected_params:
            # Temperature: based on season (15-30°C)
            base_temp = 22  # Base temperature
            temp = base_temp + (random.random() * 2 - 1) * 5  # ±5°C variation
            result["水温"] = f"{temp:.1f} °C"

        if "透明度" in selected_params:
            # Transparency: higher is better (0-10 m)
            transparency = quality_factor * 9 + 1  # 1-10 m
            result["透明度"] = f"{transparency:.1f} m"

        if "有害藻华" in selected_params:
            # Harmful Algal Bloom risk: lower is better (0-100%)
            hab_risk = 100 - quality_factor * 100  # 0-100%
            result["有害藻华风险"] = f"{hab_risk:.1f}%"

        return result

    def clear_targets(self):
        """清除所有目标位置"""
        try:
            # 传递true参数，表示清除所有目标，包括持久化目标
            self.cesium_view.page().runJavaScript("clearTargets(true);")

            # 清除内部列表
            self.target_locations = []

            # 清除表格
            self.target_table.setRowCount(0)

            # 显示成功消息
            self.system_status.setText("系统状态: 目标点已清除")
            self.system_status.setStyleSheet(self.style_manager.get_widget_style('status_success'))
        except Exception as e:
            logger.error(f"清除目标点时出错: {str(e)}")
            self.system_status.setText("系统状态: 清除目标点失败")
            self.system_status.setStyleSheet(self.style_manager.get_widget_style('status_error'))

    def on_satellite_status_update(self, satellite_id, status):
        """Handle satellite status updates from 3D map"""
        # Find the satellite in the list
        for i, sat in enumerate(self.satellites):
            if sat["id"] == satellite_id:
                # Select the corresponding row in the table
                self.satellite_table.selectRow(i)
                break

    def update_simulation(self):
        """Update simulation based on current time"""
        if not self.simulation_running:
            return

        # Get current speed factor
        speed_factor = self.speed_slider.value()

        # Update current simulation time (add seconds based on speed)
        self.current_time = self.current_time.addSecs(speed_factor)
        self.time_edit.setDateTime(self.current_time)

        # 更新这一行，确保时间格式正确传递给JavaScript
        time_str = self.current_time.toString("yyyy-MM-ddTHH:mm:ss")
        self.cesium_view.page().runJavaScript(
            f"setSimulationTime('{time_str}');"
        )

        # 添加强制更新卫星位置的命令
        self.cesium_view.page().runJavaScript("updateAllSatellitePositions();")

    def set_simulation_time(self, new_time):
        """Set the simulation time"""
        self.current_time = new_time

        # Update 3D map time
        self.cesium_view.page().runJavaScript(
            f"setSimulationTime('{self.current_time.toString(Qt.ISODate)}');"
        )

    def toggle_simulation(self, checked):
        """Toggle simulation state"""
        self.simulation_running = checked

        # Update button text
        if checked:
            self.play_button.setText("暂停仿真")
            self.timer.start(1000)  # 1 second timer
        else:
            self.play_button.setText("开始仿真")
            self.timer.stop()

        # Update 3D map
        self.cesium_view.page().runJavaScript(
            f"toggleSimulation({str(checked).lower()});"
        )

        # 更新状态栏
        self.updateStatusCounts()

    def reset_simulation(self):
        """Reset the simulation to current real time"""
        # Reset time to current
        self.current_time = QDateTime.currentDateTime()
        self.time_edit.setDateTime(self.current_time)

        # Reset 3D map
        self.cesium_view.page().runJavaScript("resetSimulation();")

        # Stop simulation
        self.simulation_running = False
        self.play_button.setChecked(False)
        self.play_button.setText("开始仿真")
        self.timer.stop()

        # 更新状态栏
        self.updateStatusCounts()

    def set_home_view(self):
        """Set camera to home view"""
        self.cesium_view.page().runJavaScript("setHomeView();")
        self.system_status.setText("系统状态: 全球视图")
        self.system_status.setStyleSheet(self.style_manager.get_widget_style('status_success'))

    def set_yueqing_view(self):
        """Set camera to Yueqing Bay view"""
        self.cesium_view.page().runJavaScript("setYueqingBayView();")
        self.system_status.setText("系统状态: 乐清湾视图")
        self.system_status.setStyleSheet(self.style_manager.get_widget_style('status_success'))

    def track_selected_satellite(self):
        """Track the selected satellite with camera"""
        if self.selected_satellite:
            self.cesium_view.page().runJavaScript(
                f"trackSatellite('{self.selected_satellite['id']}');"
            )

    def export_schedule(self, show_dialog=True, days=7):
        """Export satellite observation schedule"""
        # Get filename for export
        filename = None
        if show_dialog:
            filename, _ = QFileDialog.getSaveFileName(
                self, "导出观测计划", "", "CSV文件 (*.csv);;所有文件 (*)"
            )

            if not filename:
                return

        try:
            # Calculate visibility windows for each target and satellite
            visibility_data = []
            schedule_data = []  # For visualization

            for target in self.target_locations:
                for sat in self.satellites:
                    # For each satellite, calculate when it can observe this target
                    # This is a simplified calculation - in reality would need detailed orbital propagation

                    # Get target coordinates
                    target_lat = target["lat"]
                    target_lng = target["lng"]

                    # Calculate number of passes in next 24 hours (simplified)
                    # Based on orbit height and inclination
                    orbit_height = sat["orbit_height"]
                    inclination = sat["inclination"]

                    # Calculate orbital period in minutes
                    semi_major_axis = SatelliteOrbitCalculator.EARTH_RADIUS + orbit_height
                    orbit_period_minutes = 2 * math.pi * math.sqrt(
                        (semi_major_axis ** 3) /
                        (3.986004418e14 / 1e9)) / 60  # GM in km^3/s^2, convert to minutes

                    # Number of orbits in 24 hours
                    num_orbits_per_day = 24 * 60 / orbit_period_minutes

                    # Calculate how many passes will be visible from target location
                    # Simplified estimation based on inclination and latitude
                    max_visible_latitude = inclination if inclination <= 90 else 180 - inclination

                    # If target is outside satellite coverage, skip
                    if abs(target_lat) > max_visible_latitude:
                        continue

                    # Estimate number of visible passes
                    visibility_factor = math.cos(math.radians(abs(target_lat) / max_visible_latitude * 90))
                    visible_passes = int(num_orbits_per_day * visibility_factor) + 1

                    # For each potential pass, generate a visibility window
                    current_time = self.current_time.addSecs(0)  # Start from current sim time

                    for i in range(visible_passes * days):
                        # Calculate window start time (add random offset within orbital period)
                        window_start = current_time.addSecs(int(i * orbit_period_minutes * 60 / visible_passes))

                        # Visibility duration depends on orbit height (higher = longer visibility)
                        # Simplified formula: duration increases with altitude
                        duration_factor = math.sqrt(orbit_height / 500)  # 500 km is reference
                        base_duration = 5  # 5 minutes for 500 km orbit
                        window_duration = int(base_duration * duration_factor)
                        window_duration = max(3, min(window_duration, 15))  # Between 3 and 15 minutes

                        # Add some randomness
                        window_duration = window_duration + random.randint(-1, 1)

                        window_end = window_start.addSecs(window_duration * 60)

                        # Calculate expected resolution at this target
                        # Resolution degrades with viewing angle
                        # Simplified: resolution is better at nadir (directly below satellite)
                        nadir_resolution = sat["spatial_resolution"]
                        off_nadir_factor = 1.0 + random.uniform(0, 0.5)  # Up to 50% resolution degradation
                        actual_resolution = nadir_resolution * off_nadir_factor

                        visibility_data.append({
                            "satellite": sat["name"],
                            "satellite_id": sat["id"],
                            "target": target["name"],
                            "target_coordinates": f"{target_lat:.4f}, {target_lng:.4f}",
                            "window_start": window_start.toString("yyyy-MM-dd HH:mm:ss"),
                            "window_end": window_end.toString("yyyy-MM-dd HH:mm:ss"),
                            "duration_minutes": window_duration,
                            "resolution": f"{actual_resolution:.1f}",
                            "sensors": ", ".join(sat["sensors"])
                        })

                        # For Yueqing Bay specifically, add to visualization data
                        if target_lng > 120.9 and target_lng < 121.4 and target_lat > 28.1 and target_lat < 28.4:
                            schedule_data.append({
                                "satellite": sat["name"],
                                "satelliteId": sat["id"],
                                "start": window_start.toString(Qt.ISODate),
                                "end": window_end.toString(Qt.ISODate)
                            })

            # Sort by start time
            visibility_data.sort(key=lambda x: x["window_start"])

            # Write to CSV if requested
            if filename:
                df = pd.DataFrame(visibility_data)
                df.to_csv(filename, index=False, encoding='utf-8-sig')

            # Visualize schedule for Yueqing Bay
            if schedule_data:
                self.cesium_view.page().runJavaScript(
                    f"visualizeSchedule({json.dumps(schedule_data)});"
                )

            if show_dialog:
                QMessageBox.information(self, "导出成功",
                                        f"成功导出观测计划到：{filename}\n共计 {len(visibility_data)} 个观测窗口。")


        except Exception as e:
            logger.error(f"Error exporting schedule: {str(e)}")
            if show_dialog:
                QMessageBox.warning(self, "导出失败", f"导出观测计划时出错：{str(e)}")

    def show_trend_analysis(self):
        """Show time trend analysis for water quality"""
        # In a real implementation, this would load and analyze historic data
        # For this example, we'll just show a message
        QMessageBox.information(self, "时间趋势分析",
                                "时间趋势分析功能将展示乐清湾水质参数的历史变化趋势。\n\n"
                                "该功能将在未来版本中实现完整的图表分析界面。")

    def refresh_water_quality_data(self):
        """Refresh water quality data from satellites"""
        self.status_label.setText("正在刷新乐清湾水质数据...")

        # Simulate refresh delay
        QTimer.singleShot(1500, self.complete_refresh)

    def complete_refresh(self):
        """Complete the refresh operation"""
        now = QDateTime.currentDateTime().toString("yyyy-MM-dd HH:mm:ss")
        self.status_label.setText("数据刷新完成")
        self.last_update_label.setText(f"上次更新: {now}")

        QMessageBox.information(self, "数据刷新", "乐清湾水质监测数据已更新至最新状态。")

    def export_water_quality_data(self):
        """Export water quality monitoring data"""
        filename, _ = QFileDialog.getSaveFileName(
            self, "导出水质监测数据", "", "CSV文件 (*.csv);;所有文件 (*)"
        )

        if not filename:
            return

        try:
            # Generate simulated monitoring data
            monitoring_data = []

            # Define monitoring points across Yueqing Bay
            monitoring_points = [
                {"name": "北部湾口", "lat": 28.35, "lng": 121.05},
                {"name": "湾中心", "lat": 28.28, "lng": 121.15},
                {"name": "南部湾口", "lat": 28.20, "lng": 121.12},
                {"name": "东部海域", "lat": 28.22, "lng": 121.25},
                {"name": "西部浅滩", "lat": 28.32, "lng": 121.05}
            ]

            # Get time range
            history_text = self.history_combo.currentText()
            if "7天" in history_text:
                days = 7
            elif "30天" in history_text:
                days = 30
            elif "90天" in history_text:
                days = 90
            else:
                days = 365

            # Generate data for each point over time
            now = QDateTime.currentDateTime()
            for point in monitoring_points:
                for day in range(days):
                    # Generate data for each day
                    time_offset = -day
                    timestamp = now.addDays(time_offset).toString("yyyy-MM-dd")

                    # Get water quality data for this point
                    quality_data = self.generate_water_quality_data(point["lat"], point["lng"])

                    record = {
                        "监测点": point["name"],
                        "坐标": f"{point['lat']:.4f}, {point['lng']:.4f}",
                        "日期": timestamp,
                        "水质等级": quality_data["质量等级"],
                        "数据来源": quality_data["satellite"]
                    }

                    # Add parameters (extract values without units)
                    for param, value in quality_data.items():
                        if param not in ["质量等级", "quality", "timestamp", "satellite"]:
                            # Extract numeric value
                            try:
                                num_value = float(value.split()[0])
                                param_name = param.split('(')[0]  # Remove unit part
                                record[param_name] = num_value
                            except:
                                pass

                    monitoring_data.append(record)

            # Write to CSV
            df = pd.DataFrame(monitoring_data)
            df.to_csv(filename, index=False, encoding='utf-8-sig')

            QMessageBox.information(self, "导出成功",
                                    f"成功导出水质监测数据到：{filename}\n共计 {len(monitoring_data)} 条记录。")

            # Update status
            self.status_label.setText(f"已导出水质监测数据，共 {len(monitoring_data)} 条记录")


        except Exception as e:
            logger.error(f"Error exporting water quality data: {str(e)}")
            QMessageBox.warning(self, "导出失败", f"导出水质监测数据时出错：{str(e)}")

    def cleanup(self):
        """Clean up resources before destruction"""
        self.timer.stop()
        # Delete temporary HTML files
        try:
            temp_dir = Path('temp')
            for html_file in ['cesium_globe.html']:
                file_path = temp_dir / html_file
                if file_path.exists():
                    file_path.unlink()
        except Exception as e:
            logger.error(f"Error cleaning up temporary files: {str(e)}")
