"""清理机械臂舵机控制。"""

import logging
import math

from core.state import Waypoint
from execution.retry_policy import RetryPolicy
from execution.serial_controller import SerialController

logger = logging.getLogger("agent.servo")


class ServoArmController:
    """AI Agent 决策指令 → 舵机运动指令转换与下发。"""

    def __init__(
        self,
        serial_ctrl: SerialController,
        retry_policy: RetryPolicy,
        num_joints: int = 4,
        min_angle: int = 0,
        max_angle: int = 180,
        default_speed: int = 50,
    ):
        self.serial = serial_ctrl
        self.retry = retry_policy
        self.num_joints = num_joints
        self.min_angle = min_angle
        self.max_angle = max_angle
        self.default_speed = default_speed
        self._current_angles = [90] * num_joints

    def init(self) -> None:
        self.serial.connect()
        self.home()
        logger.info("机械臂控制器初始化完成")

    def home(self) -> None:
        self.retry.execute(self._send_servo_cmd, action="home", angles=[90] * self.num_joints, fallback=self._fallback_home)

    def execute_path(self, path: list[Waypoint]) -> bool:
        for wp in path:
            success = self.retry.execute(
                self._execute_waypoint,
                wp,
                fallback=self._fallback_waypoint,
            )
            if not success:
                logger.error("航点执行失败，中止路径: %s", wp)
                self.home()
                return False
        return True

    def _execute_waypoint(self, wp: Waypoint) -> bool:
        if wp.action == "home":
            self._send_servo_cmd(action="home", angles=[90] * self.num_joints)
        elif wp.action == "move":
            angles = self._coords_to_angles(wp.x, wp.y)
            self._send_servo_cmd(action="move", angles=angles, x=wp.x, y=wp.y)
        elif wp.action == "grab":
            self._send_servo_cmd(action="grab", angles=self._current_angles)
        elif wp.action == "release":
            self._send_servo_cmd(action="release", angles=self._current_angles)
        else:
            logger.warning("未知动作: %s", wp.action)
        return True

    def _coords_to_angles(self, x: float, y: float) -> list[int]:
        """逆运动学简化：笛卡尔坐标 → 关节角度。"""
        base_angle = int(90 + math.degrees(math.atan2(x, 30)))
        shoulder = int(90 - math.degrees(math.atan2(y, math.hypot(x, 30))))
        elbow = int(60 + abs(x) * 0.5)
        wrist = 90

        angles = [
            self._clamp(base_angle),
            self._clamp(shoulder),
            self._clamp(elbow),
            self._clamp(wrist),
        ]
        self._current_angles = angles[: self.num_joints]
        return self._current_angles

    def _send_servo_cmd(self, action: str, angles: list[int], **extra) -> bool:
        cmd = {
            "type": "servo",
            "action": action,
            "angles": angles[: self.num_joints],
            "speed": self.default_speed,
            **extra,
        }
        self.serial.send_command(cmd)
        response = self.serial.read_response()
        if response and "error" in response.lower():
            raise RuntimeError(f"下位机返回错误: {response}")
        logger.info("舵机指令已执行: action=%s angles=%s", action, angles[: self.num_joints])
        return True

    def _clamp(self, angle: int) -> int:
        return max(self.min_angle, min(self.max_angle, angle))

    def _fallback_home(self, *_args, **_kwargs) -> bool:
        logger.warning("回退策略: 本地重置关节至 home 位置")
        self._current_angles = [90] * self.num_joints
        return True

    def _fallback_waypoint(self, wp: Waypoint, *_args, **_kwargs) -> bool:
        logger.warning("回退策略: 跳过航点 %s，继续执行", wp.action)
        return True

    def shutdown(self) -> None:
        self.home()
        self.serial.disconnect()
