; Smolnikov M262–263, literal. Zone 2 leaves the final jump unloaded.
.org 0002
GROUP 0020
.half 010003
.half 000072
HALT 0              ; resume into the jump
JMP 0020

; Zone 3
.org 0020
GROUP 0100          ; application fragments on punched tape
.half 010004
.half 000761
GROUP 1230
.half 010005
.half 001310
GROUP 7660          ; ПФК and its checker
.half 020011
.half 007776
CONST 0031
JMP 3660
GROUP 6000          ; decimal input routine
.half 020176
.half 006050
CONST 0036
JMP 3700
GROUP 5500          ; packed decimal input
.half 010006
.half 005776
CONST 0052
STORE 3771
BEGIN 4276
again: -CONST 7777  ; save outer loop index
STORE 0017
-LOAD 5776
JMP 2000
MOD 0017
BEGIN 7777          ; restore outer loop
-STORE 5776
LOOP again
GROUP 5320          ; sine
.half 020173
.half 005370
CONST 0061
JMP 3700
GROUP 5364          ; exp(X)/4 reuses the sine trailer
.half 020170
.half 005426
CONST 0066
JMP 3700
GROUP 7710          ; fixed printer and two checksum stops
.half 020177
.half 007772
JMP 3710
