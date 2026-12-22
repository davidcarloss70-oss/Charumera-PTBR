"""Leitura e escrita na imagem de CD (MODE2/2352), com os códigos de correção."""
import struct


F, B, EDC = [0] * 256, [0] * 256, [0] * 256
for i in range(256):
    j = (i << 1) ^ (0x11D if i & 0x80 else 0)
    F[i] = j & 255
    B[(i ^ j) & 255] = i
    e = i
    for _ in range(8):
        e = (e >> 1) ^ (0xD8018001 if e & 1 else 0)
    EDC[i] = e


def ecc(data, majors, minors, step, inc):
    out = bytearray(majors * 2)
    size = majors * minors
    for major in range(majors):
        i, a, b = (major >> 1) * step + (major & 1), 0, 0
        for _ in range(minors):
            value = data[i]
            i += inc
            if i >= size:
                i -= size
            a, b = F[a ^ value], b ^ value
        a = B[F[a] ^ b]
        out[major], out[major + majors] = a, a ^ b
    return out


class Disc:
    def __init__(self, path):
        self.image = bytearray(path.read_bytes())
        self.changed = set()
        self.free = None

    def read(self, lba, size):
        data = b''.join(self.image[s * 2352 + 24:s * 2352 + 2072] for s in range(lba, lba + (size + 2047) // 2048))
        return data[:size]

    def files(self):
        found = {}

        def walk(record, path=''):
            lba, size = struct.unpack_from('<I4xI', record, 2)
            if not record[25] & 2:
                found[path] = (lba, size)
                return
            data, i = self.read(lba, size), 0
            while i < size:
                if not data[i]:
                    i += 2048 - i % 2048
                    continue
                entry = data[i:i + data[i]]
                i += len(entry)
                if entry[33] > 1:
                    walk(entry, path + '/' + entry[33:33 + entry[32]].decode().split(';')[0])

        walk(self.read(16, 2048)[156:])
        return found

    def file(self, name):
        return self.read(*self.files()[name])

    def _put(self, sector, chunk):
        start = sector * 2352 + 24
        if self.image[start:start + len(chunk)] != chunk:
            self.image[start:start + len(chunk)] = chunk
            self.changed.add(sector)

    def write(self, name, data):
        """Grava um arquivo; se ele cresceu, vai para o espaço vazio do fim do disco."""
        index = self.files()
        lba, size = index[name]
        if (len(data) + 2047) // 2048 > (size + 2047) // 2048:
            if self.free is None:
                self.free = index['/PADDING.'][0] + 16
            lba = self.free
            self.free += (len(data) + 2047) // 2048
            assert self.free * 2352 <= len(self.image)
            for sector in range(lba, self.free):
                self.image[sector * 2352 + 18] = self.image[sector * 2352 + 22] = 8    # setor de dados
                self.changed.add(sector)
        for k in range(0, len(data), 2048):
            self._put(lba + k // 2048, bytes(data[k:k + 2048]).ljust(2048, b'\0'))
        if (lba, len(data)) != index[name]:
            self._record(name, lba, len(data))

    def _record(self, name, lba, size):
        wanted = name.rsplit('/', 1)[1].encode() + b';1'
        root = self.read(16, 2048)[156:]
        for sector in range(struct.unpack_from('<I', root, 2)[0], len(self.image) // 2352):
            start = sector * 2352 + 24
            at = self.image.find(wanted, start, start + 2048)
            if at >= 0:
                rec = at - 33
                struct.pack_into('<I', self.image, rec + 2, lba)
                struct.pack_into('>I', self.image, rec + 6, lba)
                struct.pack_into('<I', self.image, rec + 10, size)
                struct.pack_into('>I', self.image, rec + 14, size)
                self.changed.add(sector)
                return
        raise ValueError(name)

    def _fix(self, sector):
        s = self.image[sector * 2352:(sector + 1) * 2352]
        e = 0
        for byte in s[16:2072]:
            e = (e >> 8) ^ EDC[(e ^ byte) & 255]
        s[2072:2076] = struct.pack('<I', e)
        header = bytes(s[12:16])
        s[12:16] = bytes(4)
        s[2076:2248] = ecc(s[12:2076], 86, 24, 2, 86)
        s[2248:2352] = ecc(s[12:2248], 52, 43, 86, 88)
        s[12:16] = header
        self.image[sector * 2352:(sector + 1) * 2352] = s

    def save(self, path):
        for sector in sorted(self.changed):
            self._fix(sector)
        path.write_bytes(self.image)
        path.with_suffix('.cue').write_text(
            f'FILE "{path.name}" BINARY\n  TRACK 01 MODE2/2352\n    INDEX 01 00:00:00\n')
