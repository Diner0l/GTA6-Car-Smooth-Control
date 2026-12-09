"""GTA6 Car Smooth Control (PS5, game 01.002.001): response curves on steering (left stick X) and throttle (R2)
while the player is in a vehicle.

Hook: 0x8812D39 (vmovlps [rbx+0x38], xmm8; 5 bytes) in the pad update 0x88123B0. Just before it the game has stored
the left stick after its own radial deadzone ([pad+0x38] x, [pad+0x3C] y, floats -1..1) and the triggers after their
deadzones ([pad+0x48] L2, [pad+0x4C] R2, 0..1). The cave does the store, then for pad 0 (0xE463630) while the player
sits in a vehicle:
    x  -> x  * (a  + (1 - a)  * x^2)     steering, a  = linear share (default 0.40)
    r2 -> r2 * (b  + (1 - b)  * r2^2)    throttle, b  = linear share (default 0.35)
Full lock / full throttle stay 1.0; the centre / first part of the travel gets finer.
Measured 2026-12-09: the engine throttle (engine component 0x12, +0x128) equals R2 1:1, so the curve on R2 is the curve
on the throttle.
Vehicle check, plain reads (as GET_VEHICLE_PED_IS_IN): player ped [0xE0DBCB0] -> ped component 0x47 (stride
[0xE0ECE4C], table [0xE0ECE58], comps [0xE0ECE68]) -> flags +0x10: bit5 -> vehicle [c+0x8A8], bit11 -> [c+0x8F8];
the vehicle's entity type byte +0x30 & 0xFE == 2.
State (bss page padding, zero at game start = defaults):
    +0x0 float a (0 = default)   +0x4 u32 off (non-zero: no curves)   +0x8 u32 frames curved
    +0xC float b (0 = default)   +0x10 u32 throttle off (non-zero: steering curve only)
Usage: python smooth.py CAVE STATE [out.bin]"""
import re, struct, sys
from keystone import Ks, KS_ARCH_X86, KS_MODE_64
from capstone import Cs, CS_ARCH_X86, CS_MODE_64

SITE, BACK, PAD0 = 0x8812D39, 0x8812D3E, 0xE463630
fbits = lambda f: struct.unpack('<I', struct.pack('<f', f))[0]


def source(state, a=0.40, b=0.35, throttle=False):
    thr = f"""
        cmp dword ptr [rsi + 0x10], 0
        jne @restore
        mov eax, dword ptr [rsi + 0xC]
        test eax, eax
        jnz @have_b
        mov eax, {fbits(b):#x}
    @have_b:
        lea rcx, [rbx + 0x4c]
        call @curve
    @restore:""" if throttle else '''
    @restore:'''
    return f"""
        vmovlps qword ptr [rbx + 0x38], xmm8
        pushfq
        push rax
        push rcx
        push rdx
        push rsi
        mov rax, {PAD0:#x}
        cmp rbx, rax
        jne @done
        mov rsi, {state:#x}
        cmp dword ptr [rsi + 4], 0
        jne @done
        mov rax, 0xE0DBCB0
        mov rax, qword ptr [rax]
        test rax, rax
        jz @done
        mov ecx, dword ptr [rax + 0x9c]
        mov edx, ecx
        and edx, 0x3E0000
        cmp edx, 0x60000
        jne @done
        and ecx, 0x1FFFF
        mov rdx, 0xE0ECE4C
        imul ecx, dword ptr [rdx]
        add ecx, 0x47
        mov rax, qword ptr [rdx + 0xC]
        test rax, rax
        jz @done
        movzx ecx, word ptr [rax + rcx*2]
        cmp ecx, 0xFFFF
        je @done
        mov rdx, qword ptr [rdx + 0x1C]
        test rdx, rdx
        jz @done
        imul rcx, qword ptr [rdx + 0x478]
        add rcx, qword ptr [rdx + 0x470]
        test rcx, rcx
        jz @done
        mov edx, dword ptr [rcx + 0x10]
        mov rax, qword ptr [rcx + 0x8a8]
        test dl, 0x20
        jnz @gotveh
        mov rax, qword ptr [rcx + 0x8f8]
        bt edx, 11
        jnc @done
    @gotveh:
        test rax, rax
        jz @done
        mov dl, byte ptr [rax + 0x30]
        and dl, 0xFE
        cmp dl, 2
        jne @done
        sub rsp, 64
        vmovdqu ymmword ptr [rsp], ymm14
        vmovdqu ymmword ptr [rsp + 32], ymm15
        mov eax, dword ptr [rsi]
        test eax, eax
        jnz @have_a
        mov eax, {fbits(a):#x}
    @have_a:
        lea rcx, [rbx + 0x38]
        call @curve{thr}
        inc dword ptr [rsi + 8]
        vmovdqu ymm14, ymmword ptr [rsp]
        vmovdqu ymm15, ymmword ptr [rsp + 32]
        add rsp, 64
    @done:
        pop rsi
        pop rdx
        pop rcx
        pop rax
        popfq
        jmp {BACK:#x}
    @curve:
        vmovd xmm15, eax
        mov eax, 0x3F800000
        vmovd xmm14, eax
        vsubss xmm14, xmm14, xmm15
        vmulss xmm14, xmm14, dword ptr [rcx]
        vmulss xmm14, xmm14, dword ptr [rcx]
        vaddss xmm14, xmm14, xmm15
        vmulss xmm14, xmm14, dword ptr [rcx]
        vmovss dword ptr [rcx], xmm14
        ret
    """


def assemble(src, base):
    """Keystone picks long jumps for forward labels; resolve labels to addresses and re-assemble until sizes settle,
    so jumps that fit become short."""
    ks = Ks(KS_ARCH_X86, KS_MODE_64)
    lines = [l.strip() for l in src.strip().splitlines() if l.strip()]
    labels = {}
    for _ in range(6):
        addr, out, new = base, b'', {}
        for l in lines:
            if l.startswith('@') and l.endswith(':'): new[l[:-1]] = addr; continue
            ins = re.sub(r'@\w+', lambda m: hex(labels.get(m.group(0), base)), l)
            enc, _ = ks.asm(ins, addr)
            out += bytes(enc); addr += len(enc)
        if new == labels: return out
        labels = new
    raise RuntimeError('labels did not settle')


def build(cave, state, a=0.40, b=0.35, throttle=False):
    code = assemble(source(state, a, b, throttle), cave)
    hook = b'\xe9' + struct.pack('<i', cave - (SITE + 5))
    return code, hook


def listing(code, cave):
    md = Cs(CS_ARCH_X86, CS_MODE_64)
    ins = list(md.disasm(code, cave))
    assert sum(i.size for i in ins) == len(code), 'disassembly does not cover the code'
    for i in ins: assert 'rip' not in i.op_str, i.op_str
    return ['%09x  %-10s %s' % (i.address, i.mnemonic, i.op_str) for i in ins]


if __name__ == '__main__':
    cave, state = int(sys.argv[1], 16), int(sys.argv[2], 16)
    code, hook = build(cave, state)
    print('\n'.join(listing(code, cave)))
    print('size', len(code), 'end %#x' % (cave + len(code)), 'hook', hook.hex())
    if len(sys.argv) > 3: open(sys.argv[3], 'wb').write(code)
