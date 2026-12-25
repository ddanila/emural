; Yushchenko pp. 232–234, example 7. n=3, N=5
; alpha=0110, beta=0120, gamma=0130, tau=0140
.org 0020
BEGIN 2
clear: CONST 0
-STORE 0143
LOOP clear
BEGIN 4
row: CONST 0
STORE 0100
divide: -LOAD 0125
SUB delta
JNZ column
-STORE 0125
CONST 1
ADD 0100
STORE 0100
JMP divide
column: -MOD 0125
LOAD 0130              ; inferred gamma, blank at l+0020
-MUL 0115
MOD 0100
ADD 0141               ; inferred tau+1, blank at l+0023
MOD 0100
STORE 0141
LOOP row
HALT 0
.org 0101
delta: .half 3
.org 0111
.half 100000
.half 040000
.half 440000
.half 100000
.half 040000
.org 0121
.half 1
.half 3
.half 5
.half 7
.half 11
.org 0131
.half 200000
.half 100000
.half 040000
