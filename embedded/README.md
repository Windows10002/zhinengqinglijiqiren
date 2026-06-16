# 嵌入式软件端

本目录包含 **STM32H747IGT6** 下位机固件，负责机械臂执行层：UART 接收指令、舵机 PWM 驱动、预警 IO。

## 目录

```
embedded/
└── stm32h747/          # STM32H747IGT6 CM7 固件
    ├── README.md       # CubeMX 配置与烧录说明
    └── Core/
        ├── Inc/        # 头文件
        └── Src/        # 源文件
```

## 模块说明

| 模块 | 文件 | 功能 |
|------|------|------|
| 板级配置 | `board_config.h` | USART3、TIM1、GPIO 引脚定义 |
| JSON 解析 | `json_cmd.c` | 解析树莓派下发的 JSON 行指令 |
| 串口通信 | `uart_comm.c` | 行缓冲接收 + ACK 应答 |
| 舵机驱动 | `servo_pwm.c` | TIM1 四通道 50Hz PWM |
| 应用逻辑 | `app_main.c` | 指令分发与执行 |

## 与树莓派端的接口

- **物理层**：UART 115200，8N1
- **协议**：JSON 行协议（每行以 `\n` 结束）
- **规范文档**：[`../docs/uart_protocol.md`](../docs/uart_protocol.md)

## 开发流程

1. 阅读 [`stm32h747/README.md`](stm32h747/README.md) 完成 CubeMX 外设配置
2. 将 `Core/Inc` 与 `Core/Src` 中的 app 文件加入 CM7 工程
3. 编译烧录，上电应收到 `{"status":"ready","mcu":"STM32H747IGT6"}`
4. 与树莓派联调（树莓派端见 [`../raspberry_pi/README.md`](../raspberry_pi/README.md)）

## 注意事项

- 固件运行在 **CM7** 核心，与 CM4 无关
- 引脚定义可在 `board_config.h` 修改，需与 CubeMX 保持一致
- 本目录 **不包含** Python 代码或树莓派相关配置
