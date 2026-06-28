from protocol.commands import CMD_GPIO_SET
from protocol.frame import build_frame


class MiniHILDevice:
    def __init__(self, transport):
        self.transport = transport

    def set_gpio(self, channel: int, value: int):
        payload = bytes([channel, value])
        frame = build_frame(CMD_GPIO_SET, payload)
        self.transport.send(frame)