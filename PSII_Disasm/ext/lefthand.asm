; =============================================================================
; left_hand_attacks: a strike with the weapon in the left hand is drawn as the
; right hand's mirrored. A character with a one-handed weapon in each hand
; strikes twice (CommandUsed_Attack: the second word of the command slot is the
; hand, 1 the right, 0 the left); the stock game shows the same swing both
; times. Here the left hand's strike takes the mirrored copies of the weapon's
; strike sprites and of the character's battle table (ext/lhmaps.asm, from
; tools/mirrormaps.py). The tables' idle, casting and gun frames are the stock
; ones, so the mirrored table may stay until the character's next strike,
; which sets the body's table again either way.
; =============================================================================
	if left_hand_attacks

; From loc_1F30 in place of move.l (a6)+,$44(a0) / move.w d5,$76(a0).
; a0 = the character's battle object, a6 = the weapon's first mapping set.
LH_StrikeMaps:
	movem.l	d1-d3/a1-a2, -(sp)
	move.l	(a6)+, d0		; the strike's sprites (the art index on top)
	move.w	d5, $76(a0)
	move.w	$36(a0), d1
	lsl.w	#3, d1			; character * 8
	lea	(Battle_CharObjectPtrs).l, a1
	move.l	(a1,d1.w), d2		; the stock table (its tile base on top)
	lea	(char_battle_command_index+2).w, a1
	add.w	d1, d1			; character * 16
	tst.w	(a1,d1.w)
	bne.s	LH_Set			; the right hand
	move.l	d0, d3
	andi.l	#$FFFFFF, d3
	lea	(LH_WeaponMaps).l, a1
-
	move.l	(a1)+, d1
	beq.s	LH_Set			; thrown or a gun: not mirrored
	movea.l	(a1)+, a2
	cmp.l	d1, d3
	bne.s	-
	andi.l	#$FF000000, d0
	move.l	a2, d1
	or.l	d1, d0			; the weapon's mirrored strike
	move.w	$36(a0), d1
	add.w	d1, d1
	add.w	d1, d1
	lea	(LH_BodyMaps).l, a1
	move.l	(a1,d1.w), d1
	andi.l	#$FF000000, d2
	or.l	d1, d2			; the body's mirrored table
LH_Set:
	move.l	d0, $44(a0)
	move.l	d2, 4(a0)
	movem.l	(sp)+, d1-d3/a1-a2
	rts

	include	"ext/lhmaps.asm"

	endif
