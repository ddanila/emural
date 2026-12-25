# Ural-1 instruction card

Octal opcodes. See the [programmer’s reference](index.html) for flags and sources.

|Op|Russian|Alias|Operand|Tacts|Operation|
|---|---|---|---|---|---|
|00|Ноп|NOP|-|1|Idle for one tact|
|01|Сл1|ADD|cell|1|Add memory to S|
|02|Сл2|LOAD|cell|1|Replace S with memory|
|03|Вч1|SUB|cell|1|Subtract memory from S|
|04|Вч2|DIFF|cell|1|Subtract magnitudes|
|05|Ум1|MAC|cell|1|Add R times memory to S and clear R|
|06|Ум2|MUL|cell|1|Multiply S by memory and clear R|
|07|Дл|DIV|cell|4|Divide S by memory and clear R|
|10|Фз|SIGN|cell|1|Replace S sign with memory sign|
|11|Сд|SHIFT|-|1|Shift R including sign by S bits 19–24 into S|
|12|Вд|AND|cell|1|Intersect direct-code bits|
|13|Фр|OR|cell|1|Combine direct-code bits by inclusive OR|
|14|Ср|XOR|cell|1|Compare direct-code bits including sign|
|15|Нр|NORM|cell|2|Store normalized fraction and return signed exponent|
|16|Пб|STORE|cell|1|Store S without destroying it|
|17|Пр|REG|cell|1|Load R without changing S|
|20|Пск|CONST|constant|1|Load signed constant at bit 19|
|21|Е1|JNZ|address|1|Branch when ω is set|
|22|Е2|JMP|address|1|Branch unconditionally|
|23|Е3|KEY|key|1|Skip successor if selected key is on|
|24|Е4|LOOP|address|1|Branch and decrement when count is nonzero|
|25|Нц|BEGIN|count|1|Initialize loop count and stride|
|26|См|SUM|cell|1|Checksum addition without overflow event|
|27|Ноп27|NOP27|-|1|Idle for one tact|
|30|Из|MOD|half|1|Add signed half to following command|
|31|Гр|GROUP|start|variable|Read punched (01) or magnetic (02) data, or record a magnetic zone (03)|
|32|Пч|PRINT|-|1|Print S|
|33|Ноп33|NOP33|-|1|Idle for one tact|
|34|Ин|FEED|-|1|Advance printer line|
|35|Ноп35|NOP35|-|1|Idle for one tact|
|36|Ноп36|NOP36|-|1|Idle for one tact|
|37|Ос|HALT|cell|1|Load memory into S and R then stop|
