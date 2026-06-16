/**
 * @file uart_comm.c
 * @brief USART 行缓冲接收 + JSON 应答
 */

#include "uart_comm.h"
#include <stdio.h>
#include <string.h>

extern UART_HandleTypeDef PI_UART_HANDLE;

static char rx_line[CMD_LINE_MAX_LEN];
static uint16_t rx_idx = 0;
static bool line_ready = false;
static uint8_t rx_byte = 0;
static char tx_buf[PI_UART_TX_BUF_SIZE];

void uart_comm_init(void)
{
    rx_idx = 0;
    line_ready = false;
    memset(rx_line, 0, sizeof(rx_line));
    HAL_UART_Receive_IT(&PI_UART_HANDLE, &rx_byte, 1);
}

static void uart_comm_push_byte(uint8_t byte)
{
    if (line_ready) {
        return;
    }

    if (byte == '\n' || byte == '\r') {
        if (rx_idx > 0) {
            rx_line[rx_idx] = '\0';
            line_ready = true;
        }
        return;
    }

    if (rx_idx < CMD_LINE_MAX_LEN - 1) {
        rx_line[rx_idx++] = (char)byte;
    } else {
        rx_idx = 0;
    }
}

void uart_comm_on_rx_byte(uint8_t byte)
{
    uart_comm_push_byte(byte);
    HAL_UART_Receive_IT(&PI_UART_HANDLE, &rx_byte, 1);
}

bool uart_comm_line_ready(void)
{
    return line_ready;
}

const char *uart_comm_get_line(void)
{
    return rx_line;
}

void uart_comm_clear_line(void)
{
    rx_idx = 0;
    line_ready = false;
    memset(rx_line, 0, sizeof(rx_line));
}

static void uart_send_str(const char *str)
{
    HAL_UART_Transmit(&PI_UART_HANDLE, (uint8_t *)str, (uint16_t)strlen(str), 200);
}

void uart_comm_send_ready(void)
{
    uart_send_str("{\"status\":\"ready\",\"mcu\":\"STM32H747IGT6\"}\n");
}

void uart_comm_send_ok(const char *action)
{
    snprintf(tx_buf, sizeof(tx_buf), "{\"status\":\"ok\",\"action\":\"%s\"}\n", action ? action : "");
    uart_send_str(tx_buf);
}

void uart_comm_send_error(const char *msg)
{
    snprintf(tx_buf, sizeof(tx_buf), "{\"status\":\"error\",\"msg\":\"%s\"}\n", msg ? msg : "unknown");
    uart_send_str(tx_buf);
}

uint8_t *uart_comm_rx_byte_ptr(void)
{
    return &rx_byte;
}

void HAL_UART_RxCpltCallback(UART_HandleTypeDef *huart)
{
    if (huart == &PI_UART_HANDLE) {
        uart_comm_on_rx_byte(rx_byte);
    }
}
