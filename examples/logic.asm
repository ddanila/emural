.org 0020
LOAD @value
AND @mask
OR @one
SIGN @minus
PRINT
CONST 4107
REG @value
SHIFT
PRINT
LOAD @one
NORM @fraction
PRINT
LOAD @fraction
PRINT
FEED
HALT 0
.org 0100
value: .word 400000000200
mask: .word 000000000377
one: .word 000000000001
minus: .word 400000000000
fraction: .word 0
