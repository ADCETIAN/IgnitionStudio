import serial
import serial.tools.list_ports
from PySide6.QtCore import QObject, Signal, QThread

from protocol.frame_debug import describe_frame, extract_frames


class SerialReader(QThread):
    data_received = Signal(bytes)

    def __init__(self, ser):
        super().__init__()
        self.ser = ser
        self.running = True

    def run(self):
        while self.running:
            try:
                if self.ser and self.ser.in_waiting:
                    data = self.ser.read(self.ser.in_waiting)
                    self.data_received.emit(data)
            except Exception:
                break

    def stop(self):
        self.running = False
        self.quit()
        self.wait()


class SerialTransport(QObject):
    rx_data = Signal(bytes)
    connected = Signal(str)
    disconnected = Signal()
    error = Signal(str)

    def __init__(self, debug_frames=True):
        super().__init__()
        self.ser = None
        self.reader = None
        self.debug_frames = debug_frames
        self._rx_buffer = bytearray()

    def is_connected(self):
        return self.ser is not None and self.ser.is_open

    def list_ports(self):
        return [p.device for p in serial.tools.list_ports.comports()]

    def connect_port(self, port, baudrate):
        try:
            self.ser = serial.Serial(port, baudrate, timeout=0.1)
            self._rx_buffer.clear()

            self.reader = SerialReader(self.ser)
            self.reader.data_received.connect(self._handle_rx_chunk)
            self.reader.start()

            self.connected.emit(f"{port} @ {baudrate}")
            return True

        except serial.SerialException as e:
            self.error.emit(
                f"Cannot open {port}.\n\n"
                f"The port is probably being used by another application.\n\n"
                f"Details:\n{e}"
            )
            return False

    def disconnect_port(self):
        try:
            if self.reader:
                self.reader.stop()
                self.reader = None

            if self.ser:
                if self.ser.is_open:
                    self.ser.close()
                self.ser = None

            self._rx_buffer.clear()
            self.disconnected.emit()

        except Exception as e:
            self.error.emit(f"Disconnect error:\n\n{e}")

    def send(self, data: bytes):
        if self.ser and self.ser.is_open:
            if self.debug_frames:
                print(f"[TX] {describe_frame(data)}", flush=True)
            self.ser.write(data)
        else:
            self.error.emit("Device is not connected.")

    def _handle_rx_chunk(self, chunk: bytes):
        self._rx_buffer.extend(chunk)

        for frame in extract_frames(self._rx_buffer):
            if self.debug_frames:
                print(f"[RX] {describe_frame(frame)}", flush=True)
            self.rx_data.emit(frame)
