# Packed S -> Smolnikov p in S and q at 7774 -> packed S.
.org 1050
entry: STORE @arg
REG @arg
JNZ done
LOAD 3771
STORE save
LOAD 7774
STORE @pair
LOAD @arg
AND @mant
STORE 7774
CONST 22
REG @arg
SHIFT
AND bits
STORE exp
AND signbit
JNZ positive
CONST 0
SUB exp
ADD signbit
STORE exp
positive: CONST back
STORE 3771
LOAD exp
JMP 1200
back: STORE exp
AND low
STORE mag
REG mag
JNZ pack
LOAD exp
JNZ minus
JMP pack
minus: LOAD mag
OR signbit
STORE mag
pack: LOAD 7774
AND @mant
STORE @arg
CONST 4022
REG mag
SHIFT
OR @arg
STORE @arg
LOAD @pair
STORE 7774
LOAD save
STORE 3771
done: LOAD @arg
MOD 3736
JMP 0
.org 1140
arg: .word 0
pair: .word 0
mant: .word 777777777600
bits: .half 177
exp: .half 0
signbit: .half 100
save: .half 0
low: .half 77
mag: .half 0
