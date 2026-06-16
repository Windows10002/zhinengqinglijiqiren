"""机械臂路径自动规划。"""

import logging
import math

from core.state import Detection, Waypoint

logger = logging.getLogger("agent.path")


class PathPlanner:
    """将检测目标转换为机械臂运动路径。"""

    def __init__(self, arm_reach_cm: float = 30.0, max_waypoints: int = 10, frame_size: tuple[int, int] = (640, 480)):
        self.arm_reach = arm_reach_cm
        self.max_waypoints = max_waypoints
        self.frame_w, self.frame_h = frame_size

    def plan(self, targets: list[Detection]) -> list[Waypoint]:
        if not targets:
            return [Waypoint(x=0, y=0, action="home")]

        path: list[Waypoint] = [Waypoint(x=0, y=0, action="home")]
        for target in targets[: self.max_waypoints]:
            x_norm, y_norm = self._pixel_to_arm_coords(target.center)
            path.append(Waypoint(x=x_norm, y=y_norm, action="move"))
            path.append(Waypoint(x=x_norm, y=y_norm, action="grab"))
            path.append(Waypoint(x=0, y=0, action="release"))

        path.append(Waypoint(x=0, y=0, action="home"))
        logger.info("路径规划完成，共 %d 个航点", len(path))
        return path

    def _pixel_to_arm_coords(self, center: tuple[float, float]) -> tuple[float, float]:
        """像素坐标归一化到机械臂工作空间 [-reach, +reach] cm。"""
        cx, cy = center
        x_norm = (cx / self.frame_w - 0.5) * 2 * self.arm_reach
        y_norm = (0.5 - cy / self.frame_h) * 2 * self.arm_reach
        dist = math.hypot(x_norm, y_norm)
        if dist > self.arm_reach:
            scale = self.arm_reach / dist
            x_norm *= scale
            y_norm *= scale
        return round(x_norm, 2), round(y_norm, 2)
