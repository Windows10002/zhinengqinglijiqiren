"""轻量化 LLM 推理 Agent，支持规则引擎回退。"""

import json
import logging
from pathlib import Path
from typing import Any

from core.state import Detection, SensorReading, WaterQualityLevel

logger = logging.getLogger("agent.llm")


class LLMAgent:
    """树莓派端轻量化 LLM 决策 Agent。

    优先使用 llama-cpp-python 加载 GGUF 量化模型；
    模型不可用时自动回退到规则引擎。
    """

    SYSTEM_PROMPT = """你是水下智能清理机器人的决策 Agent。
根据传感器数据和视觉检测结果，输出 JSON 决策：
{
  "action": "clean|monitor|alert|idle",
  "reason": "决策理由",
  "target_index": 0,
  "urgency": "low|medium|high"
}
只输出 JSON，不要其他文字。"""

    def __init__(self, config: dict):
        self.model_path = config["model_path"]
        self.n_ctx = config.get("n_ctx", 2048)
        self.n_threads = config.get("n_threads", 4)
        self.temperature = config.get("temperature", 0.3)
        self.max_tokens = config.get("max_tokens", 512)
        self.fallback_to_rules = config.get("fallback_to_rules", True)
        self._llm = None
        self._use_llm = False

    def load(self) -> None:
        if not Path(self.model_path).exists():
            logger.warning("LLM 模型文件不存在: %s，使用规则引擎", self.model_path)
            return
        try:
            from llama_cpp import Llama

            self._llm = Llama(
                model_path=self.model_path,
                n_ctx=self.n_ctx,
                n_threads=self.n_threads,
                verbose=False,
            )
            self._use_llm = True
            logger.info("LLM 模型已加载: %s", self.model_path)
        except Exception as exc:
            logger.warning("LLM 加载失败 (%s)，使用规则引擎", exc)

    def decide(
        self,
        sensor: SensorReading,
        detections: list[Detection],
        water_level: WaterQualityLevel,
        features: dict,
    ) -> dict[str, Any]:
        if self._use_llm and self._llm is not None:
            try:
                return self._llm_decide(sensor, detections, water_level, features)
            except Exception as exc:
                logger.error("LLM 推理失败: %s", exc)
                if not self.fallback_to_rules:
                    raise

        return self._rule_decide(sensor, detections, water_level, features)

    def _build_prompt(
        self,
        sensor: SensorReading,
        detections: list[Detection],
        water_level: WaterQualityLevel,
        features: dict,
    ) -> str:
        det_summary = [
            {"class": d.class_name, "conf": d.confidence, "priority": d.priority_score}
            for d in detections[:5]
        ]
        return (
            f"传感器: 浊度={sensor.turbidity}NTU, PH={sensor.ph}, 温度={sensor.temperature}°C\n"
            f"水质等级: {water_level.value}\n"
            f"检测到垃圾: {features.get('trash_count', 0)} 个\n"
            f"目标列表: {json.dumps(det_summary, ensure_ascii=False)}\n"
            "请给出清理决策。"
        )

    def _llm_decide(
        self,
        sensor: SensorReading,
        detections: list[Detection],
        water_level: WaterQualityLevel,
        features: dict,
    ) -> dict[str, Any]:
        prompt = self._build_prompt(sensor, detections, water_level, features)
        response = self._llm.create_chat_completion(
            messages=[
                {"role": "system", "content": self.SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
            temperature=self.temperature,
            max_tokens=self.max_tokens,
        )
        content = response["choices"][0]["message"]["content"].strip()
        return self._parse_json_response(content)

    def _rule_decide(
        self,
        sensor: SensorReading,
        detections: list[Detection],
        water_level: WaterQualityLevel,
        features: dict,
    ) -> dict[str, Any]:
        """规则引擎回退：基于阈值的确定性决策。"""
        if water_level == WaterQualityLevel.CRITICAL:
            return {
                "action": "alert",
                "reason": f"水质严重异常 (浊度={sensor.turbidity}, PH={sensor.ph})",
                "target_index": 0,
                "urgency": "high",
                "source": "rules",
            }

        if detections:
            top = detections[0]
            urgency = "high" if top.priority_score > 0.7 else "medium" if top.priority_score > 0.4 else "low"
            return {
                "action": "clean",
                "reason": f"检测到 {len(detections)} 个垃圾，优先清理 {top.class_name}",
                "target_index": 0,
                "urgency": urgency,
                "source": "rules",
            }

        if water_level == WaterQualityLevel.WARNING:
            return {
                "action": "monitor",
                "reason": "水质轻微异常，持续监测",
                "target_index": -1,
                "urgency": "medium",
                "source": "rules",
            }

        return {
            "action": "idle",
            "reason": "环境正常，无垃圾待清理",
            "target_index": -1,
            "urgency": "low",
            "source": "rules",
        }

    @staticmethod
    def _parse_json_response(content: str) -> dict[str, Any]:
        try:
            start = content.index("{")
            end = content.rindex("}") + 1
            result = json.loads(content[start:end])
            result["source"] = "llm"
            return result
        except (ValueError, json.JSONDecodeError):
            logger.warning("LLM 输出解析失败，回退规则: %s", content[:200])
            return {"action": "monitor", "reason": "LLM 输出解析失败", "urgency": "low", "source": "fallback"}
