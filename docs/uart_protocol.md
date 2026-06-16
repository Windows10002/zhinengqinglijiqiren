# UART 通信协议

树莓派软件端与 STM32H747 嵌入式端之间的跨端通信规范。

## 物理层

| 参数 | 值 |
|------|-----|
| 接口 | UART |
| 波特率 | 115200 |
| 数据位 | 8 |
| 校验 | None |
| 停止位 | 1 |
| 树莓派设备 | `/dev/ttyAMA0` 或 `/dev/serial0` |
| 接线 | Pi TX → STM32 RX，Pi RX → STM32 TX，共地 |

## 协议格式

- 每帧为 **一行 JSON 字符串**，以 `\n`（0x0A）结束
- 编码：UTF-8
- 请求-应答模式：树莓派发送指令，STM32 返回 ACK

## 树莓派 → STM32（指令）

### 舵机控制

```json
{"type":"servo","action":"move","angles":[90,75,60,90],"speed":50,"x":12.5,"y":-8.3}
```

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `type` | string | 是 | 固定 `"servo"` |
| `action` | string | 是 | `home` / `move` / `grab` / `release` |
| `angles` | int[] | 是 | 4 个关节角度 0~180 |
| `speed` | int | 否 | 运动速度 0~100，默认 50 |
| `x`, `y` | float | 否 | 目标坐标（日志用，STM32 可忽略） |

### 水质预警

```json
{"type":"alert","level":"critical","message":"水质严重异常","alerts":["浊度严重超标"]}
```

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `type` | string | 是 | 固定 `"alert"` |
| `level` | string | 否 | `warning` / `critical` |
| `message` | string | 否 | 预警描述 |

### action 行为定义

| action | 行为 |
|--------|------|
| `home` | 四关节回到 90° 中位 |
| `move` | 按 angles 平滑运动到目标角度 |
| `grab` | 夹爪闭合（关节 3 → 30°） |
| `release` | 夹爪张开（关节 3 → 90°） |

## STM32 → 树莓派（应答）

### 上电就绪

```json
{"status":"ready","mcu":"STM32H747IGT6"}
```

### 执行成功

```json
{"status":"ok","action":"move"}
```

### 执行失败

```json
{"status":"error","msg":"parse_failed"}
```

| msg 值 | 说明 |
|--------|------|
| `parse_failed` | JSON 解析失败 |
| `unknown_action` | 未知 action |
| `unsupported_type` | 未知 type |

## 实现位置

| 端 | 实现文件 |
|----|---------|
| 树莓派 | `raspberry_pi/execution/serial_controller.py` |
| 树莓派 | `raspberry_pi/execution/servo_arm.py` |
| STM32 | `embedded/stm32h747/Core/Src/json_cmd.c` |
| STM32 | `embedded/stm32h747/Core/Src/uart_comm.c` |
| STM32 | `embedded/stm32h747/Core/Src/app_main.c` |

## 联调示例

```bash
# 树莓派监听 STM32 应答
cat /dev/ttyAMA0

# 手动发送 home 指令
echo '{"type":"servo","action":"home","angles":[90,90,90,90],"speed":50}' > /dev/ttyAMA0
```
