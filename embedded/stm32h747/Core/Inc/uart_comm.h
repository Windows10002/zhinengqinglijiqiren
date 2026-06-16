/**
 * @file uart_comm.h
 * @brief 树莓派串口通信（行协议 JSON + ACK）
 */

#ifndef UART_COMM_H
#define UART_COMM_H

#include <stdint.h>
#include <stdbool.h>
#include "board_config.h"

void uart_comm_init(void);
bool uart_comm_line_ready(void);
const char *uart_comm_get_line(void);
void uart_comm_send_ok(const char *action);
void uart_comm_send_error(const char *msg);
void uart_comm_send_ready(void);
void uart_comm_send_error(const char *msg);
void uart_comm_clear_line(void);
void uart_comm_on_rx_byte(uint8_t byte);
uint8_t *uart_comm_rx_byte_ptr(void);

#endif /* UART_COMM_H */
