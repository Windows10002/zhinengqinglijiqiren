"""轻量化 YOLO 水中垃圾目标检测。"""

import logging
from pathlib import Path

import numpy as np

from core.state import Detection

logger = logging.getLogger("agent.yolo")


class YoloDetector:
    """基于 Ultralytics YOLOv8n 的轻量化检测器，适配树莓派 4B。"""

    def __init__(
        self,
        model_path: str = "models/yolov8n.pt",
        confidence: float = 0.45,
        iou: float = 0.5,
        target_classes: list[str] | None = None,
        simulation: bool = False,
    ):
        self.model_path = model_path
        self.confidence = confidence
        self.iou = iou
        self.target_classes = set(target_classes or ["bottle", "cup", "plastic", "trash"])
        self.simulation = simulation
        self._model = None

    def load(self) -> None:
        if self.simulation or not Path(self.model_path).exists():
            logger.warning("YOLO 模型不可用，使用模拟检测")
            self.simulation = True
            return
        try:
            from ultralytics import YOLO

            self._model = YOLO(self.model_path)
            logger.info("YOLO 模型已加载: %s", self.model_path)
        except Exception as exc:
            logger.warning("YOLO 加载失败 (%s)，切换模拟检测", exc)
            self.simulation = True

    def detect(self, frame: np.ndarray) -> list[Detection]:
        if self.simulation:
            return self._simulate_detections(frame)
        if self._model is None:
            return []

        results = self._model(frame, conf=self.confidence, iou=self.iou, verbose=False)
        detections: list[Detection] = []
        for result in results:
            boxes = result.boxes
            if boxes is None:
                continue
            names = result.names
            for box in boxes:
                cls_id = int(box.cls[0])
                class_name = names.get(cls_id, str(cls_id))
                if class_name not in self.target_classes:
                    continue
                x1, y1, x2, y2 = map(int, box.xyxy[0].tolist())
                conf = float(box.conf[0])
                detections.append(
                    Detection(class_name=class_name, confidence=conf, bbox=(x1, y1, x2, y2))
                )
        return detections

    def _simulate_detections(self, frame: np.ndarray) -> list[Detection]:
        h, w = frame.shape[:2]
        return [
            Detection(class_name="bottle", confidence=0.87, bbox=(200, 150, 280, 250)),
            Detection(class_name="plastic", confidence=0.72, bbox=(410, 260, 490, 340)),
        ]
