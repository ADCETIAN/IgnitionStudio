class GPIOInstrument:
    def __init__(self, pubsub, device):
        self.pubsub = pubsub
        self.device = device

        self.pubsub.subscribe("gpio.set", self.on_gpio_set)
        self.pubsub.subscribe("gpio.start", self.on_start)
        self.pubsub.subscribe("gpio.stop", self.on_stop)

    def on_gpio_set(self, data):
        self.device.set_gpio(data["channel"], data["value"])

    def on_start(self, _data=None):
        self.device.start_gpio()

    def on_stop(self, _data=None):
        self.device.stop_gpio()
