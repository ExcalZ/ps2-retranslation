"""Bounded film of left_hand_attacks: Eusis with a Knife in each hand and Nei with a Steel
Bar (claw) in each hand attack a lone enemy for one round; each strikes twice, the
second time with the left hand, which should be the first strike mirrored. Logs each
party object's sprite table pointer (4) and strike sprites ($44) whenever they change,
films every third frame (work/analysis/lefthand/) and tiles the strikes, cropped round
the enemy, into lefthand/strikes.png.

    python work/scripts/lefthand.py [rom]

LOADOUT=id:right,left;...  (item ids in hex; default 0:56,56;1:59,59 - Knife, Steel Bar)
FORMATION=n                (default 9, a lone Whirly; its HP is raised so every strike lands)
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'md'))
import ps2emu  # noqa: E402
from ps2emu import PS2, GAME_SCREEN  # noqa: E402

rom = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'ps2en.bin')
out = os.path.join(ps2emu.ANALYSIS, 'lefthand')
os.makedirs(out, exist_ok=True)
CHARS = 0xFFFFC000            # 64 bytes a character
OBJECTS = 0xFFFFE400          # the party's battle objects, $80 bytes a character
COMMANDS = 0xFFFFCC10         # 16 bytes a character: command, hand, group
ENEMY_HP = 0xFFFFC202
SCREEN_BATTLE = 0x14
FRAMES = 600

loadout = {}
for part in os.environ.get('LOADOUT', '0:56,56;1:59,59').split(';'):
    cid, hands = part.split(':')
    loadout[int(cid)] = [int(h, 16) for h in hands.split(',')]

with PS2(rom) as em:
    ps2emu.boot_to_field(em)
    for cid, (right, left) in loadout.items():
        c = CHARS + 0x40 * cid
        em.write(c + 0x21, bytes([right, left]))
        n = em.byte(c + 0x27)
        inv = bytes(em.read(c + 0x28, n))
        kept = bytes(b for b in inv if not b & 0x80)            # unequip the rest
        items = kept + bytes([right | 0x80, left | 0x80])
        if len(items) > 16:
            raise RuntimeError('inventory full for character %d' % cid)
        em.write(c + 0x27, bytes([len(items)]) + items)
        em.write(c + 0x0E, (60 - cid).to_bytes(2, 'big'))      # agility: Eusis first
        em.write(c + 0x16, (250).to_bytes(2, 'big') * 2)        # luck, dexterity: strikes land
        em.write(c + 2, (400).to_bytes(2, 'big') * 2)           # and survives
    em.write(0xFFFFCB00, int(os.environ.get('FORMATION', 9)).to_bytes(2, 'big'))
    em.write(GAME_SCREEN, bytes([SCREEN_BATTLE]))
    em.frames(330)
    if em.byte(GAME_SCREEN) != SCREEN_BATTLE:
        raise RuntimeError('no battle')
    for k in range(5):
        if em.word(ENEMY_HP + 0x40 * k):
            em.write(ENEMY_HP + 0x40 * k, (999).to_bytes(2, 'big'))

    last = {}
    shots = []
    for n in range(FRAMES):
        if n == 0:
            for cid in range(4):
                em.write(COMMANDS + 16 * cid, bytes([0, 0, 0, 0, 0, 0]))  # attack group 0
            em.pad = ps2emu.BUTTON['C']
        elif n == 2:
            em.pad = 0
        em.step_frame()
        for cid in loadout:
            o = OBJECTS + 0x80 * cid
            state = (em.long(o + 4), em.long(o + 0x44), em.word(COMMANDS + 16 * cid + 2))
            if last.get(cid) != state:
                print('%3d char %d  table %08X  strike %08X  hand %d  anim %X frame %X' % (
                    n, cid, state[0], state[1], state[2], em.word(o + 0x16), em.word(o + 0x24)),
                    flush=True)
                last[cid] = state
        if n % 3 == 0:
            shots.append(em.shot(os.path.join(out, 'f%03d.png' % n)))
        if em.byte(GAME_SCREEN) != SCREEN_BATTLE:
            print('battle over at frame', n)
            break

# the strikes, cropped round the enemy: only the frames with a party sprite over it
import pngread  # noqa: E402
import montage  # noqa: E402
crops = []
for p in shots:
    w, h, px = pngread.read(p)
    x0, x1, y0, y1 = int(w * 0.33), int(w * 0.67), int(h * 0.2), int(h * 0.7)
    crops.append([[px[y][x] for x in range(x0, x1)] for y in range(y0, y1)])
cols, g = 10, 4
cw, ch = len(crops[0][0]), len(crops[0])
rows = (len(crops) + cols - 1) // cols
W, H = cols * cw + (cols - 1) * g, rows * ch + (rows - 1) * g
canvas = [[(40, 40, 40)] * W for _ in range(H)]
for i, im in enumerate(crops):
    ox, oy = (i % cols) * (cw + g), (i // cols) * (ch + g)
    for y in range(ch):
        canvas[oy + y][ox:ox + cw] = im[y]
montage.write_rgb(os.path.join(out, 'strikes.png'), canvas, W, H)
print('wrote', os.path.join(out, 'strikes.png'))
