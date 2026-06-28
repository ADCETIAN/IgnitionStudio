class PubSub:
    def __init__(self):
        self.subscribers = {}

    def subscribe(self, topic, callback):
        self.subscribers.setdefault(topic, []).append(callback)

    def publish(self, topic, data=None):
        for callback in self.subscribers.get(topic, []):
            callback(data)