/**
 * @file board_config.h
 * @brief STM32H747IGT6 板级配置（机械臂下位机）
 *
 * 请在 STM32CubeMX 中按此文件配置外设后，将生成的 HAL 句柄名保持一致。
 * 默认以 CM7 为核心运行固件。
 */

#ifndef BOARD_CONFIG_H
#define BOARD_CONFIG_H

#include "main.h"

/* ---------- 串口：树莓派 4B UART 通信 ---------- */
#define PI_UART_HANDLE          huart3
#define PI_UART_BAUDRATE        115200
#define PI_UART_RX_BUF_SIZE     512
#define PI_UART_TX_BUF_SIZE     256

/* ---------- 舵机 PWM：4 路 50Hz 标准舵机 ---------- */
#define SERVO_NUM_JOINTS        4
#define SERVO_PWM_FREQ_HZ       50
#define SERVO_MIN_PULSE_US      500
#define SERVO_MAX_PULSE_US      2500
#define SERVO_DEFAULT_ANGLE     90

/* TIM1 四通道 PWM，引脚可在 CubeMX 中修改 */
#define SERVO_TIM_HANDLE        htim1
#define SERVO_TIM_CHANNEL_0     TIM_CHANNEL_1   /* PE9  */
#define SERVO_TIM_CHANNEL_1     TIM_CHANNEL_2   /* PE11 */
#define SERVO_TIM_CHANNEL_2     TIM_CHANNEL_3   /* PE13 */
#define SERVO_TIM_CHANNEL_3     TIM_CHANNEL_4   /* PE14 */

/* ---------- 预警输出 ---------- */
#define ALERT_GPIO_PORT         GPIOB
#define ALERT_GPIO_PIN          GPIO_PIN_0
#define ALERT_BLINK_COUNT        3

/* ---------- 系统 ---------- */
#define CMD_LINE_MAX_LEN        480
#define SERVO_MOVE_STEP_MS      20

#endif /* BOARD_CONFIG_H */
