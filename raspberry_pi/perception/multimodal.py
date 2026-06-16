"""多模态感知融合：视觉 + 传感器。"""

import logging
import time
from dataclasses import dataclass

import numpy as np

from core.state import Detection, SensorReading
from perception.camera import CameraCapture
from perception.sensors import SensorHub
from perception.yolo_detector import YoloDetector

logger = logging.getLogger("agent.multimodal")


@dataclass
class PerceptionResult:
    frame: np.ndarray | None
    sensor: SensorReading
    detections: list[Detection]
    features: dict
    timestamp: float


class MultimodalPerception:
    """融合 YOLO 视觉检测与传感器数据，输出统一感知特征。"""

    def __init__(self, config: dict, simulation: bool = True):
        cam_cfg = config["camera"]
        yolo_cfg = config["yolo"]
        sensor_cfg = config["sensors"]

        self.camera = CameraCapture(
            device_id=cam_cfg["device_id"],
            width=cam_cfg["width"],
            height=cam_cfg["height"],
            simulation=simulation,
        )
        self.detector = YoloDetector(
            model_path=yolo_cfg["model_path"],
            confidence=yolo_cfg["confidence"],
            iou=yolo_cfg["iou"],
            target_classes=yolo_cfg.get("target_classes"),
            simulation=simulation,
        )
        self.sensors = SensorHub(
            i2c_bus=sensor_cfg["i2c_bus"],
            turbidity_pin=sensor_cfg["turbidity_pin"],
            ph_pin=sensor_cfg["ph_pin"],
            temperature_pin=sensor_cfg["temperature_pin"],
            simulation=simulation,
        )

    def init(self) -> None:
        self.camera.open()
        self.detector.load()
        self.sensors.init()
        logger.info("多模态感知模块初始化完成")

    def perceive(self) -> PerceptionResult:
        ret, frame = self.camera.read()
        sensor = self.sensors.read()
        detections = self.detector.detect(frame) if ret and frame is not None else []

        features = self._extract_features(sensor, detections, frame)
        return PerceptionResult(
            frame=frame,
            sensor=sensor,
            detections=detections,
            features=features,
            timestamp=time.time(),
        )

    def _extract_features(
        self,
        sensor: SensorReading,
        detections: list[Detection],
        frame: np.ndarray | None,
    ) -> dict:
        trash_count = len(detections)
        avg_confidence = (
            sum(d.confidence for d in detections) / trash_count if trash_count else 0.0
        )
        total_area = sum(d.area for d in detections)

        return {
            "trash_count": trash_count,
            "avg_confidence": round(avg_confidence, 3),
            "total_trash_area": round(total_area, 1),
            "turbidity": sensor.turbidity,
            "ph": sensor.ph,
            "temperature": sensor.temperature,
            "frame_size": (frame.shape[1], frame.shape[0]) if frame is not None else (0, 0),
        }

    def shutdown(self) -> None:
        self.camera.release()
