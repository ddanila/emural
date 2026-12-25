# Instruction evidence and decisions

The [catalogue](../isa/instructions.json) uses one-based scan IDs bound to
[edition hashes](SHA256SUMS). K is Krinitsky et al., M is Smolnikov,
T is the technical description. Only selected material was reviewed.
The names NOP and Ноп are editorial. K33 calls these codes unused.

* K24–34, table 8.1. K33 is printed p. 259 **before** K34 p. 258.
  The unused row lists 00, 27, 33, 35, 36 and specifies one idle
  tact. 37 performs 02 then stops. K30–32 preserve ω across loop
  control and command modification. K34 distinguishes magnetic input and output from
  punched input. M142 gives the magnetic head selector. All three
  paths are implemented for [logical media](../library/magnetic.md).
* M115–121 give command fields and operation families. M122–124 give
  arithmetic usage examples. M125 specifies bits 19–24 for shifts
  (4107 means right seven), corroborated by K26. M126–128 discuss
  masking, comparison and unrounded normalization. T53, T56–57,
  T59, T61–62 and T66–67 are the sideways worked tables. T65 and
  K28 give the zero case and the transfer of the exponent into S and R.
  The missing figure near T165 still limits pulse-level reconstruction.
* M129–131. Treat a negative modifier as ones’ complement, but the
  following command as an unsigned bit pattern. Subtracting 10 2360
  from −14 4130 yields −04 1550. Indexing −02 6430 by octal 2364
  yields −02 4044. M134 explicitly changes −02 0001 to −01 7770
  when subtracting 0011. The opcode can change. Modification is local
  to the command register and leaves the drum untouched.
* M132–134. The arrows in the diagrams point from 24 to the loop body.
  Only the minus on 02 marks indexing. The one-address example visits
  0100–0111. The two-address form visits pairs starting at 4100.
  M134 warns that an odd stride-two offset never terminates. A loop
  crossing 3777 needs two ranges to avoid opcode corruption.
* M135–137. Save the single counter via −20 7777 and 16, restore
  via 30 and 25 7777 (25 3777 for stride one). M137 prints **25 5542**.
  Its binary sum is **010 101 101 110 100 010**, or **25 5642**.
  Subtracting 2135 from 7777 also gives 5642, whose 12-bit complement
  is 2135, the printed restored counter. Use that result in tests.
* T70, T128, M137–138. Checksum addition uses the 01 path including
  carry through six extra positions, with φ generation inhibited.
  Store then reload before comparison to duplicate the sign.
  M139–141 supply the three-line group format and inclusive endpoints.

The [1959 and 1963 textbook audit](books/audit.md) compares these decisions
with KK and Y, including odd operands and register side effects.

## Register and trace conventions

On 01, 03, 04 and 26 the operand magnitude remains in R. The result
sign reaches the shared sign latch at I5 (T127–129, T133). This affects
a following 05. On 20 the command address travels through R (T98, T129).
For a shift use CONST, REG, SHIFT in that order. On 10 the operand
supplies only its sign, and I3 transfers the magnitude of S into R
(T151–154). For 12–14, T162–163 specify a 36-pulse scan and a final
copy of the logical result into R. Odd short operands meet the low half.
This hardware effect explains Y216 despite the programming restriction
to even operands. These transfer paths take precedence over K26–27.

On 11, I4 leaves the shifted bits in R, then I5 copies to S. The
[35-input detector](../library/pfk.md#the-shift-zero-detector) excludes
the separate sign. Shifts of 36 bits or more leave zero.
For 14 the emulator follows T60's mismatch rule. The tiny
ω relation on K27 is hard to distinguish. For 15, tact one exposes the
normalized S with the PC held. Tact two writes memory and loads the
exponent into S and R. The intermediate values are a tact-level model.
For 01, 03 and 26 the six extra positions persist across successive
additions. T35 and T127 route carry from the sign position to the
lowest of these six. T68, T168 and T171 distinguish the sign trigger
that controls inversion from the overflow bit copied directly into
the stored sign. See [the library checksum checks](../library/README.md).

F holds the complemented 12-bit count, including the stride bit.
The emulator applies 30 before indexing the selected command. A group
continuation, a manual command and a listing bypass automatic indexing.
The model preserves a separate active state since even an all-zero F
can occur inside a nonterminating stride-two loop. See the
[examples](../examples/README.md) for runnable checks.
