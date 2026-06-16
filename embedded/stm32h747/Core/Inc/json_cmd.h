/**
 * @file json_cmd.h
 * @brief 轻量级 JSON 指令解析（无第三方库）
 */

#ifndef JSON_CMD_H
#define JSON_CMD_H

#include <stdint.h>
#include <stdbool.h>

typedef enum {
    CMD_TYPE_UNKNOWN = 0,
    CMD_TYPE_SERVO,
    CMD_TYPE_ALERT,
} cmd_type_t;

typedef enum {
    SERVO_ACTION_UNKNOWN = 0,
    SERVO_ACTION_HOME,
    SERVO_ACTION_MOVE,
    SERVO_ACTION_GRAB,
    SERVO_ACTION_RELEASE,
} servo_action_t;

typedef struct {
    cmd_type_t type;
    servo_action_t action;
    int16_t angles[4];
    uint8_t angle_count;
    uint8_t speed;
    bool valid;
} json_cmd_t;

bool json_cmd_parse(const char *line, json_cmd_t *cmd);

#endif /* JSON_CMD_H */
