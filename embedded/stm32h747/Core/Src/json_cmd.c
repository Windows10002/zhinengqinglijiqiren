/**
 * @file json_cmd.c
 * @brief 解析树莓派下发的 JSON 行指令
 */

#include "json_cmd.h"
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <ctype.h>

static const char *find_key(const char *json, const char *key)
{
    char pattern[64];
    snprintf(pattern, sizeof(pattern), "\"%s\"", key);
    return strstr(json, pattern);
}

static bool extract_string_value(const char *json, const char *key, char *out, size_t out_len)
{
    const char *p = find_key(json, key);
    if (!p) return false;
    p = strchr(p, ':');
    if (!p) return false;
    p++;
    while (*p && isspace((unsigned char)*p)) p++;
    if (*p != '"') return false;
    p++;
    size_t i = 0;
    while (*p && *p != '"' && i + 1 < out_len) {
        out[i++] = *p++;
    }
    out[i] = '\0';
    return (*p == '"');
}

static bool extract_int_value(const char *json, const char *key, int *out)
{
    const char *p = find_key(json, key);
    if (!p) return false;
    p = strchr(p, ':');
    if (!p) return false;
    p++;
    while (*p && isspace((unsigned char)*p)) p++;
    *out = (int)strtol(p, NULL, 10);
    return true;
}

static servo_action_t parse_action(const char *action_str)
{
    if (strcmp(action_str, "home") == 0)    return SERVO_ACTION_HOME;
    if (strcmp(action_str, "move") == 0)    return SERVO_ACTION_MOVE;
    if (strcmp(action_str, "grab") == 0)    return SERVO_ACTION_GRAB;
    if (strcmp(action_str, "release") == 0) return SERVO_ACTION_RELEASE;
    return SERVO_ACTION_UNKNOWN;
}

static void parse_angles(const char *json, json_cmd_t *cmd)
{
    const char *p = find_key(json, "angles");
    if (!p) return;
    p = strchr(p, '[');
    if (!p) return;
    p++;

    cmd->angle_count = 0;
    while (*p && *p != ']' && cmd->angle_count < 4) {
        while (*p && (isspace((unsigned char)*p) || *p == ',')) p++;
        if (*p == ']') break;
        cmd->angles[cmd->angle_count++] = (int16_t)strtol(p, (char **)&p, 10);
    }
}

bool json_cmd_parse(const char *line, json_cmd_t *cmd)
{
    char type_str[16] = {0};
    char action_str[16] = {0};
    int speed = 50;

    memset(cmd, 0, sizeof(*cmd));
    cmd->speed = 50;

    if (!line || line[0] == '\0') return false;

    if (!extract_string_value(line, "type", type_str, sizeof(type_str))) {
        return false;
    }

    if (strcmp(type_str, "servo") == 0) {
        cmd->type = CMD_TYPE_SERVO;
        if (!extract_string_value(line, "action", action_str, sizeof(action_str))) {
            return false;
        }
        cmd->action = parse_action(action_str);
        parse_angles(line, cmd);
        extract_int_value(line, "speed", &speed);
        cmd->speed = (uint8_t)(speed > 100 ? 100 : (speed < 0 ? 0 : speed));
        cmd->valid = (cmd->action != SERVO_ACTION_UNKNOWN);
        return cmd->valid;
    }

    if (strcmp(type_str, "alert") == 0) {
        cmd->type = CMD_TYPE_ALERT;
        cmd->valid = true;
        return true;
    }

    return false;
}
