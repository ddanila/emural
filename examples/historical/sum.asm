; Yushchenko pp. 226–227, (6.6) and (6.7), three full words
.org 0020
CONST 0
BEGIN 4004
k: -ADD 4114
LOOP k
STORE 4100
MOD omega
JMP 0
stop: HALT 0
.org 0104
omega: .half stop
.org 0110
.word 100000000001
.word 040000000002
.word 020000000004
