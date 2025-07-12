from typing import Optional, Any, Dict
import numpy as np
import pandas as pd


class DataModel:
    """数据模型类，用于在不同模块间共享数据"""

    def __init__(self):
        # 基础数据存储
        self.raw_data: Optional[np.ndarray] = None  # 原始遥感数据
        self.processed_data: Optional[np.ndarray] = None  # 预处理后的数据
        self.water_quality_data: Optional[pd.DataFrame] = None  # 水质数据

        # 文件路径
        self.current_file_path: Optional[str] = None

        # 数据属性
        self.data_properties: Dict[str, Any] = {
            'resolution': None,  # 空间分辨率
            'bands': None,  # 波段信息
            'timestamp': None,  # 时间戳
            'coordinates': None  # 坐标信息
        }

        # 处理状态
        self.processing_status: Dict[str, bool] = {
            'preprocessed': False,
            'super_resolution': False,
            'water_quality': False,
            'spatiotemporal': False
        }

        # 分析结果
        self.analysis_results: Dict[str, Any] = {}

        # 状态消息
        self.status_message: str = ""

    def load_data(self, file_path: str) -> bool:
        """加载数据文件"""
        try:
            self.current_file_path = file_path
            # 根据文件类型选择适当的加载方法
            if file_path.endswith('.tif'):
                self._load_tif_file(file_path)
            elif file_path.endswith('.csv'):
                self._load_csv_file(file_path)
            else:
                raise ValueError("不支持的文件格式")
            return True
        except Exception as e:
            self.status_message = f"数据加载失败: {str(e)}"
            return False

    def _load_tif_file(self, file_path: str):
        """加载 TIF 格式的遥感数据"""
        import rasterio
        with rasterio.open(file_path) as src:
            self.raw_data = src.read()
            self.data_properties['resolution'] = src.res
            self.data_properties['coordinates'] = src.bounds
            self.data_properties['bands'] = src.count

    def _load_csv_file(self, file_path: str):
        """加载 CSV 格式的水质数据"""
        self.water_quality_data = pd.read_csv(file_path)

    def set_processed_data(self, data: np.ndarray):
        """设置处理后的数据"""
        self.processed_data = data
        self.processing_status['preprocessed'] = True

    def get_raw_data(self) -> Optional[np.ndarray]:
        """获取原始数据"""
        return self.raw_data

    def get_processed_data(self) -> Optional[np.ndarray]:
        """获取处理后的数据"""
        return self.processed_data

    def set_analysis_result(self, analysis_type: str, result: Any):
        """保存分析结果"""
        self.analysis_results[analysis_type] = result

    def get_analysis_result(self, analysis_type: str) -> Optional[Any]:
        """获取分析结果"""
        return self.analysis_results.get(analysis_type)

    def clear_data(self):
        """清除所有数据"""
        self.raw_data = None
        self.processed_data = None
        self.water_quality_data = None
        self.current_file_path = None
        self.data_properties = {
            'resolution': None,
            'bands': None,
            'timestamp': None,
            'coordinates': None
        }
        self.processing_status = {
            'preprocessed': False,
            'super_resolution': False,
            'water_quality': False,
            'spatiotemporal': False
        }
        self.analysis_results = {}
        self.status_message = "数据已清除"

    def get_status(self) -> str:
        """获取当前状态信息"""
        return self.status_message

    def set_status(self, message: str):
        """设置状态信息"""
        self.status_message = message