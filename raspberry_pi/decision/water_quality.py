"""水质异常分级预警。"""

import logging

from core.state import SensorReading, WaterQualityLevel

logger = logging.getLogger("agent.water_quality")


class WaterQualityAnalyzer:
    """基于传感器阈值的水质分级预警。"""

    def __init__(self, config: dict):
        self.turbidity_warning = config["turbidity_warning"]
        self.turbidity_critical = config["turbidity_critical"]
        self.ph_min = config["ph_min"]
        self.ph_max = config["ph_max"]
        self.temp_min = config["temp_min"]
        self.temp_max = config["temp_max"]

    def analyze(self, reading: SensorReading) -> tuple[WaterQualityLevel, list[str]]:
        alerts: list[str] = []
        level = WaterQualityLevel.NORMAL

        if reading.turbidity >= self.turbidity_critical:
            level = WaterQualityLevel.CRITICAL
            alerts.append(f"浊度严重超标: {reading.turbidity} NTU")
        elif reading.turbidity >= self.turbidity_warning:
            level = WaterQualityLevel.WARNING
            alerts.append(f"浊度偏高: {reading.turbidity} NTU")

        if reading.ph < self.ph_min or reading.ph > self.ph_max:
            new_level = WaterQualityLevel.CRITICAL if abs(reading.ph - 7.0) > 1.5 else WaterQualityLevel.WARNING
            level = self._max_level(level, new_level)
            alerts.append(f"PH 异常: {reading.ph}")

        if reading.temperature < self.temp_min or reading.temperature > self.temp_max:
            new_level = WaterQualityLevel.WARNING
            level = self._max_level(level, new_level)
            alerts.append(f"温度异常: {reading.temperature}°C")

        if alerts:
            logger.warning("水质预警 [%s]: %s", level.value, "; ".join(alerts))
        return level, alerts

    @staticmethod
    def _max_level(a: WaterQualityLevel, b: WaterQualityLevel) -> WaterQualityLevel:
        order = {WaterQualityLevel.NORMAL: 0, WaterQualityLevel.WARNING: 1, WaterQualityLevel.CRITICAL: 2}
        return a if order[a] >= order[b] else b
