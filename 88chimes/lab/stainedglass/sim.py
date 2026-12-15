"""Physics simulation for stainedglass/ — "watch 1 shard become a cathedral window".

Monumental 8-fold Gothic Brushed-Gold Rose Window blooming ring-by-ring from 1 central golden
sunburst medallion into 128 beveled jewel-crystal stained-glass petals (ruby, sapphire, emerald,
amethyst & 24K gold) -> "CATHEDRAL COMPLETE" -> seamless loop!
Seamless 12.0s @ 60fps (720 frames), seam_err = 0.000000.

    ~/rifeenv/bin/python sim.py <out.npz>
"""
import sys
import numpy as np

FPS = 60
DUR = 12.0
TOTAL = int(round(DUR * FPS))  # 720

T_BLOOM0 = 0.45
T_BLOOM1 = 8.05
T_HOLD_END = 10.25

# Build 129 Gothic Rose Window jewel petals across 5 concentric rings:
# Ring 0: 1 central diamond sunburst (r=0.00)
# Ring 1: 8 inner ruby lancet petals (r=0.38)
# Ring 2: 16 sapphire quatrefoil petals (r=0.72)
# Ring 3: 24 emerald-gold trefoil petals (r=1.08)
# Ring 4: 32 amethyst-ruby Gothic arches (r=1.42)
# Ring 5: 48 outer 24K amber-gold crown medallions (r=1.74)
# Total = 1 + 8 + 16 + 24 + 32 + 48 = 129 petals!
RINGS = [
    (1,  0.00, 0.24, 0.24, 0),  # Gold sunburst center
    (8,  0.38, 0.14, 0.26, 1),  # Deep Ruby
    (16, 0.72, 0.12, 0.24, 2),  # Royal Sapphire
    (24, 1.08, 0.11, 0.23, 3),  # Cathedral Emerald
    (32, 1.42, 0.10, 0.21, 4),  # Imperial Amethyst
    (48, 1.74, 0.085, 0.16, 5), # Sunlit 24K Gold Crown
]

petal_xy = []
petal_ang = []
petal_sz = []
petal_ring = []
petal_t0 = []

for r_idx, (cnt, rad, sx, sy, c_id) in enumerate(RINGS):
    t_ring_base = T_BLOOM0 + (r_idx / 5.5) * (T_BLOOM1 - T_BLOOM0 - 0.55)
    for k in range(cnt):
        ang = 2.0 * np.pi * k / max(1, cnt) + (np.pi / cnt if r_idx % 2 == 1 else 0.0)
        petal_xy.append([rad * np.cos(ang), rad * np.sin(ang)])
        petal_ang.append(ang)
        petal_sz.append([sx, sy])
        petal_ring.append(c_id)
        # Spiral-symmetric ignition around each ring!
        sym_k = (k % max(1, cnt // 8)) / max(1.0, cnt / 8.0) if cnt >= 8 else 0.0
        petal_t0.append(t_ring_base + 0.45 * sym_k)

petal_xy = np.array(petal_xy, np.float32)
petal_ang = np.array(petal_ang, np.float32)
petal_sz = np.array(petal_sz, np.float32)
petal_ring = np.array(petal_ring, np.int32)
petal_t0 = np.array(petal_t0, np.float32)
N_PETALS = len(petal_ring)  # 129

petal_scale = np.zeros((TOTAL, N_PETALS), np.float32)
petal_glow = np.zeros((TOTAL, N_PETALS), np.float32)
sunbeam_ang = np.zeros((TOTAL,), np.float32)
lit_count = np.zeros((TOTAL,), np.int32)
rosette_rot = np.zeros((TOTAL,), np.float32)

for f in range(TOTAL):
    t = f / FPS
    u_all = f / TOTAL
    # Gentle continuous 1/8-turn rotation (exact 8-fold symmetry -> visually identical at frame 0 & 720!)
    rosette_rot[f] = (2.0 * np.pi / 8.0) * u_all
    sunbeam_ang[f] = -0.65 + 1.30 * (0.5 - 0.5 * np.cos(2.0 * np.pi * u_all))

    if t < T_HOLD_END:
        # Bloom outward ring by ring!
        dt = t - petal_t0
        # Center shard (idx 0) always present from frame 0!
        sc = np.clip(dt / 0.42, 0.0, 1.0)
        sc = sc * sc * (3.0 - 2.0 * sc)
        sc[0] = 1.0
        # Flash pulse right on birth + grand cathedral sunlit surge after T_BLOOM1!
        flash = np.where(dt >= 0.0, np.exp(-np.maximum(0.0, dt) / 0.35), 0.0)
        surge = 0.0
        if t >= T_BLOOM1:
            uh = (t - T_BLOOM1) / max(1e-5, T_HOLD_END - T_BLOOM1)
            surge = (1.0 - np.exp(-uh * 6.0)) * (0.85 + 0.15 * np.sin(uh * 4.0 * np.pi))
        gl = np.clip(0.32 * sc + 0.68 * flash + 0.52 * surge, 0.0, 1.0)
        gl[0] = max(gl[0], 0.48 + 0.45 * surge)
        petal_scale[f] = sc
        petal_glow[f] = gl
        lit_count[f] = int(np.sum(sc > 0.25))
    else:
        # Smooth graceful outer-to-inner fold-back to just the 1 center shard for seamless loop!
        u_r = (t - T_HOLD_END) / max(1e-5, DUR - T_HOLD_END)
        # Outer rings close first, inner rings last -> exact return to frame 0!
        ring_delay = (5 - petal_ring) * 0.11
        u_loc = np.clip((u_r - ring_delay) / 0.45, 0.0, 1.0)
        sc = 1.0 - (u_loc * u_loc * (3.0 - 2.0 * u_loc))
        sc[0] = 1.0
        petal_scale[f] = sc
        petal_glow[f] = 0.35 * sc
        petal_glow[f, 0] = 0.48
        lit_count[f] = int(np.sum(sc > 0.25))

seam_err = float(np.max(np.abs(petal_scale[0] - petal_scale[-1])))

np.savez_compressed(
    sys.argv[1],
    fps=np.int32(FPS),
    dur=np.float32(DUR),
    t_bloom0=np.float32(T_BLOOM0),
    t_bloom1=np.float32(T_BLOOM1),
    t_hold_end=np.float32(T_HOLD_END),
    petal_xy=petal_xy,
    petal_ang=petal_ang,
    petal_sz=petal_sz,
    petal_ring=petal_ring,
    petal_scale=petal_scale,
    petal_glow=petal_glow,
    rosette_rot=rosette_rot,
    sunbeam_ang=sunbeam_ang,
    lit_count=lit_count,
)
print(f"wrote {sys.argv[1]}: {TOTAL}f ({DUR:.1f}s) petals={N_PETALS} seam_err={seam_err:.6f}")
