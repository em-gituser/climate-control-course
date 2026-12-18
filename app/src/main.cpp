// Climate control node: once a second, read the sensors, run the controller and send the commands.
#include <zephyr/device.h>
#include <zephyr/drivers/uart.h>
#include <zephyr/kernel.h>
#include <zephyr/sys/printk.h>

#include <array>
#include <cstddef>
#include <optional>

#include "climate/controller.hpp"
#include "climate/link.hpp"

namespace {

constexpr int kPeriodMs = 1000;
constexpr std::size_t kLineSize = 64;
using Line = std::array<char, kLineSize>;

const device* const plant_uart = DEVICE_DT_GET(DT_ALIAS(plant_link));

K_TIMER_DEFINE(control_tick, nullptr, nullptr);
K_MSGQ_DEFINE(received_lines, sizeof(Line), 4, 1);

// Collects bytes into lines. A line that is too long is dropped whole.
void on_plant_byte(const device* uart, void*) {
    static Line line{};
    static std::size_t length = 0;
    static bool overflow = false;

    for (;;) {
        uart_irq_update(uart);
        if (uart_irq_rx_ready(uart) <= 0) {
            break;
        }
        unsigned char byte = 0;
        if (uart_fifo_read(uart, &byte, 1) != 1) {
            break;
        }
        // Accept either line ending, and ignore the empty line between the two of a CR LF pair
        if (byte == '\n' || byte == '\r') {
            if (!overflow && length > 0) {
                line[length] = '\0';
                (void)k_msgq_put(&received_lines, line.data(), K_NO_WAIT);
            }
            length = 0;
            overflow = false;
        } else if (length < line.size() - 1) {
            line[length++] = static_cast<char>(byte);
        } else {
            overflow = true;
        }
    }
}

// The newest reading that answers the previous step. Older ones are stale and ignored.
std::optional<climate::SensorReadings> fresh_reading(unsigned previous_step) {
    std::optional<climate::SensorReadings> readings;
    Line line{};
    while (k_msgq_get(&received_lines, line.data(), K_NO_WAIT) == 0) {
        const auto frame = climate::parse_sensor_line(line.data());
        if (frame && frame->step == previous_step) {
            readings = frame->readings;
        }
    }
    return readings;
}

void send_commands(unsigned step, const climate::Commands& c, bool safe) {
    Line line{};
    snprintk(line.data(), line.size(), "$A,%u,%d,%d,%d,%d\n", step, c.heater.value(), c.fan.value(),
             c.cooling.value(), safe ? 0 : 1);
    for (const char* at = line.data(); *at != '\0'; ++at) {
        uart_poll_out(plant_uart, static_cast<unsigned char>(*at));
    }
}

}  // namespace

int main() {
    if (!device_is_ready(plant_uart) ||
        uart_irq_callback_user_data_set(plant_uart, on_plant_byte, nullptr) != 0) {
        printk("climate-node: plant link unavailable\n");
        return 1;
    }
    uart_irq_rx_enable(plant_uart);
    printk("climate-node: ready period_ms=%d\n", kPeriodMs);

    climate::Controller controller;
    k_timer_start(&control_tick, K_MSEC(kPeriodMs), K_MSEC(kPeriodMs));

    for (unsigned step = 1;; ++step) {
        k_timer_status_sync(&control_tick);
        const auto readings = fresh_reading(step - 1);
        const climate::Commands commands = controller.update(readings);

        // Log first: the simulator pauses as soon as the command line is complete
        printk("climate-node: step=%u mode=%s heat=%d fan=%d cool=%d\n", step,
               controller.safe() ? "safe" : "auto", commands.heater.value(), commands.fan.value(),
               commands.cooling.value());
        send_commands(step, commands, controller.safe());
    }
}
