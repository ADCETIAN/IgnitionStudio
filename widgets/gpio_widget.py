from PySide6.QtWidgets import QWidget, QGridLayout, QPushButton


class GPIOWidget(QWidget):
    def __init__(self, pubsub):
        super().__init__()
        self.pubsub = pubsub

        layout = QGridLayout()

        for i in range(4):
            btn = QPushButton(f"GPIO {i+1}: OFF")
            btn.setCheckable(True)
            btn.clicked.connect(
                lambda checked, ch=i + 1, b=btn: self.toggle_gpio(ch, checked, b)
            )
            layout.addWidget(btn, i, 0)

        self.setLayout(layout)

    def toggle_gpio(self, channel, checked, button):
        value = 1 if checked else 0
        button.setText(f"GPIO {channel}: {'ON' if value else 'OFF'}")

        self.pubsub.publish("gpio.set", {
            "channel": channel,
            "value": value
        })