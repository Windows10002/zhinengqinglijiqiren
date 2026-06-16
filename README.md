# 智能清理机器人

基于 **树莓派 4B + STM32H747IGT6** 的水下智能清理机器人，软件按端拆分，互不混杂。

## 项目结构

```
zhinengqinglijiqiren/
├── docs/                    # 跨端共享文档（通信协议等）
├── embedded/                # 嵌入式软件端（STM32H747）
└── raspberry_pi/            # 树莓派软件端（Agent 感知/决策/执行调度）
```

## 两端职责

| 端 | 目录 | 运行平台 | 职责 |
|----|------|---------|------|
| **树莓派软件端** | [`raspberry_pi/`](raspberry_pi/) | Raspberry Pi 4B | YOLO 检测、传感器采集、LLM 决策、UART 指令下发 |
| **嵌入式软件端** | [`embedded/`](embedded/) | STM32H747IGT6 | JSON 指令解析、舵机 PWM 驱动、预警 IO |

## 系统架构

```
┌─────────────────────────────── raspberry_pi ───────────────────────────────┐
│  感知层 (YOLO + 传感器)  →  决策层 (LLM + 规划)  →  执行调度 (UART JSON)   │
└────────────────────────────────────┬───────────────────────────────────────┘
                                     │ UART 115200 (/dev/ttyAMA0)
┌────────────────────────────────────▼───────────────────────────────────────┐
│                         embedded / STM32H747IGT6                           │
│                    TIM1 舵机 PWM  ·  JSON 解析  ·  预警 LED                  │
└────────────────────────────────────────────────────────────────────────────┘
```

## 快速开始

### 树莓派端

```bash
cd raspberry_pi
pip install -r requirements.txt
python main.py --sim --once    # 模拟调试
python main.py                 # 正式运行
```

详见 [`raspberry_pi/README.md`](raspberry_pi/README.md)。

### 嵌入式端

1. 用 STM32CubeMX 创建 STM32H747IGT6 CM7 工程
2. 将 `embedded/stm32h747/Core/` 中的 app 文件集成进工程
3. 编译烧录

详见 [`embedded/stm32h747/README.md`](embedded/stm32h747/README.md)。

## 跨端通信

两端通过 **UART JSON 行协议** 通信，规范见 [`docs/uart_protocol.md`](docs/uart_protocol.md)。

## 硬件概览

| 组件 | 连接 |
|------|------|
| 树莓派 4B | 主控：感知 + 决策 |
| STM32H747IGT6 | 下位机：机械臂执行 |
| 树莓派 GPIO UART | Pi TX/RX ↔ STM32 USART3 |
| I2C 传感器 | 浊度 / PH / 温度 |
| USB/CSI 摄像头 | 水中垃圾视觉检测 |
