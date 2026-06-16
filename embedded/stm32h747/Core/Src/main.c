/**
 * @file main.c
 * @brief STM32H747IGT6 CM7 主程序入口（需配合 CubeMX 生成的 HAL 初始化）
 *
 * 使用步骤：
 * 1. STM32CubeMX 选择 STM32H747IGT6，启用 CM7
 * 2. 配置 USART3 + TIM1 PWM + GPIOB0
 * 3. 生成代码后将本目录 Core/Src 与 Core/Inc 中的 app 文件加入工程
 * 4. 在 USER CODE 区域调用 app_init() / app_loop()
 */

#include "main.h"
#include "app_main.h"

int main(void)
{
    HAL_Init();
    SystemClock_Config();
    MX_GPIO_Init();
    MX_USART3_UART_Init();
    MX_TIM1_Init();

    app_init();

    while (1) {
        app_loop();
    }
}

/* 以下函数由 STM32CubeMX 自动生成，此处仅为参考占位 */
#if 0

void SystemClock_Config(void) { }
void MX_GPIO_Init(void) { }
void MX_USART3_UART_Init(void) { }
void MX_TIM1_Init(void) { }

#endif
