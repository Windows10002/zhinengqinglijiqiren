/**
 * @file app_main.c
 * @brief 应用层：解析树莓派 JSON 指令并驱动舵机
 */

#include "app_main.h"
#include "board_config.h"
#include "json_cmd.h"
#include "servo_pwm.h"
#include "uart_comm.h"
#include <string.h>

static const char *action_to_str(servo_action_t action)
{
    switch (action) {
    case SERVO_ACTION_HOME:    return "home";
    case SERVO_ACTION_MOVE:    return "move";
    case SERVO_ACTION_GRAB:    return "grab";
    case SERVO_ACTION_RELEASE: return "release";
    default:                   return "unknown";
    }
}

static void handle_alert(void)
{
    for (uint8_t i = 0; i < ALERT_BLINK_COUNT; i++) {
        HAL_GPIO_WritePin(ALERT_GPIO_PORT, ALERT_GPIO_PIN, GPIO_PIN_SET);
        HAL_Delay(200);
        HAL_GPIO_WritePin(ALERT_GPIO_PORT, ALERT_GPIO_PIN, GPIO_PIN_RESET);
        HAL_Delay(200);
    }
    uart_comm_send_ok("alert");
}

static void handle_servo_cmd(const json_cmd_t *cmd)
{
    int16_t angles[SERVO_NUM_JOINTS] = {
        SERVO_DEFAULT_ANGLE, SERVO_DEFAULT_ANGLE,
        SERVO_DEFAULT_ANGLE, SERVO_DEFAULT_ANGLE
    };

    for (uint8_t i = 0; i < cmd->angle_count && i < SERVO_NUM_JOINTS; i++) {
        angles[i] = cmd->angles[i];
    }

    switch (cmd->action) {
    case SERVO_ACTION_HOME:
        servo_pwm_home(cmd->speed);
        break;
    case SERVO_ACTION_MOVE:
        servo_pwm_set_all(angles, cmd->speed);
        break;
    case SERVO_ACTION_GRAB:
        servo_pwm_grab();
        break;
    case SERVO_ACTION_RELEASE:
        servo_pwm_release();
        break;
    default:
        uart_comm_send_error("unknown_action");
        return;
    }

    uart_comm_send_ok(action_to_str(cmd->action));
}

void app_init(void)
{
    HAL_GPIO_WritePin(ALERT_GPIO_PORT, ALERT_GPIO_PIN, GPIO_PIN_RESET);
    servo_pwm_init();
    uart_comm_init();
    uart_comm_send_ready();
}

void app_loop(void)
{
    if (!uart_comm_line_ready()) {
        return;
    }

    const char *line = uart_comm_get_line();
    json_cmd_t cmd;

    if (!json_cmd_parse(line, &cmd)) {
        uart_comm_send_error("parse_failed");
        uart_comm_clear_line();
        return;
    }

    if (cmd.type == CMD_TYPE_ALERT) {
        handle_alert();
    } else if (cmd.type == CMD_TYPE_SERVO) {
        handle_servo_cmd(&cmd);
    } else {
        uart_comm_send_error("unsupported_type");
    }

    uart_comm_clear_line();
}
