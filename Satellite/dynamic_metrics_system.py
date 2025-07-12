"""
dynamic_metrics_system.py - 动态指标管理系统

用于跟踪和管理各个功能模块的使用统计和性能指标
"""

import json
import datetime
import threading
from pathlib import Path
from PyQt5.QtCore import QObject, pyqtSignal
import logging

logger = logging.getLogger(__name__)


class MetricsManager(QObject):
    """指标管理器 - 负责收集、存储和分发系统使用统计"""

    # 信号定义
    metrics_updated = pyqtSignal(str, dict)  # 模块名, 指标数据

    def __init__(self):
        super().__init__()
        self.data_file = Path("metrics_data.json")
        self.lock = threading.RLock()
        self.metrics = self._load_metrics()

    def _load_metrics(self):
        """从文件加载指标数据"""
        default_metrics = {
            'data_processing': {
                'success_count': 0,
                'error_count': 0,
                'total_files_processed': 0,
                'total_processing_time': 0.0,
                'last_processing_time': None,
                'processing_history': []
            },
            'super_resolution': {
                'success_count': 0,
                'error_count': 0,
                'total_images_enhanced': 0,
                'total_enhancement_time': 0.0,
                'last_enhancement_time': None,
                'enhancement_history': []
            },
            'water_quality': {
                'success_count': 0,
                'error_count': 0,
                'total_inversions': 0,
                'total_inversion_time': 0.0,
                'last_inversion_time': None,
                'inversion_history': []
            },
            'satellite': {
                'successful_passes': 0,
                'missed_passes': 0,
                'total_predictions': 0,
                'last_prediction_time': None,
                'prediction_history': []
            },
            'system': {
                'startup_time': datetime.datetime.now().isoformat(),
                'total_operations': 0,
                'session_start': datetime.datetime.now().isoformat()
            }
        }

        try:
            if self.data_file.exists():
                with open(self.data_file, 'r', encoding='utf-8') as f:
                    loaded_data = json.load(f)
                    # 合并默认数据和已加载数据
                    for module in default_metrics:
                        if module in loaded_data:
                            default_metrics[module].update(loaded_data[module])
                    return default_metrics
        except Exception as e:
            logger.error(f"加载指标数据失败: {str(e)}")

        return default_metrics

    def _save_metrics(self):
        """保存指标数据到文件"""
        try:
            with self.lock:
                with open(self.data_file, 'w', encoding='utf-8') as f:
                    json.dump(self.metrics, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.error(f"保存指标数据失败: {str(e)}")

    def record_operation_start(self, module_name, operation_type, details=None):
        """记录操作开始"""
        timestamp = datetime.datetime.now().isoformat()

        with self.lock:
            if module_name not in self.metrics:
                self.metrics[module_name] = {}

            # 记录开始时间
            self.metrics[module_name][f'current_{operation_type}_start'] = timestamp

            # 增加总操作计数
            self.metrics['system']['total_operations'] += 1

            logger.info(f"开始 {module_name} 模块的 {operation_type} 操作")

    def record_operation_success(self, module_name, operation_type, details=None, processing_time=None):
        """记录操作成功"""
        timestamp = datetime.datetime.now().isoformat()

        with self.lock:
            if module_name not in self.metrics:
                self.metrics[module_name] = {
                    'success_count': 0,
                    'error_count': 0
                }

            # 增加成功计数
            self.metrics[module_name]['success_count'] = self.metrics[module_name].get('success_count', 0) + 1

            # 更新最后操作时间
            time_key = f'last_{operation_type}_time'
            self.metrics[module_name][time_key] = timestamp

            # 记录处理时间
            if processing_time is not None:
                time_total_key = f'total_{operation_type}_time'
                self.metrics[module_name][time_total_key] = self.metrics[module_name].get(time_total_key,
                                                                                          0.0) + processing_time

            # 添加到历史记录
            history_key = f'{operation_type}_history'
            if history_key not in self.metrics[module_name]:
                self.metrics[module_name][history_key] = []

            history_entry = {
                'timestamp': timestamp,
                'status': 'success',
                'processing_time': processing_time,
                'details': details
            }

            # 保持历史记录不超过100条
            self.metrics[module_name][history_key].append(history_entry)
            if len(self.metrics[module_name][history_key]) > 100:
                self.metrics[module_name][history_key] = self.metrics[module_name][history_key][-100:]

            # 更新特定模块的计数器
            self._update_module_specific_counters(module_name, operation_type, True)

            # 保存数据
            self._save_metrics()

            # 发射信号
            self.metrics_updated.emit(module_name, self.metrics[module_name])

            logger.info(f"{module_name} 模块的 {operation_type} 操作成功完成")

    def record_operation_error(self, module_name, operation_type, error_message, details=None):
        """记录操作错误"""
        timestamp = datetime.datetime.now().isoformat()

        with self.lock:
            if module_name not in self.metrics:
                self.metrics[module_name] = {
                    'success_count': 0,
                    'error_count': 0
                }

            # 增加错误计数
            self.metrics[module_name]['error_count'] = self.metrics[module_name].get('error_count', 0) + 1

            # 添加到历史记录
            history_key = f'{operation_type}_history'
            if history_key not in self.metrics[module_name]:
                self.metrics[module_name][history_key] = []

            history_entry = {
                'timestamp': timestamp,
                'status': 'error',
                'error_message': error_message,
                'details': details
            }

            self.metrics[module_name][history_key].append(history_entry)
            if len(self.metrics[module_name][history_key]) > 100:
                self.metrics[module_name][history_key] = self.metrics[module_name][history_key][-100:]

            # 更新特定模块的计数器
            self._update_module_specific_counters(module_name, operation_type, False)

            # 保存数据
            self._save_metrics()

            # 发射信号
            self.metrics_updated.emit(module_name, self.metrics[module_name])

            logger.error(f"{module_name} 模块的 {operation_type} 操作失败: {error_message}")

    def _update_module_specific_counters(self, module_name, operation_type, success):
        """更新模块特定的计数器"""
        if module_name == 'data_processing':
            if success:
                self.metrics[module_name]['total_files_processed'] = self.metrics[module_name].get(
                    'total_files_processed', 0) + 1
        elif module_name == 'super_resolution':
            if success:
                self.metrics[module_name]['total_images_enhanced'] = self.metrics[module_name].get(
                    'total_images_enhanced', 0) + 1
        elif module_name == 'water_quality':
            if success:
                self.metrics[module_name]['total_inversions'] = self.metrics[module_name].get('total_inversions', 0) + 1
        elif module_name == 'satellite':
            if operation_type == 'prediction':
                if success:
                    self.metrics[module_name]['successful_passes'] = self.metrics[module_name].get('successful_passes',
                                                                                                   0) + 1
                else:
                    self.metrics[module_name]['missed_passes'] = self.metrics[module_name].get('missed_passes', 0) + 1
                self.metrics[module_name]['total_predictions'] = self.metrics[module_name].get('total_predictions',
                                                                                               0) + 1

    def get_metrics(self, module_name=None):
        """获取指标数据"""
        with self.lock:
            if module_name:
                return self.metrics.get(module_name, {})
            return self.metrics.copy()

    def get_summary_stats(self):
        """获取汇总统计信息"""
        with self.lock:
            total_operations = 0
            total_errors = 0

            for module_name, module_data in self.metrics.items():
                if module_name == 'system':
                    continue

                total_operations += module_data.get('success_count', 0) + module_data.get('error_count', 0)
                total_errors += module_data.get('error_count', 0)

            success_rate = (
                        (total_operations - total_errors) / total_operations * 100) if total_operations > 0 else 100.0

            return {
                'total_operations': total_operations,
                'total_errors': total_errors,
                'success_rate': success_rate,
                'uptime': self._calculate_uptime()
            }

    def _calculate_uptime(self):
        """计算系统运行时间"""
        try:
            start_time = datetime.datetime.fromisoformat(self.metrics['system']['session_start'])
            uptime = datetime.datetime.now() - start_time
            return str(uptime).split('.')[0]  # 移除微秒部分
        except:
            return "未知"

    def reset_metrics(self, module_name=None):
        """重置指标数据"""
        with self.lock:
            if module_name and module_name in self.metrics:
                # 重置特定模块
                if module_name != 'system':
                    self.metrics[module_name] = {
                        'success_count': 0,
                        'error_count': 0,
                        'last_processing_time': None,
                        'processing_history': []
                    }
                    self._save_metrics()
                    self.metrics_updated.emit(module_name, self.metrics[module_name])
                    logger.info(f"已重置 {module_name} 模块的指标数据")
            else:
                # 重置所有模块（除了系统模块）
                for module in list(self.metrics.keys()):
                    if module != 'system':
                        self.metrics[module] = {
                            'success_count': 0,
                            'error_count': 0,
                            'last_processing_time': None,
                            'processing_history': []
                        }

                # 重新设置系统启动时间
                self.metrics['system']['session_start'] = datetime.datetime.now().isoformat()
                self.metrics['system']['total_operations'] = 0

                self._save_metrics()

                # 发射所有模块的更新信号
                for module_name in self.metrics:
                    if module_name != 'system':
                        self.metrics_updated.emit(module_name, self.metrics[module_name])

                logger.info("已重置所有模块的指标数据")

    def get_recent_activity(self, limit=10):
        """获取最近的活动记录"""
        activities = []

        with self.lock:
            for module_name, module_data in self.metrics.items():
                if module_name == 'system':
                    continue

                for operation_type in ['processing', 'enhancement', 'inversion', 'prediction']:
                    history_key = f'{operation_type}_history'
                    if history_key in module_data:
                        for entry in module_data[history_key][-limit:]:
                            activities.append({
                                'module': module_name,
                                'operation': operation_type,
                                'timestamp': entry['timestamp'],
                                'status': entry['status'],
                                'details': entry.get('details')
                            })

        # 按时间排序，最新的在前
        activities.sort(key=lambda x: x['timestamp'], reverse=True)
        return activities[:limit]


# 全局指标管理器实例
_metrics_manager = None


def get_metrics_manager():
    """获取全局指标管理器实例"""
    global _metrics_manager
    if _metrics_manager is None:
        _metrics_manager = MetricsManager()
    return _metrics_manager


def record_processing_start(module_name, operation_type, details=None):
    """记录处理开始的便捷函数"""
    manager = get_metrics_manager()
    manager.record_operation_start(module_name, operation_type, details)


def record_processing_success(module_name, operation_type, details=None, processing_time=None):
    """记录处理成功的便捷函数"""
    manager = get_metrics_manager()
    manager.record_operation_success(module_name, operation_type, details, processing_time)


def record_processing_error(module_name, operation_type, error_message, details=None):
    """记录处理错误的便捷函数"""
    manager = get_metrics_manager()
    manager.record_operation_error(module_name, operation_type, error_message, details)


# 装饰器：自动记录操作指标
def track_operation(module_name, operation_type):
    """
    装饰器：自动跟踪操作的成功/失败状态

    用法:
    @track_operation('data_processing', 'processing')
    def process_data():
        # 处理逻辑
        pass
    """

    def decorator(func):
        def wrapper(*args, **kwargs):
            import time
            start_time = time.time()

            try:
                record_processing_start(module_name, operation_type)
                result = func(*args, **kwargs)
                processing_time = time.time() - start_time
                record_processing_success(module_name, operation_type, processing_time=processing_time)
                return result
            except Exception as e:
                record_processing_error(module_name, operation_type, str(e))
                raise  # 重新抛出异常

        return wrapper

    return decorator