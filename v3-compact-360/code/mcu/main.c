/*
 * OpenCanopy rev5 always-on MCU firmware (STM32L051K8T6). Compiles with the Makefile; NEVER RUN ON HARDWARE.
 *
 * Role: sleep in STOP mode, wake on PIR / reed / RTC tick, power the Raspberry Pi, tell it WHICH camera sector fired,
 * wait for "DONE", ask it to shut down, enforce the 2S Li-ion cut-off, remove Pi power.  The IR belt is switched by the Pi itself.
 *
 * Pin map (matches hardware/trigger_power_board, rev4 board):
 *   PA2 USART2_TX  PA3 USART2_RX (J12 pins 6/7)
 *   PA4 VBAT_ADC (ADC_IN4)   PB3 VBAT_SENSE_EN
 *   PA8 SOC_EN (5 V buck enable)   PA9 SHDN_REQ (out)   PB1 SOC_ALIVE (in)   PA10 LED
 *   PA11 REED_IN   PB5 PIR1 (camera 0)  PB6 PIR2 (camera 1)  PB7 PIR3 (camera 2)
 * Verify every alternate function against the ST datasheet before relying on it.
 *
 * UART protocol (ASCII lines):  MCU->Pi: "EVT PIR <mask 1..7>"  "VBAT <mV>"  "SHDN"      Pi->MCU: "ALIVE"  "DONE"
 */
#include "stm32l0xx.h"
#include <stdint.h>
#include <stdbool.h>

/* ---- configuration ---- */
#define VBAT_DIV_NUM        1330u   /* R30 1M + R31 330k */
#define VBAT_DIV_DEN         330u
#define VREF_MV             3300u   /* AON rail used as ADC reference; calibrate with VREFINT in production */
#define VBAT_CUTOFF_MV      6400u   /* 2S Li-ion, 3.2 V per cell under load: below this never keep the Pi on */
#define BOOT_TIMEOUT_S        75u   /* Pi 4 boot to our service: measure it */
#define SHUTDOWN_TIMEOUT_S    30u
#define HALT_GRACE_S          15u   /* after the Pi drops ALIVE, let it finish halting before cutting 5 V */
#define IDLE_TIMEOUT_S        90u   /* no PIR edge and no DONE for this long: give up */
#define MAX_EVENT_S          300u
#define HEARTBEAT_S           15u   /* must stay below the IWDG period even with a fast LSI */

static volatile uint32_t g_flags;          /* set by ISRs */
#define F_PIR   (1u << 0)
#define F_REED  (1u << 1)
#define F_TICK  (1u << 2)

static volatile uint8_t  g_pir_fired;      /* bit n = PIR n+1 has fired since it was last reported */

static inline void gpio_mode(GPIO_TypeDef *g, unsigned pin, unsigned mode) {
    g->MODER = (g->MODER & ~(3u << (pin * 2))) | (mode << (pin * 2));
}
static inline void pin_set(GPIO_TypeDef *g, unsigned pin, bool v) { g->BSRR = v ? (1u << pin) : (1u << (pin + 16)); }
static inline bool pin_get(GPIO_TypeDef *g, unsigned pin) { return (g->IDR >> pin) & 1u; }

/* ---------------- IWDG ---------------- */
static void iwdg_start(void) {
    IWDG->KR = 0xCCCC; IWDG->KR = 0x5555;
    IWDG->PR = 6;            /* /256 -> 37kHz/256 = 144 Hz */
    IWDG->RLR = 0xFFF;       /* ~28 s */
    while (IWDG->SR) {}
    IWDG->KR = 0xAAAA;
}
static inline void iwdg_kick(void) { IWDG->KR = 0xAAAA; }

/* ---------------- clocks / RTC ---------------- */
static void clocks_init(void) {
    RCC->CR |= RCC_CR_HSION; while (!(RCC->CR & RCC_CR_HSIRDY)) {}
    RCC->CFGR |= RCC_CFGR_STOPWUCK;          /* wake from STOP on HSI16 */
    RCC->IOPENR |= RCC_IOPENR_GPIOAEN | RCC_IOPENR_GPIOBEN;
    RCC->APB1ENR |= RCC_APB1ENR_PWREN | RCC_APB1ENR_USART2EN;
    RCC->APB2ENR |= RCC_APB2ENR_ADCEN | RCC_APB2ENR_SYSCFGEN;
    PWR->CR |= PWR_CR_DBP;
    RCC->CSR |= RCC_CSR_LSEON; while (!(RCC->CSR & RCC_CSR_LSERDY)) {}
    RCC->CSR = (RCC->CSR & ~RCC_CSR_RTCSEL) | RCC_CSR_RTCSEL_LSE | RCC_CSR_RTCEN;
    /* RTC wake-up timer: 1 Hz tick (ck_spre) */
    RTC->WPR = 0xCA; RTC->WPR = 0x53;
    RTC->CR &= ~RTC_CR_WUTE; while (!(RTC->ISR & RTC_ISR_WUTWF)) {}
    RTC->WUTR = HEARTBEAT_S - 1;
    RTC->CR = (RTC->CR & ~RTC_CR_WUCKSEL) | RTC_CR_WUCKSEL_2;   /* ck_spre 1 Hz */
    RTC->CR |= RTC_CR_WUTIE | RTC_CR_WUTE;
    RTC->WPR = 0xFF;
    EXTI->IMR |= (1u << 20); EXTI->RTSR |= (1u << 20);          /* RTC wakeup EXTI line 20 */
    NVIC_EnableIRQ(RTC_IRQn);
}

/* ---------------- GPIO ---------------- */
static void gpio_init(void) {
    /* outputs */
    gpio_mode(GPIOA, 8, 1);  pin_set(GPIOA, 8, false);   /* SOC_EN */
    gpio_mode(GPIOA, 9, 1);  pin_set(GPIOA, 9, false);   /* SHDN_REQ */
    gpio_mode(GPIOA, 10, 1); pin_set(GPIOA, 10, false);  /* LED */
    gpio_mode(GPIOB, 3, 1);  pin_set(GPIOB, 3, false);   /* VBAT_SENSE_EN */
    /* inputs: PB1 SOC_ALIVE (ext pulldown), PIRs (ext pulldown), reed (ext pullup) */
    /* EXTI routing: PB5/6/7 -> lines 5,6,7 ; PA11 -> 11 (port A is the reset default) */
    SYSCFG->EXTICR[1] = (1u << 4) | (1u << 8) | (1u << 12);  /* EXTI5,6,7 <- port B (EXTICR2: lines 4-7) */
    EXTI->RTSR |= (1u << 5) | (1u << 6) | (1u << 7);
    EXTI->FTSR |= (1u << 11);                                  /* reed closes -> low */
    EXTI->IMR  |= (1u << 5) | (1u << 6) | (1u << 7) | (1u << 11);
    NVIC_EnableIRQ(EXTI4_15_IRQn);
}

void EXTI4_15_IRQHandler(void) {
    uint32_t p = EXTI->PR;
    EXTI->PR = p;
    uint8_t m = (uint8_t)((p >> 5) & 7u);
    if (m) { g_pir_fired |= m; g_flags |= F_PIR; }
    if (p & (1u << 11)) g_flags |= F_REED;
}
void RTC_IRQHandler(void) {
    RTC->WPR = 0xCA; RTC->WPR = 0x53;
    RTC->ISR &= ~RTC_ISR_WUTF;
    RTC->WPR = 0xFF;
    EXTI->PR = (1u << 20);
    g_flags |= F_TICK;
}

/* ---------------- ADC ---------------- */
static uint16_t adc_read(unsigned ch) {
    if (!(ADC1->CR & ADC_CR_ADEN)) {
        ADC1->CR |= ADC_CR_ADCAL; while (ADC1->CR & ADC_CR_ADCAL) {}
        ADC1->ISR |= ADC_ISR_ADRDY; ADC1->CR |= ADC_CR_ADEN; while (!(ADC1->ISR & ADC_ISR_ADRDY)) {}
    }
    ADC1->CHSELR = 1u << ch;
    ADC1->SMPR = 7;                      /* long sample time for the high-impedance divider */
    ADC1->CR |= ADC_CR_ADSTART;
    while (!(ADC1->ISR & ADC_ISR_EOC)) {}
    return (uint16_t)ADC1->DR;
}
static uint32_t vbat_mv(void) {
    pin_set(GPIOB, 3, true);
    for (volatile int i = 0; i < 250000; i++) {}     /* about 150 ms: (1M || 330k) x 100n = 25 ms time constant */
    iwdg_kick();    uint32_t a = 0; for (int i = 0; i < 8; i++) a += adc_read(4);
    pin_set(GPIOB, 3, false);
    a /= 8;
    return (a * VREF_MV / 4095u) * VBAT_DIV_NUM / VBAT_DIV_DEN;
}

/* ---------------- UART2 (115200 8N1, 16 MHz HSI) ---------------- */
static void uart_init(void) {
    gpio_mode(GPIOA, 2, 2); gpio_mode(GPIOA, 3, 2);
    GPIOA->AFR[0] = (GPIOA->AFR[0] & ~(0xFFu << 8)) | (4u << 8) | (4u << 12);   /* AF4 = USART2 */
    USART2->BRR = 16000000u / 115200u;
    USART2->CR1 = USART_CR1_TE | USART_CR1_RE | USART_CR1_UE;
}
static void uart_puts(const char *s) { while (*s) { while (!(USART2->ISR & USART_ISR_TXE)) {} USART2->TDR = (uint8_t)*s++; } }
static void uart_putu(uint32_t v) { char b[11]; int i = 10; b[i] = 0; do { b[--i] = '0' + v % 10; v /= 10; } while (v); uart_puts(&b[i]); }

static char rx[24]; static uint8_t rxn;
static bool soc_done;
static void uart_poll(void) {
    if (USART2->ISR & USART_ISR_ORE) USART2->ICR = USART_ICR_ORECF;
    while (USART2->ISR & USART_ISR_RXNE) {
        char c = (char)USART2->RDR;
        if (c == '\n' || c == '\r') {
            if (rxn >= 4 && rx[0] == 'D' && rx[1] == 'O' && rx[2] == 'N' && rx[3] == 'E') soc_done = true;
            rxn = 0;
        } else if (rxn < sizeof rx - 1) rx[rxn++] = c;
    }
}
static uint8_t take_pir_mask(void) {
    __disable_irq(); uint8_t m = g_pir_fired; g_pir_fired = 0; g_flags &= ~F_PIR; __enable_irq();
    return m;
}
static void send_event(uint8_t m) { uart_puts("EVT PIR "); uart_putu(m); uart_puts("\n"); }

/* ---------------- main state machine ---------------- */
static void sleep_stop(void) {
    pin_set(GPIOA, 10, false);
    SCB->SCR |= SCB_SCR_SLEEPDEEP_Msk;
    PWR->CR = (PWR->CR & ~PWR_CR_PDDS) | PWR_CR_LPSDSR | PWR_CR_ULP;   /* STOP, regulator low-power */
    __WFI();
}
static void tick100(void) { for (volatile uint32_t k = 0; k < 160000; k++) {} iwdg_kick(); }   /* about 0.1 s at 16 MHz: calibrate */

static void run_event(void) {
    uint32_t mv = vbat_mv();
    if (mv < VBAT_CUTOFF_MV) { (void)take_pir_mask(); return; }        /* too low: do not boot */
    soc_done = false; rxn = 0;
    pin_set(GPIOA, 9, false);
    pin_set(GPIOA, 8, true);                                           /* 5 V on */
    pin_set(GPIOA, 10, true);
    uint32_t t = 0;
    while (!pin_get(GPIOB, 1) && t < BOOT_TIMEOUT_S * 10) { tick100(); t++; }
    if (!pin_get(GPIOB, 1)) goto off;                                   /* Pi never came up */
    for (t = 0; t < 5; t++) tick100();                                  /* let the Pi open its UART */
    { uint8_t m = take_pir_mask(); send_event(m ? m : 7u); }            /* reed wake: ask for all three cameras */
    uart_puts("VBAT "); uart_putu(mv); uart_puts("\n");
    uint32_t quiet = 0, total = 0;
    while (!soc_done && total < MAX_EVENT_S * 10 && quiet < IDLE_TIMEOUT_S * 10) {
        tick100(); uart_poll(); total++; quiet++;
        uint8_t m = take_pir_mask();
        if (m) { quiet = 0; send_event(m); }                            /* another sector (or the same one again) */
        if ((total % 100) == 0 && vbat_mv() < VBAT_CUTOFF_MV) break;    /* battery guard */
        if (!pin_get(GPIOB, 1)) break;                                  /* Pi dropped ALIVE */
    }
    uart_puts("SHDN\n");
    pin_set(GPIOA, 9, true);
    for (t = 0; t < SHUTDOWN_TIMEOUT_S * 10 && pin_get(GPIOB, 1); t++) tick100();
    for (t = 0; t < HALT_GRACE_S * 10; t++) tick100();
off:
    pin_set(GPIOA, 9, false);
    pin_set(GPIOA, 8, false);                                           /* cut Pi power */
    pin_set(GPIOA, 10, false);
    (void)take_pir_mask(); g_flags &= ~F_REED;                          /* edges during shutdown are dropped */
}

int main(void) {
    clocks_init(); gpio_init(); uart_init(); iwdg_start();
    for (;;) {
        iwdg_kick();
        if (g_flags & (F_PIR | F_REED)) {
            g_flags &= ~F_REED;
            run_event();
        }
        if (g_flags & F_TICK) { g_flags &= ~F_TICK; (void)vbat_mv(); }
        if (!(g_flags & (F_PIR | F_REED))) sleep_stop();
    }
}
