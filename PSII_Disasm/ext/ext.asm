; =============================================================================
; The retranslation's engine code. Each part is behind its option in
; ps2.options.asm; the hooks in ps2.asm jump here.
; =============================================================================
	include	"ext/script.asm"
	include	"ext/vwf.asm"
	include	"ext/names.asm"
	include	"ext/wintext.asm"
	include	"ext/longnames.asm"
	include	"ext/techwin.asm"
	include	"ext/partymenu.asm"
	include	"ext/titlemenu.asm"
	include	"ext/options.asm"
	include	"ext/equipscreen.asm"
	include	"ext/shopequip.asm"
	include	"ext/itemshop.asm"
	include	"ext/equipshop.asm"
	include	"ext/teleport.asm"
	include	"ext/damagepopups.asm"
	include	"ext/fieldheal.asm"
	include	"ext/improvement.asm"
	include	"ext/searchencounter.asm"
	include	"ext/battlebox.asm"
	include	"ext/macros.asm"
	include	"ext/lefthand.asm"
	if vwf_windows
	include	"ext/wtstatic.asm"
	endif
