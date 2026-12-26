# EMURAL manual audit and regression guide

The [original audit](https://github.com/ddanila/emural/blob/8e10ced/reference/audit.md)
recorded 21 passes and 16 known discrepancies. **All 16 are now ordinary
passing checks.** The [engineering reference](https://github.com/ddanila/ural-1/blob/main/reference/manuals.md) and
[checked readings](https://github.com/ddanila/ural-1/blob/main/reference/transcriptions.md) distinguish source evidence from
implementation decisions. T and Z refer to the [register](https://github.com/ddanila/ural-1/blob/main/reference/scans.csv).
M denotes supplementary Smolnikov scans.

Run `make test` for the CPU, generated loader comparison and headless
bootstrap. Run `make test-qt` for a Qt 6 build and offscreen panel test.
Both work without books or network access.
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

**Programming coverage.** The [research suite](https://github.com/ddanila/ural-1)
checks the published programs against the pinned runner. The Qt regression
loads an indexed image and exercises the timed loader, recording, write
protection and playback. See the [additional textbook audit](https://github.com/ddanila/ural-1/blob/main/reference/books/audit.md).

**Remaining work.** Physical magnetic tape timing, output punching, power and maintenance
circuitry, the division service selector and complete lamp coverage
remain open. Check T36's ambiguous
memory sign, T164–169's missing p. 149 and the M99/Z8 disagreement on
the initial listing offset before expanding fidelity.
