"""
satellite_orbit_adjust.py - 基于A3C强化学习算法的卫星轨道调整系统（完全修复版）

本模块实现了使用异步优势演员-评论家(A3C)算法的强化学习模型，
用于决策最优的卫星轨道调整策略，以覆盖目标观测点。
"""
from pathlib import Path

import numpy as np
import tensorflow as tf
import threading
import random
import math
import time
import datetime
import logging
import json
from collections import deque
from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QProgressBar, QGroupBox, QTableWidget, QTableWidgetItem,
    QHeaderView, QFormLayout, QSlider, QDialogButtonBox, QTextEdit,
    QMessageBox, QSplitter, QWidget, QSpinBox, QApplication, QFileDialog
)
from PyQt5.QtCore import Qt, QTimer, pyqtSignal, QObject

# 设置日志
logger = logging.getLogger(__name__)


class SatelliteOrbitAdjustModel:
    """A3C强化学习模型，用于卫星轨道调整决策（完全修复版）"""

    def __init__(self):
        """初始化A3C模型"""
        # 使用TF2.0+的Eager模式
        tf.config.run_functions_eagerly(True)

        # 修复：重新设计状态和动作空间，确保一致性
        self.max_satellites = 3  # 最多处理3颗卫星
        self.state_size = 2 + self.max_satellites * 4  # 目标位置(2) + 每颗卫星(4个特征) = 14
        self.action_size = self.max_satellites * 3  # 每颗卫星3种调整类型 = 9

        print(f"初始化模型: state_size={self.state_size}, action_size={self.action_size}")

        # 模型参数
        self.gamma = 0.99  # 折扣因子
        self.learning_rate = 0.0005
        self.entropy_beta = 0.05  # 熵正则化系数

        # 创建全局网络和优化器
        self.global_model = self._build_model()
        self.optimizer = tf.keras.optimizers.Adam(learning_rate=self.learning_rate)

        # 训练状态
        self.is_trained = False
        self.training_progress = 0
        self.best_reward = 0
        self.avg_reward = 0
        self.rewards_history = []
        self.loss_history = []

        # 多线程训练控制
        self.stop_training = False
        self.workers = []
        self.num_workers = 4  # 并行训练的工作线程数
        self.max_episodes = 1000  # 每个工作线程的最大训练回合数

        # 轨道调整参数
        self.orbit_params = {
            # 高度调整范围(km)
            "height_adjust": {
                "leo": (-100, 100),  # LEO轨道调整范围
                "meo": (-300, 300),  # MEO轨道调整范围
                "geo": (-50, 50),  # GEO轨道调整范围
            },
            # 倾角调整范围(度)
            "inclination_adjust": {
                "leo": (-5, 5),  # LEO轨道调整范围
                "meo": (-3, 3),  # MEO轨道调整范围
                "geo": (-1, 1),  # GEO轨道调整范围
            },
            # 升交点调整范围(度)
            "raan_adjust": {
                "leo": (-10, 10),  # LEO轨道调整范围
                "meo": (-5, 5),  # MEO轨道调整范围
                "geo": (-2, 2),  # GEO轨道调整范围
            },
        }

        # 燃料消耗模型参数
        self.fuel_consumption = {
            # 不同调整类型的基础消耗(调整单位: 百分比)
            "base_cost": {
                "height": 10.0,  # 高度调整基础消耗
                "inclination": 15.0,  # 倾角调整基础消耗
                "raan": 8.0,  # 升交点调整基础消耗
            },
            # 不同轨道类型的燃料系数(乘数)
            "orbit_factor": {
                "leo": 1.0,  # LEO轨道燃料系数
                "meo": 1.5,  # MEO轨道燃料系数
                "geo": 2.0,  # GEO轨道燃料系数
            }
        }

    def _build_model(self):
        """构建A3C神经网络模型(演员-评论家架构)"""
        input_layer = tf.keras.layers.Input(shape=(self.state_size,))

        # 共享网络层
        dense1 = tf.keras.layers.Dense(128, activation='relu')(input_layer)
        dense2 = tf.keras.layers.Dense(128, activation='relu')(dense1)

        # 策略网络(演员)
        policy_layer = tf.keras.layers.Dense(64, activation='relu')(dense2)
        policy_logits = tf.keras.layers.Dense(self.action_size)(policy_layer)

        # 值函数网络(评论家)
        value_layer = tf.keras.layers.Dense(64, activation='relu')(dense2)
        values = tf.keras.layers.Dense(1)(value_layer)

        # 合并输出
        output = tf.keras.layers.Concatenate()([policy_logits, values])

        return tf.keras.Model(inputs=input_layer, outputs=output)

    def train(self, satellites, target, callback=None, max_episodes=None):
        """训练模型"""
        self.is_trained = False
        self.training_progress = 0
        self.stop_training = False

        # 使用传入的回合数或默认值
        if max_episodes is not None:
            self.max_episodes = max_episodes

        # 创建训练环境
        env = SatelliteEnvironment(satellites, target, self.max_satellites)

        # 清除之前的线程
        self.workers = []

        # 创建并启动工作线程
        for i in range(self.num_workers):
            worker = A3CWorker(
                worker_id=i,
                global_model=self.global_model,
                optimizer=self.optimizer,
                env=env,
                gamma=self.gamma,
                max_episodes=self.max_episodes,
                entropy_beta=self.entropy_beta,
                parent=self
            )
            self.workers.append(worker)
            worker.progress_signal.connect(
                lambda p, worker_id=i: self._update_progress(p, worker_id, callback)
            )
            worker.start()

        return True

    def stop(self):
        """停止训练过程"""
        self.stop_training = True

        # 给线程一点时间来安全地退出
        time.sleep(0.5)

        # 等待所有线程完成
        for worker in self.workers:
            if worker.isRunning():
                try:
                    worker.wait(1000)  # 等待1秒
                except Exception as e:
                    logger.error(f"Error waiting for worker to stop: {str(e)}")

        # 清空工作线程列表
        self.workers = []

    def _update_progress(self, progress, worker_id, callback):
        """更新训练进度"""
        # 汇总所有工作线程的进度
        worker_progresses = [0] * self.num_workers
        worker_progresses[worker_id] = progress

        # 已完成的工作线程设为100%
        for i, worker in enumerate(self.workers):
            if not worker.isRunning() and worker_progresses[i] == 0:
                worker_progresses[i] = 100

        # 计算平均进度
        avg_progress = sum(worker_progresses) / len(worker_progresses)
        self.training_progress = avg_progress

        # 调用回调函数
        if callback:
            callback(int(avg_progress))

        # 检查是否所有工作线程都已完成
        if avg_progress >= 99.9:
            self.is_trained = True

    def predict(self, state):
        """使用模型进行预测"""
        # 添加批次维度
        state = np.expand_dims(state, axis=0)
        prediction = self.global_model(state)

        # 分离策略输出和值函数输出
        action_probs = tf.nn.softmax(prediction[0, :-1]).numpy()
        value = prediction[0, -1].numpy()

        return action_probs, value

    def decide_orbit_adjustment(self, satellites, target, max_fuel=None):
        """决定最优的轨道调整方案"""
        try:
            if not self.is_trained:
                return None, "模型未训练，无法进行决策", 0.0

            # 修复：限制卫星数量，避免索引越界
            limited_satellites = satellites[:self.max_satellites]
            print(f"处理卫星数量: {len(limited_satellites)}, 原始数量: {len(satellites)}")

            # 构建当前状态
            state = self._build_state(limited_satellites, target)
            print(f"状态向量形状: {state.shape}, 预期大小: {self.state_size}")

            # 使用模型预测最佳动作
            action_probs, value = self.predict(state)
            print(f"动作概率形状: {action_probs.shape}, 预期大小: {self.action_size}")

            # 获取可行动作列表
            feasible_actions = self._get_feasible_actions(action_probs, limited_satellites, target, max_fuel)
            print(f"可行动作数量: {len(feasible_actions)}")

            # 如果没有找到可行动作，提供一个基本调整方案
            if not feasible_actions:
                # 收集每颗卫星的覆盖度，用于诊断和选择
                coverage_info = {}
                lowest_coverage = 1.0
                lowest_sat_idx = 0

                for i, sat in enumerate(limited_satellites):
                    coverage = self._calculate_coverage(sat, target)
                    coverage_info[sat["name"]] = f"{coverage * 100:.1f}%"

                    # 找到覆盖度最低的卫星
                    if coverage < lowest_coverage:
                        lowest_coverage = coverage
                        lowest_sat_idx = i

                # 为覆盖度最低的卫星创建一个基本调整方案
                satellite = limited_satellites[lowest_sat_idx]
                orbit_type = self._get_orbit_type(satellite["orbit_height"])

                # 创建一个基本的调整方案
                plan = self._create_basic_adjustment_plan(lowest_sat_idx, limited_satellites, target, orbit_type)

                # 如果燃料不足，返回错误
                if max_fuel is not None and plan["fuel_cost"] > max_fuel:
                    return None, f"燃料不足，当前覆盖度: {coverage_info}", 0.0

                return plan, f"生成了基本调整方案以提高覆盖度，当前覆盖度: {coverage_info}", 0.3

            # 选择最佳动作
            best_action_idx, best_action_score = max(feasible_actions.items(), key=lambda x: x[1])
            confidence = best_action_score / sum(feasible_actions.values()) if feasible_actions else 0

            print(f"选择的动作索引: {best_action_idx}, 得分: {best_action_score:.4f}")

            # 根据动作生成调整方案
            plan = self._create_adjustment_plan(best_action_idx, limited_satellites, target)

            if not plan:
                # 如果无法创建方案，回退到基本方案
                sat_idx = best_action_idx // 3  # 获取卫星索引
                if sat_idx < len(limited_satellites):
                    satellite = limited_satellites[sat_idx]
                    orbit_type = self._get_orbit_type(satellite["orbit_height"])
                    plan = self._create_basic_adjustment_plan(sat_idx, limited_satellites, target, orbit_type)

                    # 如果燃料不足，返回错误
                    if max_fuel is not None and plan["fuel_cost"] > max_fuel:
                        return None, "燃料不足，无法执行调整", 0.0

                    return plan, "成功生成轨道调整方案（回退方案）", confidence / 2  # 降低置信度
                else:
                    return None, "动作索引超出范围", 0.0

            return plan, "成功生成轨道调整方案", confidence

        except Exception as e:
            # 记录详细错误
            import traceback
            logger.error(f"决策过程出错: {str(e)}")
            logger.error(traceback.format_exc())

            # 尝试提供一个紧急方案
            try:
                # 选择第一颗卫星作为备选
                limited_satellites = satellites[:self.max_satellites]
                if limited_satellites:
                    sat_idx = 0
                    satellite = limited_satellites[sat_idx]
                    orbit_type = self._get_orbit_type(satellite["orbit_height"])
                    plan = self._create_basic_adjustment_plan(sat_idx, limited_satellites, target, orbit_type)

                    return plan, f"决策过程出错，提供紧急方案: {str(e)}", 0.1
                else:
                    return None, f"无可用卫星: {str(e)}", 0.0
            except:
                # 如果连紧急方案都无法创建，只能返回错误
                return None, f"决策过程出错: {str(e)}", 0.0

    def _build_state(self, satellites, target):
        """构建状态向量 - 修复版本"""
        state = np.zeros(self.state_size)

        # 目标位置(归一化) - 2个元素
        state[0] = target["lat"] / 90.0
        state[1] = target["lng"] / 180.0

        # 卫星信息 - 每颗卫星4个特征，最多3颗卫星
        sat_count = min(self.max_satellites, len(satellites))

        for i in range(sat_count):
            sat = satellites[i]
            base_idx = 2 + i * 4  # 基础索引：2 + 卫星编号 * 4

            # 确保不会越界
            if base_idx + 3 < self.state_size:
                # 轨道高度 (归一化到0-1)
                state[base_idx] = min(1.0, sat["orbit_height"] / 36000.0)

                # 轨道倾角 (归一化到0-1)
                state[base_idx + 1] = sat["inclination"] / 180.0

                # 卫星与目标的纬度差异 (归一化到0-1)
                lat_diff = abs(sat["inclination"] - abs(target["lat"])) / 90.0
                state[base_idx + 2] = min(1.0, lat_diff)

                # 目标覆盖度 (0-1)
                state[base_idx + 3] = self._calculate_coverage(sat, target)
            else:
                logger.warning(f"状态索引 {base_idx + 3} 超出范围 {self.state_size}")
                break

        return state

    def _get_feasible_actions(self, action_probs, satellites, target, max_fuel=None):
        """获取可行的动作列表，考虑燃料约束和覆盖度提升 - 修复版本"""
        feasible_actions = {}

        sat_count = min(self.max_satellites, len(satellites))

        for sat_idx in range(sat_count):
            satellite = satellites[sat_idx]

            # 获取卫星轨道类型
            orbit_type = self._get_orbit_type(satellite["orbit_height"])

            # 当前卫星的覆盖度
            current_coverage = self._calculate_coverage(satellite, target)

            # 计算目标的特性
            target_distance_from_equator = abs(target["lat"])
            is_high_latitude = target_distance_from_equator > 60
            is_low_latitude = target_distance_from_equator < 30

            # 卫星轨道与目标纬度的差异
            inclination_diff = abs(satellite["inclination"] - target_distance_from_equator)

            for adjust_type in range(3):  # 0:高度, 1:倾角, 2:升交点
                action_idx = sat_idx * 3 + adjust_type

                # 确保动作索引在有效范围内
                if action_idx >= len(action_probs):
                    continue

                action_prob = action_probs[action_idx]

                print(f"处理动作: sat_idx={sat_idx}, adjust_type={adjust_type}, action_idx={action_idx}, prob={action_prob:.4f}")

                # 基于目标特性和卫星特性的动作偏好
                action_bias = 1.0  # 默认无偏好

                # 根据轨道与目标的关系，调整动作偏好
                if adjust_type == 0:  # 高度调整
                    action_bias = 1.0  # 高度调整基础权重
                elif adjust_type == 1:  # 倾角调整
                    # 如果卫星倾角与目标纬度差异较大，倾角调整更重要
                    if inclination_diff > 10:
                        action_bias = 2.0  # 增加倾角调整权重
                    elif inclination_diff > 5:
                        action_bias = 1.5
                    else:
                        action_bias = 1.2
                elif adjust_type == 2:  # 升交点调整
                    # 对于能覆盖目标的卫星，升交点调整可以提高质量
                    if satellite["inclination"] >= target_distance_from_equator:
                        action_bias = 1.8  # 增加升交点调整权重
                    else:
                        action_bias = 1.3

                # 应用动作偏好和概率阈值
                effective_prob = action_prob * action_bias

                # 跳过概率太低的动作
                threshold = 0.03  # 降低阈值以允许更多动作

                # 根据燃料限制调整阈值
                if max_fuel is not None:
                    if max_fuel < 20:  # 燃料非常有限
                        threshold = 0.10
                    elif max_fuel < 40:  # 燃料有限
                        threshold = 0.05

                if effective_prob < threshold:
                    continue

                # 计算燃料消耗
                fuel_cost = self._estimate_fuel_cost(satellite, adjust_type, orbit_type)

                # 检查燃料限制
                if max_fuel is not None and fuel_cost > max_fuel:
                    continue

                # 模拟调整后的覆盖情况
                adjusted_sat = self._simulate_adjustment(satellite.copy(), adjust_type, orbit_type, target)
                new_coverage = self._calculate_coverage(adjusted_sat, target)

                # 计算覆盖提升
                coverage_improvement = new_coverage - current_coverage

                # 降低最小提升要求，允许更多动作
                min_improvement_required = 0.005  # 降低最小提升要求

                # 如果燃料有限，要求更大的提升
                if max_fuel is not None:
                    if max_fuel < 20:
                        min_improvement_required = 0.05
                    elif max_fuel < 40:
                        min_improvement_required = 0.02

                # 即使覆盖提升很小，也允许执行
                if coverage_improvement > min_improvement_required or coverage_improvement > -0.1:
                    # 调整类型权重 - 确保所有类型都有机会
                    type_weights = [1.0, 1.5, 1.3]  # 高度、倾角、升交点的权重

                    # 计算动作得分
                    if coverage_improvement > 0:
                        fuel_efficiency = coverage_improvement / (fuel_cost * 0.1)
                        score = (coverage_improvement * 10.0) * effective_prob * fuel_efficiency * type_weights[adjust_type]
                    else:
                        # 即使覆盖度没有提升，也给予基础分数
                        score = effective_prob * type_weights[adjust_type] * 0.1

                    feasible_actions[action_idx] = score
                    print(f"添加可行动作: action_idx={action_idx}, score={score:.4f}, coverage_improvement={coverage_improvement:.4f}")

        return feasible_actions

    def _calculate_coverage(self, satellite, target):
        """计算卫星对目标的覆盖程度，返回0-1之间的值，1表示完全覆盖"""
        # 地球半径(km)
        earth_radius = 6371
        orbit_height = satellite["orbit_height"]

        # 简化计算：假设卫星位于轨道上与目标最近的点
        # 先检查卫星是否可能覆盖目标的纬度
        sat_inclination = satellite["inclination"]
        target_lat = target["lat"]

        # 如果目标纬度超出卫星轨道倾角范围，则无法覆盖
        max_lat = sat_inclination if sat_inclination <= 90 else 180 - sat_inclination
        if abs(target_lat) > max_lat:
            return 0.0

        # 计算卫星地平线可见距离
        # 简化公式: distance = sqrt(2 * Re * h + h^2) 其中Re是地球半径，h是轨道高度
        horizon_distance = math.sqrt(2 * earth_radius * orbit_height + orbit_height ** 2)

        # 计算卫星对该点的覆盖程度（简化为线性函数）
        # 实际中应该考虑更复杂的覆盖模型，包括卫星当前位置等
        coverage_factor = 0.8 * (max_lat - abs(target_lat)) / max_lat

        # 低轨卫星覆盖面积小但分辨率高，高轨卫星覆盖面积大但分辨率低
        if orbit_height < 1000:  # LEO
            return min(1.0, coverage_factor * 1.2)
        elif orbit_height < 20000:  # MEO
            return min(1.0, coverage_factor * 1.0)
        else:  # GEO
            return min(1.0, coverage_factor * 0.8)

    def _get_orbit_type(self, orbit_height):
        """根据轨道高度确定轨道类型"""
        if orbit_height < 1000:
            return "leo"  # 低轨道卫星
        elif orbit_height < 35000:
            return "meo"  # 中轨道卫星
        else:
            return "geo"  # 地球同步卫星

    def _estimate_fuel_cost(self, satellite, adjust_type, orbit_type):
        """估计轨道调整的燃料消耗"""
        # 基础消耗
        if adjust_type == 0:  # 高度调整
            base_cost = self.fuel_consumption["base_cost"]["height"]
        elif adjust_type == 1:  # 倾角调整
            base_cost = self.fuel_consumption["base_cost"]["inclination"]
        else:  # 升交点调整
            base_cost = self.fuel_consumption["base_cost"]["raan"]

        # 轨道类型系数
        orbit_factor = self.fuel_consumption["orbit_factor"][orbit_type]

        # 卫星质量因素(假设与轨道高度正相关)
        mass_factor = 0.5 + (satellite["orbit_height"] / 36000.0) * 0.5

        return base_cost * orbit_factor * mass_factor

    def _simulate_adjustment(self, satellite, adjust_type, orbit_type, target=None):
        """模拟轨道调整后的卫星参数，考虑目标位置特性"""
        if adjust_type == 0:  # 高度调整
            # 获取该轨道类型的高度调整范围
            height_range = self.orbit_params["height_adjust"][orbit_type]

            # 确定调整方向和幅度
            if target is not None:
                target_lat = abs(target["lat"])

                # 对于高纬度目标
                if target_lat > 60:
                    if satellite["orbit_height"] < 1000:
                        # 低轨卫星需要更高轨道以增加覆盖范围
                        adjustment = abs(height_range[1] * 0.7)
                    else:
                        # 高轨道卫星可能需要降低以提高分辨率
                        adjustment = -abs(height_range[0] * 0.5)
                # 对于中纬度目标
                elif 30 <= target_lat <= 60:
                    if satellite["orbit_height"] < 1000:
                        # 轻微提高轨道
                        adjustment = abs(height_range[1] * 0.4)
                    elif satellite["orbit_height"] > 10000:
                        # 轻微降低轨道
                        adjustment = -abs(height_range[0] * 0.3)
                    else:
                        # 保持中等高度
                        adjustment = height_range[1] * 0.1
                # 对于低纬度目标
                else:
                    if satellite["orbit_height"] > 5000:
                        # 降低轨道以提高分辨率
                        adjustment = -abs(height_range[0] * 0.6)
                    else:
                        # 提高轨道以增加覆盖时长
                        adjustment = abs(height_range[1] * 0.3)
            else:
                # 无目标信息时的默认调整
                if satellite["orbit_height"] > 5000:
                    adjustment = -abs((height_range[1] - height_range[0]) * 0.5)
                else:
                    adjustment = abs((height_range[1] - height_range[0]) * 0.5)

            satellite["orbit_height"] = max(300, satellite["orbit_height"] + adjustment)

        elif adjust_type == 1:  # 倾角调整
            # 获取该轨道类型的倾角调整范围
            inc_range = self.orbit_params["inclination_adjust"][orbit_type]

            if target is not None:
                target_lat = abs(target["lat"])
                current_inc = satellite["inclination"]

                # 计算最佳倾角 - 对于大多数情况，略高于目标纬度是理想的
                optimal_inc = min(target_lat + 5.0, 98.0)  # 加上一些余量，但不超过98度

                # 计算需要的调整
                inc_diff = optimal_inc - current_inc

                # 确定调整幅度
                if abs(inc_diff) > 5:
                    # 如果差异太大，做较大调整但不超过范围限制
                    if inc_diff > 0:
                        adjustment = min(inc_range[1], 5.0)
                    else:
                        adjustment = max(inc_range[0], -5.0)
                else:
                    # 否则做精确调整
                    adjustment = inc_diff
            else:
                # 无目标信息时的默认调整
                if satellite["inclination"] < 60:
                    adjustment = abs(inc_range[1] * 0.8)
                else:
                    adjustment = -abs(inc_range[0] * 0.5)

            satellite["inclination"] = max(0, min(180, satellite["inclination"] + adjustment))

        else:  # 升交点调整
            # 获取升交点调整范围
            raan_range = self.orbit_params["raan_adjust"][orbit_type]

            # 如果有目标信息，设置升交点以经过目标位置
            if target is not None:
                satellite["target_lng"] = target["lng"]  # 记录目标经度以便优化轨道

            # 标记为已调整升交点
            satellite["adjusted_raan"] = True

            # 增加特殊标记表示是针对特定目标的优化
            if target is not None:
                satellite["raan_optimized_for"] = {
                    "lat": target["lat"],
                    "lng": target["lng"]
                }

        return satellite

    def _create_basic_adjustment_plan(self, sat_idx, satellites, target, orbit_type):
        """创建一个基本的调整方案，确保总是返回一些行动"""
        satellite = satellites[sat_idx]

        # 默认调整轨道高度或倾角，以提高覆盖度
        if satellite["inclination"] < abs(target["lat"]):
            # 倾角太小，无法覆盖目标纬度，增加倾角
            new_incl = abs(target["lat"]) + 5  # 增加5度作为余量
            details = f"将轨道倾角从 {satellite['inclination']}° 调整至 {new_incl:.1f}°"
            adjustment_name = "倾角调整"
            adjust_type = 1
        else:
            # 调整轨道高度以改善覆盖
            if satellite["orbit_height"] > 5000:
                # 高轨卫星降低高度以提高分辨率
                new_height = satellite["orbit_height"] * 0.9  # 降低10%
            else:
                # 低轨卫星提高高度以增加覆盖面积
                new_height = satellite["orbit_height"] * 1.1  # 提高10%

            details = f"将轨道高度从 {satellite['orbit_height']} km 调整至 {new_height:.1f} km"
            adjustment_name = "高度调整"
            adjust_type = 0

        # 估算燃料消耗
        fuel_cost = self._estimate_fuel_cost(satellite, adjust_type, orbit_type)

        # 估算执行时间
        exec_hours = 4 + random.randint(0, 4)  # 4-8小时

        # 创建方案
        plan = {
            "satellite_id": satellite["id"],
            "satellite_name": satellite["name"],
            "orbit_type": orbit_type.upper(),
            "adjustment_type": adjust_type,
            "adjustment_name": adjustment_name,
            "details": details,
            "fuel_cost": fuel_cost,
            "execution_time": f"{exec_hours} 小时",
            "exec_hours": exec_hours,
            "target": target
        }

        return plan

    def _create_adjustment_plan(self, action_idx, satellites, target):
        """根据动作索引创建调整方案 - 修复版本"""
        sat_idx = action_idx // 3
        adjust_type = action_idx % 3

        print(f"创建调整方案: action_idx={action_idx}, sat_idx={sat_idx}, adjust_type={adjust_type}")
        print(f"调整类型含义: 0=高度, 1=倾角, 2=升交点, 当前={adjust_type}")

        if sat_idx >= len(satellites):
            print(f"卫星索引 {sat_idx} 超出范围 {len(satellites)}")
            return None

        satellite = satellites[sat_idx]
        orbit_type = self._get_orbit_type(satellite["orbit_height"])

        # 记录原始参数和覆盖率
        original_coverage = self._calculate_coverage(satellite, target)

        # 获取目标特性
        target_lat = abs(target["lat"])
        target_lng = target["lng"]
        is_high_latitude = target_lat > 60
        is_mid_latitude = 30 <= target_lat <= 60
        is_low_latitude = target_lat < 30

        adjustment_name_map = {0: "高度调整", 1: "倾角调整", 2: "升交点调整"}
        adjustment_name = adjustment_name_map[adjust_type]

        print(f"执行 {adjustment_name} for satellite {satellite['name']}")

        if adjust_type == 0:  # 高度调整
            # 根据目标位置选择最佳高度调整策略
            height_range = self.orbit_params["height_adjust"][orbit_type]

            if is_high_latitude:
                if satellite["orbit_height"] < 1000:
                    # 高纬度区域的低轨卫星 - 提高轨道以增加覆盖范围
                    adjustment = height_range[1] * 0.7  # 使用70%的最大正向调整
                    direction = "提高"
                    reason = "增加对高纬度区域的覆盖范围"
                else:
                    # 高纬度区域的高轨卫星 - 轻微降低以提高分辨率
                    adjustment = height_range[0] * 0.5  # 使用50%的最大负向调整
                    direction = "降低"
                    reason = "提高对高纬度区域的成像分辨率"
            elif is_mid_latitude:
                if satellite["orbit_height"] < 1000:
                    # 中纬度区域的低轨卫星 - 适度提高
                    adjustment = height_range[1] * 0.4
                    direction = "提高"
                    reason = "优化对中纬度区域的覆盖"
                elif satellite["orbit_height"] > 10000:
                    # 中纬度区域的高轨卫星 - 适度降低
                    adjustment = height_range[0] * 0.3
                    direction = "降低"
                    reason = "优化对中纬度区域的成像质量"
                else:
                    # 中轨卫星 - 微调
                    adjustment = (random.random() * 2 - 1) * height_range[1] * 0.2  # -20%到+20%的随机调整
                    direction = "调整"
                    reason = "微调轨道高度以优化性能"
            else:  # 低纬度
                if satellite["orbit_height"] > 5000:
                    # 低纬度区域的高轨卫星 - 明显降低以提高分辨率
                    adjustment = height_range[0] * 0.6
                    direction = "降低"
                    reason = "提高对低纬度目标区域的成像分辨率"
                else:
                    # 低纬度区域的低轨卫星 - 适度提高以增加覆盖时长
                    adjustment = height_range[1] * 0.3
                    direction = "提高"
                    reason = "增加对低纬度区域的覆盖时长"

            # 应用调整
            new_height = max(300, satellite["orbit_height"] + adjustment)
            details = f"将轨道高度从 {satellite['orbit_height']} km {direction}至 {new_height:.1f} km，以{reason}"

            # 计算新覆盖率
            adjusted_satellite = satellite.copy()
            adjusted_satellite["orbit_height"] = new_height

        elif adjust_type == 1:  # 倾角调整
            # 获取倾角调整范围
            inc_range = self.orbit_params["inclination_adjust"][orbit_type]

            # 计算目标的最佳倾角 (通常是目标纬度+一些余量)
            optimal_inclination = min(98.0, target_lat + 5.0)  # 不超过98度
            current_incl = satellite["inclination"]
            incl_diff = optimal_inclination - current_incl

            # 根据差异确定调整策略
            if abs(incl_diff) > 5:
                # 差异大 - 较大调整
                if incl_diff > 0:
                    adjustment = min(inc_range[1], 5.0)  # 不超过最大允许调整
                    direction = "增加"
                else:
                    adjustment = max(inc_range[0], -5.0)  # 不小于最小允许调整
                    direction = "减少"
                reason = f"显著改善对目标纬度 {target_lat:.1f}° 的覆盖"
            elif abs(incl_diff) > 2:
                # 中等差异 - 中等调整
                adjustment = incl_diff
                direction = "调整"
                reason = f"优化对目标纬度 {target_lat:.1f}° 的覆盖"
            else:
                # 小差异 - 精细调整
                adjustment = incl_diff
                direction = "微调"
                reason = f"精细优化对目标纬度 {target_lat:.1f}° 的覆盖"

            # 应用调整
            new_incl = max(0, min(180, current_incl + adjustment))
            details = f"将轨道倾角从 {current_incl}° {direction}至 {new_incl:.1f}°，以{reason}"

            # 计算新覆盖率
            adjusted_satellite = satellite.copy()
            adjusted_satellite["inclination"] = new_incl

        else:  # 升交点调整
            # 升交点调整范围
            raan_range = self.orbit_params["raan_adjust"][orbit_type]

            # 确定调整策略
            if is_high_latitude:
                reason = f"使轨道地面轨迹通过高纬度目标区域 ({target_lat:.1f}°, {target_lng:.1f}°)"
            elif is_mid_latitude:
                reason = f"优化对中纬度目标区域 ({target_lat:.1f}°, {target_lng:.1f}°) 的过境时间"
            else:
                reason = f"使轨道地面轨迹接近目标位置 ({target_lat:.1f}°, {target_lng:.1f}°)"

            details = f"调整卫星升交点，{reason}"

            # 计算新覆盖率
            adjusted_satellite = satellite.copy()
            adjusted_satellite["adjusted_raan"] = True
            adjusted_satellite["raan_optimized_for"] = {
                "lat": target["lat"],
                "lng": target["lng"]
            }

        # 计算燃料消耗
        fuel_cost = self._estimate_fuel_cost(satellite, adjust_type, orbit_type)

        # 计算新覆盖率
        new_coverage = self._calculate_coverage(adjusted_satellite, target)

        # 计算覆盖率变化
        coverage_change = new_coverage - original_coverage
        coverage_change_percent = coverage_change * 100  # 转换为百分比

        # 估算执行时间 - 不同的调整类型有不同的执行时间
        if adjust_type == 0:  # 高度调整耗时最长
            exec_hours = random.randint(6, 12)
        elif adjust_type == 1:  # 倾角调整次之
            exec_hours = random.randint(4, 8)
        else:  # 升交点调整较快
            exec_hours = random.randint(2, 6)

        # 创建完整的调整计划
        plan = {
            "satellite_id": satellite["id"],
            "satellite_name": satellite["name"],
            "orbit_type": orbit_type.upper(),
            "adjustment_type": adjust_type,
            "adjustment_name": adjustment_name,
            "details": details,
            "fuel_cost": fuel_cost,
            "execution_time": f"{exec_hours} 小时",
            "exec_hours": exec_hours,
            "target": target,
            "original_coverage": original_coverage * 100,  # 转换为百分比
            "new_coverage": new_coverage * 100,  # 转换为百分比
            "coverage_change": coverage_change_percent
        }

        print(f"创建的调整计划: {adjustment_name}, 覆盖率变化: {coverage_change_percent:.2f}%")
        return plan

    def save_model(self, file_path=None):
        """保存训练好的模型 - 修复版本"""
        if not self.is_trained:
            return False, "模型未训练，无法保存"

        try:
            # 确保停止所有训练活动
            if self.stop_training:
                time.sleep(0.5)  # 等待训练线程停止

            # 默认保存路径
            if file_path is None:
                file_path = 'models/orbit_adjust_model'

            # 创建模型目录
            model_dir = Path(file_path).parent
            model_dir.mkdir(exist_ok=True, parents=True)

            # 确保文件路径有正确的扩展名
            if not file_path.endswith('.keras'):
                file_path = file_path + '.keras'

            # 保存模型 - 使用推荐的.keras格式
            self.global_model.save(file_path, save_format='keras')

            # 保存训练历史和元数据
            metadata = {
                'training_progress': self.training_progress,
                'best_reward': self.best_reward,
                'avg_reward': self.avg_reward,
                'rewards_history': self.rewards_history[-100:],  # 只保存最近100个
                'loss_history': self.loss_history[-100:],  # 只保存最近100个
                'state_size': self.state_size,
                'action_size': self.action_size,
                'max_satellites': self.max_satellites,  # 保存重要配置
                'model_version': '2.0',  # 更新版本号
                'save_time': datetime.datetime.now().isoformat()
            }

            metadata_path = file_path.replace('.keras', '_metadata.json')
            with open(metadata_path, 'w', encoding='utf-8') as f:
                json.dump(metadata, f, indent=2, ensure_ascii=False)

            logger.info(f"模型已保存到 {file_path}")
            return True, f"模型已保存到 {file_path}"

        except Exception as e:
            error_msg = f"保存模型失败: {str(e)}"
            logger.error(error_msg)
            return False, error_msg

    def load_model(self, file_path=None):
        """加载已训练的模型 - 修复版本"""
        try:
            # 默认加载路径
            if file_path is None:
                file_path = 'models/orbit_adjust_model.keras'

            # 确保文件路径有正确的扩展名
            if not file_path.endswith('.keras'):
                file_path = file_path + '.keras'

            if not Path(file_path).exists():
                return False, f"模型文件不存在: {file_path}"

            # 停止任何正在进行的训练
            self.stop_training = True
            time.sleep(0.5)

            # 加载元数据（如果存在）先检查兼容性
            metadata_path = file_path.replace('.keras', '_metadata.json')
            if Path(metadata_path).exists():
                try:
                    with open(metadata_path, 'r', encoding='utf-8') as f:
                        metadata = json.load(f)

                    # 检查模型兼容性
                    saved_state_size = metadata.get('state_size', self.state_size)
                    saved_action_size = metadata.get('action_size', self.action_size)

                    if saved_state_size != self.state_size or saved_action_size != self.action_size:
                        logger.warning(f"模型尺寸不匹配: 保存的({saved_state_size}, {saved_action_size}) vs 当前的({self.state_size}, {self.action_size})")
                        return False, f"模型尺寸不匹配，无法加载。请重新训练模型。"

                except Exception as meta_e:
                    logger.warning(f"加载元数据失败: {str(meta_e)}")

            # 加载模型
            self.global_model = tf.keras.models.load_model(file_path)

            # 重新创建优化器（加载的模型不包含优化器状态）
            self.optimizer = tf.keras.optimizers.Adam(learning_rate=self.learning_rate)

            # 恢复元数据
            if Path(metadata_path).exists():
                try:
                    with open(metadata_path, 'r', encoding='utf-8') as f:
                        metadata = json.load(f)

                    # 恢复训练历史
                    self.training_progress = metadata.get('training_progress', 100)
                    self.best_reward = metadata.get('best_reward', 0)
                    self.avg_reward = metadata.get('avg_reward', 0)
                    self.rewards_history = metadata.get('rewards_history', [])
                    self.loss_history = metadata.get('loss_history', [])

                    logger.info(f"元数据已加载，最佳奖励: {self.best_reward:.2f}")

                except Exception as meta_e:
                    logger.warning(f"加载元数据失败: {str(meta_e)}")

            self.is_trained = True
            self.stop_training = False

            logger.info(f"模型已从 {file_path} 加载成功")
            return True, "模型加载成功"

        except Exception as e:
            error_msg = f"加载模型失败: {str(e)}"
            logger.error(error_msg)
            return False, error_msg


class A3CWorker(threading.Thread, QObject):
    """A3C工作线程，用于并行训练"""

    # 进度信号
    progress_signal = pyqtSignal(float)

    def __init__(self, worker_id, global_model, optimizer, env, gamma, max_episodes, entropy_beta, parent):
        threading.Thread.__init__(self)
        QObject.__init__(self)

        self.worker_id = worker_id
        self.global_model = global_model
        self.optimizer = optimizer
        self.env = env
        self.gamma = gamma
        self.max_episodes = max_episodes
        self.entropy_beta = entropy_beta
        self.parent = parent

        # 创建本地模型
        self.local_model = tf.keras.models.clone_model(global_model)
        self.local_model.set_weights(global_model.get_weights())

        # 跟踪状态
        self.latest_reward = 0
        self.running = False

    def run(self):
        """运行工作线程"""
        self.running = True

        try:  # 添加异常处理
            for episode in range(self.max_episodes):
                # 检查是否停止训练
                if self.parent.stop_training:
                    break

                # 重置环境
                state = self.env.reset()
                done = False
                total_reward = 0

                # 经验存储
                states, actions, rewards = [], [], []

                # 单个回合的决策循环
                while not done and not self.parent.stop_training:
                    # 使用本地模型预测动作
                    prediction = self.local_model(np.array([state]))
                    action_logits = prediction[0, :-1]
                    value = prediction[0, -1]

                    # 使用softmax计算动作概率
                    action_probs = tf.nn.softmax(action_logits).numpy()

                    # 根据概率选择动作
                    action = np.random.choice(len(action_probs), p=action_probs)

                    # 执行动作
                    next_state, reward, done = self.env.step(action)

                    # 保存训练数据
                    states.append(state)
                    actions.append(action)
                    rewards.append(reward)

                    state = next_state
                    total_reward += reward

                # 使用收集的数据进行优化，确保数据不为空且形状正确
                if len(states) > 1 and not self.parent.stop_training:  # 确保至少有2个状态
                    try:
                        # 计算累积回报
                        discounted_rewards = self._compute_returns(rewards)

                        # 确保所有数据形状一致
                        states_array = np.vstack(states)
                        actions_array = np.array(actions)
                        discounted_rewards_array = np.array(discounted_rewards, dtype=np.float32)

                        # 检查数据形状，确保一致性
                        batch_size = states_array.shape[0]
                        if (batch_size > 0 and
                                actions_array.shape[0] == batch_size and
                                discounted_rewards_array.shape[0] == batch_size):

                            # 执行梯度更新
                            self._update_global_model(states_array, actions_array, discounted_rewards_array)

                            # 同步本地模型和全局模型
                            self.local_model.set_weights(self.global_model.get_weights())

                            # 保存奖励
                            self.latest_reward = total_reward
                            self.parent.rewards_history.append(total_reward)

                            # 计算平均奖励
                            if len(self.parent.rewards_history) > 0:
                                self.parent.avg_reward = sum(self.parent.rewards_history[-20:]) / min(
                                    len(self.parent.rewards_history), 20)

                            # 更新最佳奖励
                            if total_reward > self.parent.best_reward:
                                self.parent.best_reward = total_reward
                        else:
                            logger.warning(f"Worker {self.worker_id}: 批处理大小不一致，跳过更新")
                    except Exception as batch_error:
                        logger.error(f"Worker {self.worker_id} 批处理错误: {str(batch_error)}")

                # 发送进度更新
                progress = (episode + 1) / self.max_episodes * 100
                self.progress_signal.emit(progress)

                # 打印训练信息
                if episode % 10 == 0:
                    print(
                        f"Worker {self.worker_id}, Episode {episode}/{self.max_episodes}, Reward: {total_reward:.2f}, Avg: {self.parent.avg_reward:.2f}")

        except Exception as e:
            logger.error(f"Worker {self.worker_id} error: {str(e)}")
        finally:
            self.running = False

    def _compute_returns(self, rewards):
        """计算累积折扣回报"""
        returns = np.zeros_like(rewards, dtype=np.float32)
        running_add = 0

        for t in reversed(range(len(rewards))):
            running_add = running_add * self.gamma + rewards[t]
            returns[t] = running_add

        # 归一化回报
        if len(returns) > 1:
            returns = (returns - np.mean(returns)) / (np.std(returns) + 1e-10)

        return returns

    @tf.function
    def _update_global_model(self, states, actions, returns):
        """更新全局模型参数"""
        with tf.GradientTape() as tape:
            # 从模型获取预测
            prediction = self.local_model(states)
            logits = prediction[:, :-1]
            values = prediction[:, -1]

            # 确保形状兼容 - 修复形状问题
            action_size = self.parent.action_size

            # 将returns转换为正确的形状，确保与values匹配
            returns = tf.reshape(returns, [-1])
            values = tf.reshape(values, [-1])
            actions = tf.reshape(actions, [-1])

            # 计算优势
            advantages = returns - values

            # 策略损失(使用交叉熵)
            action_one_hot = tf.one_hot(actions, action_size)
            log_probs = tf.nn.log_softmax(logits)
            selected_log_probs = tf.reduce_sum(log_probs * action_one_hot, axis=1)

            # 确保advantages的形状与selected_log_probs匹配
            advantages = tf.reshape(advantages, tf.shape(selected_log_probs))

            policy_loss = -tf.reduce_mean(selected_log_probs * advantages)

            # 值函数损失
            value_loss = 0.5 * tf.reduce_mean(tf.square(returns - values))

            # 熵正则化(鼓励探索)
            probs = tf.nn.softmax(logits)
            entropy = -tf.reduce_mean(tf.reduce_sum(probs * log_probs, axis=1))

            # 总损失
            total_loss = policy_loss + value_loss - self.entropy_beta * entropy

        # 计算梯度
        grads = tape.gradient(total_loss, self.local_model.trainable_variables)

        # 应用梯度裁剪，防止梯度爆炸
        clipped_grads, _ = tf.clip_by_global_norm(grads, 40.0)

        # 使用优化器将梯度应用到全局模型
        self.optimizer.apply_gradients(zip(clipped_grads, self.global_model.trainable_variables))

        # 记录损失值用于调试
        self.parent.loss_history.append(float(total_loss))

        # 返回各个损失分量以便监控
        return float(policy_loss), float(value_loss), float(entropy), float(total_loss)

    def isRunning(self):
        """检查线程是否在运行"""
        return self.running


class SatelliteEnvironment:
    """卫星轨道调整强化学习环境 - 修复版本"""

    def __init__(self, satellites, target, max_satellites=3):
        """初始化环境"""
        # 确保至少有一个卫星
        if not satellites:
            raise ValueError("At least one satellite is required")

        # 限制卫星数量并复制数据，避免修改原始数据
        self.max_satellites = max_satellites
        limited_satellites = satellites[:max_satellites]
        self.original_satellites = [sat.copy() for sat in limited_satellites]
        self.satellites = [sat.copy() for sat in limited_satellites]
        self.target = target.copy()

        # 环境参数
        self.max_steps = 5  # 最大调整步数
        self.current_step = 0
        self.original_fuel = {sat["id"]: 100.0 for sat in self.satellites}  # 初始燃料100%
        self.current_fuel = self.original_fuel.copy()

        # 动作空间: 与模型中定义一致
        self.action_space_size = self.max_satellites * 3

        # 状态空间: 与模型中定义一致
        self.state_space_size = 2 + self.max_satellites * 4

        print(f"环境初始化: {len(self.satellites)}颗卫星, 动作空间={self.action_space_size}, 状态空间={self.state_space_size}")

    def reset(self):
        """重置环境为初始状态"""
        # 复制原始卫星数据
        self.satellites = [sat.copy() for sat in self.original_satellites]
        # 重置燃料
        self.current_fuel = self.original_fuel.copy()
        # 重置步数
        self.current_step = 0

        # 返回初始状态（确保形状正确）
        state = self._get_state()
        return state

    def step(self, action):
        """执行一步动作，返回新状态、奖励和是否结束"""
        # 递增步数
        self.current_step += 1

        # 解析动作
        sat_idx = action // 3  # 卫星索引
        adjust_type = action % 3  # 调整类型: 0=高度, 1=倾角, 2=升交点

        # 检查动作是否有效
        if sat_idx >= len(self.satellites):
            return self._get_state(), -10, True  # 无效动作，大惩罚并结束

        # 获取要调整的卫星
        satellite = self.satellites[sat_idx]
        sat_id = satellite["id"]

        # 获取轨道类型
        orbit_type = self._get_orbit_type(satellite["orbit_height"])

        # 计算燃料消耗
        fuel_cost = self._calculate_fuel_cost(satellite, adjust_type, orbit_type)

        # 检查燃料是否足够
        if self.current_fuel[sat_id] < fuel_cost:
            return self._get_state(), -5, False  # 燃料不足，惩罚但不结束

        # 消耗燃料
        self.current_fuel[sat_id] -= fuel_cost

        # 执行轨道调整
        success = self._adjust_orbit(satellite, adjust_type, orbit_type)

        # 计算调整后的覆盖情况
        new_coverage = self._calculate_coverage(satellite, self.target)
        all_coverages = [self._calculate_coverage(sat, self.target) for sat in self.satellites]
        max_coverage = max(all_coverages)

        # 计算奖励
        reward = self._calculate_reward(satellite, adjust_type, fuel_cost, new_coverage, max_coverage)

        # 检查是否结束
        done = self._is_done(max_coverage)

        return self._get_state(), reward, done

    def _get_state(self):
        """获取当前环境状态"""
        state = np.zeros(self.state_space_size)

        # 目标位置
        state[0] = self.target["lat"] / 90.0  # 归一化到[-1, 1]
        state[1] = self.target["lng"] / 180.0  # 归一化到[-1, 1]

        # 卫星信息
        sat_count = min(self.max_satellites, len(self.satellites))
        for i in range(sat_count):
            sat = self.satellites[i]
            base_idx = 2 + i * 4

            # 轨道高度
            state[base_idx] = min(1.0, sat["orbit_height"] / 36000.0)

            # 轨道倾角
            state[base_idx + 1] = sat["inclination"] / 180.0

            # 燃料状态
            fuel_ratio = self.current_fuel[sat["id"]] / 100.0
            state[base_idx + 2] = fuel_ratio

            # 覆盖度
            state[base_idx + 3] = self._calculate_coverage(sat, self.target)

        return state

    def _get_orbit_type(self, orbit_height):
        """获取轨道类型"""
        if orbit_height < 1000:
            return "leo"
        elif orbit_height < 35000:
            return "meo"
        else:
            return "geo"

    def _calculate_fuel_cost(self, satellite, adjust_type, orbit_type):
        """计算调整操作的燃料消耗"""
        # 基础消耗
        if adjust_type == 0:  # 高度调整
            base_cost = 10.0
        elif adjust_type == 1:  # 倾角调整
            base_cost = 15.0
        else:  # 升交点调整
            base_cost = 8.0

        # 轨道类型系数
        if orbit_type == "leo":
            orbit_factor = 1.0
        elif orbit_type == "meo":
            orbit_factor = 1.5
        else:  # geo
            orbit_factor = 2.0

        # 轨道高度/卫星质量因素
        mass_factor = 0.5 + (satellite["orbit_height"] / 36000.0) * 0.5

        return base_cost * orbit_factor * mass_factor

    def _adjust_orbit(self, satellite, adjust_type, orbit_type):
        """执行轨道调整"""
        # 调整参数范围
        height_ranges = {
            "leo": (-100, 100),
            "meo": (-300, 300),
            "geo": (-50, 50)
        }

        inclination_ranges = {
            "leo": (-5, 5),
            "meo": (-3, 3),
            "geo": (-1, 1)
        }

        raan_ranges = {
            "leo": (-10, 10),
            "meo": (-5, 5),
            "geo": (-2, 2)
        }

        if adjust_type == 0:  # 高度调整
            range_min, range_max = height_ranges[orbit_type]

            # 根据当前轨道高度决定调整方向
            if satellite["orbit_height"] > 5000:
                # 高轨卫星倾向于降低轨道以提高分辨率
                adjustment = random.uniform(range_min, min(0, range_max))
            else:
                # 低轨卫星倾向于提高轨道以增加覆盖
                adjustment = random.uniform(max(0, range_min), range_max)

            # 应用调整
            new_height = max(300, satellite["orbit_height"] + adjustment)
            satellite["orbit_height"] = new_height

        elif adjust_type == 1:  # 倾角调整
            range_min, range_max = inclination_ranges[orbit_type]

            # 尝试调整倾角以覆盖目标纬度
            target_lat = abs(self.target["lat"])
            current_inc = satellite["inclination"]

            if current_inc < target_lat:
                # 需要增加倾角
                adjustment = random.uniform(0, range_max)
            else:
                # 可以适当减小倾角
                adjustment = random.uniform(range_min, 0)

            # 应用调整
            new_inc = max(0, min(180, current_inc + adjustment))
            satellite["inclination"] = new_inc

        else:  # 升交点调整
            # 实际系统中应该计算最佳升交点使卫星轨道通过目标点
            # 这里简化为改变一个状态标志
            satellite["adjusted_raan"] = True

        return True

    def _calculate_coverage(self, satellite, target):
        """计算卫星对目标的覆盖程度，返回0-1之间的值，1表示完全覆盖"""
        # 地球半径(km)
        earth_radius = 6371
        orbit_height = satellite["orbit_height"]

        # 先检查卫星是否可能覆盖目标的纬度
        sat_inclination = satellite["inclination"]
        target_lat = abs(target["lat"])

        # 如果目标纬度超出卫星轨道倾角范围，则无法覆盖
        max_lat = sat_inclination if sat_inclination <= 90 else 180 - sat_inclination
        if target_lat > max_lat:
            return 0.0

        # 计算卫星地平线可见距离
        horizon_distance = math.sqrt(2 * earth_radius * orbit_height + orbit_height ** 2)

        # 计算倾角覆盖因子 - 接近最大覆盖纬度时覆盖质量降低
        inclination_factor = 1.0
        if max_lat > 0:
            # 当目标纬度接近卫星最大覆盖纬度时，覆盖质量降低
            lat_ratio = target_lat / max_lat
            if lat_ratio > 0.8:
                inclination_factor = 1.0 - (lat_ratio - 0.8) * 2.0  # 0.8-1.0范围内线性降低
                inclination_factor = max(0.2, inclination_factor)  # 保证至少0.2的基础覆盖

        # 计算升交点覆盖因子 - 如果升交点已优化，提高覆盖质量
        raan_factor = 1.0
        if satellite.get("adjusted_raan", False):
            raan_factor = 1.2  # 基础提升

            # 如果针对当前目标优化过，额外提升
            if satellite.get("raan_optimized_for") and satellite["raan_optimized_for"]["lat"] == target["lat"] and \
                    abs(satellite["raan_optimized_for"]["lng"] - target["lng"]) < 10:
                raan_factor = 1.5  # 针对性优化提供更大提升

        # 轨道高度影响 - 不同高度适合不同类型的目标
        height_factor = 1.0
        if orbit_height < 1000:  # LEO
            # 低轨适合高分辨率，但覆盖时间短
            height_factor = 1.2 - target_lat / 90.0 * 0.4  # 低纬度效果更好
        elif orbit_height < 20000:  # MEO
            # 中轨平衡覆盖时间和分辨率
            height_factor = 1.0
        else:  # GEO
            # 高轨覆盖时间长但分辨率低
            if target_lat < 60:  # 低纬度地区GEO覆盖效果好
                height_factor = 1.0
            else:  # 高纬度地区GEO覆盖效果差
                height_factor = 0.8 - (target_lat - 60) / 30.0 * 0.7  # 60-90°纬度范围内从0.8降至0.1
                height_factor = max(0.1, height_factor)

        # 最终覆盖度计算 - 综合所有因素
        base_coverage = 0.7  # 基础覆盖水平
        coverage = base_coverage * inclination_factor * raan_factor * height_factor

        # 确保覆盖度在0-1范围内
        return min(1.0, max(0.0, coverage))

    def _calculate_reward(self, satellite, adjust_type, fuel_cost, new_coverage, max_coverage):
        """计算奖励值"""
        # 基础奖励: 覆盖提升 * 100
        old_coverage = self._calculate_coverage(satellite, self.target) - 0.1  # 假设有0.1的改进空间
        coverage_improvement = new_coverage - old_coverage
        reward = coverage_improvement * 150  # 增加覆盖率改善的权重

        # 如果是当前最好的覆盖，额外奖励
        if new_coverage >= 0.8:
            reward += 70  # 增加高覆盖度奖励
        elif new_coverage >= 0.6:
            reward += 30  # 增加中覆盖度奖励
        elif new_coverage >= 0.4:
            reward += 10  # 添加低覆盖度的小奖励

        # 燃料消耗惩罚 - 减轻惩罚
        reward -= fuel_cost * 1.5

        # 步数惩罚 - 减轻惩罚
        reward -= self.current_step * 3

        # 调整类型奖励 - 鼓励多样化的调整类型
        if adjust_type == 0:  # 高度调整
            reward += 5  # 高度调整基础奖励
        elif adjust_type == 1:  # 倾角调整
            reward += 15  # 倾角调整更高奖励
        elif adjust_type == 2:  # 升交点调整
            reward += 10  # 升交点调整中等奖励

        # 防止极端的负奖励
        reward = max(-50, reward)

        return reward

    def _is_done(self, max_coverage):
        """检查是否满足终止条件"""
        # 如果有卫星达到高覆盖率，或达到最大步数，则终止
        if max_coverage >= 0.8 or self.current_step >= self.max_steps:
            return True
        return False


class OrbitAdjustmentDialog(QDialog):
    """卫星轨道调整对话框 - 修复版本"""

    # 定义信号
    adjustment_completed = pyqtSignal(dict)

    def __init__(self, satellites, target, parent=None):
        super().__init__(parent)
        self.satellites = satellites
        self.target = target
        self.model = SatelliteOrbitAdjustModel()
        self.selected_plan = None

        self.setWindowTitle("卫星轨道调整")
        self.setMinimumWidth(800)
        self.setMinimumHeight(600)
        self.initUI()

    def initUI(self):
        main_layout = QVBoxLayout()

        # 创建分割视图
        splitter = QSplitter(Qt.Vertical)
        splitter.setChildrenCollapsible(False)

        # 上半部分: 目标信息与卫星覆盖状态
        top_widget = QWidget()
        top_layout = QVBoxLayout(top_widget)

        # 目标信息区域
        target_group = QGroupBox("目标信息")
        target_layout = QFormLayout()
        target_layout.addRow(QLabel("<b>目标名称:</b>"), QLabel(self.target.get("name", "未命名目标")))
        target_layout.addRow(QLabel("<b>目标坐标:</b>"),
                             QLabel(f"{self.target['lat']:.4f}°N, {self.target['lng']:.4f}°E"))
        target_group.setLayout(target_layout)
        top_layout.addWidget(target_group)

        # 卫星覆盖状态
        coverage_group = QGroupBox("当前卫星覆盖状态")
        coverage_layout = QVBoxLayout()

        self.status_label = QLabel("正在分析目标可观测性...")
        coverage_layout.addWidget(self.status_label)

        self.coverage_table = QTableWidget(0, 4)
        self.coverage_table.setHorizontalHeaderLabels(["卫星", "覆盖度", "燃料", "状态"])
        self.coverage_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.coverage_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.coverage_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.coverage_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.coverage_table.setSelectionBehavior(QTableWidget.SelectRows)
        coverage_layout.addWidget(self.coverage_table)

        coverage_group.setLayout(coverage_layout)
        top_layout.addWidget(coverage_group)

        # 将上半部分添加到分割器
        splitter.addWidget(top_widget)

        # 下半部分: A3C模型与调整建议
        bottom_widget = QWidget()
        bottom_layout = QVBoxLayout(bottom_widget)

        # A3C模型状态
        model_group = QGroupBox("A3C强化学习模型")
        model_layout = QVBoxLayout()

        model_status_layout = QHBoxLayout()
        self.model_status_label = QLabel("模型状态: 未训练")
        model_status_layout.addWidget(self.model_status_label)

        self.train_button = QPushButton("训练模型")
        self.train_button.clicked.connect(self.train_model)
        model_status_layout.addWidget(self.train_button)

        # 修复：正确连接保存和加载按钮到模型的方法
        self.save_model_button = QPushButton("保存模型")
        self.save_model_button.clicked.connect(self.save_model)
        self.save_model_button.setEnabled(False)
        model_status_layout.addWidget(self.save_model_button)

        self.load_model_button = QPushButton("加载模型")
        self.load_model_button.clicked.connect(self.load_model)
        model_status_layout.addWidget(self.load_model_button)

        self.stop_button = QPushButton("停止训练")
        self.stop_button.clicked.connect(self.stop_training)
        self.stop_button.setEnabled(False)
        model_status_layout.addWidget(self.stop_button)

        model_layout.addLayout(model_status_layout)

        episodes_layout = QHBoxLayout()
        episodes_layout.addWidget(QLabel("训练回合数:"))
        self.episodes_spinbox = QSpinBox()
        self.episodes_spinbox.setRange(100, 5000)
        self.episodes_spinbox.setValue(1000)
        self.episodes_spinbox.setSingleStep(100)
        episodes_layout.addWidget(self.episodes_spinbox)
        model_layout.addLayout(episodes_layout)

        # 训练进度
        progress_layout = QHBoxLayout()
        progress_layout.addWidget(QLabel("训练进度:"))
        self.train_progress = QProgressBar()
        self.train_progress.setRange(0, 100)
        self.train_progress.setValue(0)
        progress_layout.addWidget(self.train_progress)
        model_layout.addLayout(progress_layout)

        # 训练结果
        results_layout = QHBoxLayout()
        results_layout.addWidget(QLabel("平均奖励:"))
        self.avg_reward_label = QLabel("0.0")
        results_layout.addWidget(self.avg_reward_label)
        results_layout.addWidget(QLabel("最佳奖励:"))
        self.best_reward_label = QLabel("0.0")
        results_layout.addWidget(self.best_reward_label)
        model_layout.addLayout(results_layout)

        model_group.setLayout(model_layout)
        bottom_layout.addWidget(model_group)

        # 轨道调整建议
        adjustment_group = QGroupBox("轨道调整建议")
        adjustment_layout = QVBoxLayout()

        self.suggestion_label = QLabel("请先训练模型以获取调整建议")
        adjustment_layout.addWidget(self.suggestion_label)

        # 调整方案详情
        self.plan_details = QTextEdit()
        self.plan_details.setReadOnly(True)
        self.plan_details.setMinimumHeight(150)
        self.plan_details.setVisible(False)
        adjustment_layout.addWidget(self.plan_details)

        # 燃料限制滑块
        fuel_layout = QHBoxLayout()
        fuel_layout.addWidget(QLabel("燃料限制:"))
        self.fuel_slider = QSlider(Qt.Horizontal)
        self.fuel_slider.setRange(10, 100)
        self.fuel_slider.setValue(50)
        self.fuel_slider.setTickPosition(QSlider.TicksBelow)
        self.fuel_slider.setTickInterval(10)
        fuel_layout.addWidget(self.fuel_slider)
        self.fuel_label = QLabel("50%")
        self.fuel_slider.valueChanged.connect(self.update_fuel_label)
        fuel_layout.addWidget(self.fuel_label)
        adjustment_layout.addLayout(fuel_layout)

        # 按钮区域
        button_layout = QHBoxLayout()

        self.generate_button = QPushButton("生成调整方案")
        self.generate_button.clicked.connect(self.generate_adjustment_plan)
        self.generate_button.setEnabled(False)
        button_layout.addWidget(self.generate_button)

        self.execute_button = QPushButton("执行轨道调整")
        self.execute_button.clicked.connect(self.execute_adjustment)
        self.execute_button.setEnabled(False)
        button_layout.addWidget(self.execute_button)

        adjustment_layout.addLayout(button_layout)
        adjustment_group.setLayout(adjustment_layout)
        bottom_layout.addWidget(adjustment_group)

        # 将下半部分添加到分割器
        splitter.addWidget(bottom_widget)

        # 设置分割器的初始大小
        splitter.setSizes([300, 300])

        # 添加到主布局
        main_layout.addWidget(splitter)

        # 对话框底部按钮
        buttons = QDialogButtonBox(QDialogButtonBox.Close)
        buttons.rejected.connect(self.reject)
        main_layout.addWidget(buttons)

        self.setLayout(main_layout)

        # 初始化分析
        QTimer.singleShot(100, self.analyze_coverage)

    def save_model(self):
        """保存模型 - 修复版本"""
        try:
            # 显示文件对话框让用户选择保存位置
            filename, _ = QFileDialog.getSaveFileName(
                self, "保存模型",
                "models/orbit_adjust_model.keras",
                "Keras模型文件 (*.keras);;所有文件 (*)"
            )

            if not filename:
                return

            # 确保文件扩展名正确
            if not filename.endswith('.keras'):
                filename += '.keras'

            # 调用模型的保存方法
            success, message = self.model.save_model(filename)

            if success:
                QMessageBox.information(self, "保存成功", message)
                logger.info(f"模型保存成功: {message}")
            else:
                QMessageBox.warning(self, "保存失败", message)
                logger.error(f"模型保存失败: {message}")

        except Exception as e:
            error_msg = f"保存模型时发生错误: {str(e)}"
            QMessageBox.critical(self, "错误", error_msg)
            logger.error(error_msg)

    def load_model(self):
        """加载模型 - 修复版本"""
        try:
            # 显示文件对话框让用户选择模型文件
            filename, _ = QFileDialog.getOpenFileName(
                self, "加载模型",
                "models/",
                "Keras模型文件 (*.keras);;所有文件 (*)"
            )

            if not filename:
                return

            # 调用模型的加载方法
            success, message = self.model.load_model(filename)

            if success:
                # 更新UI状态
                self.model_status_label.setText("模型状态: 已加载")
                self.save_model_button.setEnabled(True)
                self.generate_button.setEnabled(True)

                # 更新训练进度显示
                self.train_progress.setValue(100)
                self.avg_reward_label.setText(f"{self.model.avg_reward:.1f}")
                self.best_reward_label.setText(f"{self.model.best_reward:.1f}")

                self.suggestion_label.setText("模型已加载，可以生成调整方案")

                QMessageBox.information(self, "加载成功", message)
                logger.info(f"模型加载成功: {message}")
            else:
                QMessageBox.warning(self, "加载失败", message)
                logger.error(f"模型加载失败: {message}")

        except Exception as e:
            error_msg = f"加载模型时发生错误: {str(e)}"
            QMessageBox.critical(self, "错误", error_msg)
            logger.error(error_msg)

    def train_model(self):
        """训练A3C模型"""
        try:
            # 更新UI状态
            self.train_button.setEnabled(False)
            self.stop_button.setEnabled(True)
            self.model_status_label.setText("模型状态: 正在训练...")
            self.train_progress.setValue(0)

            # 获取用户设置的回合数
            max_episodes = self.episodes_spinbox.value()

            # 启动训练
            success = self.model.train(self.satellites, self.target, self.update_training_progress, max_episodes)

            if not success:
                self.train_button.setEnabled(True)
                self.stop_button.setEnabled(False)
                self.model_status_label.setText("模型状态: 训练失败")
                QMessageBox.warning(self, "训练失败", "无法启动模型训练")

        except Exception as e:
            error_msg = f"训练模型时发生错误: {str(e)}"
            QMessageBox.critical(self, "错误", error_msg)
            logger.error(error_msg)

            # 恢复UI状态
            self.train_button.setEnabled(True)
            self.stop_button.setEnabled(False)
            self.model_status_label.setText("模型状态: 训练错误")

    def update_training_progress(self, progress):
        """更新训练进度"""
        try:
            self.train_progress.setValue(int(progress))

            # 更新奖励显示
            self.avg_reward_label.setText(f"{self.model.avg_reward:.1f}")
            self.best_reward_label.setText(f"{self.model.best_reward:.1f}")

            # 检查训练是否完成
            if progress >= 99:
                self.model_status_label.setText("模型状态: 训练完成")
                self.train_button.setEnabled(True)
                self.stop_button.setEnabled(False)
                self.generate_button.setEnabled(True)
                self.save_model_button.setEnabled(True)
                self.suggestion_label.setText("模型训练完成，可以生成调整方案")

        except Exception as e:
            logger.error(f"更新训练进度时出错: {str(e)}")

    def stop_training(self):
        """停止训练过程"""
        try:
            self.model.stop()
            self.train_button.setEnabled(True)
            self.stop_button.setEnabled(False)
            self.model_status_label.setText("模型状态: 训练中断")

        except Exception as e:
            logger.error(f"停止训练时出错: {str(e)}")
            QMessageBox.warning(self, "错误", f"停止训练时发生错误: {str(e)}")

    def analyze_coverage(self):
        """分析当前卫星对目标的覆盖情况"""
        try:
            # 清空表格
            self.coverage_table.setRowCount(0)

            # 检查每个卫星的覆盖情况
            max_coverage = 0
            for sat in self.satellites:
                # 计算覆盖度
                coverage = self.model._calculate_coverage(sat, self.target)
                max_coverage = max(max_coverage, coverage)

                # 添加到表格
                row = self.coverage_table.rowCount()
                self.coverage_table.insertRow(row)

                # 卫星名称
                self.coverage_table.setItem(row, 0, QTableWidgetItem(sat["name"]))

                # 覆盖度
                coverage_text = f"{coverage * 100:.1f}%"
                coverage_item = QTableWidgetItem(coverage_text)
                if coverage >= 0.8:
                    coverage_item.setBackground(Qt.green)
                elif coverage >= 0.5:
                    coverage_item.setBackground(Qt.yellow)
                else:
                    coverage_item.setBackground(Qt.red)
                self.coverage_table.setItem(row, 1, coverage_item)

                # 燃料
                fuel = sat.get("fuel", 100)
                self.coverage_table.setItem(row, 2, QTableWidgetItem(f"{fuel:.1f}%"))

                # 状态
                if coverage >= 0.8:
                    status = "可观测"
                elif coverage >= 0.5:
                    status = "部分可观测"
                else:
                    status = "无法观测"
                self.coverage_table.setItem(row, 3, QTableWidgetItem(status))

            # 更新状态标签
            if max_coverage >= 0.8:
                self.status_label.setText("目标可被现有卫星完全观测")
                self.status_label.setStyleSheet("color: green; font-weight: bold;")
            elif max_coverage >= 0.5:
                self.status_label.setText("目标可被现有卫星部分观测，建议调整轨道以提高观测效果")
                self.status_label.setStyleSheet("color: orange; font-weight: bold;")
            else:
                self.status_label.setText("目标当前无法被任何卫星观测，需要调整卫星轨道")
                self.status_label.setStyleSheet("color: red; font-weight: bold;")

        except Exception as e:
            logger.error(f"分析覆盖情况时出错: {str(e)}")
            self.status_label.setText("分析覆盖情况时出错")
            self.status_label.setStyleSheet("color: red; font-weight: bold;")

    def update_fuel_label(self, value):
        """更新燃料限制标签"""
        self.fuel_label.setText(f"{value}%")

    def generate_adjustment_plan(self):
        """生成轨道调整方案"""
        if not self.model.is_trained:
            QMessageBox.warning(self, "警告", "请先完成模型训练")
            return

        # 添加状态提示
        self.suggestion_label.setText("正在生成调整方案...")
        QApplication.processEvents()  # 确保UI更新

        # 获取燃料限制
        max_fuel = self.fuel_slider.value()

        try:
            # 获取调整方案
            plan, message, confidence = self.model.decide_orbit_adjustment(
                self.satellites, self.target, max_fuel)

            # 更新UI
            if plan:
                self.suggestion_label.setText(f"调整建议 (置信度: {confidence * 100:.1f}%)")
                self.selected_plan = plan

                # 显示方案详情
                details = f"<h3>轨道调整方案</h3>"
                details += f"<p><b>卫星:</b> {plan['satellite_name']} ({plan['orbit_type']})</p>"
                details += f"<p><b>调整类型:</b> {plan['adjustment_name']}</p>"
                details += f"<p><b>调整详情:</b> {plan['details']}</p>"
                details += f"<p><b>燃料消耗:</b> {plan['fuel_cost']:.1f}%</p>"
                details += f"<p><b>执行时间:</b> {plan['execution_time']}</p>"

                # 如果有覆盖率信息，添加到详情中
                if "original_coverage" in plan and "new_coverage" in plan:
                    details += f"<p><b>覆盖率变化:</b> {plan['original_coverage']:.1f}% → {plan['new_coverage']:.1f}% "
                    details += f"({plan['coverage_change']:+.1f}%)</p>"

                self.plan_details.setHtml(details)
                self.plan_details.setVisible(True)
                self.execute_button.setEnabled(True)
            else:
                self.suggestion_label.setText(f"无法生成调整方案: {message}")
                self.plan_details.setVisible(False)
                self.execute_button.setEnabled(False)
                self.selected_plan = None
                QMessageBox.warning(self, "警告", f"无法生成调整方案: {message}")
        except Exception as e:
            self.suggestion_label.setText("生成调整方案时出错")
            self.plan_details.setVisible(False)
            self.execute_button.setEnabled(False)
            self.selected_plan = None
            QMessageBox.warning(self, "错误", f"生成调整方案时出错: {str(e)}")
            # 记录错误以便调试
            import traceback
            logger.error(f"生成调整方案错误: {str(e)}")
            logger.error(traceback.format_exc())

    def execute_adjustment(self):
        """执行轨道调整"""
        if not self.selected_plan:
            return

        # 获取要调整的卫星
        sat_id = self.selected_plan["satellite_id"]
        sat_name = self.selected_plan["satellite_name"]

        # 确认执行
        coverage_info = ""
        if "original_coverage" in self.selected_plan and "new_coverage" in self.selected_plan:
            orig_cov = self.selected_plan["original_coverage"]
            new_cov = self.selected_plan["new_coverage"]
            change = self.selected_plan["coverage_change"]
            change_sign = "+" if change > 0 else ""

            coverage_info = f"\n覆盖率变化: {orig_cov:.1f}% → {new_cov:.1f}% ({change_sign}{change:.1f}%)"

        reply = QMessageBox.question(
            self, "确认执行",
            f"确定要调整卫星 {sat_name} 的轨道吗？\n"
            f"调整类型: {self.selected_plan['adjustment_name']}\n"
            f"燃料消耗: {self.selected_plan['fuel_cost']:.1f}%\n"
            f"执行时间: {self.selected_plan['execution_time']}{coverage_info}",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )

        if reply == QMessageBox.Yes:
            # 执行调整
            # 在实际应用中，这里应该调用卫星控制系统执行调整
            # 在此示例中，我们只是更新燃料状态并发送完成信号

            # 更新燃料状态
            for i, sat in enumerate(self.satellites):
                if sat["id"] == sat_id:
                    # 添加燃料属性（如果不存在）
                    if "fuel" not in sat:
                        sat["fuel"] = 100.0

                    # 消耗燃料
                    sat["fuel"] -= self.selected_plan["fuel_cost"]
                    sat["fuel"] = max(0, sat["fuel"])

                    # 更新表格
                    self.coverage_table.setItem(i, 2, QTableWidgetItem(f"{sat['fuel']:.1f}%"))

                    # 如果有覆盖率信息，尝试更新覆盖率显示
                    if "new_coverage" in self.selected_plan:
                        new_coverage = self.selected_plan["new_coverage"]
                        coverage_text = f"{new_coverage:.1f}%"
                        coverage_item = QTableWidgetItem(coverage_text)

                        if new_coverage >= 80:
                            coverage_item.setBackground(Qt.green)
                            status = "可观测"
                        elif new_coverage >= 50:
                            coverage_item.setBackground(Qt.yellow)
                            status = "部分可观测"
                        else:
                            coverage_item.setBackground(Qt.red)
                            status = "无法观测"

                        self.coverage_table.setItem(i, 1, coverage_item)
                        self.coverage_table.setItem(i, 3, QTableWidgetItem(status))

                    break

            # 发送完成信号
            self.adjustment_completed.emit(self.selected_plan)

            # 更新状态
            success_message = f"卫星 {sat_name} 轨道调整指令已发送。\n预计 {self.selected_plan['execution_time']} 后完成调整。"

            if coverage_info:
                success_message += f"\n{coverage_info}"

            QMessageBox.information(self, "执行成功", success_message)

            # 禁用执行按钮
            self.execute_button.setEnabled(False)