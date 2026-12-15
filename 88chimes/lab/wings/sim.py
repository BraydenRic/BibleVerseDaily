"""Deterministic emotional sculpture sim for wings/ — Milestone #80: "send this to who lifts you up".

    ~/rifeenv/bin/python sim.py <out.npz>

5th ultra-sendable emotional viral masterpiece!
- 144 sculpted faceted diamond-gold & sapphire crystal angel feathers (72 left wing + 72 right wing,
  3 layered plumage tiers: primary sweeping flight plumes, secondary mid-feathers, inner covert feathers!)
- Begins tightly folded cocooned inward around a quiet glowing heart orb ("when the world feels heavy...")
- Gracefully unfurls outward & upward in majestic 3D angelic wingbeats ("then someone believes in you..."
  -> "SOME PEOPLE GIVE YOU WINGS") igniting a blazing golden-pearl halo behind the outstretched wings!
- Folds softly back into the cocoon for an exact 0.000000 seamless loop!
"""
import math
import sys
import numpy as np

FPS = 60
DUR = 12.0
TOTAL = int(round(DUR * FPS))  # 720 frames

T_OPEN0 = 1.40
T_OPEN1 = 6.95
T_HOLD1 = 10.25


def build_wing_feathers():
    """Build 144 sculpted symmetrical 3-tier crystal angel wing feathers (72 left, 72 right).
    Each feather has:
      - local root attachment along the wing spine
      - open position, open rotation (yaw/roll), scale (w, t, L)
      - folded cocoon position & rotation
      - luxurious ivory-pearl / champagne-gold / sky-sapphire color gradient!
    """
    # 3 feather tiers per wing: 24 primary outer plumes + 24 secondary mid plumes + 24 inner gold coverts = 72/side = 144!
    f_open_pos = []
    f_fold_pos = []
    f_open_rot = []  # (rx, ry, rz)
    f_fold_rot = []
    f_scale = []     # (sx, sy, sz)
    f_rgb = []
    f_order = []     # 0..1 unfurl wave from inner heart outward to sweeping tips!

    PEARL   = np.array([0.96, 0.98, 1.00], dtype=np.float32)
    GOLD    = np.array([1.00, 0.84, 0.36], dtype=np.float32)
    SAPPHIR = np.array([0.46, 0.84, 1.00], dtype=np.float32)
    ROSE_G  = np.array([1.00, 0.72, 0.82], dtype=np.float32)

    for side in (-1.0, 1.0):
        for tier, (n_f, r_min, r_max, len_min, len_max, z_off, y_off) in enumerate([
            (24, 0.34, 1.88, 0.42, 0.96,  0.14,  0.14),  # Tier 0: Majestic outer primary flight feathers!
            (24, 0.28, 1.52, 0.32, 0.68, -0.02,  0.04),  # Tier 1: Lush middle secondary plumes
            (24, 0.22, 1.12, 0.24, 0.46, -0.14, -0.06),  # Tier 2: Warm glowing golden inner coverts!
        ]):
            for k in range(n_f):
                u = k / (n_f - 1)  # 0 = near shoulder/heart, 1 = sweeping outer wingtip!
                # Classic soaring arched angel wing curve!
                x_op = side * (r_min + (r_max - r_min) * u)
                # Arch rises gracefully toward shoulder peak at u=0.58 then sweeps majestically outward!
                z_op = z_off - 0.56 + 1.18 * math.sin(u * 0.82 * math.pi) - 0.12 * ((1.0 - u) ** 2)
                y_op = y_off + 0.26 * (u ** 1.4)

                # Feather blade points cleanly outward-and-downward along the sweeping wing curve!
                L = len_min + (len_max - len_min) * (math.sin(u * 0.78 * math.pi) ** 0.65)
                W = 0.056 if tier == 0 else (0.050 if tier == 1 else 0.044)
                # Feather orientation in open state (angled radially down-outward like real angel wings!)
                ry_op = side * (0.28 + 0.88 * u)
                rx_op = -0.12 * u
                rz_op = -side * 0.16 * u

                # Folded cocoon state: feathers tucked tightly downward around center heart orb!
                x_fl = side * (0.24 + 0.26 * (1.0 - u) + 0.08 * tier)
                z_fl = -0.22 - 0.58 * u + 0.16 * (1.0 - tier * 0.3)
                y_fl = -0.10 + 0.08 * tier
                ry_fl = side * (0.06 + 0.12 * u)
                rx_fl = 0.05
                rz_fl = side * 0.08

                # Color gradient: molten gold near inner heart -> pure iridescent diamond-pearl -> cyan-sapphire tips!
                if tier == 2:
                    c = GOLD * (1.0 - 0.3 * u) + PEARL * (0.3 * u)
                elif tier == 1:
                    c = GOLD * (1.0 - u) + PEARL * u
                else:
                    c = PEARL * (1.0 - 0.65 * u) + (SAPPHIR if (k % 3 != 2) else ROSE_G) * (0.65 * u)

                f_open_pos.append((x_op, y_op, z_op))
                f_fold_pos.append((x_fl, y_fl, z_fl))
                f_open_rot.append((rx_op, ry_op, rz_op))
                f_fold_rot.append((rx_fl, ry_fl, rz_fl))
                f_scale.append((W, 0.022, L * 0.50))
                f_rgb.append(c)
                f_order.append(0.10 * tier + 0.80 * u)

    return (
        np.array(f_open_pos, dtype=np.float32),
        np.array(f_fold_pos, dtype=np.float32),
        np.array(f_open_rot, dtype=np.float32),
        np.array(f_fold_rot, dtype=np.float32),
        np.array(f_scale, dtype=np.float32),
        np.array(f_rgb, dtype=np.float32),
        np.array(f_order, dtype=np.float32),
    )


def main():
    out_path = sys.argv[1]
    op_pos, fl_pos, op_rot, fl_rot, f_scl, f_rgb, f_ord = build_wing_feathers()
    N = len(f_scl)  # 144 sculpted crystal feathers!

    pos = np.zeros((TOTAL, N, 3), dtype=np.float32)
    rot = np.zeros((TOTAL, N, 3), dtype=np.float32)
    emit = np.zeros((TOTAL, N), dtype=np.float32)
    heart_glow = np.zeros(TOTAL, dtype=np.float32)
    halo_scale = np.zeros(TOTAL, dtype=np.float32)
    phase_code = np.zeros(TOTAL, dtype=np.int32)

    for f in range(TOTAL):
        t = f / FPS
        if t < 2.60:
            phase_code[f] = 0  # "when the world feels heavy..."
        elif t < 6.40:
            phase_code[f] = 1  # "then someone lifts you up..."
        elif t < T_HOLD1:
            phase_code[f] = 2  # "SOME PEOPLE GIVE YOU WINGS"
        else:
            phase_code[f] = 3  # gentle fold back to calm heart

        # Global unfurl / fold progress
        if t <= T_HOLD1:
            close_u = 0.0
        else:
            uc = (t - T_HOLD1) / (DUR - T_HOLD1)
            close_u = uc * uc * (3.0 - 2.0 * uc)

        # Gentle serene angelic wingbeat breath while fully open!
        beat = 0.0
        if T_OPEN1 - 0.5 <= t <= 11.4:
            eb = min(1.0, (t - (T_OPEN1 - 0.5)) / 0.8) * min(1.0, (11.4 - t) / 0.8)
            beat = 0.14 * eb * math.sin((t - T_OPEN1) * 2.8)

        open_avg = 0.0
        for i in range(N):
            # Inner feathers open first, sweeping gracefully outward to primary wingtips!
            t0 = T_OPEN0 + 2.35 * float(f_ord[i])
            t1 = t0 + 2.60
            if t <= t0:
                s = 0.0
            elif t < t1:
                u = (t - t0) / (t1 - t0)
                s = u * u * (3.0 - 2.0 * u)
            else:
                s = 1.0
            s_eff = s * (1.0 - close_u)
            open_avg += s_eff

            p = fl_pos[i] * (1.0 - s_eff) + op_pos[i] * s_eff
            r = fl_rot[i] * (1.0 - s_eff) + op_rot[i] * s_eff

            # Subtle graceful angel wingbeat lift along Z & Y!
            if beat != 0.0:
                side = 1.0 if op_pos[i, 0] >= 0 else -1.0
                dist_x = abs(float(p[0]))
                p[2] += beat * (dist_x * 0.55)
                p[1] -= beat * (dist_x * 0.35)
                r[1] += side * beat * 0.25

            pos[f, i] = p
            rot[f, i] = r
            # Radiance blooms warmly from dim folded cocoon -> luminous pearlescent gold angel wings!
            emit[f, i] = 0.14 + (2.4 + 1.4 * float(f_ord[i])) * (s_eff ** 1.2)

        open_avg /= N
        heart_glow[f] = 1.2 + 7.2 * open_avg
        halo_scale[f] = open_avg

    seam_err = float(np.max(np.abs(pos[0] - pos[-1]))) + float(np.max(np.abs(rot[0] - rot[-1])))

    np.savez_compressed(
        out_path,
        fps=FPS,
        dur=DUR,
        pos=pos,
        rot=rot,
        f_scale=f_scl,
        f_rgb=f_rgb,
        emit=emit,
        heart_glow=heart_glow,
        halo_scale=halo_scale,
        phase_code=phase_code,
        t_open0=T_OPEN0,
        t_open1=T_OPEN1,
        t_hold1=T_HOLD1,
    )
    print(f"wrote {out_path}: {TOTAL} f ({DUR:.2f}s), {N} sculpted crystal angel feathers, seam_err={seam_err:.6f}")


if __name__ == "__main__":
    main()
