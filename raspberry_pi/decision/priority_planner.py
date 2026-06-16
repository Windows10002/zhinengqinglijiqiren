"""垃圾清理优先级排序。"""

import logging
import math

from core.state import Detection, SensorReading, WaterQualityLevel

logger = logging.getLogger("agent.priority")


class PriorityPlanner:
    """综合置信度、目标大小、距离与水质状态，计算清理优先级。"""

    def __init__(self, weights: dict | None = None, frame_size: tuple[int, int] = (640, 480)):
        self.weights = weights or {
            "confidence": 0.3,
            "size": 0.25,
            "distance": 0.25,
            "water_quality": 0.2,
        }
        self.frame_w, self.frame_h = frame_size
        self._center = (self.frame_w / 2, self.frame_h / 2)
        self._max_dist = math.hypot(self.frame_w, self.frame_h) / 2

    def rank(
        self,
        detections: list[Detection],
        sensor: SensorReading,
        water_level: WaterQualityLevel,
    ) -> list[Detection]:
        if not detections:
            return []

        max_area = max(d.area for d in detections) or 1.0
        wq_factor = {WaterQualityLevel.NORMAL: 0.3, WaterQualityLevel.WARNING: 0.6, WaterQualityLevel.CRITICAL: 1.0}[
            water_level
        ]

        ranked: list[Detection] = []
        for det in detections:
            dist = math.hypot(det.center[0] - self._center[0], det.center[1] - self._center[1])
            dist_score = 1.0 - min(dist / self._max_dist, 1.0)
            size_score = det.area / max_area

            score = (
                self.weights["confidence"] * det.confidence
                + self.weights["size"] * size_score
                + self.weights["distance"] * dist_score
                + self.weights["water_quality"] * wq_factor
            )
            det.priority_score = round(score, 4)
            ranked.append(det)

        ranked.sort(key=lambda d: d.priority_score, reverse=True)
        logger.info(
            "优先级排序完成: %s",
            [(d.class_name, d.priority_score) for d in ranked[:5]],
        )
        return ranked
