.org 0020
CONST 0
BEGIN 4004
sum: -SUM 4104
LOOP sum
STORE @actual
LOAD @actual
XOR @expected
JNZ bad
LOAD @actual
PRINT
HALT 0
bad: HALT @actual
.org 0100
.word 200000000000
.word 200000000000
.word 000000000007
expected: .word 000000000007
actual: .word 0
