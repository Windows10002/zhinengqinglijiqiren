# STM32H747IGT6 下位机固件

机械臂执行层下位机，运行在 **STM32H747IGT6 CM7** 核心，通过 UART 接收树莓派 Agent 的 JSON 指令，驱动 4 路舵机 PWM。

## 硬件连接

### 树莓派 4B ↔ STM32H747IGT6

| 树莓派 GPIO | STM32 引脚 | 说明 |
|-------------|-----------|------|
| GPIO14 (TXD) | PD9 (USART3_RX) | Pi 发送 → STM32 接收 |
| GPIO15 (RXD) | PD8 (USART3_TX) | Pi 接收 ← STM32 发送 |
| GND | GND | 共地 |

树莓派端串口设备：`/dev/ttyAMA0`（配置见 [`../../raspberry_pi/config/config.yaml`](../../raspberry_pi/config/config.yaml)）。

> 启用树莓派硬件 UART：`sudo raspi-config` → Interface Options → Serial Port → 登录 Shell 选 No，硬件 UART 选 Yes。

### 舵机 PWM（TIM1 四通道）

| 舵机 | STM32 引脚 | TIM 通道 | 功能 |
|------|-----------|---------|------|
| 关节 0（底座） | PE9  | TIM1_CH1 | 旋转 |
| 关节 1（大臂） | PE11 | TIM1_CH2 | 俯仰 |
| 关节 2（小臂） | PE13 | TIM1_CH3 | 俯仰 |
| 关节 3（夹爪） | PE14 | TIM1_CH4 | 抓取 |

- PWM 频率：**50 Hz**
- 脉宽范围：**500 ~ 2500 μs**（对应 0° ~ 180°）

### 预警指示

| 功能 | 引脚 |
|------|------|
| 水质预警 LED | PB0 |

## STM32CubeMX 配置步骤

1. **MCU 选择**：STM32H747IGT6（LQFP176）
2. **核心**：仅启用 **Cortex-M7**，生成 CM7 工程
3. **USART3**（连接树莓派）：
   - Mode: Asynchronous
   - PD8 = USART3_TX, PD9 = USART3_RX
   - Baud Rate: **115200**
   - 启用 NVIC → USART3 global interrupt
4. **TIM1**（4 路舵机 PWM）：
   - Clock Source: Internal Clock
   - Channel 1~4: **PWM Generation CH1~CH4**
   - PE9 / PE11 / PE13 / PE14
   - Prescaler: 按系统时钟计算，使计数频率 = **1 MHz**（1 tick = 1 μs）
   - Period (ARR): **19999**（20 ms = 50 Hz）
   - Pulse: 初始 1500（90° 中位）
5. **GPIO**：
   - PB0: GPIO_Output（预警 LED）
6. **Clock**：配置 HSE + PLL，系统时钟建议 480 MHz（CM7）
7. 生成代码（STM32CubeIDE / Makefile 均可）

## 工程集成

将以下文件加入 CubeMX 生成的 CM7 工程：

```
Core/
├── Inc/
│   ├── board_config.h
│   ├── json_cmd.h
│   ├── servo_pwm.h
│   ├── uart_comm.h
│   └── app_main.h
└── Src/
    ├── json_cmd.c
    ├── servo_pwm.c
    ├── uart_comm.c
    ├── app_main.c
    └── main.c          # 合并到 CubeMX 生成的 main.c USER CODE 区
```

在 `main.c` 的 `USER CODE BEGIN 2` 中调用：

```c
#include "app_main.h"

app_init();

while (1) {
    app_loop();
}
```

确保 CubeMX 生成的全局句柄名称与 `board_config.h` 一致：

```c
extern UART_HandleTypeDef huart3;
extern TIM_HandleTypeDef htim1;
```

## 通信协议

与树莓派端的 JSON 行协议规范见 [`../../docs/uart_protocol.md`](../../docs/uart_protocol.md)。

### 树莓派 → STM32（指令）

```json
{"type":"servo","action":"move","angles":[90,75,60,90],"speed":50,"x":12.5,"y":-8.3}
{"type":"servo","action":"grab","angles":[90,75,60,90],"speed":50}
{"type":"servo","action":"home","angles":[90,90,90,90],"speed":50}
{"type":"alert","level":"critical","message":"水质严重异常"}
```

| action | 说明 |
|--------|------|
| `home` | 所有关节回到 90° 中位 |
| `move` | 按 angles 平滑运动到目标角度 |
| `grab` | 夹爪闭合（关节 3 → 30°） |
| `release` | 夹爪张开（关节 3 → 90°） |

### STM32 → 树莓派（应答）

```json
{"status":"ready","mcu":"STM32H747IGT6"}
{"status":"ok","action":"move"}
{"status":"error","msg":"parse_failed"}
```

## 编译与烧录

```bash
# STM32CubeIDE
# 1. Import CM7 工程
# 2. Build → Debug
# 3. ST-Link 烧录

# 或使用 STM32CubeProgrammer CLI
STM32_Programmer_CLI -c port=SWD -w build/firmware.bin 0x08000000 -rst
```

## 调试

1. 上电后 STM32 应发送：`{"status":"ready","mcu":"STM32H747IGT6"}`
2. 树莓派测试：

```bash
# 监听 STM32 应答
cat /dev/ttyAMA0

# 手动发送指令
echo '{"type":"servo","action":"home","angles":[90,90,90,90],"speed":50}' > /dev/ttyAMA0
```

3. Python Agent 测试（在 `raspberry_pi/` 目录下）：

```bash
cd ../../raspberry_pi
python main.py --once   # config.yaml 中 simulation_mode: false
```

## 故障排查

| 现象 | 可能原因 | 处理 |
|------|---------|------|
| 无 ready 消息 | UART 接线错误或波特率不匹配 | 检查 TX/RX 交叉、共地、115200 |
| parse_failed | JSON 格式错误 | 确保单行、双引号、以 `\n` 结尾 |
| 舵机不动 | TIM1 未启动或引脚错误 | 检查 CubeMX PWM 配置与 HAL_TIM_PWM_Start |
| Pi 串口权限 | 用户不在 dialout 组 | `sudo usermod -aG dialout pi` |
