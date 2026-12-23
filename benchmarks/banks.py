"""Compare bank signals before and after coherent summation at equal distance.

Run with python benchmarks/banks.py --wav banks.wav to export a stereo probe
pair. The channels represent two separate virtual probes, one per bank.
"""

import argparse
import wave
from pathlib import Path

import numpy as np

from enginesim.acoustics import RATE, pressure
from enginesim.catalog import CATALOG
from enginesim.model import Run, phased


def bank_signals(run, seconds=1):
    e = run.engine
    if not e.bank_angle or len(e.phases) < 2:
        raise ValueError("Choose an engine with two banks")

    def predict(flow):
        return pressure(
            flow, e.rpm, e.pipe_length, e.pipe_diameter / 2000, e.exhaust_k, seconds
        )

    cyl = run.data["exhaust_kg_s"][:-1]
    probes = np.column_stack([predict(phased(cyl, e.phases[j::2])) for j in (0, 1)])
    return probes, predict(run.flow)


def strongest(signal):
    amplitude = abs(np.fft.rfft(signal))
    index = amplitude.argmax()
    return index * RATE / len(signal), amplitude[index] ** 2 / np.dot(
        amplitude, amplitude
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--preset",
        default="ls3",
        choices=[k for k, x in CATALOG.items() if x.engine.bank_angle],
    )
    parser.add_argument("--wav", type=Path)
    args = parser.parse_args()
    e = CATALOG[args.preset].engine
    probes, combined = bank_signals(Run(e), 4)
    for name, signal in zip(
        ("odd", "even", "combined"), (*probes.T, combined), strict=True
    ):
        peak, share = strongest(signal)
        print(f"{name} slots    {peak:g} Hz    peak share {share:.2%}")
    err = np.linalg.norm(combined - probes.sum(axis=1)) / np.linalg.norm(combined)
    print(f"Relative difference after coherent summation {err:.2e}")
    if args.wav:
        scaled = probes * (0.8 * 32767 / max(abs(probes).max(), 20e-6))
        with wave.open(str(args.wav), "wb") as wav:
            wav.setparams((2, 2, RATE, 0, "NONE", "not compressed"))
            wav.writeframes(np.rint(scaled).astype("<i2").tobytes())


if __name__ == "__main__":
    main()
