# Running Smolnikov’s ПФК

Run `make pfk` for the fixed logarithm demonstration and `make test-pfk`
for all 19 relocatable routines, damaged media and retries. The demonstration
prints **405427103002** for ln(½)/32 after 492 tacts from the drum and
604 with the punched bootstrap and magnetic input. The CPU executes
the [printed words](pfk.oct). Tests separately assemble the [annotated
source](pfk.asm), compare its [listing](pfk.lst) and use the offline
relocator as an independent check of the final drum.

## Reproduce an individual job

```sh
make
python3 tools/pfk.py asin2 --base 1200 -o build/asin2
build/ural-run build/asin2.mem
build/ural-run build/asin2.upt --magnetic build/asin2.umt --trace build/asin2.trace --dump-drum build/asin2.end
python3 tools/pfk_trace.py build/asin2.trace
```

The generated caller is a test harness based on M258–261. These numbers
denote one-based Smolnikov scans. The [complete library](reconstruction.md) records three editorial changes.
The raw octal input includes the
relocation masks, range pair and checksum. Both loading paths execute
the same checks and formation code. The direct image preloads the
unmodified zones and skips the group reads. The punched tape loads only
the caller and its data.

| Job | Zone | Body length | Source | Checksum |
|---|---|---|---|---|
| [tan](tan.oct) | 0172 | 0040 | M279 | 522073220625 |
| [log32](log32.oct) | 0171 | 0054 | M281–282 | 001776403237 |
| [ln](ln.oct) | 0071 | 0060 | M314–315 | 143027217125 |
| [asin2](asin2.oct) | 0166 | 0122 | M287–289 | 052012101010 |

1. The group at 0020 reads zone 0011 into 3660–3777. At 0023 load
   k+3 and jump to 3660. The checker saves that address in 3677, sums
   3700–3775 and writes **544160134033** over its first two commands.
   The checker itself lies outside this sum. Success returns to 0025.
2. The group at 0026 reads the selected routine. At 0031 load k+3
   and jump to 3700. ПФК uses 0002–0011 as scratch, derives the base
   and end from the group, compares the checksum at 3732 and modifies
   3751 to fetch each mask. Indexed stores at 3771 relocate the selected
   halves in place. The return goes to 0033.
3. In this loader test only log32 is called after formation. The caller reuses 3771 as the
   return cell and the logarithm overwrites 3710–3717. Load all routines
   before running them. The other loader jobs stop after relocation. Use
   [standard.py](../tools/standard.py) to call any routine.

The tests compare every half, including the untouched trailer, at bases
0100, 1200 and the highest even placement below 3660. They compare mask
fetches, the ordered stores and both returns between the two runs.

## The SHIFT zero detector

The phrase “all bits” on T54–55 refers to a physical register. T95
identifies the 35-bit register in block 10. T98 explicitly connects its
zero detector to SHIFT, REG and normalization. T158–159 put the sign in a
separate latch before I5, and T208 specifies 35 detector inputs. Thus a
shift still carries the sign bit but either signed zero raises ω. This
also explains the negative-zero sentinel in M256 without a special case.

At base 1200, direct tact 589 leaves S=1777777777777, R=400000000000,
ω=1 and F=7761. The branch at 3756 takes 3745 and the mask fetch changes
from 025324 to 025322. The former 36-bit test silently misrelocated
1243, 1246, 1247, 1251, 1253, 1256 and 1260. The checksum precedes
formation and cannot catch this. The default now agrees with the offline
relocator. The existing `--shift-signed-zero` flag remains accepted.

## Magnetic images and operator retry

The headless runner accepts a read-only logical image. Each header
is `zone NNNN`, followed by one or more lines of six or twelve octal
digits. Full words are high half first. Each zone holds up to 2048
halves. Keys 0000–0177 select the upper head and 1000–1177 the lower
(M142). Blank lines, duplicate keys, empty zones and reserved bits are
invalid. A failed parse leaves the existing medium intact.

For 31, the first operand specifies width and start. Continuation 01
selects punched input, 02 magnetic input. The third word gives the
inclusive end. Each read consumes one or two halves, wrapping the drum
as necessary. The model omits physical tape timing, the spurious final
add reported in M142–143 and magnetic writing via 03. Mounting magnetic
images is currently limited to the headless runner.

On a checksum mismatch ПФК executes a modified 37 at 3674 or 3736.
R shows the offending 02 command in its high half. To simulate an
operator replacing the tape, add `--retry-magnetic corrected.umt` to
a run with damaged media. This resumes once after the first 37 of
**any** kind, without resetting the CPU. The program itself jumps back
to the failed group. Use this option only when expecting an error stop.
[Tests](../tests/pfk_jobs.py) flip bits in ПФК and in routine code,
constants, masks, ranges and checksums, then check the zone display,
absence of premature edits and successful reread.
