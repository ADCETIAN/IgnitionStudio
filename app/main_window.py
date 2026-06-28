from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QMessageBox, QFrame, QTabWidget
)
from PySide6.QtCore import Qt

from core.pubsub import PubSub
from devices.minihil_device import MiniHILDevice
from instruments.gpio_instrument import GPIOInstrument
from widgets.gpio_widget import GPIOWidget
from widgets.adc_widget import ADCWidget
from protocol.commands import CMD_ADC_DATA


class MainWindow(QMainWindow):
    def __init__(self, transport):
        super().__init__()

        self.setWindowTitle("Ignition Studio - Mini HIL")
        self.resize(1200, 800)

        self.pubsub = PubSub()
        self.transport = transport
        self.device = MiniHILDevice(self.transport)
        self.gpio_instrument = GPIOInstrument(self.pubsub, self.device)

        self.transport.rx_data.connect(self.handle_rx_data)

        self.open_windows = {}

        self.create_menu_bar()
        self.create_main_layout()
        self.create_status_bar()

    def create_menu_bar(self):
        menu_bar = self.menuBar()

        workspace_menu = menu_bar.addMenu("Workspace")
        workspace_menu.addAction("New Workspace")
        workspace_menu.addAction("Open Workspace")
        workspace_menu.addAction("Save Workspace")
        workspace_menu.addSeparator()
        workspace_menu.addAction("Exit").triggered.connect(self.close)

        menu_bar.addMenu("Control")
        menu_bar.addMenu("Settings")

        self.windows_menu = menu_bar.addMenu("Window")
        self.windows_menu.aboutToShow.connect(self.update_windows_menu)

        help_menu = menu_bar.addMenu("Help")
        help_menu.addAction("About Ignition Studio").triggered.connect(self.show_about)

    def create_main_layout(self):
        central = QWidget()
        main_layout = QHBoxLayout()
        central.setLayout(main_layout)

        self.sidebar = self.create_sidebar()
        self.tabs = QTabWidget()
        self.tabs.setTabsClosable(True)
        self.tabs.tabCloseRequested.connect(self.close_tab)

        main_layout.addWidget(self.sidebar)
        main_layout.addWidget(self.tabs, 1)

        self.setCentralWidget(central)

        self.show_welcome_window()

    def create_sidebar(self):
        panel = QFrame()
        panel.setFixedWidth(150)
        panel.setFrameShape(QFrame.StyledPanel)

        layout = QVBoxLayout()
        panel.setLayout(layout)

        title = QLabel("Instruments")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("font-weight: bold;")
        layout.addWidget(title)

        self.add_instrument_button(layout, "Scope\nADC Waveform", self.open_adc_window)
        self.add_instrument_button(layout, "GPIO\nDigital IO", self.open_gpio_window)
        self.add_instrument_button(layout, "DAC\nAnalog Out", self.not_ready)
        self.add_instrument_button(layout, "CAN\nBus Monitor", self.not_ready)
        self.add_instrument_button(layout, "LIN\nBus Monitor", self.not_ready)
        self.add_instrument_button(layout, "SPI\nProtocol", self.not_ready)
        self.add_instrument_button(layout, "UART\nTerminal", self.not_ready)

        layout.addStretch()
        return panel

    def add_instrument_button(self, layout, text, callback):
        btn = QPushButton(text)
        btn.setMinimumHeight(55)
        btn.setStyleSheet("""
            QPushButton {
                text-align: left;
                padding-left: 10px;
                border: 1px solid #aaa;
                border-radius: 4px;
                background-color: #f5f5f5;
            }
            QPushButton:hover {
                background-color: #e6f0ff;
            }
        """)
        btn.clicked.connect(callback)
        layout.addWidget(btn)

    def show_welcome_window(self):
        welcome = QWidget()
        layout = QVBoxLayout()
        welcome.setLayout(layout)

        title = QLabel("Welcome to Ignition Studio")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("font-size: 24px; font-weight: bold;")

        msg = QLabel("Select an instrument from the left panel to start.")
        msg.setAlignment(Qt.AlignCenter)

        layout.addStretch()
        layout.addWidget(title)
        layout.addWidget(msg)
        layout.addStretch()

        self.add_tab_window("Welcome", welcome)

    def add_tab_window(self, title, widget):
        if title in self.open_windows:
            index = self.open_windows[title]
            self.tabs.setCurrentIndex(index)
            return

        index = self.tabs.addTab(widget, title)
        self.tabs.setCurrentIndex(index)
        self.open_windows[title] = index

    def open_gpio_window(self):
        widget = GPIOWidget(self.pubsub)
        self.add_tab_window("GPIO", widget)

    def open_adc_window(self):
        self.adc_widget = ADCWidget()
        self.add_tab_window("Scope - ADC Waveform", self.adc_widget)
    def close_tab(self, index):
        title = self.tabs.tabText(index)

        self.tabs.removeTab(index)

        if title in self.open_windows:
            del self.open_windows[title]

        # Rebuild index map after closing
        self.open_windows = {
            self.tabs.tabText(i): i
            for i in range(self.tabs.count())
        }
    def update_windows_menu(self):
        self.windows_menu.clear()

        if self.tabs.count() == 0:
            action = self.windows_menu.addAction("No open windows")
            action.setEnabled(False)
            return

        for i in range(self.tabs.count()):
            title = self.tabs.tabText(i)
            action = self.windows_menu.addAction(title)
            action.triggered.connect(
                lambda checked=False, index=i: self.tabs.setCurrentIndex(index)
            )

    def create_status_bar(self):
        self.device_status_label = QLabel()
        self.statusBar().addPermanentWidget(self.device_status_label)

        if self.transport.is_connected():
            self.update_connected_status()
        else:
            self.update_disconnected_status()

    def update_connected_status(self):
        self.device_status_label.setText("● Mini HIL Connected")
        self.device_status_label.setStyleSheet("color: green; font-weight: bold;")

    def update_disconnected_status(self):
        self.device_status_label.setText("● Device Disconnected")
        self.device_status_label.setStyleSheet("color: gray; font-weight: bold;")

    def not_ready(self):
        QMessageBox.information(self, "Coming Soon", "This instrument will be added later.")

    def show_about(self):
        QMessageBox.information(
            self,
            "About",
            "Ignition Studio\nMini HIL Professional Workbench"
        )

    def handle_rx_data(self, data: bytes):
        if len(data) < 6:
            return

        if data[0] != 0xAA:
            return

        cmd = data[1]
        length = data[2]

        if cmd == CMD_ADC_DATA and length == 2:
            raw = (data[3] << 8) | data[4]
            voltage = raw * 3.3 / 4095

            if hasattr(self, "adc_widget"):
                self.adc_widget.update_adc(voltage)