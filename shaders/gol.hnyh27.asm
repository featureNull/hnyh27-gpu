; Conways Game of Life
; M0 = Zahl der lebenden Nachbarn

LDA -1,-1
GT 127,1
LDM 0
ADD
STB 0

LDA 0,-1
GT 127,1
LDM 0
ADD
STB 0

LDA 1,-1
GT 127,1
LDM 0
ADD
STB 0

LDA -1,0
GT 127,1
LDM 0
ADD
STB 0

LDA 1,0
GT 127,1
LDM 0
ADD
STB 0

LDA -1,1
GT 127,1
LDM 0
ADD
STB 0

LDA 0,1
GT 127,1
LDM 0
ADD
STB 0

LDA 1,1
GT 127,1
LDM 0
ADD
STB 0

LDA 0,0
GT 127,1      ; B = c
LDM 0         ; A = n
OR            ; B = n | c
SWP
EQ 3,255      ; lebt = 255, sonst 0
OUT
