from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel
import pyqtgraph as pg

class ADCWidget(QWidget):
    def __init__(self):
        super().__init__()

        self.label = QLabel("ADC: -- V")
        self.plot = pg.PlotWidget()
        self.data = []

        layout = QVBoxLayout()
        layout.addWidget(self.label)
        layout.addWidget(self.plot)
        self.setLayout(layout)

    def update_adc(self, voltage):
        self.label.setText(f"ADC: {voltage:.3f} V")

        self.data.append(voltage)
        if len(self.data) > 200:
            self.data.pop(0)

        self.plot.clear()
        self.plot.plot(self.data)