from protocol.commands import (
    CMD_GPIO_SET,
    CMD_GPIO_START,
    CMD_GPIO_STOP,
    CMD_LED_SET,
    CMD_LED_START,
    CMD_LED_STOP,
    CMD_ADC_START,
    CMD_ADC_STOP,
    CMD_PWM_SET,
    CMD_PWM_START,
    CMD_PWM_STOP,
    CMD_RELAY_SET,
    CMD_RELAY_START,
    CMD_RELAY_STOP,
    CMD_POWER_OUTPUT_SET,
    CMD_POWER_OUTPUT_START,
    CMD_POWER_OUTPUT_STOP,
)
from protocol.frame import build_frame


class MiniHILDevice:
    def __init__(self, transport):
        self.transport = transport

    def _send_cmd(self, cmd: int, payload: bytes = b""):
        frame = build_frame(cmd, payload)
        self.transport.send(frame)

    def set_gpio(self, channel: int, value: int):
        self._send_cmd(CMD_GPIO_SET, bytes([channel, value]))

    def start_gpio(self):
        self._send_cmd(CMD_GPIO_START)

    def stop_gpio(self):
        self._send_cmd(CMD_GPIO_STOP)

    def set_led(self, channel: int, value: int):
        self._send_cmd(CMD_LED_SET, bytes([channel, value]))

    def start_led(self):
        self._send_cmd(CMD_LED_START)

    def stop_led(self):
        self._send_cmd(CMD_LED_STOP)

    def start_adc(self):
        self._send_cmd(CMD_ADC_START)

    def stop_adc(self):
        self._send_cmd(CMD_ADC_STOP)

    def set_pwm(self, channel: int, frequency: int, duty_cycle: int):
        self._send_cmd(CMD_PWM_SET, bytes([
            channel,
            (frequency >> 8) & 0xFF,
            frequency & 0xFF,
            max(0, min(100, duty_cycle)),
        ]))

    def start_pwm(self):
        self._send_cmd(CMD_PWM_START)

    def stop_pwm(self):
        self._send_cmd(CMD_PWM_STOP)

    def set_relay(self, channel: int, value: int):
        self._send_cmd(CMD_RELAY_SET, bytes([channel, value]))

    def start_relay(self):
        self._send_cmd(CMD_RELAY_START)

    def stop_relay(self):
        self._send_cmd(CMD_RELAY_STOP)

    def set_power_output(self, channel: int, value: int):
        self._send_cmd(CMD_POWER_OUTPUT_SET, bytes([channel, value]))

    def start_power_output(self):
        self._send_cmd(CMD_POWER_OUTPUT_START)

    def stop_power_output(self):
        self._send_cmd(CMD_POWER_OUTPUT_STOP)
