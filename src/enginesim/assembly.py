"""Parametric 3D crank train. Lengths in mm, axes X shaft, Y up, Z toward viewer."""

import math
from functools import lru_cache

import numpy as np

STEEL = (0.53, 0.59, 0.64)
BRIGHT = (0.79, 0.81, 0.82)
ALUMINIUM = (0.76, 0.74, 0.69)
DARK = (0.255, 0.30, 0.34)
IRON = (0.36, 0.40, 0.44)
COPPER = (0.99, 0.53, 0.15)
CYAN = (0.17, 0.71, 0.77)
BLACK = (0.067, 0.079, 0.094)
BRONZE = (0.83, 0.47, 0.14)


def translate(x=0.0, y=0.0, z=0.0):
    mat = np.eye(4)
    mat[:3, 3] = (x, y, z)
    return mat


def turn(rad):
    c, s = math.cos(rad), math.sin(rad)
    return np.array([[1.0, 0, 0, 0], [0, c, -s, 0], [0, s, c, 0], [0, 0, 0, 1]])


# Rotate a cylinder's local Y axis onto the crank axis.
AXIAL = np.array([[0, 1.0, 0.0, 0], [-1.0, 0, 0, 0], [0, 0, 1.0, 0], [0, 0, 0, 1.0]])


def joints(e, angle):
    """Transforms of each bank, crank pin and piston wrist at one crank angle."""
    r = e.stroke / 2
    pitch = 1.19 * e.bore
    for i, phase in enumerate(e.phases):
        x = pitch * (i - (len(e.phases) - 1) * 0.5)
        bank = math.radians(e.bank_angle * 0.5 * (1 if i % 2 == 0 else -1))
        a = math.radians(angle - phase)
        base = translate(x) @ turn(bank)
        pin = base @ turn(a) @ translate(y=r)
        side = r * math.sin(a)
        rise = math.sqrt(e.rod**2 - side**2)
        wrist = base @ translate(y=r * math.cos(a) + rise)
        rod = (
            base @ translate(y=r * math.cos(a), z=side) @ turn(math.atan2(-side, rise))
        )
        yield base, pin, wrist, rod


def valve_fraction(local, opening, closing):
    if opening < local < closing:
        return math.sin(math.pi * (local - opening) / (closing - opening)) ** 2
    return 0.0


def valves(e, local):
    """Yield (port, x, z, radius, travel) relative to the roof in mm."""
    b = e.bore
    for port, side, start, end in (
        ("intake", -1, -360, -180 + e.ivc),
        ("exhaust", 1, 180 - e.evo, 360),
    ):
        fraction = valve_fraction(local, start, end)
        if e.head is None:
            yield port, side * 0.227 * b, 0, 0.193 * b, 0.12 * b * fraction
        else:
            radius = getattr(e.head, port + "_diameter") / 2
            lift = getattr(e.head, port + "_lift")
            for x, z in e.head.centers(port, b):
                yield port, x, z, radius, lift * fraction


def roof(e):
    """TDC piston crown plus the equivalent clearance height in mm."""
    return e.rod + e.stroke / 2 + 0.25 * e.bore + e.stroke / (e.compression - 1)


def stem_extension(engine):
    """Lengthen the illustrative valve gear for unusually large valve travels."""
    head = engine.head
    return (
        max(0, max(head.intake_lift, head.exhaust_lift) - 0.15 * engine.bore)
        if head
        else 0.0
    )


def assembly(run, angle, sleeves=True):
    """Group by mesh type for instanced drawing. Secondary dimensions are schematic."""
    e = run.engine
    b = e.bore
    r = e.stroke / 2
    n = len(e.phases)
    pitch = b * 1.19
    batches = {}
    peak = run.pressure.max()

    def piece(pose, dim, color, mesh="round"):
        if mesh == "round" and dim[0] < 0.141 * b:
            mesh = "small"
        model = pose * (*dim, 1.0)
        batches.setdefault(mesh, []).append((*model.T.ravel(), *color))

    def axle(pose, radius, width, color, mesh="round"):
        piece(pose @ AXIAL, (radius, width, radius), color, mesh)

    def drum(pose, y, radius, width, color, mesh="round"):
        piece(
            pose @ translate(y=y * b), (radius * b, width * b, radius * b), color, mesh
        )

    for i, (base, pin, wrist, rod) in enumerate(joints(e, angle)):
        local = (angle - e.phases[i] + 360) % 720 - 360
        idx = round((local + 360) * (len(run.angle) - 1) / 720)
        glow = run.pressure[idx] / peak
        fire = e.heat > 0 and e.burn_start <= local < 180 - e.evo
        throw = base @ turn(math.radians(angle - e.phases[i]))

        # Machined journals, crank cheeks, oil plugs and sector counterweights.
        axle(pin, 0.142 * b, 0.47 * b, BRIGHT)
        for sign in (-1, 1):
            web = throw @ translate(x=sign * 0.31 * b)
            axle(web @ translate(y=r), b * 0.202, b * 0.154, IRON)
            piece(web @ translate(y=r * 0.5), (b * 0.154, r, b * 0.4), IRON, "box")
            axle(web, b * 0.24, b * 0.158, IRON)
            radius = r * 0.72 + 0.29 * b
            piece(web, (0.188 * b, radius, 0.462 * b), IRON, "weight")
            for side in (-1, 1):
                recess = web @ translate(
                    x=sign * 0.094 * b, y=-0.695 * radius, z=side * 0.13 * b
                )
                axle(recess, 0.056 * b, 0.004 * b, STEEL)
                axle(recess, 0.047 * b, 0.006 * b, DARK)
            axle(web @ translate(x=sign * 0.08 * b, y=r), 0.105 * b, 0.012 * b, DARK)
            axle(web @ translate(x=sign * 0.087 * b, y=r), 0.073 * b, 0.01 * b, STEEL)
            axle(
                web @ translate(x=sign * 0.093 * b, y=r),
                0.043 * b,
                0.01 * b,
                BLACK,
                "hex",
            )
            journal = base @ translate(x=sign * 0.49 * b)
            axle(journal, 0.18 * b, 0.21 * b, BRIGHT)
            axle(journal, 0.191 * b, 0.094 * b, BRONZE)
            axle(journal, 0.196 * b, 0.036 * b, DARK)
            axle(journal, 0.198 * b, 0.016 * b, STEEL)

        # Tapered connecting rod, bearing shell, cap and fasteners.
        piece(rod, (0.087 * b, e.rod, 0.122 * b), IRON, "beam")
        for sign in (-1, 1):
            face = rod @ np.diag([sign, 1, sign, 1])
            piece(face, (0.16 * b, e.rod, 0.162 * b), STEEL, "flange")
            bolt = rod @ translate(z=sign * 0.197 * b)
            piece(
                bolt @ translate(y=-0.055 * b),
                (0.188 * b, 0.13 * b, 0.097 * b),
                STEEL,
                "box",
            )
            drum(bolt, -0.026, 0.053, 0.018, DARK)
            drum(bolt, -0.133, 0.048, 0.038, DARK, "hex")
            drum(bolt, -0.155, 0.03, 0.02, BRIGHT, "hex")
        axle(rod, 0.218 * b, 0.232 * b, STEEL)
        axle(rod, 0.182 * b, 0.246 * b, DARK)
        axle(rod, 0.16 * b, 0.26 * b, BRONZE)
        axle(wrist, 0.142 * b, 0.21 * b, IRON)

        # Skirt, oil control and compression rings, gudgeon pin and crown.
        drum(wrist, -0.076, 0.486, 0.322, ALUMINIUM)
        drum(wrist, -0.218, 0.488, 0.024, STEEL)
        for a in (-0.47, -0.28, -0.09, 0.1, 0.29, 0.48):
            # Oil return holes on the thrust face.
            c, s = math.cos(a), math.sin(a)
            pose = (
                wrist
                @ translate(x=0.486 * s * b, y=0.049 * b, z=0.486 * c * b)
                @ turn(math.pi / 2)
            )
            piece(pose, (0.013 * b, 0.005 * b, 0.013 * b), BLACK, "hex")
        drum(wrist, 0.146, 0.488, 0.142, ALUMINIUM)
        for off, width in ((0.095, 0.038), (0.147, 0.026), (0.192, 0.026)):
            drum(wrist, off, 0.497, width, BLACK)
            drum(wrist, off + 0.002, 0.499, 0.011, STEEL)
        for sign in (-1, 1):
            boss = wrist @ translate(x=sign * 0.481 * b)
            axle(boss, 0.093 * b, 0.02 * b, DARK)
            axle(boss, 0.077 * b, 0.024 * b, BRIGHT)
            axle(boss, 0.06 * b, 0.026 * b, BLACK)
        crown = (
            tuple(np.array(BRIGHT) * (1 - glow) + np.array(COPPER) * glow)
            if fire
            else BRIGHT
        )
        drum(wrist, 0.23, 0.49, 0.04, crown)
        if fire:
            drum(wrist, 0.224, 0.498, 0.044, COPPER)

        if sleeves:
            top = roof(e)
            bottom = e.rod - r - 0.245 * b
            piece(
                base @ translate(y=(top + bottom) / 2),
                (b, top - bottom - 0.064 * b, b),
                DARK,
                "cut",
            )
            for y in (top, bottom):
                edge = base @ translate(y=y, z=0.0001 * b)
                drum(edge, 0, 1, 0.064, STEEL, "lip")
                drum(edge @ translate(z=0.0001 * b), 0, 1, 0.027, IRON, "band")
            deck = base @ translate(y=top)
            drum(deck @ translate(z=0.0002 * b), -0.054, 1, 0.022, BRONZE, "band")

            # Horseshoe carrier behind the stems, with fixed spring seats.
            drum(deck, 0.109, 1, 0.043, IRON, "lip")
            for side in (-1, 1):
                stud = deck @ translate(x=side * 0.51 * b, z=-0.082 * b)
                drum(stud, 0.069, 0.041, 0.093, DARK)
                drum(stud, 0.147, 0.045, 0.036, BRIGHT, "hex")
                drum(stud, 0.166, 0.018, 0.005, BLACK, "hex")
            # Spring base remains fixed while the retainer follows the valve.
            for port, x, z, radius, lift in valves(e, local):
                accent = CYAN if port == "intake" else COPPER
                seat = deck @ translate(x=x, z=z)
                valve = seat @ translate(y=-lift)
                size = radius / b
                reach = z + math.sqrt((0.528 * b) ** 2 - x * x)
                piece(
                    seat @ translate(y=0.111 * b, z=-reach * 0.5),
                    (0.785 * radius, 0.039 * b, reach),
                    IRON,
                    "box",
                )
                extra = stem_extension(e) / b
                cap = (0.425 + extra) * b - lift
                drum(valve, 0.018, size, 0.036, accent)
                drum(valve, 0.04, 0.795 * size, 0.016, DARK)
                drum(valve, 0.246 + extra / 2, 0.155 * size, 0.426 + extra, BRIGHT)
                drum(seat, 0.121, 0.32 * size, 0.102, IRON)
                drum(seat, 0.132, 0.545 * size, 0.026, STEEL)
                piece(
                    seat @ translate(y=0.145 * b),
                    (0.435 * radius, cap - 0.145 * b, 0.435 * radius),
                    STEEL,
                    "spring",
                )
                drum(valve, 0.43 + extra, 0.535 * size, 0.031, STEEL)
                drum(valve, 0.449 + extra, 0.34 * size, 0.015, accent)

    # End flanges, inertia ring, starter gear and grooved pulley.
    crank = turn(math.radians(angle))
    fly = crank @ translate(x=-n * pitch / 2 - 0.158 * b)
    pulley = crank @ translate(x=n * pitch / 2 + 0.171 * b)
    axle(fly, 0.82 * b, 0.175 * b, DARK)
    axle(fly, 0.769 * b, 0.204 * b, STEEL)
    axle(fly, 0.70 * b, 0.213 * b, IRON)
    axle(fly, 0.665 * b, 0.217 * b, DARK)
    axle(fly, 0.34 * b, 0.23 * b, IRON)
    axle(fly, 0.309 * b, 0.275 * b, STEEL)
    axle(fly, 0.146 * b, 0.338 * b, DARK)
    axle(fly, 0.106 * b, 0.348 * b, BLACK)
    axle(pulley, 0.177 * b, 0.412 * b, STEEL)
    axle(pulley, 0.343 * b, 0.23 * b, DARK)
    axle(pulley, 0.293 * b, 0.25 * b, IRON)
    axle(pulley, 0.108 * b, 0.438 * b, BRONZE, "hex")
    for dx in (-0.11, -0.055, 0, 0.055, 0.11):
        axle(pulley @ translate(x=dx * b), 0.371 * b, 0.019 * b, STEEL)
    for i in range(72):
        pose = fly @ turn(2 * math.pi * i / 72)
        piece(
            pose @ translate(y=0.836 * b),
            (0.146 * b, 0.053 * b, 0.04 * b),
            STEEL,
            "box",
        )
        if i % 6 == 0:
            hole = pose @ translate(y=0.504 * b)
            axle(hole, 0.112 * b, 0.22 * b, IRON)
            axle(hole, 0.098 * b, 0.222 * b, BLACK)
        if i % 9 == 0:
            bolt = pose @ translate(y=0.226 * b)
            axle(bolt, 0.052 * b, 0.282 * b, DARK)
            axle(bolt, 0.042 * b, 0.328 * b, BRIGHT, "hex")
            axle(bolt, 0.018 * b, 0.33 * b, DARK, "hex")
    return batches


@lru_cache
def mesh(kind, compact=False):
    """Unit triangle meshes with explicit normals for flat and turned surfaces."""
    verts = []

    def quad(a, b, c, d, na, nb=None, nc=None, nd=None):
        if nb is None:
            nb = na
        if nc is None:
            nc = nb
        if nd is None:
            nd = na
        verts.extend(((*a, *na), (*b, *nb), (*c, *nc), (*a, *na), (*c, *nc), (*d, *nd)))

    if kind in ("box", "beam", "flange"):
        # Loft a rectangular section between stations in the rod frame.
        levels = {
            "box": [(-0.5, 1, -0.5, 0.5), (0.5, 1, -0.5, 0.5)],
            "beam": [
                (0, 1, -0.97, 0.97),
                (0.32, 1, -0.5, 0.5),
                (0.74, 1, -0.4, 0.4),
                (1, 1, -0.63, 0.63),
            ],
            "flange": [
                (0, 1.2, 0.6, 0.88),
                (0.32, 1, 0.315, 0.52),
                (0.74, 0.83, 0.26, 0.46),
                (1, 1, 0.42, 0.60),
            ],
        }[kind]

        def rim(y, w, z0, z1):
            x = w / 2
            if kind == "flange":
                return np.array(
                    [
                        (-x, y, z0),
                        (x, y, z0),
                        (x, y, z1 - 0.065),
                        (x - 0.065, y, z1),
                        (-x + 0.065, y, z1),
                        (-x, y, z1 - 0.065),
                    ]
                )
            return np.array([(-x, y, z0), (x, y, z0), (x, y, z1), (-x, y, z1)])

        rings = [rim(*level) for level in levels]
        for a, b in zip(rings, rings[1:]):
            for i in range(len(a)):
                n = np.cross(b[i] - a[i], a[i] - a[i - 1])
                quad(a[i - 1], a[i], b[i], b[i - 1], n / np.linalg.norm(n))
        for ring, sign in ((rings[0], -1), (rings[-1], 1)):
            for i in range(2, len(ring), 2):
                quad(ring[0], ring[i - 1], ring[i], ring[i + 1], (0, sign, 0))
    elif kind == "weight":
        # A sector of the swept circle with bevelled flanks.
        tip = 0.25, 0
        outline = (
            [tip]
            + [(-math.cos(a), math.sin(a)) for a in np.linspace(-1.12, 1.12, 23)]
            + [tip]
        )
        for (y, z), (v, w) in zip(outline, outline[1:]):

            def edge(x, k):
                return (x, y * k, z * k), (x, v * k, w * k)

            dy, dz = z - w, v - y
            length = math.hypot(dy, dz)
            normal = (0, dy / length, dz / length)
            quad(*edge(-0.4, 1), *reversed(edge(0.4, 1)), normal)
            for s in (-1, 1):
                quad(
                    *edge(s * 0.4, 1), *reversed(edge(s * 0.5, 0.965)), (s, *normal[1:])
                )
                center = (s * 0.5, 0, 0)
                quad(*edge(s * 0.5, 0.965), center, center, (s, 0, 0))
    elif kind == "spring":
        # A tube with four helical turns. The retainer compresses its axial scale.
        def ring(t):
            a = 8 * math.pi * t
            c, s = math.cos(a), math.sin(a)
            return [
                (
                    (c * (1 + 0.155 * u), t + 0.043 * v, s * (1 + 0.155 * u)),
                    (c * u, v * 0.155 / 0.043, s * u),
                )
                for u, v in wire
            ]

        wire = [
            (math.cos(a), math.sin(a))
            for a in np.linspace(0, 2 * math.pi, 6 if compact else 9)
        ]
        prev = ring(0)
        for t in np.linspace(0, 1, 41 if compact else 81)[1:]:
            curr = ring(t)
            for i in range(len(wire) - 1):
                quad(
                    *[p for p, n in (prev[i], curr[i], curr[i + 1], prev[i + 1])],
                    *[n for p, n in (prev[i], curr[i], curr[i + 1], prev[i + 1])],
                )
            prev = curr
    else:
        # Profiles are (radius, axial distance), ordered from lower to upper cap.
        cuts = {"cut": 0.544, "lip": 0.565, "band": 0.576}
        inner = {"cut": 0.5, "band": 0.54, "lip": 0.5}.get(kind, 0.0)
        outer = cuts.get(kind, 1.0)
        count = {"hex": 6, "small": 20, "round": 48}.get(kind, 32)
        inset = 0.007 if kind in cuts else 0.025
        profile = [
            (inner, -0.5),
            (outer - inset, -0.5),
            (outer, -0.46),
            (outer, 0.46),
            (outer - inset, 0.5),
            (inner, 0.5),
        ]
        if compact and kind not in cuts:
            # Omit bevels once their projected width drops below one pixel.
            count = {"hex": 6, "small": 10, "round": 24}[kind]
            profile = [(0, -0.5), (1, -0.5), (1, 0.5), (0, 0.5)]
        if inner:
            profile.append(profile[0])
        angles = (
            np.linspace(-math.pi, 0, count + 1)
            if inner
            else np.linspace(0, 2 * math.pi, count + 1)
        )

        def point(a, r, h):
            return math.cos(a) * r, h, math.sin(a) * r

        for (r, y), (t, h) in zip(profile, profile[1:]):
            for a, b in zip(angles, angles[1:]):
                na, nb = (a, b) if kind != "hex" else ((a + b) * 0.5,) * 2
                quad(
                    point(a, r, y),
                    point(b, r, y),
                    point(b, t, h),
                    point(a, t, h),
                    point(na, h - y, r - t),
                    point(nb, h - y, r - t),
                )
        if inner:
            for a in (-math.pi, 0):
                quad(
                    point(a, inner, -0.5),
                    point(a, outer, -0.5),
                    point(a, outer, 0.5),
                    point(a, inner, 0.5),
                    (0, 0, 1),
                )
    # Orient front faces consistently for culling, removing zero-area cap triangles.
    faces = np.array(verts, dtype="f4").reshape(-1, 3, 6)
    a, b, c = faces[:, :, :3].transpose(1, 0, 2)
    cross = np.cross(b - a, c - a)
    direction = (cross * faces[:, 0, 3:]).sum(axis=1)
    faces[direction < 0] = faces[direction < 0, ::-1]
    return faces[direction != 0].reshape(-1, 6)
