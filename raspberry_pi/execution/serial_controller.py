"""串口通信控制器。"""

import json
import logging
import sys

logger = logging.getLogger("agent.serial")


class SerialController:
    """通过 UART 向 STM32H747IGT6 下位机下发 JSON 指令。"""

    def __init__(self, port: str = "/dev/ttyAMA0", baudrate: int = 115200, timeout: float = 1.0, simulation: bool = True):
        self.port = port
        self.baudrate = baudrate
        self.timeout = timeout
        self.simulation = simulation
        self._ser = None

    def connect(self) -> bool:
        if self.simulation:
            logger.info("串口模拟模式: port=%s", self.port)
            return True
        try:
            import serial

            self._ser = serial.Serial(self.port, self.baudrate, timeout=self.timeout)
            logger.info("串口已连接: %s @ %d", self.port, self.baudrate)
            return True
        except Exception as exc:
            logger.warning("串口连接失败 (%s)，切换模拟模式", exc)
            self.simulation = True
            return True

    def send_command(self, cmd: dict) -> bool:
        payload = json.dumps(cmd, ensure_ascii=False) + "\n"
        if self.simulation:
            logger.debug("[SIM] 串口发送: %s", payload.strip())
            return True
        if self._ser is None:
            raise ConnectionError("串口未连接")
        self._ser.write(payload.encode("utf-8"))
        logger.debug("串口发送: %s", payload.strip())
        return True

    def read_response(self) -> str | None:
        if self.simulation:
            return '{"status":"ok","mcu":"STM32H747IGT6"}'
        if self._ser is None:
            return None
        line = self._ser.readline().decode("utf-8", errors="ignore").strip()
        return line or None

    def disconnect(self) -> None:
        if self._ser is not None:
            self._ser.close()
            self._ser = None

    @staticmethod
    def default_port() -> str:
        """树莓派默认 GPIO UART；Windows 开发环境用 COM 口模拟。"""
        return "COM3" if sys.platform == "win32" else "/dev/ttyAMA0"
