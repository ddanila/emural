# EMURAL manual audit and regression guide

The [original audit](https://github.com/ddanila/emural/blob/8e10ced/reference/audit.md)
recorded 21 passes and 16 known discrepancies. **All 16 are now ordinary
passing checks.** The [engineering reference](manuals.md) and
[checked readings](transcriptions.md) distinguish source evidence from
implementation decisions. T and Z refer to the [register](scans.csv).
M denotes supplementary Smolnikov scans.

Run `./tests/manual.sh` for the register, fixture comparison and 99
headless checks plus the program suite. Every mismatch fails the run. Run `./tests/qt.sh` for
a Qt 6 build and panel test. Neither command needs the books, network
or OCR models. For local edition checks use `python3 reference/check.py --local`.
The [CI jobs](../.github/workflows/regression.yml) run the CPU with GCC
and Clang sanitizers and the interactive code with Qt's offscreen platform.

## Resolution of the 16 observations

| Evidence | Original failures | Current behaviour and test |
| --- | ---: | --- |
| T37, T69 | 3 | Negative overflow sets both ω and φ. Immediate constants set ω according to sign. |
| T43, T45 | 2 | 05 takes R and accumulates the product in S. 06 takes S and replaces it. The negative product and half squared match. |
| T46–51, T142–151 | 2 | Four tacts, held PC, correct rounding. Check the first difference, third-tact remainder and final 13/16. |
| Z7–8 | 2 | Unblocked overflow selects 0305 and 02 7304 together before continuing or stopping. Both blocked cases still select 0304. |
| Z11, Z20, M121 | 2 | 37 loads the operand, selects the successor and stops. Tested with both zero and nonzero data. |
| Z8–10, M99–101 | 2 | Mode I lists across a jump. Mode II emits the first instruction and its own result, including after console positioning. |
| Z18–20, M103, M106, M139–141 | 3 | Decoder 31 stays selected. Odd 0011 receives the first zone-3 half without damaging 0010. Replay reaches the halt after zone 4. |

### Why several fixtures changed

* Z7 now waits four tacts before checking either unblocked or blocked
  behaviour. T147 separates the sign and 17 quotient bits from the
  remaining 18 bits. T149 places rounding across tacts three and four.
  A separate 1/7 case distinguishes 17 from 18 intermediate digits.
* Z8–10 position the counter with 22 before enabling printing. Two
  listing tacts produce two entries. Mode II checks both complete pairs,
  including the direct-code minus zero from subtracting equal magnitudes.
* The [tape generator](../tests/loader.py) supplies Z18's seven words
  and first stop instruction. Remaining zone-3 words are zero. Zone 4
  starts with Z13's packed example and uses synthetic positive values
  through the inclusive end. The test no longer preloads the drum.
  Search, transfer and the simulated 22 0002 are observable separately.
* A fixed seed supplies 2,048 operand pairs for independent integer
  checks of 01, 03, 05, 06 and proper-fraction 07. Directed tests cover
  both zeros, overflow directions, equality, a zero divisor, large
  ratios, reset, address wrap and manual examples.

## Implementation and limits

**Execution.** [The CPU](../ecvm/ural_cpu.cpp) advances one bounded
step per running call to `tact()`. Inspect `snapshot()` between calls.
`singleStep()` advances one tact and rejects group execution. Stop
reasons distinguish halt, manual, step, address, overflow, write
protection, tape and unsupported commands. A new overflow event controls
the next fetch independently of the latched indicator. The main Z7
variant uses K+2 and retains decoder 07. Early-machine 0001 is deferred.
The M119–120 reading supports the existing enabled-key skip for 23.

**Arithmetic.** The model uses integer fixed point and six extra product
bits. Internal division uses magnitude remainders and a separate sign.
For a zero divisor the emulator signals overflow with zero magnitude.
For ratios at least two the result is out of range. The emulator retains
a single excess bit and bounds the remainder. These fallback values
lack a verified historical quotient. Exact register transitions within
a tact and electrical pulse shapes are outside this model.

**Tape.** [PunchTape](../libural/ural.cpp) reads eleven decimal track
digits per line. A zone marker introduces three octal digits with 2
added to the first, followed by two blank intervals. The reader also
accepts legacy input without blanks, so two leading blank data frames
are ambiguous on such tapes. Search scans the mounted file at most once.
The CPU uses one step per transferred frame, a scheduling approximation.
A full address advances by two halves and requires even endpoints.
Odd endpoints stop with a diagnostic instead of hanging as described
in M141. Missing, truncated and malformed media have separate checks.
The punched access switch pauses before search. Release resumes it.

**Panel.** [Qt tests](../tests/panel.cpp) drive the keyboard, sign
buttons, release, transfer, step, pause at address, skip, repeat,
overflow stop and indicator clear, timed double erase, printer and
loader. One Qt event loop serializes UI actions and tacts. The 10 ms
timer waits while the printer drains its queue at 640 ms per line.
Headless calls never sleep. The panel title reports the stop cause.
The control display currently shows the containing word for either
half. The reset inhibit approximates retention of the command register.
Initial reset is a deterministic emulator reset and also clears S and R.
The drum editor is a separate debugging interface.

**Programming coverage.** The [program suite](../tests/programs.py)
observes all 32 decoder positions in production CPU traces. Five codes
idle for one tact (K33). Group 31 reads punched and magnetic zones and records magnetic zones. Coverage
means a slot executed at least once. See the [catalogue](../isa/card.md)
and [evidence](isa.md) for individual semantics. Tests exercise nine
programs through both load paths, round-trip a random full drum and
compare 448 cases against Python integer calculations. The [library suite](../library/README.md) also compares the complete [recorded library](../library/magnetic.md)
with its source images and measures 4,096 calls to the original logarithm routine.
The Qt test loads an assembled image and checks the first indexed selection.

[ПФК](../library/pfk.md) runs from both a direct image and a punched
caller with read-only logical magnetic input. [Historical regressions](../examples/historical/README.md)
exercise self-modification, signed zero, indirect addressing and arithmetic.

See the [additional textbook audit](books/audit.md) for open differences in
zero division, odd operands and register state.

**Remaining work.** Physical magnetic tape timing, output punching, power and maintenance
circuitry, the division service selector and complete lamp coverage
remain open. Check T36's ambiguous
memory sign, T164–169's missing p. 149 and the M99/Z8 disagreement on
the initial listing offset before expanding fidelity.
