SOF = 0xAA

def crc8(data: bytes) -> int:
    return sum(data) & 0xFF

def build_frame(cmd: int, payload: bytes) -> bytes:
    length = len(payload)
    body = bytes([cmd, length]) + payload
    crc = crc8(body)
    return bytes([SOF]) + body + bytes([crc])