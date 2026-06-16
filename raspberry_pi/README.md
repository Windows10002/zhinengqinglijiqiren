# 树莓派软件端

运行在 **Raspberry Pi 4B** 上的 Agent 系统，负责感知、决策与执行调度，通过 UART 向 STM32H747 下位机下发指令。

## 目录结构

```
raspberry_pi/
├── main.py              # 主入口
├── requirements.txt     # Python 依赖
├── config/
│   └── config.yaml      # 全局配置
├── core/                # Agent 编排与状态
├── perception/          # 感知层：YOLO + 传感器 + 多模态融合
├── decision/            # 决策层：LLM + 水质预警 + 路径规划
├── execution/           # 执行调度：UART 指令下发 + 重试策略
├── utils/               # 工具：日志、配置加载
├── deploy/              # systemd 开机自启
└── models/              # YOLO / LLM 模型（需自行下载）
```

## 三层架构

```
感知层                    决策层                     执行调度层
┌─────────────┐    ┌──────────────────┐    ┌─────────────────────┐
│ Camera      │    │ WaterQuality     │    │ SerialController    │
│ YoloDetector│ →  │ PriorityPlanner  │ →  │ ServoArmController  │
│ SensorHub   │    │ PathPlanner      │    │ RetryPolicy         │
│ Multimodal  │    │ LLMAgent         │    │ (UART → STM32)      │
└─────────────┘    └──────────────────┘    └─────────────────────┘
```

## 快速开始

### 1. 安装依赖

```bash
cd raspberry_pi
pip install -r requirements.txt
```

### 2. 下载模型（可选）

```bash
mkdir -p models
wget -O models/yolov8n.pt https://github.com/ultralytics/assets/releases/download/v0.0.0/yolov8n.pt
# LLM 量化模型放入 models/llama-2-7b-chat.Q4_K_M.gguf
```

### 3. 运行

```bash
# 模拟模式（无硬件）
python main.py --sim --once

# 持续运行
python main.py
```

## 配置

编辑 `config/config.yaml`：

| 配置项 | 说明 |
|--------|------|
| `system.simulation_mode` | 无硬件时设为 `true` |
| `perception.sensors` | 浊度/PH/温度阈值 |
| `decision.llm.model_path` | GGUF 模型路径 |
| `execution.serial.port` | UART 设备（默认 `/dev/ttyAMA0`） |

## 与嵌入式端的通信

- 通过 GPIO UART 连接 STM32H747 USART3
- 协议规范：[`../docs/uart_protocol.md`](../docs/uart_protocol.md)
- 嵌入式固件：[`../embedded/stm32h747/`](../embedded/stm32h747/)

## 树莓派部署

```bash
# 启用 I2C 与硬件 UART
sudo raspi-config

# 安装 LLM 推理（ARM）
CMAKE_ARGS="-DLLAMA_BLAS=ON -DLLAMA_BLAS_VENDOR=OpenBLAS" pip install llama-cpp-python

# 开机自启
sudo cp deploy/cleaning-agent.service /etc/systemd/system/
sudo systemctl enable cleaning-agent
sudo systemctl start cleaning-agent
```

## 注意事项

- 本目录 **不包含** STM32 固件代码
- 运行 `main.py` 时请在 `raspberry_pi/` 目录下执行
- 模型路径相对于 `raspberry_pi/` 目录
