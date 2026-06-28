from pathlib import Path

from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QMessageBox, QFrame, QTabWidget, QFileDialog,
)
from PySide6.QtCore import Qt

from core.pubsub import PubSub
from core.workspace import WorkspaceManager, WORKSPACE_VERSION, WORKSPACE_FILTER
from devices.minihil_device import MiniHILDevice
from instruments.gpio_instrument import GPIOInstrument
from instruments.adc_instrument import ADCInstrument
from instruments.led_instrument import LEDInstrument
from instruments.pwm_instrument import PWMInstrument
from instruments.relay_instrument import RelayInstrument
from instruments.power_output_instrument import PowerOutputInstrument
from widgets.gpio_widget import GPIOWidget
from widgets.led_widget import LEDWidget
from widgets.adc_widget import ADCWidget
from widgets.pwm_widget import PWMWidget
from widgets.relay_widget import RelayWidget
from widgets.power_output_widget import PowerOutputWidget
from protocol.commands import CMD_ADC_DATA


INSTRUMENT_REGISTRY = {
    "scope": ("Scope", ADCWidget),
    "logic_inputs": ("Logic Inputs", GPIOWidget),
    "onboard_led": ("Onboard LED", LEDWidget),
    "pwm": ("PWM Gen", PWMWidget),
    "load_relays": ("Load Relays", RelayWidget),
    "power_outputs": ("Power Outputs", PowerOutputWidget),
}


class MainWindow(QMainWindow):
    def __init__(self, transport):
        super().__init__()

        self.setWindowTitle("Ignition Studio")
        self.resize(1200, 800)

        self.pubsub = PubSub()
        self.transport = transport
        self.device = MiniHILDevice(self.transport)
        self.gpio_instrument = GPIOInstrument(self.pubsub, self.device)
        self.adc_instrument = ADCInstrument(self.pubsub, self.device)
        self.led_instrument = LEDInstrument(self.pubsub, self.device)
        self.pwm_instrument = PWMInstrument(self.pubsub, self.device)
        self.relay_instrument = RelayInstrument(self.pubsub, self.device)
        self.power_output_instrument = PowerOutputInstrument(self.pubsub, self.device)

        self.transport.rx_data.connect(self.handle_rx_data)

        self.open_windows = {}
        self.workspace_path = None
        self.workspace_name = "Untitled Workspace"
        self.workspace_dirty = False

        self.create_menu_bar()
        self.create_main_layout()
        self.create_status_bar()
        self.update_window_title()

    def create_menu_bar(self):
        menu_bar = self.menuBar()

        workspace_menu = menu_bar.addMenu("Workspace")
        workspace_menu.addAction("New Workspace", self.new_workspace)
        workspace_menu.addAction("Open Workspace...", self.open_workspace)
        workspace_menu.addAction("Save Workspace", self.save_workspace)
        workspace_menu.addAction("Save Workspace As...", self.save_workspace_as)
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
        self.tabs.currentChanged.connect(self._mark_workspace_dirty)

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

        self.add_instrument_button(layout, "Scope", self.open_adc_window)
        self.add_instrument_button(layout, "Logic Inputs", self.open_gpio_window)
        self.add_instrument_button(layout, "Onboard\nLED", self.open_led_window)
        self.add_instrument_button(layout, "WaveGen", self.not_ready)
        self.add_instrument_button(layout, "PWM Gen", self.open_pwm_window)
        self.add_instrument_button(layout, "Load\nRelays", self.open_relay_window)
        self.add_instrument_button(layout, "Power\nOutputs", self.open_power_output_window)
        self.add_instrument_button(layout, "CAN\nBus Monitor", self.not_ready)
        self.add_instrument_button(layout, "LIN\nBus Monitor", self.not_ready)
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

    def update_window_title(self):
        suffix = " *" if self.workspace_dirty else ""
        self.setWindowTitle(f"Ignition Studio - {self.workspace_name}{suffix}")

    def _mark_workspace_dirty(self, _index=None):
        if not self.workspace_dirty:
            self.workspace_dirty = True
            self.update_window_title()

    def create_instrument_widget(self, instrument_id):
        if instrument_id not in INSTRUMENT_REGISTRY:
            return None

        _, widget_cls = INSTRUMENT_REGISTRY[instrument_id]
        widget = widget_cls(self.pubsub)

        if instrument_id == "scope":
            self.adc_widget = widget

        return widget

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

    def add_tab_window(self, title, widget, mark_dirty=True):
        if title in self.open_windows:
            index = self.open_windows[title]
            self.tabs.setCurrentIndex(index)
            return self.tabs.widget(index)

        index = self.tabs.addTab(widget, title)
        self.tabs.setCurrentIndex(index)
        self.open_windows[title] = index

        if mark_dirty:
            self._mark_workspace_dirty()

        return widget

    def open_instrument_tab(self, instrument_id):
        if instrument_id not in INSTRUMENT_REGISTRY:
            return None

        title, _ = INSTRUMENT_REGISTRY[instrument_id]
        widget = self.create_instrument_widget(instrument_id)
        return self.add_tab_window(title, widget)

    def open_gpio_window(self):
        self.open_instrument_tab("logic_inputs")

    def open_led_window(self):
        self.open_instrument_tab("onboard_led")

    def open_adc_window(self):
        self.open_instrument_tab("scope")

    def open_pwm_window(self):
        self.open_instrument_tab("pwm")

    def open_relay_window(self):
        self.open_instrument_tab("load_relays")

    def open_power_output_window(self):
        self.open_instrument_tab("power_outputs")

    def close_tab(self, index):
        widget = self.tabs.widget(index)
        if hasattr(widget, "stop_if_running"):
            widget.stop_if_running()

        title = self.tabs.tabText(index)

        self.tabs.removeTab(index)

        if title in self.open_windows:
            del self.open_windows[title]

        self.open_windows = {
            self.tabs.tabText(i): i
            for i in range(self.tabs.count())
        }

        if title == "Scope":
            self.adc_widget = None

        self._mark_workspace_dirty()

    def clear_all_tabs(self):
        while self.tabs.count() > 0:
            widget = self.tabs.widget(0)
            if hasattr(widget, "stop_if_running"):
                widget.stop_if_running()
            self.tabs.removeTab(0)

        self.open_windows = {}
        self.adc_widget = None

    def collect_workspace_state(self):
        tabs = []

        for i in range(self.tabs.count()):
            title = self.tabs.tabText(i)
            widget = self.tabs.widget(i)

            if title == "Welcome" or not hasattr(widget, "save_state"):
                continue

            tabs.append({
                "instrument": widget.INSTRUMENT_ID,
                "title": title,
                "state": widget.save_state(),
            })

        return {
            "version": WORKSPACE_VERSION,
            "name": self.workspace_name,
            "window": {
                "width": self.width(),
                "height": self.height(),
            },
            "tabs": tabs,
            "active_tab": self.tabs.currentIndex(),
        }

    def apply_workspace_state(self, data):
        if not WorkspaceManager.validate(data):
            raise ValueError("Invalid workspace file.")

        self.clear_all_tabs()

        restored_widgets = []

        for tab_data in data.get("tabs", []):
            instrument_id = tab_data.get("instrument")
            title = tab_data.get("title")

            if instrument_id not in INSTRUMENT_REGISTRY:
                continue

            default_title, _ = INSTRUMENT_REGISTRY[instrument_id]
            widget = self.create_instrument_widget(instrument_id)
            self.add_tab_window(title or default_title, widget, mark_dirty=False)
            widget.restore_state(tab_data.get("state", {}))
            restored_widgets.append(widget)

        for widget in restored_widgets:
            if hasattr(widget, "finish_restore"):
                widget.finish_restore()

        active_tab = data.get("active_tab", 0)
        if 0 <= active_tab < self.tabs.count():
            self.tabs.setCurrentIndex(active_tab)

        window = data.get("window", {})
        width = window.get("width")
        height = window.get("height")
        if width and height:
            self.resize(width, height)

        self.workspace_name = data.get("name", "Untitled Workspace")
        self.workspace_dirty = False
        self.update_window_title()

        if self.tabs.count() == 0:
            self.show_welcome_window()

    def new_workspace(self):
        if not self._confirm_discard_changes():
            return

        self.clear_all_tabs()
        self.show_welcome_window()
        self.workspace_path = None
        self.workspace_name = "Untitled Workspace"
        self.workspace_dirty = False
        self.update_window_title()

    def open_workspace(self):
        if not self._confirm_discard_changes():
            return

        path, _ = QFileDialog.getOpenFileName(
            self,
            "Open Workspace",
            "",
            WORKSPACE_FILTER,
        )
        if not path:
            return

        self._load_workspace_from_path(path)

    def save_workspace(self):
        if not self.workspace_path:
            self.save_workspace_as()
            return

        self._save_workspace_to_path(self.workspace_path)

    def save_workspace_as(self):
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Save Workspace As",
            f"{self.workspace_name}.igws",
            WORKSPACE_FILTER,
        )
        if not path:
            return

        if not path.endswith(".igws"):
            path += ".igws"

        self._save_workspace_to_path(path)

    def _save_workspace_to_path(self, path):
        try:
            data = self.collect_workspace_state()
            WorkspaceManager.save(path, data)
            self.workspace_path = path
            self.workspace_name = Path(path).stem
            self.workspace_dirty = False
            self.update_window_title()
        except OSError as exc:
            QMessageBox.critical(self, "Save Failed", f"Could not save workspace:\n\n{exc}")

    def _load_workspace_from_path(self, path):
        try:
            data = WorkspaceManager.load(path)
            self.apply_workspace_state(data)
            self.workspace_path = path
            self.workspace_name = Path(path).stem
            self.workspace_dirty = False
            self.update_window_title()
        except (OSError, ValueError, KeyError) as exc:
            QMessageBox.critical(self, "Open Failed", f"Could not open workspace:\n\n{exc}")

    def _confirm_discard_changes(self):
        if not self.workspace_dirty:
            return True

        answer = QMessageBox.question(
            self,
            "Unsaved Workspace",
            "Save changes to the current workspace before continuing?",
            QMessageBox.StandardButton.Save
            | QMessageBox.StandardButton.Discard
            | QMessageBox.StandardButton.Cancel,
        )

        if answer == QMessageBox.StandardButton.Save:
            self.save_workspace()
            return not self.workspace_dirty
        if answer == QMessageBox.StandardButton.Discard:
            return True

        return False

    def closeEvent(self, event):
        if self._confirm_discard_changes():
            event.accept()
        else:
            event.ignore()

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

            if hasattr(self, "adc_widget") and self.adc_widget and self.adc_widget.run_bar.running:
                self.adc_widget.update_adc(voltage)
