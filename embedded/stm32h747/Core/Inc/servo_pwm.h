/**
 * @file servo_pwm.h
 * @brief 舵机 PWM 驱动（TIM1 四通道）
 */

#ifndef SERVO_PWM_H
#define SERVO_PWM_H

#include <stdint.h>
#include "board_config.h"

void servo_pwm_init(void);
void servo_pwm_set_angle(uint8_t joint, uint16_t angle_deg);
void servo_pwm_set_all(const int16_t angles[SERVO_NUM_JOINTS], uint8_t speed);
void servo_pwm_home(uint8_t speed);
void servo_pwm_grab(void);
void servo_pwm_release(void);

#endif /* SERVO_PWM_H */
