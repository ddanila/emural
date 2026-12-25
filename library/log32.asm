; Smolnikov, scans 281–282. Relative half addresses, octal.
; Enter with S = X. Caller has stored its return address at 3771.
entry: NORM 7710       ; x, signed exponent p in S
JNZ invalid
DIV scale              ; p / 32
SUB offset             ; (p - 1/2) / 32
MUL @ln2
STORE 7712             ; beta
LOAD 7710
JNZ invalid
MUL half
ADD @center
STORE 7714             ; (x + sqrt(2)/2) / 2
LOAD 7710
MUL half
SUB @center
DIV 7714
STORE 7714             ; u
MUL 7714
STORE 7716             ; u squared
MUL @a3
ADD @a2
MUL 7716
ADD @a1
MUL 7716
ADD @a0
MUL 7714
ADD 7712
MOD 3771
JMP 0000
invalid: HALT 3771
half: .half 200000
offset: .half 004000
scale: .half 000040
ln2: .word 261344137677
center: .word 132404746320
a3: .word 002323625250
a2: .word 003145001642
a1: .word 005252533112
a0: .word 020000000000
; Library parameters, excluded from executable body
mask: .word 363460657777
last: .half 000027
span: .half 000026
checksum: .word 001776403237
