import os
import struct
import sys

# Embedded files inside FLOWERS_CHS.exe (.enigma1)
EMBEDDED_FILES = [
    (0x3A553, "data00.iga", 1434853),
    (0x198A90, "data01.iga", 5702457),
    (0x708E21, "data02.iga", 1600227),
    (0x88F95C, "data03.iga", 9537735),
    (0x11A827B, "data04.iga", 7124837),
    (0x1873A38, "IGPatch.dll", 148480),
]


def extract_embedded(game_dir: str) -> None:
    chs_path = os.path.join(game_dir, "FLOWERS_CHS.exe")
    if not os.path.exists(chs_path):
        raise FileNotFoundError(f"Missing {chs_path}")

    with open(chs_path, "rb") as f:
        data = f.read()

    for off, name, sz in EMBEDDED_FILES:
        after = off + len(name.encode("utf-16le")) + 2
        start = after + 50
        chunk = data[start : start + sz]
        out_path = os.path.join(game_dir, name)
        with open(out_path, "wb") as out_f:
            out_f.write(chunk)
        print(f"Extracted {name}: {len(chunk)} bytes (magic={chunk[:4]!r})")


def patch_exe(game_dir: str) -> None:
    orig_path = os.path.join(game_dir, "FLOWERS.exe")
    if not os.path.exists(orig_path):
        raise FileNotFoundError(f"Missing {orig_path}")

    with open(orig_path, "rb") as f:
        b = bytearray(f.read())

    pe = struct.unpack("<I", b[0x3C:0x40])[0]
    num_sec = struct.unpack("<H", b[pe + 6 : pe + 8])[0]
    opt_sz = struct.unpack("<H", b[pe + 20 : pe + 22])[0]
    ep = struct.unpack("<I", b[pe + 40 : pe + 44])[0]
    sec_off = pe + 24 + opt_sz

    def va_to_ra(va: int):
        for i in range(num_sec):
            s = sec_off + i * 40
            v_s, v_a, r_s, r_a = struct.unpack("<IIII", b[s + 8 : s + 24])
            if v_a <= va < v_a + max(v_s, r_s):
                return r_a + (va - v_a)
        return None

    imp_va = struct.unpack("<I", b[pe + 128 : pe + 132])[0]
    imp_ra = va_to_ra(imp_va)
    iat_va = None
    pos = imp_ra
    while True:
        oft, ts, fc, name_rva, ft = struct.unpack("<IIIII", b[pos : pos + 20])
        if oft == 0 and ft == 0:
            break
        t_ra = va_to_ra(oft if oft else ft)
        if t_ra is not None:
            idx = 0
            while True:
                val = struct.unpack("<I", b[t_ra + idx * 4 : t_ra + idx * 4 + 4])[0]
                if val == 0:
                    break
                if not (val & 0x80000000):
                    fn_ra = va_to_ra(val)
                    if fn_ra:
                        name = b[fn_ra + 2 : fn_ra + 20].split(b"\x00")[0]
                        if name == b"LoadLibraryA":
                            iat_va = ft + idx * 4
                            break
                idx += 1
        if iat_va:
            break
        pos += 20

    if not iat_va:
        raise RuntimeError("Could not find LoadLibraryA IAT entry in FLOWERS.exe")

    new_va = 0x3D000
    new_ra = len(b)
    str_va = 0x400000 + new_va + 0x20

    code = bytearray()
    code += b"\x68" + struct.pack("<I", str_va)
    code += b"\xFF\x15" + struct.pack("<I", 0x400000 + iat_va)
    jmp_rel = ep - (new_va + len(code) + 5)
    code += b"\xE9" + struct.pack("<i", jmp_rel)
    code = code.ljust(0x20, b"\x90")
    code += b"IGPatch.dll\x00"
    code = code.ljust(0x200, b"\x00")

    s_new = sec_off + num_sec * 40
    b[s_new : s_new + 40] = struct.pack(
        "<8sIIIIIIHHI", b".patch\x00\x00", 0x200, new_va, 0x200, new_ra, 0, 0, 0, 0, 0x60000020
    )
    struct.pack_into("<H", b, pe + 6, num_sec + 1)
    struct.pack_into("<I", b, pe + 40, new_va)
    struct.pack_into("<I", b, pe + 80, new_va + 0x1000)

    # Disable ASLR (IMAGE_DLLCHARACTERISTICS_DYNAMIC_BASE)
    dc = struct.unpack("<H", b[pe + 94 : pe + 96])[0]
    struct.pack_into("<H", b, pe + 94, dc & ~0x0040)

    out_path = os.path.join(game_dir, "FLOWERS_CHS_new.exe")
    with open(out_path, "wb") as f:
        f.write(bytes(b) + bytes(code))
    print(f"Generated {out_path}: {len(b) + len(code)} bytes")


if __name__ == "__main__":
    target_dir = sys.argv[1] if len(sys.argv) > 1 else os.getcwd()
    extract_embedded(target_dir)
    patch_exe(target_dir)
    print("Done! Run FLOWERS_CHS_new.exe directly.")
