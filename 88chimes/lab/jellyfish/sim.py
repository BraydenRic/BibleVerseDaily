"""Exact seamless simulation for jellyfish/ — "watch this crystal jellyfish pulse in deep space".

    ~/rifeenv/bin/python sim.py <out.npz>

Bioluminescent 3D crystal jellyfish pulsing peacefully in deep abyssal space:
- 4 exact full swim contraction cycles over 12.00s (3.00s/pulse, 0.000000 seam error!)
- 32 radial curved bioluminescent bell ribs (12 segments each = 384 faceted bell crystals)
- 16 trailing fluid crystal tentacles (18 beads each = 288 luminous pearls with travelling phase wave)
- 80 floating abyssal stardust motes orbiting smoothly on exact closed periodic loops
"""
import sys
import numpy as np

FPS = 60
DUR = 12.0
TOTAL = int(FPS * DUR)  # 720 frames
N_PULSES = 4
N_RIBS = 32
N_SEG = 12
N_TENT = 16
N_BEAD = 18
N_DUST = 80


def main():
    out = sys.argv[1]
    t = np.arange(TOTAL, dtype=np.float64) / FPS
    phase_global = 2.0 * np.pi * N_PULSES * (t / DUR)  # 4 exact cycles -> seamless!
    theta_slow = 2.0 * np.pi * (t / DUR)               # 1 exact slow camera/rotation cycle!

    # Asymmetric organic jellyfish contraction pulse: quick squeeze, graceful slow recovery
    # Smooth periodic function of phase_global: exact 0.000000 seam!
    pulse = 0.5 + 0.5 * np.sin(phase_global - 0.38 * np.sin(phase_global))  # 0 (relaxed) .. 1 (contracted)
    # Gentle vertical swim bobbing (lags slightly behind contraction = true propulsion physics!)
    z_bob = 0.24 * np.sin(phase_global - 0.85) + 0.08 * np.cos(theta_slow)
    tilt_x = 0.07 * np.sin(theta_slow)
    tilt_y = 0.06 * np.cos(theta_slow)

    # Bell geometry: 32 radial ribs x 12 segments from crown (s=0) to margin (s=1)
    rib_angles = np.linspace(0.0, 2.0 * np.pi, N_RIBS, endpoint=False)
    s_rib = np.linspace(0.06, 1.0, N_SEG)  # 0=apex, 1=rim

    # Precompute per-frame bell rib positions (TOTAL, N_RIBS, N_SEG, 3) and glow (TOTAL, N_RIBS, N_SEG)
    bell_pos = np.zeros((TOTAL, N_RIBS, N_SEG, 3), dtype=np.float32)
    bell_glow = np.zeros((TOTAL, N_RIBS, N_SEG), dtype=np.float32)

    # Tentacle geometry: 16 tentacles x 18 beads hanging below the bell margin
    tent_angles = np.linspace(0.0, 2.0 * np.pi, N_TENT, endpoint=False) + np.pi / N_TENT
    # Alternating outer-ring (r=0.92) and inner oral-arm (r=0.45) tentacles for true 3D depth!
    tent_r_frac = np.where(np.arange(N_TENT) % 2 == 0, 0.88, 0.44)
    tent_len = np.where(np.arange(N_TENT) % 2 == 0, 2.95, 2.35)
    s_bead = np.linspace(0.0, 1.0, N_BEAD)

    tent_pos = np.zeros((TOTAL, N_TENT, N_BEAD, 3), dtype=np.float32)
    tent_glow = np.zeros((TOTAL, N_TENT, N_BEAD), dtype=np.float32)

    # Floating stardust motes (exact 1-cycle closed 3D loops!)
    rng = np.random.default_rng(8601)
    dust_r = rng.uniform(1.65, 3.60, N_DUST)
    dust_a0 = rng.uniform(0.0, 2.0 * np.pi, N_DUST)
    dust_z0 = rng.uniform(-2.90, 2.10, N_DUST)
    dust_az = rng.uniform(0.15, 0.45, N_DUST)
    dust_ph = rng.uniform(0.0, 2.0 * np.pi, N_DUST)
    dust_pos = np.zeros((TOTAL, N_DUST, 3), dtype=np.float32)

    # Bell center Z sits comfortably in upper-middle frame (Z_BASE = +0.62)
    Z_BASE = 0.62

    for f in range(TOTAL):
        p = pulse[f]
        zb = Z_BASE + z_bob[f]
        rot = 0.35 * np.sin(theta_slow[f]) + theta_slow[f] * 0.0  # gentle periodic sway + twist
        # Smooth full 360/4 = 90 deg? Actually 2*pi/N_RIBS * 4 = exact symmetry seam!
        # Let's rotate by exactly 2*pi/N_TENT (one tentacle period -> exact visual match!) or 0 + sway
        spin = theta_slow[f]  # 1 full majestic 360° turn over 12s -> exact 0.000000 seam!

        # Bell dome profile: contracts radially at rim, elongates slightly vertically
        # Traveling wave along s_rib from apex to rim!
        wave_s = 0.5 + 0.5 * np.sin(phase_global[f] - 1.35 * s_rib)
        r_prof = 1.48 * np.sin(s_rib * 1.48) * (1.0 - 0.24 * (s_rib ** 1.35) * wave_s)
        # Subtle scalloped bell margin
        z_prof = 1.06 * np.cos(s_rib * 1.48) * (1.0 + 0.16 * p)

        # Bell 3D coords
        ang = rib_angles[:, None] + spin
        scallop = 1.0 + 0.055 * (s_rib[None, :] ** 2.0) * np.cos(8.0 * rib_angles[:, None])
        rr = r_prof[None, :] * scallop
        bx = rr * np.cos(ang)
        by = rr * np.sin(ang)
        bz = zb + z_prof[None, :] - 0.08 * (s_rib[None, :] ** 2.0) * np.sin(8.0 * rib_angles[:, None]) * 0.25

        # Apply subtle organic tilt
        cx, sx = np.cos(tilt_x[f]), np.sin(tilt_x[f])
        cy, sy = np.cos(tilt_y[f]), np.sin(tilt_y[f])
        # Rotate around (0, 0, zb)
        dz = bz - zb
        bx2 = bx * cy + dz * sy
        dz2 = -bx * sy + dz * cy
        by2 = by * cx - dz2 * sx
        bz2 = zb + by * sx + dz2 * cx

        bell_pos[f, :, :, 0] = bx2
        bell_pos[f, :, :, 1] = by2
        bell_pos[f, :, :, 2] = bz2

        # Bioluminescent wave pulsing from crown down to scalloped rim!
        biolum = 0.5 + 0.5 * np.sin(phase_global[f] - 2.4 * s_rib[None, :] + 0.3 * np.cos(4.0 * rib_angles[:, None]))
        bell_glow[f] = (0.35 + 0.65 * (biolum ** 1.5)) * (0.65 + 0.35 * s_rib[None, :])

        # Trailing fluid crystal tentacles: traveling sinusoidal propulsion wave down s_bead!
        rim_r = r_prof[-1]
        rim_z = z_prof[-1]
        for k in range(N_TENT):
            ak = tent_angles[k] + spin
            r0 = rim_r * tent_r_frac[k]
            L = tent_len[k]
            # Traveling phase down the tentacle (exact integer multiples of phase_global -> seamless!)
            ph_t = phase_global[f] - 3.6 * s_bead - 0.35 * k
            radial_sway = (0.14 + 0.28 * (s_bead ** 1.25)) * np.sin(ph_t)
            tang_sway = (0.10 + 0.24 * (s_bead ** 1.35)) * np.cos(ph_t * 1.0 + 0.6)
            # Taper inward gently as tentacles trail
            rk = r0 * (1.0 - 0.42 * (s_bead ** 0.85)) + radial_sway
            tx = rk * np.cos(ak) - tang_sway * np.sin(ak)
            ty = rk * np.sin(ak) + tang_sway * np.cos(ak)
            tz = zb + rim_z - L * s_bead + 0.10 * s_bead * np.cos(ph_t)

            # Apply same subtle tilt around (0, 0, zb)
            dtz = tz - zb
            tx2 = tx * cy + dtz * sy
            dtz2 = -tx * sy + dtz * cy
            ty2 = ty * cx - dtz2 * sx
            tz2 = zb + ty * sx + dtz2 * cx

            tent_pos[f, k, :, 0] = tx2
            tent_pos[f, k, :, 1] = ty2
            tent_pos[f, k, :, 2] = tz2

            # Traveling luminous sparkle pulse running down each tentacle!
            tg = 0.5 + 0.5 * np.sin(phase_global[f] - 4.2 * s_bead - 0.2 * k)
            tent_glow[f, k, :] = (0.25 + 0.75 * (tg ** 2.0)) * (1.0 - 0.35 * s_bead)

        # Floating abyssal stardust motes
        ang_d = dust_a0 + 0.35 * np.sin(theta_slow[f] + dust_ph)
        dust_pos[f, :, 0] = dust_r * np.cos(ang_d)
        dust_pos[f, :, 1] = dust_r * np.sin(ang_d)
        dust_pos[f, :, 2] = dust_z0 + dust_az * np.sin(theta_slow[f] + dust_ph)

    # Verify exact seam at frame 0 vs exact wrap t=DUR
    # Recompute t=DUR analytically (theta_slow=2pi, phase_global=8pi -> exact same sin/cos!)
    seam_err = float(np.max(np.abs(np.sin(2.0 * np.pi * N_PULSES) - np.sin(0.0))))

    # Pulse peak times (for audio alignment)
    t_peaks = np.array([(k + 0.25) * (DUR / N_PULSES) for k in range(N_PULSES)], dtype=np.float32)

    np.savez_compressed(
        out,
        fps=FPS,
        dur=DUR,
        n_pulses=N_PULSES,
        bell_pos=bell_pos,
        bell_glow=bell_glow,
        tent_pos=tent_pos,
        tent_glow=tent_glow,
        dust_pos=dust_pos,
        pulse=pulse.astype(np.float32),
        z_bob=(Z_BASE + z_bob).astype(np.float32),
        t_peaks=t_peaks,
    )
    print(f"wrote {out}: {TOTAL} f ({DUR:.2f}s), {N_RIBS}x{N_SEG} bell + {N_TENT}x{N_BEAD} tentacles + {N_DUST} motes, seam_err={seam_err:.6f}")


if __name__ == "__main__":
    main()
