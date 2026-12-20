; Gulliver Boy (PC Engine CD) movie subtitles: sprites in the black band under the HuVideo picture.
; Both players load at $4800-$57FF in bank $69: Arcade Card (sector $102) or Super CD-ROM2 ($202).
;
; Header + 3 free sectors go to Arcade RAM 0-$1FFF or Super CD RAM at $8000, then to VRAM $4000-$4FFF:
;   byte $20 = cue count; $22: per cue start, end (frames, $75/$76), line 0, line 1 (VRAM word address, 0 = none)
;   line: word x0 | count << 8, then one glyph per word; ADV ($4780 + g) = advance; FONT ($4800 + g*16 + r) =
;   row r (0-11) of glyph g, MSB = left pixel.
; Per movie frame (IRQ at $4DC1 or $4D98): at a cue start one line is drawn per frame into buf (12 rows x 32
; columns of 8 px) and uploaded as plane 0 of 16 sprite cells; 8 sprites of 32x16 per line, palette 0 colour 1.

.MEMORYMAP
DEFAULTSLOT 0
SLOT 0 $4000 $2000
.ENDME
.ROMBANKMAP
BANKSTOTAL 1
BANKSIZE $2000
BANKS 1
.ENDRO
.EMPTYFILL $00
.BANK 0 SLOT 0

.DEFINE DATA  $4000
.DEFINE ADV   $4780
.DEFINE FONT  $4800
.DEFINE PAT   $7000     ; line k cell c at PAT + (k*16 + c)*64 words
.DEFINE SATB  $7F00
.DEFINE YLINE 176       ; screen y of the first line (picture ends at 168); a single line sits 8 px lower

; ---- player patches ------------------------------------------------------------------------------------
.IFDEF SUPER_CD
.ORGA $49B2
        .db 4
.ORGA $49BE
        jsr hdr                 ; after CD_READ succeeds, replaces LDA $8010
.ORGA $4D98
        jsr frame
        .db $80, $06            ; BRA $4DA3
.DEFINE STATE $54B6             ; keep clear of the Super CD fade routine through $50D8
.ELSE
.ORGA $49A9
        .db 4                   ; header read: 4 sectors (was 1)
.ORGA $49B0
        jsr hdr                 ; was JSR $5579 (read the header sectors)
.ORGA $4DC1
        jsr frame               ; was BBR1 $6E,$4DCC / RMB1 $6E / JSR $4F98 / JSR $4F0F (moved into frame)
        .db $80, $06            ; BRA $4DCC
.DEFINE STATE $50B6
.ENDIF

; ---- code + data in the zero block ----------------------------------------------------------------------
; variables as constants (labels + 1 would assemble as zero page)
.DEFINE v_st   STATE+$00
.DEFINE v_n    STATE+$01
.DEFINE v_ci   STATE+$02
.DEFINE v_cs   STATE+$03            ; cue: start, end, line 0, line 1 (read together by load)
.DEFINE v_ce   STATE+$05
.DEFINE v_l0   STATE+$07
.DEFINE v_l1   STATE+$09
.DEFINE v_k    STATE+$0B
.DEFINE v_y    STATE+$0C
.DEFINE v_x    STATE+$0E
.DEFINE v_tp   STATE+$10
.DEFINE v_pen  STATE+$12
.DEFINE v_cnt  STATE+$13
.DEFINE v_lp   STATE+$14
.DEFINE v_g    STATE+$16
.DEFINE v_adv  STATE+$17
.DEFINE v_t    STATE+$18
.DEFINE v_q    STATE+$19
.DEFINE v_lo   STATE+$1A
.DEFINE v_cell STATE+$1B
; 384 bytes: rows 0-7 at q*8 + r, rows 8-11 at 256 + q*4 + r - 8. In the zero block $4228-$43C7 of the sector
; loaded at $4000 with the player (disc sector 0x82), also untouched while a movie plays
.DEFINE buf    $4228

.IFDEF SUPER_CD
.ORGA $50DA
hdr:    lda $8020               ; the player already mapped the header bank
        bne +
        lda #$FF
        sta v_st
        lda $8010
        rts
+       php
        sei
        jmp upload
.ORGA $50FD
.ELSE
.ORGA $50B6
        .dsb 28, 0
hdr:    jsr $5579
        lda #$20                ; cue count (byte $20); no subtitles: VRAM untouched (the title movie's logo
        sta $1A02               ; is sprites, its data in VRAM)
        stz $1A03
        stz $1A04
        lda $1A00
        bne +
        lda #$FF
        sta v_st
        rts
+       php
        sei
        tma #$10
        pha
        lda #$40                ; Arcade port 0 at $8000
        tam #$10
        stz $1A02               ; base 0 (the player sets its own address next)
        stz $1A03
        stz $1A04
.ENDIF
upload:
        st0 #0
        st1 #<DATA
        st2 #>DATA
        st0 #2
        tia $8000, $0002.w, $2000
        st0 #0                  ; clear patterns + SATB ($7000-$7FFF)
        st1 #<PAT
        st2 #>PAT
        st0 #2
        ldy #16
        clx
-       st1 #0
        st2 #0
        dex
        bne -
        dey
        bne -
        lda #1                  ; sprite palette 0, colour 1: white
        sta $0402
        sta $0403
        lda #$FF
        sta $0404
        lda #$01
        sta $0405
        lda #<(DATA + $10)
        ldx #>(DATA + $10)
        jsr setr
        lda $0002.w
        bit $0003.w
        sta v_n
        stz v_ci
        ldx #$FF
        cmp #0
        beq +
        jsr load
        ldx #0
+       stx v_st
        st0 #$13                ; SATB DMA from our (empty) table
        st1 #<SATB
        st2 #>SATB
.IFDEF SUPER_CD
        plp
        lda $8010               ; restore the original frame count load
.ELSE
        pla
        tam #$10
        plp
.ENDIF
        rts

; setr: VRAM read address = A/X, data register selected. VDC ports are written $0002.w: a plain $0002 assembles
; as zero page, which is RAM $2002 on the HuC6280
setr:   st0 #1
        sta $0002.w
        stx $0003.w
        st0 #2
        rts

load:   lda v_ci                ; cue v_ci -> v_cs, v_ce, v_l0, v_l1
        asl a
        asl a
        clc
        adc #<(DATA + $11)
        ldx #>(DATA + $11)
        bcc +
        inx
+       jsr setr
        clx
-       lda $0002.w
        sta v_cs,x
        lda $0003.w
        sta v_cs+1,x
        inx
        inx
        cpx #8
        bne -
        rts

frame:  bbr1 $6E, +             ; displaced player code
        rmb1 $6E
.IFDEF SUPER_CD
        jsr $4FB1
        jsr $4EFC
.ELSE
        jsr $4F98
        jsr $4F0F
.ENDIF
+       lda v_st
        bmi done
        beq idle
        cmp #1
        beq second
        lda $75                 ; showing: until the end frame
        cmp v_ce
        lda $76
        sbc v_ce+1
        bcc done
        jsr hide
        inc v_ci
        lda v_ci
        cmp v_n
        bcs over
        jsr load
        stz v_st
done:   rts
over:   lda #$FF
        sta v_st
        rts
idle:   lda $75
        cmp v_cs
        lda $76
        sbc v_cs+1
        bcc done
        lda v_l0
        ldx v_l0+1
        cly
        jsr line
        lda v_l1+1
        bne +
        jsr show
        lda #2
        sta v_st
        rts
+       lda #1
        sta v_st
        rts
second: lda v_l1
        ldx v_l1+1
        ldy #1
        jsr line
        jsr show
        lda #2
        sta v_st
        rts

; show: SATB entries for the drawn lines, then DMA
show:   st0 #0
        st1 #<SATB
        st2 #>SATB
        st0 #2
        lda #<(YLINE + 64 + 8)  ; one line: 8 px lower
        ldx v_l1+1
        beq +
        lda #<(YLINE + 64)
+       cly
        jsr row
        lda v_l1+1
        beq +
        lda #<(YLINE + 64 + 16)
        ldy #1
        jsr row
+       st0 #$13
        st1 #<SATB
        st2 #>SATB
        rts

; row: A = y + 64 (low byte; the high byte is 0 or 1: y + 64 >= 256), Y = line k
row:    sta v_y
        stz v_y+1
        cmp #64                 ; values that wrapped past 255 are small
        bcs +
        inc v_y+1
+       tya
        asl a
        asl a
        asl a
        asl a
        asl a                   ; k * 32 (pattern code of the line's first cell, in 32-word units)
        clc
        adc #<(PAT >> 5)
        sta v_tp
        lda #>(PAT >> 5)
        adc #0
        sta v_tp+1
        lda #32
        sta v_x
        stz v_x+1
        ldx #8
-       lda v_y
        sta $0002.w
        lda v_y+1
        sta $0003.w
        lda v_x
        sta $0002.w
        lda v_x+1
        sta $0003.w
        lda v_tp
        sta $0002.w
        lda v_tp+1
        sta $0003.w
        lda #$80                ; in front of the BG, palette 0
        sta $0002.w
        lda #$01                ; 32 px wide
        sta $0003.w
        lda v_tp
        clc
        adc #4
        sta v_tp
        bcc +
        inc v_tp+1
+       lda v_x
        clc
        adc #32
        sta v_x
        bcc +
        inc v_x+1
+       dex
        bne -
        rts

hide:   st0 #0
        st1 #<SATB
        st2 #>SATB
        st0 #2
        ldx #64
-       st1 #0
        st2 #0
        dex
        bne -
        st0 #$13
        st1 #<SATB
        st2 #>SATB
        rts

; line: A/X = VRAM word address of the line, Y = line k (sprite cells k*16 ..)
line:   sty v_k
        sta v_lp
        stx v_lp+1
        jsr setr
        lda $0002.w               ; x0, glyph count
        ldx $0003.w
        sta v_pen
        stx v_cnt
        inc v_lp
        bne +
        inc v_lp+1
+       clx
-       stz buf,x               ; clear 384 bytes
        stz buf+128,x
        stz buf+256,x
        inx
        bpl -
gl:     lda v_cnt
        bne +
        jmp up
+       lda v_lp                ; glyph g = word at v_lp
        ldx v_lp+1
        jsr setr
        lda $0002.w
        bit $0003.w
        sta v_g
        inc v_lp
        bne +
        inc v_lp+1
+       lda v_g                 ; advance: ADV + g
        clc
        adc #<ADV
        ldx #>ADV
        bcc +
        inx
+       jsr setr
        lda $0002.w
        bit $0003.w
        sta v_adv
        lda v_g                 ; rows: FONT + g*16
        stz v_t
        asl a
        rol v_t
        asl a
        rol v_t
        asl a
        rol v_t
        asl a
        rol v_t
        pha
        lda v_t
        clc
        adc #>FONT
        tax
        pla
        jsr setr
        lda v_pen               ; shift s = pen & 7: enter the unrolled shifts 7 - s pairs late
        and #7
        eor #7
        asl a
        asl a                   ; (7 - s) * 4 bytes
        sta (sh1+1).w
        sta (sh2+1).w
        lda v_pen
        lsr a
        lsr a
        lsr a
        sta v_q                 ; column 0..30
        asl a
        asl a
        asl a
        tax                     ; rows 0-7: buf + q*8 + r
        ldy #8
r1:     lda $0002.w
        bit $0003.w
        and #$FF
        beq n1
        stz v_lo
sh1:    bra s1                  ; offset patched
s1:     lsr a
        ror v_lo
        lsr a
        ror v_lo
        lsr a
        ror v_lo
        lsr a
        ror v_lo
        lsr a
        ror v_lo
        lsr a
        ror v_lo
        lsr a
        ror v_lo
        ora buf,x
        sta buf,x
        lda v_lo
        ora buf+8,x
        sta buf+8,x
n1:     inx
        dey
        bne r1
        lda v_q                 ; rows 8-11: buf+256 + q*4 + r - 8
        asl a
        asl a
        tax
        ldy #4
r2:     lda $0002.w
        bit $0003.w
        and #$FF
        beq n2
        stz v_lo
sh2:    bra s2
s2:     lsr a
        ror v_lo
        lsr a
        ror v_lo
        lsr a
        ror v_lo
        lsr a
        ror v_lo
        lsr a
        ror v_lo
        lsr a
        ror v_lo
        lsr a
        ror v_lo
        ora buf+256,x
        sta buf+256,x
        lda v_lo
        ora buf+260,x
        sta buf+260,x
n2:     inx
        dey
        bne r2
        lda v_pen
        clc
        adc v_adv
        sta v_pen
        dec v_cnt
        jmp gl

; upload buf as plane 0 of cells k*16 .. k*16+15: word r = left column << 8 | right column
up:     lda v_k
        asl a
        asl a
        asl a
        asl a
        sta v_cell
        clx
        cly
uc:     st0 #0                  ; MAWR = PAT + cell * 64
        lda v_cell
        lsr a
        lsr a
        clc
        adc #>PAT
        sta v_t
        lda v_cell
        asl a
        asl a
        asl a
        asl a
        asl a
        asl a
        sta $0002.w
        lda v_t
        sta $0003.w
        st0 #2
        lda #8
        sta v_lo
-       lda buf+8,x
        sta $0002.w
        lda buf,x
        sta $0003.w
        inx
        dec v_lo
        bne -
        txa
        clc
        adc #8
        tax
        lda #4
        sta v_lo
-       lda buf+260,y
        sta $0002.w
        lda buf+256,y
        sta $0003.w
        iny
        dec v_lo
        bne -
        tya
        clc
        adc #4
        tay
        inc v_cell
        lda v_cell
        and #15
        bne uc
        rts
.IFDEF SUPER_CD
code_end:
.ORGA STATE
        .dsb 28, 0
.ENDIF
end:
