; Gulliver Boy (PC Engine CD) English VWF, patched into the text engine bank $6B (card RAM, mapped at $8000;
; on disc raw at 0x25000). Assembled and applied by tools/vwf_patch.py (only the .ORGA ranges are copied).
;
; Text engine (docs/re/README.md "Text engine"): $8563 draws the string at $E000,Y; $85 = next fresh tile
; column, $86 = row, $84 bit4 = "column $85-1 is half filled" (kanji are 12 px wide), $F08A/B = VRAM address of
; that column's top tile. Glyph buffer: $3644 + 2*row (left byte, right byte), rows 0-15; $3664 = shadow plane
; (plane 3). $8A56 allocates a tile pair (top, top+$10) -> $F8/$F9; $8B13 X writes buffer column X (0/1, +$10 =
; bottom half) as a fresh tile; $8B6D X ORs it into the tile; $8A25 points BAT cell (col $85, row $86) at $F8/$F9.
;
; Glyph slots 0-127: English byte b ($A0-$DF, $EB-$FF; tools/en_encode.py) -> slot b & $7F; half-width ASCII
; (old 8 px software font path, replaced) -> slot ASCII, so slots $20-$5F keep ASCII digits/capitals.
; Font, in place of the old half-width font (system chain records 3 and 4):
;   record 3 (128 bytes): header per slot = advance << 4 | first ink row (0 = no ink); 0 = zero width / unused
;   record 4: ink rows of every inked slot in slot order, MSB = left pixel; bit 0 set = last row of the glyph
;             (ink is at most 7 px wide, so bit 0 is free).
; No drop shadow ($83 bit 6; dialogue windows have it off). $3664-$3683 is left alone: $8B13/$8B6D write it as
; plane 3 of every tile, and windows keep it filled (FF = palette 8-15), so clearing it blacks out the text.

.MEMORYMAP
DEFAULTSLOT 0
SLOT 0 $8000 $2000
SLOT 1 $6000 $2000
.ENDME
.ROMBANKMAP
BANKSTOTAL 2
BANKSIZE $2000
BANKS 2
.ENDRO
.EMPTYFILL $00
.BANK 0 SLOT 0

.DEFINE GETREC $8022    ; A = record -> X = data pointer low, Y = high & $1F; banks mapped at $A000-$DFFF
.DEFINE ALLOC  $8A56
.DEFINE WTILE  $8B13
.DEFINE OTILE  $8B6D
.DEFINE BAT    $8A25
.DEFINE BUF    $3644
.DEFINE LASTLO $F08A
.DEFINE LASTHI $F08B
.DEFINE v_idx  $7EF0    ; variables at the start of chunk C
.DEFINE v_hdr  $7EF1
.DEFINE v_cur  $7EF2
.DEFINE v_col  $7EF3
.DEFINE v_row  $7EF4    ; row of that column too (a label on another row can share the column number)

; ---- dispatcher hook: bytes >= $80 (was CMP #$80 / BCC $859F) --------------------------------------------
.ORGA $856D
        jmp hook
        nop

; ---- half-width caller: no INC $85 after the draw (the VWF advances $85 itself) --------------------------
.ORGA $865B
        nop
        nop

; ---- chunk A: $8849-$88E7 (old half-width draw) ----------------------------------------------------------
.ORGA $8849
ascii:  cmp #$0E                ; A = ASCII - $20; '.' is the old font's x (shop "x 1"): draw slot $2A
        bne notdot
        lda #$0A
notdot: clc
        adc #$20
        cmp #$20                ; half-width space: a full 8 px cell, as the old font (menus print one as the
        bne index               ; cursor cell before each item)
        lda #1
index:  sta v_idx              ; A = slot
        lda #3
        jsr GETREC
        stx $FA
        tya
        ora #$A0
        sta $FB
        ldy v_idx
        lda ($FA),y
        bne +
        rts                     ; zero width
+       sta v_hdr
        lda #4
        jsr GETREC
        stx $FC
        tya
        ora #$A0
        sta $FD
        cly                     ; skip the rows of slots 0 .. idx-1
-       cpy v_idx
        beq found
        lda ($FA),y
        and #$0F
        beq next
skip:   jsr getrow              ; until the row with bit 0 (last row of the slot)
        lsr a
        bcc skip
next:   iny
        bra -
found:  cla                     ; pixels already used in column $85-1
        bbr4 $84,+              ; bit 4 survives some position changes (a label after a half-filled name)
        ldx $85
        cpx v_col
        bne kanji
        ldx $86
        cpx v_row
        bne kanji
        lda v_cur               ; still where the last English glyph left it
        bra +
kanji:  ldx v_col               ; $FE: the last glyph was a kanji (hook), its half column
        cpx #$FE
        bne +                   ; else a fresh position: 0
        lda #4
+       sta v_cur
        ldx #$1F                ; clear the glyph buffer only: $3664 is plane 3 of every tile (window fill)
-       stz BUF,x
        dex
        bpl -
        lda v_hdr
        and #$0F
        beq inked
        asl a
        tax
row:    jsr getrow
        pha
        and #$FE
        ldy v_cur
        beq +
-       lsr a
        ror BUF+1,x
        dey
        bne -
+       sta BUF,x
        inx
        inx
        pla
        lsr a
        bcc row
inked:  jmp draw
chunkA_end:                     ; must stay <= $88E8 (checked by vwf_patch.py)

; ---- chunk B: $8AB8-$8B12 (old half-width glyph fetch) ---------------------------------------------------
.ORGA $8AB8
hook:   cmp #$80
        beq dict
        bcc ctrl
        cmp #$A0
        bcc sjis
        cmp #$E0
        bcc +
        cmp #$EB
        bcc sjis
+       sta words.w            ; one glyph = the word at offset 0
        cla
        bra word
dict:   lda $E000,y             ; $80 n: word at offset n of the table (2-byte slots, e.g. window colours)
        iny
word:   phy
        tax
        tma #$20                ; the font lookup maps $A000-$DFFF; the kanji path never did
        pha
        tma #$40
        pha
-       lda words.w,x
        beq +
        phx
        and #$7F
        jsr index
        plx
        inx
        bra -
+       pla
        tam #$40
        pla
        tam #$20
        ply
        jmp $8663               ; same exit as the half-width path
ctrl:   cmp #$64                ; $64 = set position: the half-filled column left by narrow English glyphs is
        bne +                   ; meaningless there, and later codes skip a column for it (shop rows after a
        rmb4 $84                ; price started 8 px right)
+       clc                     ; $859F was reached by BCC: carry clear
        jmp $859F
sjis:   pha
        lda #$FE                ; v_col $FE: a kanji is drawn last (its half column = 4 px, see found)
        sta v_col
        pla
        jmp $8571

getrow: lda ($FC)
        inc $FC
        bne +
        inc $FD
+       rts
chunkB_end:                     ; must stay <= $8B13 (checked by vwf_patch.py)

; ---- chunk C: bank $70 (resident, mapped at $6000), its FF padding $7EEB-$7FFF ----------------------------
.BANK 1 SLOT 1
.ORGA $7EF0
        .db 0, 0, 0, $FF, 0     ; v_idx v_hdr v_cur v_col v_row
draw:   ldx v_cur
        beq newcol              ; X = 0: left halves into a fresh column
        lda LASTLO              ; OR the left halves into the half-filled column
        sta $F8
        lda LASTHI
        sta $F9
        clx
        jsr OTILE
        lda LASTLO
        ora #$10
        sta $F8
        lda LASTHI
        sta $F9
        ldx #$10
        jsr OTILE
        jsr total
        cmp #9
        bcc adv
        ldx #1                  ; spill: right halves into a fresh column
newcol: phx
        jsr ALLOC
        lda $F8
        sta LASTLO
        lda $F9
        sta LASTHI
        plx
        phx
        jsr WTILE
        jsr BAT
        inc $86
        lda LASTLO
        ora #$10
        sta $F8
        lda LASTHI              ; BAT ($8A25) shifts $F9 in place
        sta $F9
        pla
        ora #$10
        tax
        jsr WTILE
        jsr BAT
        dec $86
        inc $85
adv:    jsr total               ; new fill of the last column
        and #7
        sta v_cur
        beq +
        smb4 $84
        lda $85
        sta v_col
        lda $86
        sta v_row
        rts
+       rmb4 $84
        rts

total:  lda v_hdr               ; A = fill + advance
        lsr a
        lsr a
        lsr a
        lsr a
        clc
        adc v_cur
        rts

words:  .db 0, 0                ; offset 0: one-glyph word (hook); dictionary words from offset 2, each
        .dsb 62, 0              ; 00-terminated, filled in by tools/vwf_patch.py (WORDS)
chunkC_end:                     ; must stay <= $8000 (checked by vwf_patch.py)
