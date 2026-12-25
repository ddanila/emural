# Worked exercise results

Verified substitute datasets. Addresses in decoded output include the full-word flag and are decimal. The [runner](../../../tools/era_exercises.py) produces the octal listings and individual replay decks. Each row counts the magnetic reload, including the bootstrap. E08 replays the seven named alternatives.

| Exercise and input | Variant | Peak halves | Instructions | Tacts |
|---|---|---:|---:|---:|
| [E01](E01/default.json) | standard | 468 | 465 | 2561 |
| [E01](E01/default.json) | switch | 485 | 481 | 2594 |
| [E02](E02/default.json) | standard | 484 | 7155 | 9279 |
| [E02](E02/default.json) | increment | 483 | 7138 | 9261 |
| [E03](E03/default.json) | standard | 491 | 7246 | 9377 |
| [E03](E03/default.json) | decrement | 494 | 7285 | 9419 |
| [E04](E04/default.json) | standard | 488 | 2108 | 4213 |
| [E04](E04/default.json) | fixator | 487 | 2102 | 4206 |
| [E05](E05/default.json) | standard | 469 | 993 | 3073 |
| [E05](E05/default.json) | offset | 471 | 1005 | 3087 |
| [E06](E06/default.json) | standard | 493 | 2749 | 4861 |
| [E06](E06/default.json) | loop | 495 | 2732 | 4846 |
| [E07](E07/default.json) | standard | 477 | 720 | 2805 |
| [E07](E07/default.json) | fixator | 476 | 714 | 2798 |
| [E08](E01/default.json) | E01 | 485 | 481 | 2594 |
| [E08](E02/default.json) | E02 | 483 | 7138 | 9261 |
| [E08](E03/default.json) | E03 | 494 | 7285 | 9419 |
| [E08](E04/default.json) | E04 | 487 | 2102 | 4206 |
| [E08](E05/default.json) | E05 | 471 | 1005 | 3087 |
| [E08](E06/default.json) | E06 | 495 | 2732 | 4846 |
| [E08](E07/default.json) | E07 | 476 | 714 | 2798 |
| [E09](E09/default.json) | standard | 527 | 7075 | 9313 |
| [E10](E10/default.json) | standard | 172 | 456 | 2574 |
| [E11](E11/default.json) | standard | 123 | 1197 | 3272 |
| [E12](E12/default.json) | standard | 148 | 1906 | 3998 |
| [E13](E13/default.json) | standard | 508 | 48308 | 50869 |
| [E14](E14/default.json) | standard | 523 | 16991 | 19261 |
| [E15](E15/default.json) | standard | 125 | 100 | 2165 |
| [E15](E15/default.json) | minus-prime | 142 | 143 | 2225 |
| [E16](E16/default.json) | standard | 128 | 100 | 2165 |
| [E16](E16/default.json) | minus-prime | 145 | 143 | 2225 |
| [E17](E17/default.json) | standard | 645 | 8422 | 10671 |
| [E17](E17/default.json) | literal | 648 | 8648 | 10900 |
| [E18](E18/default.json) | standard | 180 | 152 | 2256 |
| [E19](E19/default.json) | standard | 454 | 711 | 2793 |
| [E19](E19/default.json) | minus-prime | 471 | 754 | 2853 |
| [E20](E20/default.json) | standard | 220 | 111 | 2260 |
| [E21](E21/default.json) | standard | 599 | 27045 | 29605 |
| [E21](E21/default.json) | print | 593 | 26898 | 29444 |
| [E22](E22/default.json) | standard | 203 | 648 | 2766 |
| [E22](E22/default.json) | minus-prime | 220 | 803 | 2938 |
| [E22](E22/default.json) | literal | 203 | 648 | 2766 |
| [E23](E23/default.json) | standard | 560 | 4032 | 6278 |
| [E23](E23/default.json) | exchange | 541 | 3972 | 6222 |
| [E24](E24/default.json) | standard | 189 | 324 | 2464 |
| [E24](E24/default.json) | minus-prime | 206 | 386 | 2543 |
| [E25](E25/default.json) | standard | 222 | 357 | 2508 |
| [E25](E25/default.json) | minus-prime | 239 | 426 | 2594 |
| [E26](E26/default.json) | standard | 192 | 768 | 2908 |
| [E26](E26/default.json) | minus-prime | 209 | 1035 | 3192 |
| [E27](E27/default.json) | standard | 543 | 3753 | 5961 |
| [E28](E28/default.json) | standard | 532 | 8401 | 10608 |
| [E29](E29/default.json) | standard | 535 | 5757 | 7963 |
| [E30](E30/default.json) | standard | 595 | 5581 | 8418 |
| [E31](E31/default.json) | standard | 543 | 3753 | 5961 |

## Decoded outputs

### E01 · Piecewise evaluation · standard

```json
{"out": [6.125]}
```

### E02 · Tabulate and print · standard

```json
{"printer": [4.5, 3.125, 2.0, 1.5, 1.0, 0.5, 0.0, 0.5, 1.0, 1.5, 2.0, 3.125, 4.5]}
```

### E03 · Tabulate and store · standard

```json
{"out": [4.5, 3.125, 2.0, 1.5, 1.0, 0.5, 0.0, 0.5, 1.0, 1.5, 2.0, 3.125, 4.5]}
```

### E04 · Map over sequence · standard

```json
{"out": [4.5, 2.0, 1.0, 0.0, 0.5, 8.0]}
```

### E05 · Positive sum of squares · standard

```json
{"pos": 20.25}
```

### E06 · Positive and negative square sums · standard

```json
{"pos": 20.25, "neg": 10.0, "difference": 10.25, "product": 202.5}
```

### E07 · First within magnitude bound · standard

```json
{"address": 2214}
```

### E09 · Sequence reductions · standard

```json
{"span": 10.0, "larger": 7.0, "positive": 4, "changes": 2, "lagged": 18.0}
```

### E10 · Parity and bounded product · standard

```json
{"even": 8, "address": 145, "prefix": 0}
```

### E11 · Factorial · standard

```json
{"answer": 479001600}
```

### E12 · Binomial coefficient · standard

```json
{"answer": 792}
```

### E13 · Trigonometric series · standard

```json
{"sinval": 0.6183697953820229, "cosval": 0.7858872525393963, "atanval": 0.5880025811493397, "printer": [0.04938271502032876, 0.001097393651434686, 1.1612630999024987e-05, 7.168290627745932e-08, 0.2222222201526165, 0.008230452483985573, 0.0001219326277350774, 9.677192522872247e-07, 4.778860418497288e-09, 0.09876543004065752, 0.026337447576224804, 0.008361094340216368, 0.0028902547928737476, 0.0010510017236811109, 0.00039524850399175193, 0.00015224386515910737, 5.9703475699279807e-05, 2.3741732661619608e-05, 9.546939963911427e-06, 3.874120466207387e-06, 1.5840847780168588e-06, 6.518867294857955e-07, 2.697462271328277e-07, 1.1215255124596979e-07, 4.682463328187225e-08]}
```

### E14 · Joint sine and cosine · standard

```json
{"sinval": 0.6183697916567326, "cosval": 0.7858872525393963, "printer": [0.2222222201526165, 0.008230452483985573, 0.0001219326277350774, 9.677192522872247e-07, 4.778860418497288e-09]}
```

### E15 · Count word occurrences · standard

```json
{"count": 3}
```

### E16 · Replace matching words · standard

```json
{"seq": [4, 0, 34359738368, 4, 68719476735, 4]}
```

### E17 · Vector statistics · standard

```json
{"difference": -0.4369325637817383, "defined": 1, "cosine": 0.38269189931452274, "best": 4.0, "same": 2, "changes": 2, "total": -1.0}
```

### E17 · Vector statistics · literal

```json
{"difference": -0.4369325637817383, "defined": 1, "cosine": 0.38269189931452274, "best": 4.0, "same": 2, "changes": 2, "total": 7.0}
```

### E18 · Interleave and exchange · standard

```json
{"mixed": [1, 7, 3, 9, 5], "x": [1, 6, 3, 8, 5], "y": [2, 7, 4, 9, 10]}
```

### E19 · Select by matching component · standard

```json
{"sumval": 16.0, "y": [0.0, -2.0, 0.0, 0.0, 0.0]}
```

### E20 · Overlapping group transfer · standard

```json
{"data": [1, 2, 1, 2, 3, 4]}
```

### E21 · Pair products and rational functions · standard

```json
{"total": -5.0, "positive": 14.0, "same": 6, "triangle": 3.0, "lower": 0.0, "ordinarymask": [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1], "ordinary": [0.23529411759227514, 0.0, 0.2999999988824129, -0.3999999985098839, 0.5, -0.5, 0.0, -0.4615384601056576, 0.5, -0.3999999985098839, 0.3999999985098839, 0.0, 0.0, 0.0, 0.0], "shiftedmask": [1, 1, 1, 1, 1, 1], "shifted": [-0.3999999985098839, 0.5, -0.5, -0.3999999985098839, 0.3999999985098839, 0.0]}
```

### E21 · Pair products and rational functions · print

```json
{"total": -5.0, "positive": 14.0, "same": 6, "triangle": 3.0, "lower": 0.0, "ordinarymask": [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1], "shiftedmask": [1, 1, 1, 1, 1, 1], "printer": [0.23529411759227514, 0.0, 0.2999999988824129, -0.3999999985098839, 0.5, -0.5, 0.0, -0.4615384601056576, 0.5, -0.3999999985098839, 0.3999999985098839, 0.0, 0.0, 0.0, 0.0, -0.3999999985098839, 0.5, -0.5, -0.3999999985098839, 0.3999999985098839, 0.0]}
```

### E22 · Cross-sequence word matching · standard

```json
{"first": 2196, "second": 2194, "present": 4, "best": 3, "winner": 2198, "matches": [2212, 2216]}
```

### E22 · Cross-sequence word matching · literal

```json
{"first": 2196, "second": 2196, "present": 4, "best": 3, "winner": 2198, "matches": [2212, 2216]}
```

### E23 · Matrix operations · standard

```json
{"column": 1, "best": 10.0, "traceval": 0.0, "positive": 5.0, "transpose": [1.0, 4.0, 5.0, -2.0, 0.0, 1.0, 3.0, 2.0, -1.0]}
```

### E24 · First column search · standard

```json
{"address": 2198}
```

### E25 · Matrix substitution · standard

```json
{"count": 3, "rowids": [1, 2, 3], "colids": [3, 3, 3], "mat": [8, 1, 9, 2, 2, 9, 7, 4, 9]}
```

### E26 · Column with most repetitions · standard

```json
{"column": 3, "best": 3, "modeval": 3}
```

### E27 · Packed symmetric reductions · standard

```json
{"column": 2, "best": 6.0, "traceval": 7.0, "positive": 3.0}
```

### E28 · Matrix square · standard

```json
{"out": [8.0, 1.0, -4.0, 14.0, -6.0, 10.0, 4.0, -11.0, 18.0]}
```

### E29 · Symmetric matrix square · standard

```json
{"out": [5.0, 5.0, 2.0, 14.0, -5.0, 18.0]}
```

### E30 · Symmetric determinant · standard

```json
{"det": -22.99999976158142, "printer": [2.0, -2.5, 4.599999964237213]}
```

### E31 · Maximum absolute column sum · standard

```json
{"column": 2, "best": 6.0, "traceval": 7.0, "positive": 3.0}
```
