# GTA6 Car Smooth Control

**Smooth steering for GTA VI on PS5.** The left stick steers gently around the centre and harder towards the edge. You can take corners smoothly, and a small touch no longer throws the car sideways. Full lock stays the same. On foot nothing changes.

This is an XML patch in the [VI-Patch](https://github.com/ZiZc3/VI-Patch) format. You don't need a PC, a payload or a menu while you play.

![Demo: the same corner and the same 29% stick tilt, first with the patch, then stock](media/demo.gif)

The same corner with the stick held at the same 29%. With the patch on, the car steers 13%. Stock, it steers 29%. [Full-quality video (MP4, 1080p60)](https://github.com/Diner0l/GTA6-Car-Smooth-Control/releases/download/v1.0.0/GTA6_Car_Smooth_Control_demo.mp4)

| Stick tilt | Steering, stock | Steering, with the patch |
|---|---|---|
| 10% | 10% | 4% |
| 30% | 30% | 14% |
| 50% | 50% | 28% |
| 70% | 70% | 49% |
| 100% | 100% | 100% |

The curve is `x · (0.4 + 0.6 · x²)`. The patch applies it after the game's own stick deadzone, and only while you are in a vehicle.

## Does your car hold a speed at half throttle, then suddenly shoot off?

That isn't the throttle curve. It's the game's **Adaptive Speed Limiter**, a PS5-only option that is **on by default**. It holds a "reasonable speed for the road" until you press R2 past the resistance point. Then it lets go and the car jumps.

To turn it off, go to **Settings → Controller → Adaptive Speed Limiter → Off**.

The option is only shown while **Adaptive Triggers Resistance** is on. If you turned resistance off earlier, the limiter is hidden but still active. Turn resistance on, switch the limiter off, then turn resistance off again if you like.

## Requirements

- GTA VI **PPSA38500, game version 01.002.001** only. The addresses are different in other versions.
- A jailbroken PS5 with an XML patch loader, such as ps-patch-system (the loader VI-Patch uses).

## Install

**If you already have a `PPSA38500.xml`:**
1. Paste the whole content of [`PPSA38500_car_smooth_control_block.xml`](PPSA38500_car_smooth_control_block.xml) just before the last line, `</Patch>`.
2. Save, turn on **Smooth steering**, and restart the game.

**If you have no XML yet:** use [`PPSA38500_car_smooth_control.xml`](PPSA38500_car_smooth_control.xml) as your `PPSA38500.xml`. For ps-patch-system the folder is `/data/user/patches/xml_prospero/`.

## Compatibility

- **Works with every VI-Patch patch**, including Gyro aim, which patches the same pad function at a different place. It also works with [GTA6 Remote Engine Start](https://github.com/Diner0l/GTA6-Remote-Engine-Start).
- **Does not work together with** these mods, because they use the same free code space:
  - LPZ Framegen;
  - ViceTuner;
  - rawaim;
  - vice-mod-menu-ps5;
  - GTA VI TR;
  - deFIATer's "No clothing (Nearby NPCs)".
- Code: 312 bytes at `0x936A940`. State: 0x14 bytes at `0xEBC5F00`. Both are in free space that VI-Patch leaves unused (its `src/caves.map`, commit `64766a7`).

## How it works

- **Hook.** A 5-byte jump at `0x8812D39` in the pad update. At this point the game has just stored the left stick, after its own radial deadzone, at `pad + 0x38`.
- **Curve.** For the first pad, the cave makes the same store and then applies the curve to the X value. It does this only while the player is in a vehicle.
- **Vehicle check.** It is plain memory reads, the same way `GET_VEHICLE_PED_IS_IN` checks: player ped, then its vehicle component, then the vehicle.
- **Live tuning.** State `+0` holds the linear share. 0 means the default 0.4. A lower value gives a softer centre.

## Build

```
pip install keystone-engine capstone
cd src
python mkxml.py               # steering only (the release)
python mkxml.py --throttle    # optional: the same curve on R2 too
```

## Credits

- [VI-Patch](https://github.com/ZiZc3/VI-Patch) by ZiZc3 and contributors: the XML patch format, and the shared map of free code space that this patch is placed by.
- ps-patch-system: the XML patch loader.

## License

MIT
