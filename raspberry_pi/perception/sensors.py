"""浊度 / PH / 温度传感器采集。"""

import logging
import random
import time

from core.state import SensorReading

logger = logging.getLogger("agent.sensors")


class SensorHub:
    """多传感器数据采集中心，支持 I2C/ADC 与模拟模式。"""

    def __init__(
        self,
        i2c_bus: int = 1,
        turbidity_pin: int = 0,
        ph_pin: int = 1,
        temperature_pin: int = 2,
        simulation: bool = True,
    ):
        self.i2c_bus = i2c_bus
        self.turbidity_pin = turbidity_pin
        self.ph_pin = ph_pin
        self.temperature_pin = temperature_pin
        self.simulation = simulation
        self._adc = None

    def init(self) -> None:
        if self.simulation:
            logger.info("传感器模拟模式已启用")
            return
        try:
            import board
            import busio
            from adafruit_ads1x15 import ADS1115

            i2c = busio.I2C(board.SCL, board.SDA)
            self._adc = ADS1115(i2c)
            logger.info("ADS1115 传感器已初始化")
        except ImportError:
            logger.warning("传感器库不可用，切换模拟模式")
            self.simulation = True
        except Exception as exc:
            logger.warning("传感器初始化失败 (%s)，切换模拟模式", exc)
            self.simulation = True

    def read(self) -> SensorReading:
        if self.simulation:
            return self._simulate_reading()
        return self._read_hardware()

    def _read_hardware(self) -> SensorReading:
        assert self._adc is not None
        turbidity_raw = self._adc.read(self.turbidity_pin)
        ph_raw = self._adc.read(self.ph_pin)
        temp_raw = self._adc.read(self.temperature_pin)

        turbidity = turbidity_raw * 100.0
        ph = 4.0 + ph_raw * 4.0
        temperature = 10.0 + temp_raw * 30.0

        return SensorReading(
            turbidity=round(turbidity, 2),
            ph=round(ph, 2),
            temperature=round(temperature, 2),
            timestamp=time.time(),
        )

    def _simulate_reading(self) -> SensorReading:
        return SensorReading(
            turbidity=round(random.uniform(20, 80), 2),
            ph=round(random.uniform(6.8, 8.2), 2),
            temperature=round(random.uniform(18, 28), 2),
            timestamp=time.time(),
        )
