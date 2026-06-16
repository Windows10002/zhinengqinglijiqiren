"""高清摄像头采集模块。"""

import logging
import time

import cv2
import numpy as np

logger = logging.getLogger("agent.camera")


class CameraCapture:
    """树莓派摄像头 / USB 摄像头采集。"""

    def __init__(self, device_id: int = 0, width: int = 640, height: int = 480, simulation: bool = False):
        self.device_id = device_id
        self.width = width
        self.height = height
        self.simulation = simulation
        self._cap: cv2.VideoCapture | None = None

    def open(self) -> bool:
        if self.simulation:
            logger.info("摄像头模拟模式已启用")
            return True
        self._cap = cv2.VideoCapture(self.device_id)
        if not self._cap.isOpened():
            logger.warning("无法打开摄像头，切换至模拟模式")
            self.simulation = True
            return True
        self._cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
        self._cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
        logger.info("摄像头已打开 device=%s", self.device_id)
        return True

    def read(self) -> tuple[bool, np.ndarray | None]:
        if self.simulation:
            return True, self._generate_simulated_frame()
        if self._cap is None:
            return False, None
        ret, frame = self._cap.read()
        return ret, frame

    def _generate_simulated_frame(self) -> np.ndarray:
        """生成模拟水下场景帧，便于开发调试。"""
        frame = np.zeros((self.height, self.width, 3), dtype=np.uint8)
        frame[:, :] = (80, 140, 180)  # 蓝绿色水体
        cv2.putText(frame, "SIMULATED WATER", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        cv2.rectangle(frame, (200, 150), (280, 250), (0, 200, 255), -1)
        cv2.putText(frame, "bottle", (200, 140), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        cv2.circle(frame, (450, 300), 40, (200, 200, 200), -1)
        cv2.putText(frame, "plastic", (420, 260), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        return frame

    def release(self) -> None:
        if self._cap is not None:
            self._cap.release()
            self._cap = None
