DEFAULT_SIZE = 64 * 1024


class MemoryAccessError(Exception):
    pass


class Memory:
    def __init__(self, size=DEFAULT_SIZE):
        self.size = size
        self._data = bytearray(size)
        self._reservation = None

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
        self._invalidate(addr, width)
        self._data[addr:addr + width] = (value & ((1 << (8 * width)) - 1)).to_bytes(width, "little")

    def load_bytes(self, addr, data):
        if addr < 0 or addr + len(data) > self.size:
            raise MemoryAccessError(f"carga fuera de rango: 0x{addr:08x}")
        self._invalidate(addr, len(data))
        self._data[addr:addr + len(data)] = data

    def _invalidate(self, addr, width):
        reserved = self._reservation
        if reserved is not None and addr < reserved + 4 and reserved < addr + width:
            self._reservation = None

    def atomic_word(self, name, addr, value):
        old = self.read(addr, 4)
        if name == "lr.w":
            self._reservation = addr
            return old
        if name == "sc.w":
            success = self._reservation == addr
            self._reservation = None
            if success:
                self.write(addr, 4, value)
            return int(not success)
        if name == "amoswap.w":
            new = value
        elif name == "amoadd.w":
            new = old + value
        elif name == "amoxor.w":
            new = old ^ value
        elif name == "amoand.w":
            new = old & value
        elif name == "amoor.w":
            new = old | value
        elif name in ("amomin.w", "amomax.w"):
            choose = min if name == "amomin.w" else max
            new = choose(old, value, key=lambda n: n ^ 0x80000000)
        elif name == "amominu.w":
            new = min(old, value)
        elif name == "amomaxu.w":
            new = max(old, value)
        else:
            raise ValueError(f"operación atómica desconocida: {name}")
        self.write(addr, 4, new)
        return old

    def dump(self):
        return bytes(self._data)

    def reset(self):
        self._data = bytearray(self.size)
        self._reservation = None

    def words(self):
        return [int.from_bytes(self._data[i:i + 4], "little") for i in range(0, self.size, 4)]
