from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel,
    QComboBox, QPushButton, QMessageBox
)


class DeviceSelectDialog(QDialog):
    def __init__(self, transport):
        super().__init__()

        self.transport = transport
        self.selected_port = None
        self.baudrate = 115200

        self.setWindowTitle("Select Mini HIL Device")
        self.resize(400, 150)

        self.port_box = QComboBox()
        self.refresh_btn = QPushButton("Refresh")
        self.connect_btn = QPushButton("Connect")
        self.cancel_btn = QPushButton("Cancel")

        layout = QVBoxLayout()

        layout.addWidget(QLabel("Select Mini HIL Device:"))
        layout.addWidget(self.port_box)
        layout.addWidget(QLabel("Baud Rate: 115200 fixed"))

        btn_layout = QHBoxLayout()
        btn_layout.addWidget(self.refresh_btn)
        btn_layout.addWidget(self.connect_btn)
        btn_layout.addWidget(self.cancel_btn)

        layout.addLayout(btn_layout)
        self.setLayout(layout)

        self.refresh_btn.clicked.connect(self.refresh_ports)
        self.connect_btn.clicked.connect(self.connect_device)
        self.cancel_btn.clicked.connect(self.reject)

        self.refresh_ports()

    def refresh_ports(self):
        self.port_box.clear()
        ports = self.transport.list_ports()
        self.port_box.addItems(ports)

    def connect_device(self):
        port = self.port_box.currentText()

        if not port:
            QMessageBox.warning(self, "No Device", "No COM port found.")
            return

        ok = self.transport.connect_port(port, self.baudrate)

        if ok:
            self.selected_port = port
            self.accept()