# Reconstructed programming block. 0006 holds N, $out holds N1.
.org 20
.entry start
start: CONST 2200; STORE 6
CONST 3765; STORE $slot
CONST 0; BEGIN 11; clear: -STORE 3776; LOOP clear
LOAD =5600; STORE $temp
CONST 1662; STORE $sp
CONST 3755; STORE $depth
read: CONST 0; STORE $left
GROUP 2340
input: .half 010004
.half 2777
CONST 2340; STORE $src
CONST 2200; STORE $out
reset: LOAD =020000; STORE $op
CONST 0; STORE $print; STORE $pred; STORE $masked
next: !get
REG $field; JNZ next
STORE $tag
REG $haltpos; JNZ dispatch
LOAD $field; XOR =21; JNZ maybeaddr
JMP dispatch
maybeaddr: LOAD $field; XOR =17; JNZ plainhalt
CONST 0; STORE $haltpos; JMP dispatch
plainhalt: LOAD =370000; !emit
CONST 0; STORE $haltpos; LOAD =020000; STORE $op
dispatch: LOAD $tag; MOD $field; JMP table
table: switch next binary binary binary binary binary binary binary
switch binary binary binary binary binary dot binary address
switch index prime open close endloop loopstart predicate zone
switch finish branch printing call define loopstart unequal stop
switch integer endloop register native floating fixed bad bad
switch bad bad bad bad bad bad bad bad
switch bad bad bad bad bad bad bad bad
bad: HALT 1

# ЦА. Fetch the next pair, including zeros, without reading ahead.
get: REG $left; JNZ refill
LOAD $left; SUB =1; STORE $left
JNZ low
CONST 4006; REG $buffer; SHIFT; JMP mask
low: LOAD $buffer; JMP mask
refill: LOAD $src; XOR =3000; JNZ available; JMP bad
available: MOD $src; LOAD 0; STORE $buffer
LOAD $src; ADD =1; STORE $src
CONST 2; STORE $left
CONST 4014; REG $buffer; SHIFT
mask: AND =77; STORE $field; return get
pair: !get
CONST 6; REG $field; SHIFT; STORE $high
!get
ADD $high; STORE $addr; return pair

emit: LOAD $src; SUB $out; JNZ bad
LOAD 6; XOR =3700; JNZ space; JMP bad
space: LOAD $word; MOD $out; STORE 0
LOAD $out; ADD =1; STORE $out
LOAD 6; ADD =1; STORE 6
return emit

binary: CONST 14; REG $field; SHIFT; STORE $op; JMP next
register: LOAD =170000; STORE $op; JMP next
unequal: STORE $masked; LOAD =140000; STORE $op; JMP next
prime: LOAD $rank; ADD =1; STORE $rank; JMP next
integer: LOAD =200000; STORE $op
address: LOAD $out; STORE $first
!pair
LOAD $op; XOR =160000; JNZ ordinary
JMP indirect
ordinary: REG $rank; JNZ operand
decrease: LOAD $rank; SUB =1; AND =7777; STORE $rank
indirect: REG $rank; JNZ operand
LOAD =300000; ADD $addr; !emit
CONST 0; STORE $addr; JMP decrease
operand: LOAD $op; ADD $addr; !emit
JMP next
index: MOD $first; LOAD 0; OR =400000; MOD $first; STORE 0; JMP next

# Store operation and rank on parallel stacks. Use two full cells per level.
open: LOAD $op; MOD $sp; STORE 0
LOAD $rank; MOD $sp; STORE 14
CONST 0; STORE $rank
LOAD $sp; ADD =1; STORE $sp
LOAD $op; XOR =020000; JNZ save
JMP descend
save: LOAD =160000; ADD $temp; !emit
descend: LOAD $temp; ADD =4; STORE $temp
LOAD =020000; STORE $op; JMP next
close: LOAD $temp; SUB =4; STORE $temp
LOAD $sp; SUB =1; STORE $sp
MOD $sp; LOAD 14; STORE $rank
MOD $sp; LOAD 0; STORE $op; XOR =020000; JNZ combine
REG $rank; JNZ next
LOAD =160002; ADD $temp; !emit
JMP pointer
combine: LOAD =160002; ADD $temp; !emit
LOAD =020000; ADD $temp; !emit
REG $rank; JNZ checkstore
JMP pointer
checkstore: LOAD $op; XOR =160000; JNZ simple
pointer: LOAD $temp; ADD =2; STORE $addr
LOAD $op; XOR =160000; JNZ indirect
LOAD $rank; ADD =1; STORE $rank; JMP indirect
simple: LOAD $op; ADD $temp; ADD =2; !emit
JMP next

printing: STORE $print; JMP next
stop: LOAD =370000; STORE $op; LOAD $out; STORE $haltpos; JMP next
dot: REG $print; JNZ checkhalt
LOAD =320000; !emit
checkhalt: JMP reset

# 2000 definitions, 2100 switch addresses. A forward jump always uses R.
predicate: STORE $pred; JMP next
branch: REG $masked; JNZ target
LOAD =127752; !emit
LOAD =167750; !emit
LOAD =200000; !emit
LOAD =147750; !emit
target: !get
MOD $field; LOAD 2000; STORE $dest; REG $dest; JNZ unresolved
JMP jump
unresolved: MOD $field; LOAD 2100; STORE $dest; REG $dest; JNZ allocate
JMP jump
allocate: LOAD $slot; XOR =3777; JNZ reserve; JMP bad
reserve: LOAD $slot; STORE $dest; MOD $field; STORE 2100
ADD =1; STORE $slot
jump: REG $pred; JNZ always
LOAD =210000; JMP transfer
always: LOAD =220000
transfer: ADD $dest; !emit
JMP reset
define: !get
LOAD 6; MOD $field; STORE 2000
MOD $field; LOAD 2100; STORE $dest; REG $dest; JNZ next
LOAD =220000; ADD 6; MOD $dest; STORE 0; JMP next

loopstart: STORE $kind
!get
XOR =2; JNZ single
LOAD =254000; JMP maximum
single: LOAD =250000
maximum: STORE $begin
MOD $level; STORE 1740
bound: !get
REG $field; JNZ bound
XOR =40; JNZ dynamic
!pair
LOAD $begin; ADD $addr; JMP beginloop
dynamic: !get
!pair
LOAD =300000; ADD $addr; !emit
LOAD $begin
beginloop: !emit
LOAD 6; MOD $level; STORE 1760
LOAD $kind; XOR =25; JNZ body
LOAD =607777; !emit
LOAD =160000; ADD $depth; !emit
body:
LOAD $level; ADD =1; STORE $level
LOAD $depth; ADD =1; STORE $depth; JMP next
endloop: LOAD $level; SUB =1; STORE $level
LOAD $depth; SUB =1; STORE $depth
MOD $level; LOAD 1760; ADD =240000; !emit
LOAD $depth; XOR =3755; JNZ restore
JMP next
restore: LOAD $depth; ADD =277777; !emit
MOD $level; LOAD 1737; ADD =3777; !emit
JMP next

call: !get
REG $field; JNZ call
!get
!pair
STORE $arg
!pair
STORE $entry
!pair
LOAD =200004; ADD 6; !emit
LOAD =160000; ADD $addr; !emit
LOAD =020000; ADD $arg; !emit
LOAD =220000; ADD $entry; !emit
JMP next
native: !get
STORE $count
CONST 0; STORE $left
copy: LOAD $src; XOR =3000; JNZ raw; JMP bad
raw: LOAD $src; STORE $first; ADD =1; STORE $src
MOD $first; LOAD 0; !emit

LOAD $count; SUB =1; STORE $count; JNZ next
JMP copy
floating: LOAD =200002; ADD 6; !emit
LOAD =163734; !emit
LOAD =223445; !emit
JMP next
fixed: CONST 0; !emit
JMP next

zone: !record
LOAD input; ADD =1; STORE input
LOAD output; ADD =1; STORE output; JMP read
finish: !record
GROUP 3765
.half 030177
.half 3776
JMP 1402
record: LOAD $out; SUB =1; STORE last
GROUP 2200
output: .half 030001
last: .half 0
return record
.org 1402
HALT 0
JMP 2200
.org 2177
.half 0
