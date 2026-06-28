class GPIOInstrument:
    def __init__(self, pubsub, device):
        self.pubsub = pubsub
        self.device = device

        self.pubsub.subscribe("gpio.set", self.on_gpio_set)

    def on_gpio_set(self, data):
        channel = data["channel"]
        value = data["value"]

        self.device.set_gpio(channel, value)