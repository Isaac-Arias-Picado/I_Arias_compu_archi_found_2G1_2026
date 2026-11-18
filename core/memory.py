DEFAULT_SIZE = 64 * 1024


class MemoryAccessError(Exception):
    pass


class Memory:
    def __init__(self, size=DEFAULT_SIZE):
        self.size = size
        self._data = bytearray(size)

    def _check(self, addr, width):
        if addr < 0 or addr + width > self.size:
            raise MemoryAccessError(f"direccion fuera de rango: 0x{addr:08x}")
        if addr % width:
            raise MemoryAccessError(f"acceso desalineado: 0x{addr:08x}")

    def read(self, addr, width):
        self._check(addr, width)
        return int.from_bytes(self._data[addr:addr + width], "little")

    def write(self, addr, width, value):
        self._check(addr, width)
        self._data[addr:addr + width] = (value & ((1 << (8 * width)) - 1)).to_bytes(width, "little")

    def load_bytes(self, addr, data):
        if addr < 0 or addr + len(data) > self.size:
            raise MemoryAccessError(f"carga fuera de rango: 0x{addr:08x}")
        self._data[addr:addr + len(data)] = data

    def dump(self):
        return bytes(self._data)

    def reset(self):
        self._data = bytearray(self.size)

    def words(self):
        return [int.from_bytes(self._data[i:i + 4], "little") for i in range(0, self.size, 4)]
