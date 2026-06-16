"""Agent 全局状态与数据结构。"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class WaterQualityLevel(Enum):
    NORMAL = "normal"
    WARNING = "warning"
    CRITICAL = "critical"


@dataclass
class SensorReading:
    turbidity: float  # NTU
    ph: float
    temperature: float  # °C
    timestamp: float = 0.0

    def to_dict(self) -> dict[str, float]:
        return {
            "turbidity": self.turbidity,
            "ph": self.ph,
            "temperature": self.temperature,
        }


@dataclass
class Detection:
    class_name: str
    confidence: float
    bbox: tuple[int, int, int, int]  # x1, y1, x2, y2
    center: tuple[float, float] = (0.0, 0.0)
    area: float = 0.0
    priority_score: float = 0.0

    def __post_init__(self) -> None:
        x1, y1, x2, y2 = self.bbox
        self.center = ((x1 + x2) / 2, (y1 + y2) / 2)
        self.area = float((x2 - x1) * (y2 - y1))


@dataclass
class Waypoint:
    x: float
    y: float
    action: str = "move"  # move | grab | release | home


@dataclass
class AgentState:
    sensor: SensorReading | None = None
    detections: list[Detection] = field(default_factory=list)
    water_quality: WaterQualityLevel = WaterQualityLevel.NORMAL
    priority_targets: list[Detection] = field(default_factory=list)
    planned_path: list[Waypoint] = field(default_factory=list)
    last_decision: dict[str, Any] = field(default_factory=dict)
    error_count: int = 0
    is_running: bool = True
