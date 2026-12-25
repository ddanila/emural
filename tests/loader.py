"""Generate the Z18 demonstration tape on stdout. All drum addresses are octal."""
def header(zone):
    print(f"# Zone {zone}")
    for i, digit in enumerate([2, 0, zone, 0, 0]):
        print(f"8{2 if not i else 0}000{digit}00000")


header(2)
for command in "310011 010003 001723 000000 315724 010004 007402".split():
    print(f"80{command}000")
for _ in range(20):
    print("80000000000")
header(3)
for address in range(0o11, 0o1724):
    print("80370000000" if address == 0o11 else "80000000000")
header(4)
for address in range(0o1724, 0o3403, 2):
    print("84937689432" if address == 0o1724 else "80123456788")
