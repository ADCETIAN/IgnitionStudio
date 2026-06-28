import sys
from PySide6.QtWidgets import QApplication

from app.main_window import MainWindow
from transport.serial_transport import SerialTransport
from widgets.device_select_dialog import DeviceSelectDialog


app = QApplication(sys.argv)

transport = SerialTransport()

dialog = DeviceSelectDialog(transport)

if dialog.exec():
    window = MainWindow(transport)
    window.show()
    sys.exit(app.exec())
else:
    sys.exit(0)