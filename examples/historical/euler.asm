; Kitov & Krinitsky pp. 190–191. a=0020, b=4200, c=4130, b'=0120
; Initialize x, y. n = 900 decimal, offset 2n−2.
.org 0021
LOAD @x0
STORE 4132
LOAD @y0
STORE 4134
BEGIN 7406
slope: LOAD 4132
MUL 4132
REG 4134
MAC 4134
STORE 4136
LOAD @scale
DIV 4136
ADD 4132
STORE 4136
ret1: .half 0
advance: LOAD 4134
REG @step
MAC 4136
STORE 4140
ret2: .half 0
LOAD 4132
ADD @dx
STORE 4132
LOAD 4134
STORE 4142
LOAD 4136
STORE 4144
LOAD 4140
STORE 4134
LOAD link1
STORE ret1
JMP slope
correct: LOAD @half
MUL 4136
REG @half
MAC 4144
STORE 4136
LOAD 4142
STORE 4134
LOAD link2
STORE ret2
JMP advance
save: LOAD 0
STORE ret1
STORE ret2
LOAD 4140
STORE 4134
-STORE 7610
LOOP slope
HALT 0                 ; harness replaces omitted output
.org 0121
link1: JMP correct
link2: JMP save
.org 0166
dx: .word 000024365605
scale: .word 000005000000
step: .word 002436560510
half: .word 200000000000
x0: .word 004000000000
y0: .word 004000000000
