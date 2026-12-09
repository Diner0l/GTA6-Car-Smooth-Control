"""Builds the XML patch: python mkxml.py [--throttle] [--cave 0x...] [OUT_PREFIX]
Needs keystone-engine and capstone (pip install keystone-engine capstone)."""
import sys
from smooth import build, listing, SITE
args = sys.argv[1:]
throttle = '--throttle' in args
cave = int(args[args.index('--cave') + 1], 16) if '--cave' in args else 0x936A940    # VI-Patch: VA 0x8F6A940 is free
STATE = 0xEBC5F00                                                                       # VA 0xE7C5F00, free bss padding
pre = [a for a in args if not a.startswith('--') and not a.startswith('0x')]
pre = pre[0] if pre else '../PPSA38500_car_smooth_control'
code, hook = build(cave, STATE, throttle=throttle)
listing(code, cave)
name = 'Smooth steering' + (' and throttle' if throttle else '')
note = ("In a vehicle the left stick steers gently around the centre and stronger towards the edge; full lock is unchanged. "
        "On foot nothing changes." + (" R2 throttle gets the same curve." if throttle else ""))
lines = ''.join('      <Line Type="bytes" Address="0x%08x" Value="%s" />\n' % (a, v.hex()) for a, v in ((cave, code), (SITE, hook)))
meta = ('  <Metadata Title="Grand Theft Auto VI" Name="%s" Note="%s" Author="Diner0l" PatchVer="1.0" AppVer="01.002.001" '
        'AppElf="eboot.bin">\n    <PatchList>\n%s    </PatchList>\n  </Metadata>\n') % (name, note, lines)
open(pre + '_block.xml', 'w', encoding='utf-8', newline='\n').write(meta)
open(pre + '.xml', 'w', encoding='utf-8', newline='\n').write(
    '<?xml version="1.0" encoding="utf-8"?>\n<Patch>\n  <TitleID>\n    <ID>PPSA38500</ID>\n  </TitleID>\n' + meta + '</Patch>\n')
print('%s: cave %#x, %d bytes, hook %s' % (name, cave, len(code), hook.hex()))
