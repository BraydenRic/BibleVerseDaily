"""Shared timing of the softening bell: one ball, 11 hits, 0% -> 100% soft, then a seamless loop.

Units: bell height 1, seconds. Contacts are prescribed (not emergent) so picture and sound share
exact hit times. Frame 0 is a point in the fall toward hit 0, reached again after the last launch.
"""
import numpy as np

FPS = 60
G = 8.5
R = 0.25                       # ball radius
H = 1.0                        # bell height (ball touches the knob at z = H)
PF = [.70, .70, .68, .66, .64, .62, .60, .58, .56, .84]   # flight after hits 0..9 (last: tension, clears 3D %)
PF_LOOP = .74                  # flight from the re-forming launch back to hit 0
LEAD = .13                     # video starts this long before hit 0
SINK, HOLD, REFORM = .20, 1.02, .34
PUDDLE_Z = .055                # puddle thickness under the resting ball


def soft(i):
    return i / 10


def contact(i):
    if i <= 0:
        return .012
    return .018 + .46 * soft(i) ** .78   # v2: unmistakable squish starting at 10%


HITS, REL = [LEAD], []
for i in range(10):
    REL.append(HITS[i] + contact(i))
    HITS.append(REL[i] + PF[i])
T_SPLAT = HITS[10]
T_REST = T_SPLAT + SINK
T_REFORM = T_REST + HOLD
T_LAUNCH = T_REFORM + REFORM
DUR_RAW = T_LAUNCH + PF_LOOP - LEAD
NF = int(round(DUR_RAW * FPS))
DUR = NF / FPS                 # the loop error (< half a frame) is absorbed in the last flight


def ball_z(t):
    """Height of the ball's lowest point and which phase we are in."""
    if t < HITS[0]:
        v = G * PF_LOOP / 2
        tau = t - (HITS[0] - PF_LOOP)
        return H + v * tau - G * tau * tau / 2, "fly", -1
    for i in range(10):
        if t < REL[i]:
            vin = G * (PF_LOOP if i == 0 else PF[i - 1]) / 2
            x = (t - HITS[i]) / contact(i)
            d = vin * contact(i) / np.pi
            return H - d * np.sin(np.pi * x), "touch", i
        if t < HITS[i + 1]:
            tau = t - REL[i]
            return H + G * PF[i] / 2 * tau - G * tau * tau / 2, "fly", i
    if t < T_REST:
        x = (t - T_SPLAT) / SINK
        return PUDDLE_Z + (H - PUDDLE_Z) * (1 - x) ** 1.9, "splat", 10
    if t < T_REFORM:
        tau = t - T_REST
        return PUDDLE_Z + .035 * np.exp(-5 * tau) * np.sin(17 * tau), "rest", 10
    if t < T_LAUNCH:
        # rises with growing speed and leaves at exactly the loop's launch speed
        x = (t - T_REFORM) / REFORM
        v = G * PF_LOOP / 2
        p = v * REFORM / (H - PUDDLE_Z)
        return PUDDLE_Z + (H - PUDDLE_Z) * x ** p, "reform", 10
    tau = t - T_LAUNCH
    return H + G * PF_LOOP / 2 * tau - G * tau * tau / 2, "fly", 10


def percent(t):
    if t >= T_LAUNCH - .06:
        return 0
    k = sum(t >= h for h in HITS) - 1
    return max(0, k) * 10


if __name__ == "__main__":
    print("hits", [round(h, 2) for h in HITS], "splat", round(T_SPLAT, 2), "launch", round(T_LAUNCH, 2), "dur", round(DUR, 3), NF)
    print("depths", [round(G * ([PF_LOOP] + PF)[i] / 2 * contact(i) / np.pi, 2) for i in range(10)])
