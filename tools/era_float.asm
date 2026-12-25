# МПР. $a and $ae are the virtual accumulator, $r and $re the register.
.org 3445
.entry enter
enter: JMP fetch
.org 500
fetch: LOAD 3734; ADD =1; STORE 3734
MOD 3734; LOAD 0; STORE $ins; REG $ins; JNZ leave
LOAD $ins; AND =400000; JNZ unindexed
-CONST 7777; ADD =3777; STORE $offset
LOAD $ins; AND =377777; SUB $offset; STORE $ins
unindexed: LOAD $ins; AND =770000; XOR =300000; JNZ decode
LOAD $ins; AND =3777; STORE $ptr
MOD $ptr; LOAD 0; STORE $delta
LOAD 3734; ADD =1; STORE 3734
MOD 3734; LOAD 0; ADD $delta; STORE $ins
decode: LOAD $ins; AND =3777; STORE $ptr
CONST 4014; REG $ins; SHIFT; AND =77; STORE $op
XOR =16; JNZ unpack
# Pack the exponent, canonicalizing either exponent zero.
LOAD $ae; AND =77; STORE $exp; REG $exp; JNZ join
LOAD $ae; JNZ minus
JMP join
minus: LOAD $exp; OR =100; STORE $exp
join: CONST 4022; REG $exp; SHIFT; OR @$a
MOD $ptr; STORE @0; JMP fetch
leave: MOD 3734; JMP 1

unpack: MOD $ptr; LOAD @0; STORE @$packed
AND @mant; STORE @$b
CONST 22; REG @$packed; SHIFT; AND =177; STORE $exp; AND =77; STORE $be
LOAD $exp; AND =100; JNZ dispatch
CONST 0; SUB $be; STORE $be
dispatch: MOD $op; JMP table
table: switch error plus take subtract difference accumulate product quotient
switch error error error error error error error regload
error: HALT 1
regload: LOAD @$b; STORE @$r
LOAD $be; STORE $re; JMP fetch
take: LOAD @$b; STORE @$a
LOAD $be; STORE $ae; JMP fetch

product: LOAD $ae; ADD $be; STORE $ae
LOAD @$a; MUL @$b; JMP normalize
quotient: REG @$b; JNZ zero_divisor
LOAD $ae; SUB $be; ADD =1; STORE $ae
!half_a
LOAD @$a; DIV @$b; JMP normalize
zero_divisor: HALT 2
accumulate: LOAD $re; ADD $be; STORE $be
LOAD @$r; MUL @$b; NORM @$b; JNZ fetch
ADD $be; STORE $be; JMP plus
subtract: LOAD @$b; XOR =400000; STORE @$b; JMP plus
difference: LOAD @$a; AND @mag; STORE @$a
LOAD @$b; OR =400000; STORE @$b
plus: REG @$b; JNZ keep
REG @$a; JNZ replace
align: LOAD $ae; SUB $be; STORE $d; REG $d; JNZ sum
LOAD $d; JNZ smaller
!half_b
LOAD $be; ADD =1; STORE $be; JMP align
smaller: !half_a
LOAD $ae; ADD =1; STORE $ae; JMP align
sum: !half_a
!half_b
LOAD $ae; ADD =1; STORE $ae
LOAD @$a; ADD @$b; JMP normalize
keep: LOAD @$a; JMP normalize
replace: LOAD $be; STORE $ae; LOAD @$b
normalize: NORM @$a; JNZ zero
ADD $ae; STORE $ae; DIFF =77; JNZ truncate
range_error: HALT 3
truncate: LOAD @$a; AND @mant; STORE @$a; JMP fetch
zero: CONST 0; STORE @$a; STORE $ae; JMP fetch
half_a: LOAD @$a; AND @mag; STORE @$tmp
CONST 4001; REG @$tmp; SHIFT; SIGN @$a; STORE @$a; return half_a
half_b: LOAD @$b; AND @mag; STORE @$tmp
CONST 4001; REG @$tmp; SHIFT; SIGN @$b; STORE @$b; return half_b
.org 1370
mant: .word 777777777600
mag: .word 377777777777
