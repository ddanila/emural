# Ural execution and operator reference

The [scan register](scans.csv) maps T (technical description, volume 2)
and Z (Zhdanyuk) to printed pages. Numbers after letters are **scan
numbers**, starting at one. Machine addresses, instructions and word
dumps are octal. Counts, times, bit indices and fractions are decimal.
[Russian excerpts](transcriptions.md) preserve the readings, including
the switch contradiction. [Audit and regression tests](audit.md) separate
the emulator's behaviour from these requirements.

## What one tact does

The program resides on the magnetic drum (НМБ). Punched tape provides
input, magnetic tape provides backing storage, and the arithmetic unit
(АУ) supplies output for printing or punching (T3, §7.1).

* T5–6, table 7.1. An 18-bit command or short number occupies two
  nine-bit rows, high part first. A full number occupies four rows in
  four zones of 512 rows. The low 12 bits of a command feed the operand
  address block. Bits 13–17 select the operation. T6 excludes bit 18
  from that decode. M129–134 explain indexing via bit 18. See the [instruction notes](isa.md).
* T7–11, table 7.2. The command and operand paths overlap. An operation
  can execute while the next command is being selected. In the table
  the counter passes through 0100, 0101, 0102, 0103, 0104, 0200,
  0201. At 0104 the transfer Е2 redirects selection to 0200, overriding
  the transient 0105. The Ум2 at 0105 is absent from the execution row.
  Multi-tact work holds the counter. A short store takes the high 18 bits
  into the addressed half, including odd addresses.
* T12–15, §7.2, fig. 7.2. At 6000 rpm one revolution takes 10 ms.
  С2048 has four groups of 512 pulses for addressed reads and writes.
  С4 coincides with the gaps used for address changes. С53 drives
  control timing. Pulse widths are about 2.5–3 µs for С2048 and С53,
  8–10 µs for С4. The 53 intervals total 50 × 190 + 2 × 150 + 200
  = 10000 µs. The short intervals are 1→2 and 2→3, the long one
  53→1. С120, С100 and С50 denote derived pulse widths in µs.
* T21–22, §8.2, table 8.1. С50 controls shift and reset. С100 and
  С120 gate writes and transfers. И1 and И2 prepare the unit, И3–И5
  finish the operation. The 190 µs period allows addition across 43
  positions (sign, overflow, 35 fraction and six extra). Дл1–Дл4 and
  Нр1–Нр2 distinguish successive tacts of division and normalization.
* Z15 p. 14 and Z22 fig. 6. At an ordinary stop the 11-bit counter
  (СЧК) addresses the **next** 18-bit command (РГК). The five
  Номер операции lamps show the previous decoder value. Test both
  registers when checking a branch. A correct counter alone can conceal
  an incorrect pending instruction.

## Arithmetic and flags

T19–20, T30, T32–35 and Z13–15. Drum and АУ register R use direct
sign and magnitude (прямой код). A full fraction has 35 magnitude bits
with the point immediately after the sign. A short magnitude occupies
positions 19–35. The accumulator S uses modified ones' complement
(модифицированный обратный код) with end-around carry. For a negative
fraction complement the 35 magnitude bits and prefix 11. The two
leading bits are sign and overflow. Ordinary positive and negative
values have 00 and 11. Positive and negative overflow have 01 and 10.
The operation defines ω. In particular, negative overflow can produce
**both** ω and φ (T37). Zero tests need to account for signed zero.

| Code | Effect and special cases | Evidence |
| --- | --- | --- |
| 01 Сл1, 02 Сл2 | Add memory to S, or clear S then add. 01 can overflow. 02 clears φ. | T30, T32–37 |
| 03 Вч1, 04 Вч2 | Subtract memory, or subtract its magnitude from the magnitude of S. 04 clears φ. | T38–40 |
| 05 Ум1, 06 Ум2 | Accumulate R × memory into S, or replace S with S × memory. 06 clears φ. | T41–43, T45–46 |
| 07 Дл | Divide S by memory. A dividend larger in magnitude than the divisor raises φ. Negative result sets ω. | T46–48, T50–51 |
| 10 Фз | Replace the sign of S with the memory sign. Negative sets ω. | T52 |
| 11 Сд | Logical shift of R including sign, result in S. Count from S bits 19–24, positive left, negative right. Either zero sets ω. The detector has 35 inputs (T98, T158, T208). No rounding. | T52, T54–55, M125, K26 |
| 12 Вд, 13 Фр | Direct-code AND and inclusive OR including sign. All-zero result sets ω. | T55, T58, T60 |
| 14 Ср | Bitwise mismatch including sign (XOR). Any mismatch sets ω. | T60 |
| 15 Нр | Normalize in two tacts. Store the shifted value and put signed count in S and R with unit at bit 19. Right one on overflow (+1), otherwise shift left until normalized. Either zero sets ω. A zero shift returns −0. | T60, T63–65, T164, K28 |
| 16 Пб, 17 Пр | Store S without destroying it. Bit 36 comes from the overflow position, while the sign trigger controls fraction inversion. 17 loads R without changing S. Loading either zero sets ω. | T68–69, T168, T171 |
| 20 Пск | Load the address constant through R into S (T129). Bit 12 supplies sign, magnitude aligned to bit 19. Negative sets ω. | T69 |
| 24 Е4, 25 Нц | 25 complements the count into F. When the remaining offset is nonzero, 24 reduces it by the stride and branches. | K30–31, M132–134 |
| 26 См | Add as in 01 with a new φ event inhibited. | T70, T128, M137–138 |
| 30 Из | Add a signed half to the next command with end-around carry. | M129–131 |
| 31 Гр | Read through the inclusive end. Select punched input with 01 or magnetic input with 02. Record a magnetic zone with 03. See [limits and operation](../library/magnetic.md). | M139–143, K34 |
| 37 Ос | Load S and R as for 02, set ω from sign and stop. | K33 |

T41–43 and T45. Multiplication processes four groups of nine pulses
including the sign, leaving 35 magnitude positions. Retain six extra
bits. With a positive result and high guard bit 1, add a unit at the
last retained place. For a negative result and high guard bit 0,
subtract one there. Restore the extra positions to the sign. In T45
the negative product ends in 110 with guards 010000 before correction,
then 101 with guards 111111.

T46–48 and T50–51. Division first reads and assesses the divisor,
forms the quotient in tacts two and three by shifting and adding or
subtracting according to the remainder, and transfers the rounded
quotient to S in tact four. The extra quotient digit in T51 adds one
to the retained result. The worked example separates incorrect rounding
from incorrect scheduling.

| Scan and printed page | Inputs | Expected S (sign pair and low 35 bits), ω, φ |
| --- | --- | --- |
| T37 p. 36 | S = 11 057513053055, add negative magnitude 357513053057 | 10 077777777776, 1, 1 |
| T39 p. 38 | 252005520055 − 151001250152 | 00 101004247703, 0, 0 |
| T40 p. 39 | magnitude of −050507705050 less magnitude 017170001010 | 00 031317704040, 0, 0 |
| T45 p. 43 | S zero, R negative magnitude 127000000032, multiplier 250000000002 | 11 306717777755, 1, 0 |
| T50–51 pp. 47–48 | (+91/256) ÷ (+7/16) = 13/16 | 00 320000000000, 0, 0 |

## Panel procedures

Use Z23 fig. 1 for locations and Z22 fig. 6 for indications. These
are historical machine descriptions for emulation.

| Control | Observable behaviour | Scan |
| --- | --- | --- |
| Сеть, Накал, Анод-смещение, Контроль напряжений | Left bank for mains, heaters and fans, rectifiers and voltage selection. Up enables toggles. | Z4 |
| Магнитный барабан | Write block and two Стирание buttons. Hold both for 1–1.5 s to clear all cells. | Z4–5 |
| Магнитная лента, Перфолента | Stop on access before transfer. Punched tape motor stays idle. Releasing resumes at zone search. Magnetic write block also prevents erasure. | Z5 |
| Начальный сброс, Начальный пуск | Reset counter and cyclic-operation register. Initial start reads zone 2 and hands control to its first command. | Z5, Z19 |
| Остановка, Пуск | Pause and continue. The manual excepts group operations from the ordinary resume guarantee. | Z5 |
| Однотактный режим | One tact per press. Service selector allows one press or four for division, one or two for normalization. Split normalization gives a wrong result. Group operations unavailable. | Z5–6 |
| Пропуск такта, Многократная выдача, Блокировка сброса регистра команд | Clear РГК to skip, freeze the counter to repeat, inhibit command reset for maintenance. | Z6 |
| Остановка по адресу | Enable plus 11 switches. Stop before executing the selected address, with its instruction loaded. | Z6 |
| Адрес контрольного регистра | 12 switches select the drum contents displayed in the 36-bit control row. | Z12, Z15 |
| Передача управления | Seven keys for 23. See the conflict below. 21 uses ω, 22 transfers unconditionally. | Z6, Z11–12 |
| Блокировка φ, Остановка по φ, Сброс φ | Select overflow response. Reset clears the indication independently of program execution. | Z7–8 |
| Печать программы, Печать восьмеричная — десятичная, Печать содержимого сумматора | Select I or II, number format, or one-shot S output. | Z8–11 |

**Keyboard.** Z12–15, figs. 4–5. Two red operation columns and four
black address columns form a command. И transfers, Вз releases the
keys. Enter 22 2740, transfer and step. СЧК should read 2740 and
РГК should show the contents there. The S keyboard has six white high
and six black low octal columns. Minus is equivalent to adding 4 to
the leading digit for a positive magnitude. И transfers to R and S in
their respective encodings. To replace 03 4206 at 0101, put 04 4206
in the high half, transfer 16 0101 to РГК and step.

**Decimal entry.** Z13 p. 12. For −0.937689432, pack the nine digits
as tetrads, omit the implied last zero bit and prepend the sign.
The derived expression `(1ULL << 35) | (0x937689432ULL >> 1)` yields
keyboard digits 623355045031. These digits encode decimal data.
Converting the fraction numerically to base eight would change it.

**Lamps.** Z15–16 and Z22. Read S (37), R (36), control (36), φ, ω,
decoder, counter and РГК in triads where applicable. Around the clock,
mode indicators cover magnetic write/playback, punched read, result
printing, punching, program I/II, repeat and stop. Stop causes distinguish
power and the two tape accesses. Не выключено warns about maintenance
settings, blocking, both write inhibits and φ blocking.

## Branches and stops

Z7–8, pp. 6–7. Force overflow at 0303 (07 6242). The following cells
are 0304 (22 0320) and 0305 (02 7304).

| Block φ | Stop on φ | Next address and РГК | Run state |
| --- | --- | --- | --- |
| on | either | 0304, 22 0320 | continue normally |
| off | on | 0305, 02 7304 | stop, decoder 00 or 07 |
| off | off | 0305, 02 7304 | continue, skipping 0304 |

The footnote gives 0001 for early machines in the last case. The tests
target the main text. In the blocked case the prose lists 0305 after
0304 even though 0304 is a jump. Only the immediate successor is used.

Z11 p. 10. The rule above the example says an enabled key executes the
successor. The example says key 6 **on** at 0127 (23 0006) skips
0130 (22 0214) and reaches 0131 (37 7422), stopping with the contents
of 7422 in S. Off takes the jump to 0214. Tests use the example.
Smolnikov M119–120 independently confirms the example. Follow enabled
= skip, preserving the contradictory sentence in the transcription.
M121 specifies that 37 loads the operand and stops at the next command.

## Printing

Z8–11, figs. 2–3. For I, set the starting address with 22 K, select I,
octal at both switches, print and rods 1–12, then start. List sequential
addresses and instructions until manual or address stop. For ordinary
punch output select punching and omit the rods. For two commands per
interval select decimal on both and punch full cells with the Z9 loop
`25 n / 02 a₂ / 32 0000 / 24 / 37 0000`, where n = a₂ − a₁ + 4000.

II executes the program. Each address and instruction precedes its
post-execution S line. Figure 3 starts with 1242 200000000000 then
000000000000. For number output the printer receives direct code.
Either octal switch selects 12 octal digits including sign. Decimal
needs both switches, prior binary-to-decimal packing, a separate sign
and nine digits ending in an even digit.

## Initial input

Z16–18, figs. 7–8. The illustrated threading uses emulsion inward and
the marker aligned to the sprocket mark. Якорь tests transport without
reading. Z18–20 describe the following sequence.

1. Stop, clear S and РГК via И, erase the drum and perform initial
   reset. Select any breakpoint, overflow policy, output and transfer keys.
2. Начальный пуск starts the motor and illumination, lights Считывание
   с НПЛ, seeks zone 2 and transfers control to 0002. See the
   [seven loader words and markers](transcriptions.md).
   The subscript 20 denotes about twenty blank zeros between zones.
3. At 0002 execute 31 0011 / 01 0003 / 00 1723. Hold decoder 31.
   Keep the second line in РГК until zone 3 is found, then hold the
   third during input. The counter shows 0004 during transfer.
   The first program word from zone 3 is 37 0000 at 0011.
4. After 0005, the group at 0006 reads zone 4 decimal data with
   31 5724 / 01 0004 / 00 7402. Continue at 0011 and stop.
   Z20 recommends stop on punched access after loading.


## Supplementary evidence for the implementation

M refers to [selected Smolnikov passages](transcriptions.md) checked
against the edition in SHA256SUMS. M99 specifies m−2 when positioning
for a listing whereas Z8 gives 22 K+0. The implemented operator sequence
follows Z8. M100–101 confirm the print pair and direct-code output.
M102–105 cover retention of the counter, keys and drum inspection.

M103 lists the hardware equivalent of 31 0002 / 01 0002 / 00 0010 /
22 0002. M106 gives counter 0001 and command display 00 0002 while
searching for the initial zone. M139–141 describe the group format.
The first address selects full or short transfer, the last is inclusive
and may precede the first across drum wrap. Decimal input requires an
even end address.

T142–151, figures 8.35–8.39. T145 detects equality via negative zero.
T147 gives the sign and 17 fraction positions in tact two, followed
by 18 more in tact three. T149 describes the rounding pulse, sets φ
for equality and clears the register in tact four. T151 describes the
negative-result correction. See the [audit](audit.md) for model limits.
