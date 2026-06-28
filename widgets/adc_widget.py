from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel
import pyqtgraph as pg

from widgets.run_bar import RunBar


class ADCWidget(QWidget):
    INSTRUMENT_ID = "scope"

    def __init__(self, pubsub):
        super().__init__()
        self.pubsub = pubsub
        self._pending_running = False

        self.label = QLabel("ADC: -- V")
        self.plot = pg.PlotWidget()
        self.data = []

        self.run_bar = RunBar(on_toggle=self._handle_run_toggle)

        layout = QVBoxLayout()
        layout.addWidget(self.run_bar)
        layout.addWidget(self.label)
        layout.addWidget(self.plot)
        self.setLayout(layout)

    def _handle_run_toggle(self, running):
        if running:
            self.data.clear()
            self.plot.clear()
            self.label.setText("ADC: -- V")
            self.pubsub.publish("adc.start")
        else:
            self.pubsub.publish("adc.stop")

    def stop_if_running(self):
        self.run_bar.stop_if_running()

    def save_state(self):
        return {"running": self.run_bar.running}

    def restore_state(self, state):
        self._pending_running = state.get("running", False)

    def finish_restore(self):
        if self._pending_running:
            self.run_bar.set_running(True)

    def update_adc(self, voltage):
        if not self.run_bar.running:
            return

        self.label.setText(f"ADC: {voltage:.3f} V")

        self.data.append(voltage)
        if len(self.data) > 200:
            self.data.pop(0)

        self.plot.clear()
        self.plot.plot(self.data)
