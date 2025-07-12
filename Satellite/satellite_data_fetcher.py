"""
satellite_data_fetcher.py - 改进的真实卫星数据获取模块

支持多数据源和实时更新的卫星轨道数据获取
"""

import os
import json
import time
import logging
import requests
import datetime
import math
import random
import threading
from pathlib import Path
from typing import List, Dict, Optional, Callable
from concurrent.futures import ThreadPoolExecutor, as_completed
import xml.etree.ElementTree as ET
from PyQt5.QtCore import QObject, pyqtSignal, QThread, QTimer


import os
import json
import time
import logging
import requests
import datetime
import math
import random
import threading
from pathlib import Path
from typing import List, Dict, Optional, Callable
from concurrent.futures import ThreadPoolExecutor, as_completed
import xml.etree.ElementTree as ET
from PyQt5.QtCore import QObject, pyqtSignal, QThread, QTimer

# 配置
CELESTRAK_BASE_URL = "https://celestrak.org"
SPACE_TRACK_USER = os.environ.get("SPACE_TRACK_USER", "995872247@qq.com")
SPACE_TRACK_PASS = os.environ.get("SPACE_TRACK_PASS", "Lcc199595135330.0")
N2YO_API_KEY = os.environ.get("N2YO_API_KEY", "X36548-UBS9EW-YLTV7C-5IGE")
CACHE_DIR = Path("data/satellite_cache")
CACHE_DIR.mkdir(parents=True, exist_ok=True)

logger = logging.getLogger(__name__)

# 真实的水质监测相关卫星NORAD ID - 更新为当前活跃的卫星
WATER_QUALITY_SATELLITES = {
    # 美国卫星 - 已验证活跃
    'LANDSAT-8': 39084,
    'LANDSAT-9': 49260,
    'TERRA': 25994,
    'AQUA': 27424,
    'SUOMI-NPP': 37849,
    'NOAA-20': 43013,
    'NOAA-21': 54234,

    # 欧洲卫星 - 已验证活跃
    'SENTINEL-2A': 40697,
    'SENTINEL-2B': 42063,
    'SENTINEL-3A': 41335,
    'SENTINEL-3B': 43437,
    'SENTINEL-1A': 39634,
    'SENTINEL-1B': 41456,
    'SENTINEL-6A': 46984,

    # 中国卫星 - 更新为确认活跃的卫星
    'GF-1': 39150,
    'GF-2': 40118,
    'GF-3': 41727,
    'GF-5': 43484,
    'GF-6': 43484,
    'HY-1C': 43485,
    # 'HY-1D': 46026,  # 暂时注释掉获取失败的卫星
    'HY-2B': 43518,
    'HY-2C': 48621,
    'HY-2D': 49757,
    'ZY-3': 37804,
    'ZY-3-02': 41556,
    'ZY-3-03': 45721,
}

# 卫星详细规格
SATELLITE_SPECS = {
    'LANDSAT-8': {
        'full_name': 'Landsat 8 (LDCM)',
        'agency': 'NASA/USGS',
        'launch_date': '2013-02-11',
        'mission_type': '地球观测',
        'spatial_resolution': 30,
        'temporal_resolution': 16,
        'swath_width': 185,
        'sensors': ['OLI', 'TIRS'],
        'applications': ['土地利用', '水质监测', '环境监测']
    },
    'LANDSAT-9': {
        'full_name': 'Landsat 9',
        'agency': 'NASA/USGS',
        'launch_date': '2021-09-27',
        'mission_type': '地球观测',
        'spatial_resolution': 30,
        'temporal_resolution': 16,
        'swath_width': 185,
        'sensors': ['OLI-2', 'TIRS-2'],
        'applications': ['土地利用', '水质监测', '环境监测']
    },
    'SENTINEL-2A': {
        'full_name': 'Sentinel-2A',
        'agency': 'ESA',
        'launch_date': '2015-06-23',
        'mission_type': '地球观测',
        'spatial_resolution': 10,
        'temporal_resolution': 10,
        'swath_width': 290,
        'sensors': ['MSI'],
        'applications': ['农业监测', '森林监测', '水体监测']
    },
    'SENTINEL-2B': {
        'full_name': 'Sentinel-2B',
        'agency': 'ESA',
        'launch_date': '2017-03-07',
        'mission_type': '地球观测',
        'spatial_resolution': 10,
        'temporal_resolution': 10,
        'swath_width': 290,
        'sensors': ['MSI'],
        'applications': ['农业监测', '森林监测', '水体监测']
    },
    'HY-1C': {
        'full_name': '海洋一号C (Haiyang-1C)',
        'agency': 'CNSA',
        'launch_date': '2018-09-07',
        'mission_type': '海洋监测',
        'spatial_resolution': 50,
        'temporal_resolution': 3,
        'swath_width': 950,
        'sensors': ['COCTS', 'CZI'],
        'applications': ['海洋水色监测', '海洋环境监测', '海洋灾害监测']
    },
    'HY-2B': {
        'full_name': '海洋二号B',
        'agency': 'CNSA',
        'launch_date': '2018-10-25',
        'mission_type': '海洋动力环境监测',
        'spatial_resolution': 25,
        'temporal_resolution': 14,
        'swath_width': 1650,
        'sensors': ['雷达高度计', '微波辐射计', '散射计'],
        'applications': ['海面高度', '海面风场', '海面温度']
    },
    'GF-1': {
        'full_name': '高分一号',
        'agency': 'CNSA',
        'launch_date': '2013-04-26',
        'mission_type': '地球观测',
        'spatial_resolution': 2,
        'temporal_resolution': 4,
        'swath_width': 60,
        'sensors': ['PMS', 'WFV'],
        'applications': ['国土资源调查', '环境监测', '农业监测']
    },
    'GF-2': {
        'full_name': '高分二号',
        'agency': 'CNSA',
        'launch_date': '2014-08-19',
        'mission_type': '地球观测',
        'spatial_resolution': 0.8,
        'temporal_resolution': 5,
        'swath_width': 45,
        'sensors': ['PMS'],
        'applications': ['城市规划', '土地监测', '环境监测']
    },
    'TERRA': {
        'full_name': 'Terra (EOS AM-1)',
        'agency': 'NASA',
        'launch_date': '1999-12-18',
        'mission_type': '地球观测',
        'spatial_resolution': 250,
        'temporal_resolution': 1,
        'swath_width': 2330,
        'sensors': ['MODIS', 'ASTER', 'CERES', 'MISR', 'MOPITT'],
        'applications': ['气候监测', '环境监测', '水质监测']
    },
    'AQUA': {
        'full_name': 'Aqua (EOS PM-1)',
        'agency': 'NASA',
        'launch_date': '2002-05-04',
        'mission_type': '地球观测',
        'spatial_resolution': 250,
        'temporal_resolution': 1,
        'swath_width': 2330,
        'sensors': ['MODIS', 'AIRS', 'AMSU-A', 'CERES', 'AMSR-E'],
        'applications': ['水循环', '海洋监测', '大气监测']
    }
}


class RealSatelliteDataFetcher:
    """真实卫星数据获取器 - 只获取真实数据，不包含任何模拟"""

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Marine Water Quality Monitoring System/3.0'
        })

        # 缓存配置
        self.cache = {}
        self.cache_timeout = 300  # 5分钟缓存

        # Space-Track 认证
        self.space_track_cookie = None

        # 线程池
        self.executor = ThreadPoolExecutor(max_workers=5)

    def get_yueqing_coverage_satellites(self, min_coverage_quality=50):
        """只获取真实的卫星数据"""
        try:
            logger.info("开始获取真实卫星数据（仅真实数据）...")

            real_satellites = []
            failed_satellites = []

            total_satellites = len(WATER_QUALITY_SATELLITES)
            current = 0

            # 获取每颗卫星的数据
            for sat_name, norad_id in WATER_QUALITY_SATELLITES.items():
                current += 1
                logger.info(f"获取 {sat_name} ({current}/{total_satellites})...")

                # 尝试获取数据
                sat_data = self._fetch_satellite_data_from_all_sources(sat_name, norad_id)

                if sat_data:
                    # 只添加覆盖质量符合要求的卫星
                    if sat_data.get('coverage_quality', 0) >= min_coverage_quality:
                        real_satellites.append(sat_data)
                        logger.info(f"成功获取 {sat_name} 的数据，覆盖质量: {sat_data['coverage_quality']:.1f}%")
                    else:
                        logger.info(f"{sat_name} 覆盖质量不足: {sat_data.get('coverage_quality', 0):.1f}%")
                else:
                    failed_satellites.append((sat_name, norad_id))
                    logger.warning(f"无法获取 {sat_name} 的数据")

                # 避免过于频繁的请求
                time.sleep(0.5)

            # 统计结果
            logger.info(f"获取完成: 成功 {len(real_satellites)} 颗，失败 {len(failed_satellites)} 颗")

            if failed_satellites:
                logger.warning(f"以下卫星获取失败: {[name for name, _ in failed_satellites]}")

            # 保存到缓存
            if real_satellites:
                self.save_satellites_to_json(real_satellites, "real_satellites_only.json")

            return real_satellites

        except Exception as e:
            logger.error(f"获取真实卫星数据失败: {str(e)}")
            return []

    def _fetch_satellite_data_from_all_sources(self, sat_name, norad_id):
        """从所有可用源尝试获取单个卫星的数据"""
        # 先检查缓存
        cache_key = f"{sat_name}_{norad_id}"
        cached_data = self._get_from_cache(cache_key)
        if cached_data:
            logger.debug(f"从缓存获取 {sat_name} 的数据")
            return cached_data

        # 尝试 CelesTrak
        tle_data = self._fetch_tle_from_celestrak(norad_id)

        # 如果 CelesTrak 失败，尝试 Space-Track
        if not tle_data and SPACE_TRACK_USER and SPACE_TRACK_PASS:
            tle_data = self._fetch_tle_from_space_track(norad_id)

        # 如果还是失败，尝试 N2YO
        if not tle_data and N2YO_API_KEY:
            tle_data = self._fetch_tle_from_n2yo(norad_id)

        if not tle_data:
            return None

        # 解析并构建卫星数据
        try:
            orbit_params = self._parse_tle_data(tle_data)
            specs = SATELLITE_SPECS.get(sat_name, {})
            coverage_quality = self._calculate_real_coverage_quality(orbit_params, specs)

            satellite_data = {
                'id': f"real_{norad_id}",
                'name': sat_name,
                'full_name': specs.get('full_name', sat_name),
                'type': specs.get('mission_type', '地球观测卫星'),
                'orbit_type': self._determine_orbit_type(orbit_params['altitude']),
                'orbit_height': orbit_params['altitude'],
                'inclination': orbit_params['inclination'],
                'spatial_resolution': specs.get('spatial_resolution', 30),
                'temporal_resolution': specs.get('temporal_resolution', 16),
                'spectral_resolution': len(specs.get('sensors', [])),
                'sensors': specs.get('sensors', ['Optical']),
                'coverage_quality': coverage_quality,
                'norad_id': norad_id,
                'tle_data': tle_data,
                'last_updated': datetime.datetime.now().isoformat(),
                'real_data': True,
                'data_source': tle_data.get('source', 'unknown'),
                'agency': specs.get('agency', 'Unknown'),
                'launch_date': specs.get('launch_date', 'Unknown'),
                'applications': specs.get('applications', [])
            }

            # 缓存数据
            self._save_to_cache(cache_key, satellite_data)

            return satellite_data

        except Exception as e:
            logger.error(f"解析 {sat_name} TLE 数据失败: {str(e)}")
            return None

    def _fetch_tle_from_celestrak(self, norad_id):
        """从CelesTrak获取TLE数据"""
        endpoints = [
            f'https://celestrak.org/NORAD/elements/gp.php?CATNR={norad_id}&FORMAT=TLE',
            f'https://celestrak.org/satcat/tle.php?CATNR={norad_id}',
            f'https://celestrak.com/NORAD/elements/gp.php?CATNR={norad_id}&FORMAT=JSON'
        ]

        for endpoint in endpoints:
            try:
                logger.debug(f"尝试 CelesTrak URL: {endpoint}")

                response = self.session.get(endpoint, timeout=10)
                response.raise_for_status()

                content = response.text.strip()

                # 检查是否是 JSON 格式
                if 'FORMAT=JSON' in endpoint:
                    try:
                        json_data = json.loads(content)
                        if json_data and isinstance(json_data, list) and len(json_data) > 0:
                            sat_data = json_data[0]
                            return {
                                'name': sat_data.get('OBJECT_NAME', ''),
                                'line1': sat_data.get('TLE_LINE1', ''),
                                'line2': sat_data.get('TLE_LINE2', ''),
                                'source': 'celestrak',
                                'fetch_time': datetime.datetime.now()
                            }
                    except json.JSONDecodeError:
                        pass

                # 检查是否是 TLE 格式
                lines = content.split('\n')
                if len(lines) >= 3:
                    line1 = lines[1].strip()
                    line2 = lines[2].strip()

                    if (line1.startswith('1 ') and len(line1) == 69 and
                            line2.startswith('2 ') and len(line2) == 69):
                        logger.info(f"成功从 CelesTrak 获取 NORAD {norad_id} 的TLE数据")
                        return {
                            'name': lines[0].strip(),
                            'line1': line1,
                            'line2': line2,
                            'source': 'celestrak',
                            'fetch_time': datetime.datetime.now()
                        }

            except Exception as e:
                logger.debug(f"CelesTrak 端点失败 {endpoint}: {str(e)}")
                continue

        return None

    def _fetch_tle_from_space_track(self, norad_id):
        """从 Space-Track 获取 TLE 数据"""
        try:
            # 首先进行认证
            if not self.space_track_cookie:
                self._authenticate_space_track()

            if not self.space_track_cookie:
                logger.warning("Space-Track 认证失败")
                return None

            # 获取 TLE 数据
            url = f"https://www.space-track.org/basicspacedata/query/class/tle_latest/NORAD_CAT_ID/{norad_id}/format/tle"

            response = self.session.get(
                url,
                cookies={'chocolatechip': self.space_track_cookie},
                timeout=15
            )

            if response.status_code == 200:
                lines = response.text.strip().split('\n')
                if len(lines) >= 2:
                    logger.info(f"成功从 Space-Track 获取 NORAD {norad_id} 的TLE数据")
                    return {
                        'name': f'NORAD {norad_id}',
                        'line1': lines[0].strip(),
                        'line2': lines[1].strip(),
                        'source': 'space_track',
                        'fetch_time': datetime.datetime.now()
                    }

        except Exception as e:
            logger.error(f"Space-Track 获取失败: {str(e)}")

        return None

    def _authenticate_space_track(self):
        """Space-Track 认证"""
        try:
            auth_url = "https://www.space-track.org/ajaxauth/login"
            response = self.session.post(
                auth_url,
                data={
                    'identity': SPACE_TRACK_USER,
                    'password': SPACE_TRACK_PASS
                },
                timeout=10
            )

            if response.status_code == 200:
                self.space_track_cookie = response.cookies.get('chocolatechip')
                logger.info("Space-Track 认证成功")
            else:
                logger.error(f"Space-Track 认证失败: {response.status_code}")

        except Exception as e:
            logger.error(f"Space-Track 认证错误: {str(e)}")

    def _fetch_tle_from_n2yo(self, norad_id):
        """从 N2YO API 获取 TLE 数据"""
        try:
            url = f"https://api.n2yo.com/rest/v1/satellite/tle/{norad_id}&apiKey={N2YO_API_KEY}"
            response = self.session.get(url, timeout=10)

            if response.status_code == 200:
                data = response.json()
                if 'tle' in data:
                    tle_lines = data['tle'].split('\r\n')
                    if len(tle_lines) >= 2:
                        logger.info(f"成功从 N2YO 获取 NORAD {norad_id} 的TLE数据")
                        return {
                            'name': data.get('info', {}).get('satname', f'NORAD {norad_id}'),
                            'line1': tle_lines[0].strip(),
                            'line2': tle_lines[1].strip(),
                            'source': 'n2yo',
                            'fetch_time': datetime.datetime.now()
                        }

        except Exception as e:
            logger.error(f"N2YO 获取失败: {str(e)}")

        return None

    def _parse_tle_data(self, tle_data):
        """解析TLE数据提取轨道参数"""
        try:
            line1 = tle_data['line1']
            line2 = tle_data['line2']

            # 验证TLE格式
            if not (line1.startswith('1 ') and len(line1) == 69):
                raise ValueError(f"TLE第一行格式错误: {line1}")

            if not (line2.startswith('2 ') and len(line2) == 69):
                raise ValueError(f"TLE第二行格式错误: {line2}")

            # 解析轨道要素
            inclination = float(line2[8:16].strip())
            raan = float(line2[17:25].strip())
            eccentricity_str = line2[26:33].strip()
            eccentricity = float('0.' + eccentricity_str)
            arg_perigee = float(line2[34:42].strip())
            mean_anomaly = float(line2[43:51].strip())
            mean_motion = float(line2[52:63].strip())

            # 计算轨道高度
            mu = 398600.4418  # 地球重力参数 km³/s²
            n_rad_per_sec = mean_motion * 2 * math.pi / 86400
            semi_major_axis = (mu / (n_rad_per_sec ** 2)) ** (1 / 3)
            altitude = semi_major_axis - 6378.137

            return {
                'inclination': inclination,
                'raan': raan,
                'eccentricity': eccentricity,
                'arg_perigee': arg_perigee,
                'mean_anomaly': mean_anomaly,
                'mean_motion': mean_motion,
                'altitude': max(0, altitude),
                'semi_major_axis': semi_major_axis
            }

        except Exception as e:
            logger.error(f"解析TLE数据失败: {str(e)}")
            raise

    def _calculate_real_coverage_quality(self, orbit_params, specs):
        """计算乐清湾覆盖质量"""
        YUEQING_LAT = 28.28

        score = 0

        # 1. 轨道倾角覆盖能力 (40分)
        inclination = orbit_params['inclination']
        max_latitude = inclination if inclination <= 90 else 180 - inclination

        if abs(YUEQING_LAT) <= max_latitude:
            lat_margin = max_latitude - abs(YUEQING_LAT)
            if lat_margin >= 10:
                score += 40
            else:
                score += 40 * (lat_margin / 10)
        else:
            return 0

        # 2. 轨道高度适用性 (25分)
        altitude = orbit_params['altitude']
        if 300 <= altitude <= 1000:
            score += 25
        elif 1000 <= altitude <= 2000:
            score += 20
        elif altitude > 35000:
            score += 15
        else:
            score += 10

        # 3. 空间分辨率 (20分)
        spatial_res = specs.get('spatial_resolution', 100)
        if spatial_res <= 10:
            score += 20
        elif spatial_res <= 30:
            score += 15
        elif spatial_res <= 100:
            score += 10
        else:
            score += 5

        # 4. 时间分辨率 (10分)
        temporal_res = specs.get('temporal_resolution', 16)
        if temporal_res <= 5:
            score += 10
        elif temporal_res <= 16:
            score += 7
        else:
            score += 3

        # 5. 任务适用性 (5分)
        applications = specs.get('applications', [])
        if any('水质' in app or '海洋' in app for app in applications):
            score += 5
        elif any('环境' in app or '监测' in app for app in applications):
            score += 3

        return min(100, max(0, score))

    def _determine_orbit_type(self, altitude):
        """确定轨道类型"""
        if altitude < 1000:
            return "LEO"
        elif altitude < 35000:
            return "MEO"
        else:
            return "GEO"

    def _get_from_cache(self, key):
        """从缓存获取数据"""
        if key in self.cache:
            cached_data, timestamp = self.cache[key]
            if (datetime.datetime.now() - timestamp).total_seconds() < self.cache_timeout:
                return cached_data

        cache_file = CACHE_DIR / f"{key}.json"
        if cache_file.exists():
            try:
                with open(cache_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    cached_time = datetime.datetime.fromisoformat(data.get('cached_time', ''))
                    if (datetime.datetime.now() - cached_time).total_seconds() < self.cache_timeout:
                        return data.get('data')
            except:
                pass

        return None

    def _save_to_cache(self, key, data):
        """保存到缓存"""
        timestamp = datetime.datetime.now()

        self.cache[key] = (data, timestamp)

        cache_file = CACHE_DIR / f"{key}.json"
        try:
            with open(cache_file, 'w', encoding='utf-8') as f:
                json.dump({
                    'data': data,
                    'cached_time': timestamp.isoformat()
                }, f, ensure_ascii=False, indent=2, default=str)
        except Exception as e:
            logger.error(f"保存缓存失败: {str(e)}")

    def save_satellites_to_json(self, satellites, filename):
        """保存卫星数据到JSON文件"""
        try:
            CACHE_DIR.mkdir(parents=True, exist_ok=True)

            data = {
                "satellites": satellites,
                "last_updated": datetime.datetime.now().isoformat(),
                "total_count": len(satellites),
                "data_type": "real_only",
                "sources": ["CelesTrak", "Space-Track", "N2YO"]
            }

            file_path = CACHE_DIR / filename
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False, default=str)

            logger.info(f"真实卫星数据已保存到 {file_path}")
            return True

        except Exception as e:
            logger.error(f"保存卫星数据失败: {str(e)}")
            return False


def test_real_data_fetch():
    """测试真实数据获取"""
    logging.basicConfig(level=logging.INFO)

    fetcher = RealSatelliteDataFetcher()

    print("正在获取真实卫星数据（仅真实数据）...")
    satellites = fetcher.get_yueqing_coverage_satellites(min_coverage_quality=50)

    print(f"\n成功获取 {len(satellites)} 颗真实卫星数据:")

    # 按数据源分组统计
    source_count = {}
    for sat in satellites:
        source = sat.get('data_source', 'unknown')
        source_count[source] = source_count.get(source, 0) + 1

    print("\n数据源统计:")
    for source, count in source_count.items():
        print(f"- {source}: {count} 颗")

    print("\n卫星详情:")
    for sat in satellites:
        print(f"- {sat['name']}: 覆盖质量 {sat['coverage_quality']:.1f}%, "
              f"高度 {sat['orbit_height']:.1f}km, "
              f"分辨率 {sat['spatial_resolution']}m "
              f"[来源: {sat.get('data_source', 'unknown')}]")

    # 保存数据
    if satellites:
        fetcher.save_satellites_to_json(satellites, "real_satellites_only.json")
        print(f"\n数据已保存到: {CACHE_DIR}/real_satellites_only.json")

    return satellites


if __name__ == "__main__":
    test_real_data_fetch()
