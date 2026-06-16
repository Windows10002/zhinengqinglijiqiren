#!/usr/bin/env python3
"""智能清理机器人 - 主入口。"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from core.agent import CleaningAgent
from utils.config_loader import load_config
from utils.logger import setup_logger


def main() -> None:
    parser = argparse.ArgumentParser(description="树莓派智能清理机器人 Agent")
    parser.add_argument("--config", default=None, help="配置文件路径")
    parser.add_argument("--once", action="store_true", help="只运行一个循环（调试用）")
    parser.add_argument("--sim", action="store_true", help="强制模拟模式")
    args = parser.parse_args()

    config = load_config(args.config)
    if args.sim:
        config["system"]["simulation_mode"] = True

    log_cfg = config.get("logging", {})
    setup_logger(level=log_cfg.get("level", "INFO"), log_file=log_cfg.get("file"))

    agent = CleaningAgent(config)

    if args.once:
        agent.init()
        state = agent.run_once()
        print(f"\n--- 运行结果 ---")
        print(f"水质等级: {state.water_quality.value}")
        print(f"检测目标: {len(state.detections)} 个")
        print(f"决策: {state.last_decision}")
        print(f"路径航点: {len(state.planned_path)} 个")
        agent.shutdown()
    else:
        agent.run()


if __name__ == "__main__":
    main()
