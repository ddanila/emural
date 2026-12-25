; Yushchenko pp. 230–231, example 5, d=2, p=3
.org 0020
MOD c
BEGIN 0
r: MOD phi
LOAD 0
MOD psi
STORE 0
CONST 2
ADD phi
STORE phi
CONST 3
ADD psi
STORE psi
LOOP r
MOD omega
JMP 0
stop: HALT 0
.org 0100
c: .half 2
phi: .half 0110
psi: .half 0120
.org 0104
omega: .half stop
.org 0110
.half 100000
.half 1
.half 440000
.half 2
.half 020000
