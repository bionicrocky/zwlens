"""Upload a .gbl through the Gecko bootloader serial menu (XMODEM-CRC, 128-byte blocks).

usage: xmodem_gbl.py PORT FILE.gbl [--dtr-rts] [--erase-nvm]
       xmodem_gbl.py PORT --menu-only [--dtr-rts]   (enter the bootloader, print its banner, upload nothing)
--dtr-rts  enter the bootloader with the CP210x DTR/RTS sequence used by the SONOFF web flasher (PZG23).
           Without it the board must already sit in the bootloader menu (ZWA-2: "BZ" over the ESP bridge).
"""
import sys, time, serial
args = [a for a in sys.argv[1:] if not a.startswith("--")]
port = args[0]
menu_only = "--menu-only" in sys.argv
data = b"" if menu_only else open(args[1], "rb").read()
s = serial.Serial(port, 115200, timeout=0.2)
if "--dtr-rts" in sys.argv:
    s.dtr, s.rts = False, True; time.sleep(0.1)
    s.dtr, s.rts = True, False; time.sleep(0.5)
    s.dtr = False; time.sleep(0.3)
def readall(t):
    end = time.time() + t; b = b""
    while time.time() < end: b += s.read(512)
    return b
def crc16(d):
    c = 0
    for x in d:
        c ^= x << 8
        for _ in range(8): c = ((c << 1) ^ 0x1021) if c & 0x8000 else (c << 1)
        c &= 0xFFFF
    return c
s.reset_input_buffer(); s.write(b"\r\n"); m = readall(1.0)
if b"BL >" not in m: sys.exit(f"no bootloader menu: {m[-80:]!r}")
print("bootloader:", m.decode(errors="replace").strip())
if menu_only: s.close(); sys.exit(0)
s.write(b"1"); b = readall(3.0)
if b"C" not in b: sys.exit(f"no XMODEM C: {b[-80:]!r}")
blocks = [data[i:i+128].ljust(128, b"\x1a") for i in range(0, len(data), 128)]
for n, blk in enumerate(blocks, 1):
    pkt = bytes([0x01, n & 0xFF, 0xFF - (n & 0xFF)]) + blk + crc16(blk).to_bytes(2, "big")
    for attempt in range(10):
        s.write(pkt); t = time.time(); r = b""
        while time.time() - t < 3:
            r = s.read(1)
            if r in (b"\x06", b"\x15", b"\x18"): break
        if r == b"\x06": break
        if r == b"\x18": sys.exit(f"cancelled at block {n}")
    else: sys.exit(f"block {n} failed")
    if n % 100 == 0: print(f"{n}/{len(blocks)}", flush=True)
s.write(b"\x04"); r = readall(2.0)
print("EOT reply:", r[-200:])
if b"BL >" not in r and b"complete" not in r.lower(): sys.exit("no completion message")
if "--erase-nvm" in sys.argv:
    s.write(b"4"); r = readall(1.5); print("erase prompt:", r[-120:])
    if b"sure" in r.lower(): s.write(b"y"); print("erase:", readall(3.0)[-120:])
s.write(b"2"); print("run:", readall(2.0)[-80:]); s.close()
