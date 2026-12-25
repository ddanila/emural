# EMURAL manual audit

Baseline [03e1100](https://github.com/ddanila/emural/tree/03e1100).
See the [reference](manuals.md), [checked Russian text](transcriptions.md)
and [scan IDs](scans.csv). This pass changes no emulator behaviour.

## Reproduce

From the checkout run `./tests/manual.sh` with Python 3 and a C++11
compiler. Set `CXX=clang++` to select Clang. No Qt, models, network or
books are needed. The script checks the register and builds the
[fixture](../tests/manual.cpp) with the production CPU and word code
in a temporary directory. CPU debug output is captured separately.
Each result prints its scan, expectation and observation in octal
without leading zeros. State tuples are counter, command, decoder,
stopped. Arithmetic tuples are sign pair as a number (3 means binary
11), low 35 bits, ω, φ. C and W are command and word callbacks.

**21 PASS and 16 XFAIL** on the audited revision. An XFAIL requires an
exact observed value. Changes to a known mismatch, unexpected passes,
or new failures exit nonzero. After reviewing a fix, remove the last
argument of that check and retain the documentary target. Counts refer
to observations, several of which can share a cause.

The tests use independent zero-initialized fixtures, reset after
construction and a cleared drum. They inject the documented keyboard
values at the CPU boundary. Tests with synthetic data include the
address stop, two signs for 21, ½ + ½, ½ × ½, constants ±1 aligned
to bit 19, and ½ ÷ ¼ for Z7. The switch-6 test follows the example.
The CPU's decoder 07 is retained for the overflow stop. Z7 also permits
00. A change to that variant would require review.

## CPU findings

Confirmed means agreement for the stated observation. Partial means
some phases or inputs remain outside the check. Missing means no
implementation found on this path. Contradictory means the observed
result disagrees. Unresolved marks a question about the source or its
interpretation. Function names below refer to
[CPU](../ecvm/ural_cpu.cpp), [declarations](../ecvm/ural_cpu.hpp),
[word layout](../libural/ural.hpp) and
[fixed-point operators](../libural/fixed_coding.hpp).

| Evidence | Status | Implementation and observation |
| --- | --- | --- |
| T5–11, Z6, Z12, Z15 | Confirmed for ordinary step and breakpoint | execute sets the decoder then fetch loads the next half. 22 2740 steps to 2740. The enabled address stop leaves the selected command pending. |
| T12–15, T21–22, T46–48 | Partial | [qural.cpp](../ecvm/qural.cpp) requests 10 ms timer ticks. No drum phase or pulse sequencing in tact. div_07 advances in one call instead of four. |
| T33, T37–40 | Partial | sum1_01 detects positive overflow. sub1_03 and sub2_04 reproduce both table results. T37 gives the correct negative overflow bits and φ, but ω=0. The sign comparison accepts only 3 and misses 2. |
| T41–46 | Contradictory | mul1_05 gives sign 2, low bits 243777777632, ω=0, φ=1 on T45. SignedMagnitude right-shift assignment discards the shifted value. mul2_06 overwrites the loaded operand with S and multiply consumes a separate multiplier register. Half squared gives zero on a fresh machine. Check both paths independently. |
| T50–51 | Contradictory | div_07 yields 317777777777 instead of 320000000000. The final rounding block is commented out. |
| T52–65 | Missing | CPU dispatch has no 10–15 handlers, including two-tact normalization. Unknown commands advance the counter. |
| T68–69, Z13–15 | Partial | mov_16 round-trips the negative packed value and patches the odd half without changing the even half. loadR_17 checks magnitude for zero. load_20 sets ω for positive and clears it for negative, opposite to T69. |
| Z6–8 | Partial | jmp_21 follows ω both ways. Both blocked φ cases work at the first successor. fetch reads 0304 before processing φ. Unblocked continue increments to 0305 but leaves 22 0320 pending. Stop leaves both registers at 0304 instead of 0305. |
| Z11 | Unresolved for 23, missing for 37 | cjmp_23 agrees with the example in both positions. No handler for 37. At 0131 the CPU continues and leaves S zero instead of stopping with the test contents 123. |
| Z8–10 | Contradictory | In I the CPU executes the listed command. A jump at 0562 prints 0600 instead of listing 0562 and 0563. In II steady-state callbacks pair a prefetched command with its eventual result. Enabling after positioning at 1242 emits W0 then C1243, losing the first command line. |
| Z9 | Missing | The full-cell punch loop needs 25, 24 and 37 in addition to the registered 02 and 32. |

### Tape replay

Z18–20. The fixture supplies the seven zone-2 words because there is no
initial-start CPU entry point. Zone 3 starts with 37 0000. Unspecified
payload is zero-filled, including zone 4. Search completes synchronously.
No transport or decimal decoding is claimed. The continuous replay is
bounded to eight calls (two three-line groups, separator and halt).

* **Contradictory.** group_31 and groupTapeRead_01 reach zone 3 and
  counter 0004 but the decoder shows 01 in place of 31. The enum assigns
  both active group states the same value. Check legal transitions and
  register holds with a delayed reader.
* **Contradictory.** groupTapeReadEnd_00 writes odd addresses to the
  high half. Fetch and mov_16 use the low half for odd addresses.
  The first zone-3 word replaces 0010, leaving 0011 empty. The second
  group then consumes a different third line. The bounded replay requests
  zones 2, 3 and 4 and never stops.
* **Partial.** An isolated intact second group selects zone 4 and
  advances to 0011. Its transfer loop always calls readHalfWord.
  [QtPunchDrive](../ecvm/punchdrives.cpp) has a separate readWord
  decoder. Check a nonzero packed input and end addresses before
  deciding the correct full-cell stride.
* **Missing.** Injecting 37 0000 at 0011 independently confirms the
  missing stop even with a correct load.

## Console wiring review

These are static findings. The fixtures do not drive Qt widgets.
[main.cpp](../ecvm/main.cpp) connects the panel, wrapper, display and
printer. The following checks distinguish visible switches from CPU effects.

| Evidence | Status | Path and follow-up |
| --- | --- | --- |
| Z4–5, Z23 | Missing | [PowerPultWidget](../ecvm/PowerPultWidget.cpp) sets up the UI. No linked mains, heater, anode or meter sequence found. setSupplyVoltage computes a state but tact does not gate execution on it. |
| Z4–6, Z19 | Partial | [PultWIdget](../ecvm/PultWIdget.cpp) routes reset, run, stop and step. reset clears S, R, command, counter and flags, leaves group state alone. No cyclic register reset demonstrated. clearDrum works directly. No timed dual erase, drum inhibit, skip, repeat, command-reset inhibit or division service selector found on the active path. singleStep calls tact even for groups. |
| Z5, Z16–20 | Missing | No initial-start sequence, stop-before-access interlocks, magnetic write inhibit or independent Якорь dry run found in the CPU/drive path. |
| Z12–15 | Partial | Command И copies the keyboard word. Both release handlers clear keyboard buffers. Accumulator И sets only S. Verify R and sign buttons on a live panel. Conversion tests explicitly seed R. |
| Z6–8, Z11–12 | Partial | [AuxControlsWidget](../ecvm/AuxControlsWidget.cpp) maps address enable to bit 11 and keys to bits 1–7. It passes both φ toggles. No independent overflow indicator reset found. Control address masks 04000 and drops parity, always returning a full word. Check short-cell display against hardware. |
| Z15–16, Z22 | Partial | [PanelWidget](../ecvm/PanelWidget.cpp) refreshes six registers, status and modes. The CPU exposes ω, φ and stop. No complete source for the other operating, stop-cause or maintenance lamps found. |
| Z8–11 | Partial | AuxControlsWidget selects modes I/II and one-shot printAdder. [QtPrintDevice](../ecvm/printdevice.cpp) formats octal and packed decimal with doubled final triplet. commandToString masks the high address digit with 3, losing 04000 in 027540. Verify printed text and the two physical selectors separately from callback order. |

## Evidence still needed

1. **Z11.** Compare another 23 example or an original control circuit
   against both switch positions before changing the branch polarity.
2. **T36 p. 35.** The second operand's memory sign looks like 0 while
   its sign trigger is 1 and the addition row is complemented. Compare
   another copy before adopting the operand as a regression vector.
3. **T164–169.** Locate p. 149 and figure 8.47 in another copy before
   inferring pulse-level normalization from adjacent figures.
4. **T6, T46, Z7.** Check the top command bit and equal-magnitude
   division against the detailed circuits. Distinguish the early 0001
   overflow variant from the later skip sequence when identifying a model.
