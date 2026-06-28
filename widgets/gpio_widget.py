from PySide6.QtWidgets import QWidget, QVBoxLayout, QGridLayout, QPushButton

from widgets.run_bar import RunBar


class GPIOWidget(QWidget):
    INSTRUMENT_ID = "logic_inputs"

    def __init__(self, pubsub):
        super().__init__()
        self.pubsub = pubsub
        self.buttons = []
        self._pending_running = False
        self._pending_channels = []

        self.run_bar = RunBar(on_toggle=self._handle_run_toggle)

        content = QWidget()
        grid = QGridLayout()

        for i in range(4):
            btn = QPushButton(f"GPIO {i + 1}: OFF")
            btn.setCheckable(True)
            btn.setEnabled(False)
            btn.clicked.connect(
                lambda checked, ch=i + 1, b=btn: self.toggle_gpio(ch, checked, b)
            )
            self.buttons.append(btn)
            grid.addWidget(btn, i, 0)

        content.setLayout(grid)

        layout = QVBoxLayout()
        layout.addWidget(self.run_bar)
        layout.addWidget(content)
        self.setLayout(layout)

    def _handle_run_toggle(self, running):
        for btn in self.buttons:
            btn.setEnabled(running)

        if running:
            self.pubsub.publish("gpio.start")
            self._sync_device_outputs()
        else:
            for btn in self.buttons:
                if btn.isChecked():
                    btn.setChecked(False)
                    btn.setText(btn.text().split(":")[0] + ": OFF")
            self.pubsub.publish("gpio.stop")

    def stop_if_running(self):
        self.run_bar.stop_if_running()

    def toggle_gpio(self, channel, checked, button):
        if not self.run_bar.running:
            return

        value = 1 if checked else 0
        button.setText(f"GPIO {channel}: {'ON' if value else 'OFF'}")

        self.pubsub.publish("gpio.set", {
            "channel": channel,
            "value": value,
        })

    def save_state(self):
        return {
            "running": self.run_bar.running,
            "channels": [
                {"channel": i + 1, "value": btn.isChecked()}
                for i, btn in enumerate(self.buttons)
            ],
        }

    def restore_state(self, state):
        self._pending_running = state.get("running", False)
        self._pending_channels = state.get("channels", [])

        for channel_state in self._pending_channels:
            idx = channel_state["channel"] - 1
            if 0 <= idx < len(self.buttons):
                checked = channel_state["value"]
                self.buttons[idx].setChecked(checked)
                self.buttons[idx].setText(
                    f"GPIO {channel_state['channel']}: {'ON' if checked else 'OFF'}"
                )

    def finish_restore(self):
        if self._pending_running:
            self.run_bar.set_running(True)

    def _sync_device_outputs(self):
        for i, btn in enumerate(self.buttons):
            if btn.isChecked():
                self.pubsub.publish("gpio.set", {
                    "channel": i + 1,
                    "value": 1,
                })
