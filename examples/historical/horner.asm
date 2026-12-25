; Yushchenko p. 229, example 2
.org 0020
CONST 0
MOD c
BEGIN 0
r: MUL x
MOD phi
-ADD 0
LOOP r
STORE 0103
MOD omega
JMP 0
stop: HALT 0
.org 0100
c: .half 2
phi: .half 0112
x: .half 200000
.org 0104
omega: .half stop
.org 0110
.half 100000
.half 040000
.half 020000
