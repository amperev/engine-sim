import argparse
from pathlib import Path

from .acoustics import wav_bytes
from .catalog import CATALOG
from .model import PRESETS, Engine, Run


def main():
    parser = argparse.ArgumentParser(description="Engine Lab • four-stroke simulation")
    model = parser.add_mutually_exclusive_group()
    model.add_argument("--engine", type=Path, help="read a JSON build")
    model.add_argument(
        "--preset",
        choices=["road", "twin", "v8", "truck", "marine", *CATALOG],
        default="road",
    )
    parser.add_argument(
        "--headless",
        action="store_true",
        help="print indicated metrics instead of opening Qt",
    )
    parser.add_argument(
        "--list", action="store_true", help="list example engines and exit"
    )
    parser.add_argument(
        "--sweep",
        nargs=4,
        metavar=("INPUT", "FROM", "TO", "COUNT"),
        help="sample one input, e.g. --sweep rpm 1500 6000 13",
    )
    parser.add_argument("--csv", type=Path)
    parser.add_argument("--wav", type=Path)
    parser.add_argument("--save", type=Path, help="write JSON")
    parser.add_argument(
        "--resolution", type=int, default=4, help="headless solver steps per degree"
    )
    parser.add_argument(
        "--inertia", type=float, help="run a 4 s shaft experiment, inertia in kg m²"
    )
    parser.add_argument(
        "--load", type=float, default=0, help="constant resistance in N·m"
    )
    parser.add_argument(
        "--propeller",
        type=float,
        default=0,
        help="quadratic resistance in N·m at starting rpm",
    )
    args = parser.parse_args()
    if args.inertia is None and (args.load or args.propeller):
        parser.error("Specify --inertia for a shaft load")
    try:
        presets = dict(
            zip(
                ("road", "twin", "v8", "truck", "marine"), PRESETS.values(), strict=True
            )
        )
        presets.update({slug: example.engine for slug, example in CATALOG.items()})
        if args.list:
            for slug, name in zip(
                presets, [*PRESETS, *(v.name for v in CATALOG.values())], strict=True
            ):
                print(f"{slug:9}  {name}")
            return
        e = Engine.load(args.engine) if args.engine else presets[args.preset]
        if args.sweep:
            from .study import Study

            if args.inertia is not None or args.save or args.wav:
                parser.error(
                    "Sweep output supports --csv. Use a single point for shaft, JSON or WAV."
                )
            key, low, high, count = args.sweep
            result = Study(e, key, float(low), float(high), int(count), args.resolution)
            if args.csv:
                result.csv(args.csv)
            else:
                import sys

                result.csv(sys.stdout)
            return
        if args.inertia is None and not any(
            (args.headless, args.csv, args.wav, args.save)
        ):
            if args.resolution != 4:
                parser.error("Use --headless for non-default resolution")
            from .desktop import launch

            return launch(e)
        r = Run(e, args.resolution)
        print(
            f"{e.displacement:.3f} L at {e.rpm:g} rpm | {r.cycles} cycles | closure {r.closure:.2e}"
        )
        print(
            f"Indicated {r.power:.3f} kW | {r.torque:.3f} N·m | net IMEP {r.imep:.3f} bar | peak {r.pressure.max():.3f} bar abs"
        )
        if args.inertia is not None:
            from .shaft import Shaft

            r = Shaft(
                e, args.inertia, args.load, args.propeller, resolution=args.resolution
            )
            print(
                f"Shaft at {r.time[-1]:.3f} s | {r.rpm[-1]:.2f} rpm | {'speed map limit' if r.limited else 'complete'}"
            )
        if args.save:
            e.save(args.save)
        if args.csv:
            r.csv(args.csv)
        if args.wav:
            args.wav.write_bytes(wav_bytes(r.audio()))
    except (OSError, TypeError, ValueError, RuntimeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    raise SystemExit(main())
