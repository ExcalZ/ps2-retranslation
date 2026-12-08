; =============================================================================
; left_hand_attacks: a strike with the weapon in the left hand is drawn as the
; right hand's mirrored. A character with a one-handed weapon in each hand
; strikes twice (CommandUsed_Attack: the second word of the command slot is the
; hand, 1 the right, 0 the left); the stock game shows the same swing both
; times. Here the left hand's strike takes the mirrored copies of the weapon's
; strike sprites and of the character's battle table (ext/lhmaps.asm, from
; tools/mirrormaps.py): a held weapon's streak and the attack frames, or a
; slicer's flight (its path is drawn into its frames) and the casting frame
; Amia throws from. The stock table is put back when the action ends, so a
; technique cast afterwards has the stock casting frame.
;
; swing_streak_fix: Huey and Kainz (one battle art) wind up over the other
; shoulder from the rest, but the stock game gives every character the same
; streak, which runs against their swing. Their streak is the mirrored one on
; the right hand's strike, and so the stock one on the left hand's. Likewise
; the slicer's stock flight leaves from beside Amia's head on the side away
; from her raised arm: it is flagged in LH_WeaponMaps, and its flight is the
; mirrored one on the right hand's throw.
; =============================================================================
	if swing_streak_fix
	if left_hand_attacks==0
	error "swing_streak_fix needs left_hand_attacks"
	endif
	endif

	if left_hand_attacks

; From loc_1F30 in place of move.l (a6)+,$44(a0) / move.w d5,$76(a0).
; a0 = the character's battle object, a6 = the weapon's first mapping set.
LH_StrikeMaps:
	movem.l	d1-d4/a1, -(sp)
	move.l	(a6)+, d0		; the strike's sprites (the art index on top)
	move.w	d5, $76(a0)
	move.w	$36(a0), d1
	lea	(LH_StreakSide).l, a1
	moveq	#0, d4
	move.b	(a1,d1.w), d4		; 1: the character's streak runs the other way
	lsl.w	#3, d1			; character * 8
	lea	(Battle_CharObjectPtrs).l, a1
	move.l	(a1,d1.w), d2		; the stock table (its tile base on top)
	lea	(char_battle_command_index+2).w, a1
	add.w	d1, d1			; character * 16
	moveq	#0, d3
	tst.w	(a1,d1.w)
	bne.s	+			; the right hand
	moveq	#1, d3			; the left hand
+
	eor.b	d3, d4			; d4: the streak mirrored
	move.l	d0, d1
	andi.l	#$FFFFFF, d1
	lea	(LH_WeaponMaps).l, a1
-
	tst.l	(a1)
	beq.s	LH_Set			; not listed (a gun): as stock
	cmp.l	(a1)+, d1
	beq.s	+
	addq.w	#6, a1
	bra.s	-
+
	move.w	4(a1), d1		; 1: the weapon's own sprites run against the hand
	eor.b	d1, d4
	tst.b	d4
	beq.s	+
	andi.l	#$FF000000, d0
	or.l	(a1), d0		; the weapon's mirrored strike
+
	tst.b	d3
	beq.s	LH_Set
	move.w	$36(a0), d1
	add.w	d1, d1
	add.w	d1, d1
	lea	(LH_BodyMaps).l, a1
	andi.l	#$FF000000, d2
	or.l	(a1,d1.w), d2		; the body's mirrored table
LH_Set:
	move.l	d0, $44(a0)
	move.l	d2, 4(a0)
	movem.l	(sp)+, d1-d4/a1
	rts

; From loc_26CC in place of move.w #$128,$E(a0): the character's action is over.
LH_EndAction:
	move.w	#$128, $E(a0)
	move.l	a1, -(sp)
	move.w	d0, -(sp)
	move.w	$36(a0), d0
	lsl.w	#3, d0
	lea	(Battle_CharObjectPtrs).l, a1
	move.l	(a1,d0.w), 4(a0)	; the stock table, its tile base on top
	move.w	(sp)+, d0
	movea.l	(sp)+, a1
	rts

; Per character (Battle_CharObjectPtrs order): 1 where the stock streak runs
; against the swing.
LH_StreakSide:
	if swing_streak_fix
	dc.b	0, 0, 0, 0, 1, 0, 1, 0	; Huey and Kainz
	else
	dc.b	0, 0, 0, 0, 0, 0, 0, 0
	endif

	include	"ext/lhmaps.asm"

	endif
