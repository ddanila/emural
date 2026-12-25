; Yushchenko p. 231, example 6
.org 0020
MOD c
BEGIN 0
r: MOD phi
-MOD 0
LOAD 0
MOD psi
-MOD 0
STORE 0
LOOP r
MOD omega
JMP 0
stop: HALT 0
.org 0100
c: .half 2
phi: .half 0112
psi: .half 0122
.org 0104
omega: .half stop
.org 0110
.half 0161
.half 0133
.half 0154
.org 0120
.half 0151
.half 0165
.half 0132
.org 0133
.half 440000
.org 0154
.half 020000
.org 0161
.half 100000
