"""智能清理机器人 Agent 主控制器。"""

import logging
import signal
import time

from core.state import AgentState, WaterQualityLevel
from decision.llm_agent import LLMAgent
from decision.path_planner import PathPlanner
from decision.priority_planner import PriorityPlanner
from decision.water_quality import WaterQualityAnalyzer
from execution.retry_policy import RetryPolicy
from execution.serial_controller import SerialController
from execution.servo_arm import ServoArmController
from perception.multimodal import MultimodalPerception

logger = logging.getLogger("agent")


class CleaningAgent:
    """感知 → 决策 → 执行 闭环 Agent。"""

    def __init__(self, config: dict):
        self.config = config
        self.state = AgentState()
        sim = config["system"].get("simulation_mode", True)

        self.perception = MultimodalPerception(config["perception"], simulation=sim)
        self.water_analyzer = WaterQualityAnalyzer(config["perception"]["sensors"])
        self.priority_planner = PriorityPlanner(config["decision"]["priority"]["weights"])
        self.path_planner = PathPlanner(
            arm_reach_cm=config["decision"]["path"]["arm_reach_cm"],
            max_waypoints=config["decision"]["path"]["max_waypoints"],
        )
        self.llm_agent = LLMAgent(config["decision"]["llm"])

        exec_cfg = config["execution"]
        port = exec_cfg["serial"]["port"]
        if sim and port.startswith("/dev/"):
            port = SerialController.default_port()

        self.serial_ctrl = SerialController(
            port=port,
            baudrate=exec_cfg["serial"]["baudrate"],
            timeout=exec_cfg["serial"]["timeout"],
            simulation=sim,
        )
        self.retry_policy = RetryPolicy(
            max_attempts=exec_cfg["retry"]["max_attempts"],
            backoff_sec=exec_cfg["retry"]["backoff_sec"],
            backoff_multiplier=exec_cfg["retry"]["backoff_multiplier"],
        )
        self.arm = ServoArmController(
            serial_ctrl=self.serial_ctrl,
            retry_policy=self.retry_policy,
            num_joints=exec_cfg["servo"]["num_joints"],
            min_angle=exec_cfg["servo"]["min_angle"],
            max_angle=exec_cfg["servo"]["max_angle"],
            default_speed=exec_cfg["servo"]["default_speed"],
        )
        self.loop_interval = config["system"].get("loop_interval_sec", 2.0)

    def init(self) -> None:
        logger.info("=== 智能清理机器人 Agent 启动 ===")
        self.perception.init()
        self.llm_agent.load()
        self.arm.init()

    def run_once(self) -> AgentState:
        """执行一次完整的 感知→决策→执行 循环。"""
        perception = self.perception.perceive()
        self.state.sensor = perception.sensor
        self.state.detections = perception.detections

        water_level, alerts = self.water_analyzer.analyze(perception.sensor)
        self.state.water_quality = water_level

        frame_size = perception.features.get("frame_size", (640, 480))
        self.priority_planner.frame_w, self.priority_planner.frame_h = frame_size
        self.path_planner.frame_w, self.path_planner.frame_h = frame_size

        ranked = self.priority_planner.rank(
            perception.detections, perception.sensor, water_level
        )
        self.state.priority_targets = ranked

        decision = self.llm_agent.decide(
            perception.sensor, ranked, water_level, perception.features
        )
        self.state.last_decision = decision
        logger.info("决策结果: %s", decision)

        action = decision.get("action", "idle")
        if action == "clean" and ranked:
            path = self.path_planner.plan(ranked)
            self.state.planned_path = path
            success = self.arm.execute_path(path)
            if not success:
                self.state.error_count += 1
        elif action == "alert":
            self._handle_alert(alerts, decision)
        elif action == "monitor":
            logger.info("监测模式: %s", decision.get("reason"))
        else:
            logger.info("空闲模式: %s", decision.get("reason"))

        return self.state

    def _handle_alert(self, alerts: list[str], decision: dict) -> None:
        logger.critical("!!! 水质预警 !!! %s", "; ".join(alerts))
        self.serial_ctrl.send_command({
            "type": "alert",
            "level": "critical",
            "message": decision.get("reason", ""),
            "alerts": alerts,
        })

    def run(self) -> None:
        self.init()
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)

        try:
            while self.state.is_running:
                self.run_once()
                time.sleep(self.loop_interval)
        finally:
            self.shutdown()

    def _signal_handler(self, _signum, _frame) -> None:
        logger.info("收到停止信号，正在安全关闭...")
        self.state.is_running = False

    def shutdown(self) -> None:
        logger.info("Agent 关闭中...")
        self.arm.shutdown()
        self.perception.shutdown()
        logger.info("Agent 已安全关闭")
