; Editorial zone 5. Move the loop test here from 0055 so the last
; iteration can restore the ПФК words overwritten by the converter.
.org 1230
LOOP 0046
GROUP 7660
.half 020011
.half 007776
CONST 1234
JMP 3660
JMP 0056
