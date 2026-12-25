; Yushchenko p. 230, example 4B
.org 0020
CONST 0
MOD c
BEGIN 0
r: MOD phi
-MOD 0
ADD 0
LOOP r
STORE 0103
MOD omega
JMP 0
stop: HALT 0
.org 0100
c: .half 2
phi: .half 0112
.org 0104
omega: .half stop
.org 0110
.half 0161
.half 0133
.half 0154
.org 0133
.half 040000
.org 0154
.half 020000
.org 0161
.half 100000
