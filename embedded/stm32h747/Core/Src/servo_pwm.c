/**
 * @file servo_pwm.c
 * @brief TIM1 四通道 50Hz 舵机 PWM 驱动
 */

#include "servo_pwm.h"
#include <string.h>

extern TIM_HandleTypeDef SERVO_TIM_HANDLE;

static const uint32_t servo_channels[SERVO_NUM_JOINTS] = {
    SERVO_TIM_CHANNEL_0,
    SERVO_TIM_CHANNEL_1,
    SERVO_TIM_CHANNEL_2,
    SERVO_TIM_CHANNEL_3,
};

static uint16_t current_angles[SERVO_NUM_JOINTS];

static uint16_t angle_to_pulse_us(uint16_t angle_deg)
{
    if (angle_deg > 180) {
        angle_deg = 180;
    }
    return (uint16_t)(SERVO_MIN_PULSE_US +
        (angle_deg * (SERVO_MAX_PULSE_US - SERVO_MIN_PULSE_US)) / 180);
}

static void servo_pwm_apply_pulse(uint8_t joint, uint16_t pulse_us)
{
    if (joint >= SERVO_NUM_JOINTS) {
        return;
    }

    /* 假设 TIM 周期已配置为 1MHz 计数（1us 分辨率） */
    __HAL_TIM_SET_COMPARE(&SERVO_TIM_HANDLE, servo_channels[joint], pulse_us);
}

void servo_pwm_init(void)
{
    for (uint8_t i = 0; i < SERVO_NUM_JOINTS; i++) {
        current_angles[i] = SERVO_DEFAULT_ANGLE;
        HAL_TIM_PWM_Start(&SERVO_TIM_HANDLE, servo_channels[i]);
        servo_pwm_set_angle(i, SERVO_DEFAULT_ANGLE);
    }
}

void servo_pwm_set_angle(uint8_t joint, uint16_t angle_deg)
{
    if (joint >= SERVO_NUM_JOINTS) {
        return;
    }
    current_angles[joint] = angle_deg;
    servo_pwm_apply_pulse(joint, angle_to_pulse_us(angle_deg));
}

static uint16_t move_step_delay_ms(uint8_t speed)
{
    if (speed > 100) {
        speed = 100;
    }
    return (uint16_t)(SERVO_MOVE_STEP_MS + (100 - speed) / 5);
}

void servo_pwm_set_all(const int16_t angles[SERVO_NUM_JOINTS], uint8_t speed)
{
    int16_t target[SERVO_NUM_JOINTS];
    for (uint8_t i = 0; i < SERVO_NUM_JOINTS; i++) {
        target[i] = angles[i];
        if (target[i] < 0) target[i] = 0;
        if (target[i] > 180) target[i] = 180;
    }

    bool reached = false;
    while (!reached) {
        reached = true;
        for (uint8_t i = 0; i < SERVO_NUM_JOINTS; i++) {
            if (current_angles[i] < (uint16_t)target[i]) {
                current_angles[i]++;
                reached = false;
            } else if (current_angles[i] > (uint16_t)target[i]) {
                current_angles[i]--;
                reached = false;
            }
            servo_pwm_apply_pulse(i, angle_to_pulse_us(current_angles[i]));
        }
        if (!reached) {
            HAL_Delay(move_step_delay_ms(speed));
        }
    }
}

void servo_pwm_home(uint8_t speed)
{
    int16_t home[SERVO_NUM_JOINTS] = {
        SERVO_DEFAULT_ANGLE, SERVO_DEFAULT_ANGLE,
        SERVO_DEFAULT_ANGLE, SERVO_DEFAULT_ANGLE
    };
    servo_pwm_set_all(home, speed);
}

void servo_pwm_grab(void)
{
    servo_pwm_set_angle(3, 30);
    HAL_Delay(500);
}

void servo_pwm_release(void)
{
    servo_pwm_set_angle(3, 90);
    HAL_Delay(500);
}
