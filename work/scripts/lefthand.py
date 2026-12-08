"""Bounded film of left_hand_attacks: party members with the same one-handed weapon in
each hand attack the first enemy group for one round; each strikes twice, the second
time with the left hand, which should be the first strike mirrored. Logs each member's
sprite table pointer (4) and strike sprites ($44) whenever they change, films every
second frame of each strike (work/analysis/lefthand/) and writes, per member, a sheet
pairing the right strike (top row) with the left (bottom row) frame for frame,
cropped round the member: lefthand/pair_<id>.png.

    python work/scripts/lefthand.py [rom]

LOADOUT=id:right,left;...  (character ids, item ids in hex; default 0:56,56;1:59,59 -
                            Eusis with Knives, Nei with Steel Bars); the party is these
                            characters, in this order (four at most)
FORMATION=n                (default 9, a lone Whirly; the enemies' HP is raised so the
                            round runs whole)
CROP=w                     half-width of the crop round the member, px (default 48)
FIRST=n, SPAN=n            the sheet's rows start at the body's first mapping frame n
                            (default 3, the first attack frame) and run n frames (default 52)
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'md'))
import ps2emu  # noqa: E402
from ps2emu import PS2, GAME_SCREEN  # noqa: E402
import pngread  # noqa: E402
import montage  # noqa: E402

rom = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'ps2en.bin')
out = os.path.join(ps2emu.ANALYSIS, 'lefthand')
os.makedirs(out, exist_ok=True)
CHARS = 0xFFFFC000            # 64 bytes a character
OBJECTS = 0xFFFFE400          # the party's battle objects, $80 bytes a character
COMMANDS = 0xFFFFCC10         # 16 bytes a character: command, hand, group
PARTY_COUNT = 0xFFFFC600
PARTY_IDS = 0xFFFFC608
ENEMY_HP = 0xFFFFC202
SCREEN_BATTLE = 0x14
FRAMES = 900                  # the round's bound
STRIKE = 90                   # frames filmed from a strike's start

loadout = {}
for part in os.environ.get('LOADOUT', '0:56,56;1:59,59').split(';'):
    cid, hands = part.split(':')
    loadout[int(cid)] = [int(h, 16) for h in hands.split(',')]
party = list(loadout)
if not 1 <= len(party) <= 4:
    raise SystemExit('one to four characters')
half = int(os.environ.get('CROP', 48))

with PS2(rom) as em:
    ps2emu.boot_to_field(em)
    em.write(PARTY_COUNT, (len(party) - 1).to_bytes(2, 'big'))
    em.write(PARTY_IDS, b''.join(c.to_bytes(2, 'big') for c in party))
    for k, (cid, (right, left)) in enumerate(loadout.items()):
        c = CHARS + 0x40 * cid
        em.write(c + 0x21, bytes([right, left]))
        n = em.byte(c + 0x27)
        if n > 16:
            raise RuntimeError('character %d: inventory count %d' % (cid, n))
        inv = bytes(em.read(c + 0x28, n))
        kept = bytes(b for b in inv if not b & 0x80)            # unequip the rest
        items = kept + bytes([right | 0x80, left | 0x80])
        if len(items) > 16:
            raise RuntimeError('inventory full for character %d' % cid)
        em.write(c + 0x27, bytes([len(items)]) + items)
        em.write(c + 0x0E, (200 - 20 * k).to_bytes(2, 'big'))  # agility: in LOADOUT order
        em.write(c + 0x16, (250).to_bytes(2, 'big') * 2)        # luck, dexterity: strikes land
        em.write(c + 2, (400).to_bytes(2, 'big') * 2)           # and survives
    em.write(0xFFFFCB00, int(os.environ.get('FORMATION', 9)).to_bytes(2, 'big'))
    em.write(GAME_SCREEN, bytes([SCREEN_BATTLE]))
    em.frames(330)
    if em.byte(GAME_SCREEN) != SCREEN_BATTLE:
        raise RuntimeError('no battle')
    for k in range(8):
        if em.word(ENEMY_HP + 0x40 * k):
            em.write(ENEMY_HP + 0x40 * k, (999).to_bytes(2, 'big'))

    last = {}
    starts = {}               # (cid, hand) -> (frame, X on screen)
    shots = {}                # (cid, hand) -> {offset: path}
    for n in range(FRAMES):
        if n == 0:
            for cid in party:
                em.write(COMMANDS + 16 * cid, bytes([0, 0, 0, 0, 0, 0]))  # attack group 0
            em.pad = ps2emu.BUTTON['C']
        elif n == 2:
            em.pad = 0
        em.step_frame()
        for cid in party:
            o = OBJECTS + 0x80 * cid
            hand = em.word(COMMANDS + 16 * cid + 2)
            state = (em.long(o + 4), em.long(o + 0x44), hand)
            if last.get(cid) != state:
                print('%3d char %d  table %08X  strike %08X  hand %d  anim %X  X %X' % (
                    n, cid, state[0], state[1], hand, em.word(o + 0x16), em.word(o + 0xA)),
                    flush=True)
                if state[1] and (not last.get(cid) or last[cid][1] != state[1] or last[cid][2] != hand) \
                        and (cid, hand) not in starts:
                    starts[(cid, hand)] = (n, em.word(o + 0xA) - 128)
                last[cid] = state
        for key, (f0, _) in starts.items():
            off = n - f0
            if 0 <= off < STRIKE and off % 2 == 0:
                path = os.path.join(out, 'c%d_h%d_%03d.png' % (key[0], key[1], off))
                frame = em.word(OBJECTS + 0x80 * key[0] + 0x24)     # the body's mapping frame
                shots.setdefault(key, {})[off] = (em.shot(path), frame)
        if len(starts) == 2 * len(party) and all(n - f0 >= STRIKE for f0, _ in starts.values()):
            print('every strike filmed at frame', n)
            break
        if em.byte(GAME_SCREEN) != SCREEN_BATTLE:
            print('battle over at frame', n)
            break
    else:
        print('bound reached: %d of %d strikes started' % (len(starts), 2 * len(party)))


def crop(path, cx):
    w, h, px = pngread.read(path)
    s = w / 320
    x0 = max(0, int((cx - half) * s))
    x1 = min(w, int((cx + half) * s))
    y0, y1 = int(30 * s), int(170 * s)
    rows = [[px[y][x] for x in range(x0, x1)] for y in range(y0, y1)]
    width = int(2 * half * s)
    return [r + [(0, 0, 0)] * (width - len(r)) for r in rows]


for cid in party:
    if (cid, 1) not in shots or (cid, 0) not in shots:
        print('character %d: %s' % (cid, 'no left strike' if (cid, 1) in shots else 'no strikes'))
        continue
    # each row from the body's first strike frame: 3, the first attack frame (a thrown
    # slicer's body uses 1, its cast frame); the animation steps every 4 frames, so the
    # two strikes' starts differ in phase
    first = {}
    for hand in (1, 0):
        seq = shots[(cid, hand)]
        first[hand] = next((o for o in sorted(seq) if seq[o][1] == int(os.environ.get('FIRST', 3))),
                           min(seq))
    span = min(max(shots[(cid, h)]) - first[h] for h in (1, 0))
    offs = list(range(0, min(span, int(os.environ.get('SPAN', 52))) + 1, 4))
    rows = [[crop(shots[(cid, hand)][first[hand] + o][0], starts[(cid, hand)][1]) for o in offs]
            for hand in (1, 0)]
    cw, ch, g = len(rows[0][0][0]), len(rows[0][0]), 4
    W, H = len(offs) * (cw + g) - g, 2 * ch + g
    canvas = [[(60, 60, 60)] * W for _ in range(H)]
    for r, row in enumerate(rows):
        for i, im in enumerate(row):
            for y in range(ch):
                canvas[r * (ch + g) + y][i * (cw + g):i * (cw + g) + cw] = im[y]
    sheet = os.path.join(out, 'pair_%d.png' % cid)
    montage.write_rgb(sheet, canvas, W, H)
    print('wrote', sheet, 'from offsets', first[1], first[0], 'span', offs[-1])
