"""Leitura mínima de ISO9660 (o suficiente para achar arquivos da ISO de PSP)."""
import struct

SECTOR = 0x800


def find_record(f, path_parts):
    """Acha o registro de diretório de um arquivo.

    f: arquivo da ISO aberto em 'rb'. path_parts: ex. ['PSP_GAME', 'USRDIR', 'BIN', 'GVF_DAT.BIN'].
    Retorna (offset_do_registro, lba, tamanho).
    """
    f.seek(16 * SECTOR)
    pvd = f.read(SECTOR)
    if pvd[1:6] != b'CD001':
        raise ValueError('não parece uma ISO9660 (faltou o descritor CD001)')
    root = pvd[156:156 + 34]
    lba, size = struct.unpack_from('<I', root, 2)[0], struct.unpack_from('<I', root, 10)[0]
    found = None
    for name in path_parts:
        found = None
        pos = 0
        f.seek(lba * SECTOR)
        d = f.read(size)
        while pos < len(d):
            ln = d[pos]
            if ln == 0:
                pos = (pos // SECTOR + 1) * SECTOR
                continue
            nl = d[pos + 32]
            nm = d[pos + 33:pos + 33 + nl].decode('ascii', 'replace').split(';')[0]
            if nm.upper() == name.upper():
                found = (lba * SECTOR + pos, struct.unpack_from('<I', d, pos + 2)[0],
                         struct.unpack_from('<I', d, pos + 10)[0])
                break
            pos += ln
        if not found:
            raise FileNotFoundError('/'.join(path_parts) + ' não encontrado na ISO')
        _, lba, size = found
    return found


def read_file(f, path_parts):
    _, lba, size = find_record(f, path_parts)
    f.seek(lba * SECTOR)
    return f.read(size)
