; Smolnikov M259–261. k identifies a three-word input group.
.org 3660
self: STORE saved       ; S holds k+3
CONST 0
BEGIN 4074
sumself: -SUM 7774      ; 3700 through 3774 inclusive, full words
LOOP sumself
STORE @self             ; overwrite the first pair with the checksum
LOAD @self
XOR @check
JNZ badself
MOD saved
JMP 2                   ; k+5
badself: MOD saved
NOP36 7776              ; becomes HALT k+1
MOD saved
.half 217775            ; becomes JMP k
saved: .half 0

form: STORE 2           ; save second k+3
MOD 2
.half 017775            ; LOAD k
STORE 4
CONST 3777
AND 4
STORE 3                 ; destination base
MOD 2
.half 017777            ; LOAD k+2
STORE 4                 ; full checksum address
SUB 3
STORE 10
MOD 4
ADD 7776                ; becomes LOAD of range pair
STORE @6
ADD 3
STORE 6                 ; absolute last target
CONST 0
MOD 10
.half 247776            ; becomes BEGIN over body, masks and range
sum: MOD 4
-BEGIN 7776             ; becomes indexed SUM
LOOP sum
STORE @10
LOAD @10
MOD 4
XOR 0
JNZ bad
JMP valid
bad: MOD 2
NOP36 7776
MOD 2
.half 217775
valid: MOD 7
BEGIN 0                 ; span
LOAD seed
STORE mask
next: CONST 4002        ; negative two
ADD mask
STORE mask              ; step back a full word
MOD 4
mask: ADD 7774          ; becomes LOAD S_i
STORE @10
bit: CONST 1
REG @10
SHIFT
JNZ next                ; M256 expects negative zero here
STORE @10
JNZ patch
LOOP bit
patch: MOD 6
-LOAD 0
SIGN 3764               ; clear index bit for arithmetic
ADD 3
MOD 6
-SIGN 0                 ; restore original index bit
MOD 6
-STORE 0
LOOP bit
MOD 2
JMP 2
seed: ADD 7776
check: .word 544160134033
