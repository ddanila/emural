; Yushchenko p. 229, example 3A
.org 0020
CONST 0
STORE 0103
BEGIN 3
r: -LOAD 0113
JNZ done
ADD 0103
STORE 0103
LOOP r
done: MOD omega
JMP 0
stop: HALT 0
.org 0104
omega: .half stop
.org 0110
.half 100000
.half 040000
.half 420000
.half 010000
