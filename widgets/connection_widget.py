from PySide6.QtWidgets import (
    QWidget, QHBoxLayout, QPushButton, QComboBox,
    QLabel, QMessageBox
)


class ConnectionWidget(QWidget):
    def __init__(self, transport):
        super().__init__()
        self.transport = transport

        self.port_box = QComboBox()

        self.baud_box = QComboBox()
        self.baud_box.addItems(["9600", "115200", "921600"])

        self.refresh_btn = QPushButton("Refresh")
        self.connect_btn = QPushButton("Connect")
        self.disconnect_btn = QPushButton("Disconnect")

        self.status_label = QLabel("Status: Disconnected")

        layout = QHBoxLayout()
        layout.addWidget(QLabel("Port:"))
        layout.addWidget(self.port_box)
        layout.addWidget(QLabel("Baud:"))
        layout.addWidget(self.baud_box)
        layout.addWidget(self.refresh_btn)
        layout.addWidget(self.connect_btn)
        layout.addWidget(self.disconnect_btn)
        layout.addWidget(self.status_label)

        self.setLayout(layout)

        self.refresh_btn.clicked.connect(self.refresh_ports)
        self.connect_btn.clicked.connect(self.connect_port)
        self.disconnect_btn.clicked.connect(self.transport.disconnect_port)

        self.transport.connected.connect(self.on_connected)
        self.transport.disconnected.connect(self.on_disconnected)
        self.transport.error.connect(self.show_error)

        self.refresh_ports()
        self.on_disconnected()

    def refresh_ports(self):
        self.port_box.clear()
        self.port_box.addItems(self.transport.list_ports())

    def connect_port(self):
        port = self.port_box.currentText()
        baud = int(self.baud_box.currentText())

        if not port:
            QMessageBox.warning(self, "No Port", "No COM port selected.")
            return

        self.transport.connect_port(port, baud)

    def on_connected(self, text):
        self.status_label.setText(f"Status: Connected ({text})")
        self.connect_btn.setEnabled(False)
        self.disconnect_btn.setEnabled(True)
        self.port_box.setEnabled(False)
        self.baud_box.setEnabled(False)

    def on_disconnected(self):
        self.status_label.setText("Status: Disconnected")
        self.connect_btn.setEnabled(True)
        self.disconnect_btn.setEnabled(False)
        self.port_box.setEnabled(True)
        self.baud_box.setEnabled(True)

    def show_error(self, message):
        QMessageBox.critical(self, "Connection Error", message)