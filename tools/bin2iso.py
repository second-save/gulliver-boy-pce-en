"""bin2iso.py: MODE1/2352 track .bin -> 2048-byte user data image.

usage: bin2iso.py TRACK.bin OUT.iso [PREGAP_SECTORS]
The data tracks here start with a 2:74 pregap (224 sectors) inside the .bin (see the .cue)."""
import sys


def convert(src, dst, skip=224):
    d = open(src, "rb").read()
    n = len(d) // 2352
    with open(dst, "wb") as o:
        for i in range(skip, n):
            o.write(d[i * 2352 + 16:i * 2352 + 2064])
    return n - skip


if __name__ == "__main__":
    print(convert(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 224), "sectors")
