import baseline as b, mmap, re, struct

with open(b.lab.MODEL, "rb") as f:
    m = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
    for match in re.finditer(rb"blk\.(\d+)\.ffn_(\w+)_exps.weight", m[:16000000]):
        pos = match.end()
        if struct.unpack_from("<I", m, pos)[0] == 3:
            print(
                *[v.decode() for v in match.groups()],
                struct.unpack_from("<I", m, pos + 28)[0]
            )
