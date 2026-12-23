import io
import wave

import numpy as np
import pytest

from enginesim.acoustics import (
    RATE,
    _outlet_flow,
    _reflection,
    pressure,
    render,
    wav_bytes,
)
from enginesim.model import PRESETS, Run


def test_unflanged_reflection_is_passive_with_expected_end_correction():
    ka = np.linspace(0, 2, 5000)
    reflection = _reflection(ka)
    assert reflection[0] == -1
    assert np.all(np.abs(reflection) <= 1)
    # At low frequency a pressure release acts like an extra length of pipe.
    end_correction = -np.angle(-reflection[1]) / (2 * ka[1])
    assert end_correction == pytest.approx(0.6133, abs=0.001)


@pytest.mark.parametrize(
    "length,radius,temp", [(1.2, 0.025, 600), (0.75, 0.04, 800), (3, 0.018, 350)]
)
def test_first_resonance_is_close_to_open_closed_quarter_wave(length, radius, temp):
    nominal = (1.33 * 287.05 * temp) ** 0.5 / (4 * (length + 0.6133 * radius))
    freq = np.linspace(0.5, 1.5, 1001) * nominal
    level = abs(_outlet_flow(2 * np.pi * freq, length, radius, temp))
    assert freq[level.argmax()] == pytest.approx(nominal, rel=0.03)
    assert level.max() > 5 * level.min()


def test_short_pipe_approaches_free_monopole_and_preserves_linearity():
    phase = 2 * np.pi * np.arange(2880) / 2880
    flow = 0.003 * np.sin(phase)
    args = (2400, 0.001, 0.03, 600, 0.1)
    result = pressure(flow, *args)
    omega = 2 * np.pi * 20
    expected = (
        0.003 * omega * np.cos(omega * np.arange(len(result)) / RATE) / (4 * np.pi)
    )
    np.testing.assert_allclose(result, expected, atol=1e-6)
    np.testing.assert_allclose(
        pressure(0.01 - 2 * flow, *args), -2 * result, atol=1e-12
    )


@pytest.mark.parametrize("rpm, cylinders", [(1140, 4), (3330, 6), (1500, 1)])
def test_phased_firings_and_loop_seam(rpm, cylinders):
    # Sum identical, evenly phased pulses at the inlet. Check for spurious orders
    # and a phase jump where the four-second preview would restart.
    phase = 2 * np.pi * np.arange(2880) / 2880
    flow = sum(
        np.exp(np.cos(phase - i * 2 * np.pi / cylinders)) for i in range(cylinders)
    )
    result = render(flow, rpm, 1.2, 0.025, 600, seconds=4.1)
    loop = result[: 4 * RATE]
    assert np.max(np.abs(loop)) == pytest.approx(0.8)
    spectrum = np.abs(np.fft.rfft(loop))
    firing_bin = round(4 * cylinders * rpm / 120)
    assert spectrum[firing_bin] > 0.1 * spectrum.max()
    assert (
        spectrum[np.arange(spectrum.size) % firing_bin != 0].max()
        < 1e-7 * spectrum.max()
    )
    np.testing.assert_allclose(result[loop.size :], loop[: RATE // 10], atol=1e-9)


def test_noninteger_cycle_length_preserves_pitch():
    rpm = 2017
    result = render(np.sin(2 * np.pi * np.arange(300) / 300), rpm, 1, 0.025, 600)
    t = np.arange(result.size) / RATE
    basis = np.exp(2j * np.pi * t * rpm / 120)
    coefficients, *_ = np.linalg.lstsq(
        np.stack((basis.real, basis.imag), axis=1), result, rcond=None
    )
    np.testing.assert_allclose(
        result, (coefficients @ [basis.real, basis.imag]), atol=1e-6
    )


def test_no_sound_from_constant_flow_or_above_nyquist():
    assert not render(np.full(2800, 0.15), 2100, 1.3, 0.05, 750).any()
    high = np.cos(2 * np.pi * 500 * np.arange(2880) / 2880)
    # 500 cycles per 720 degrees at 7200 rpm gives 30 kHz.
    assert np.max(abs(pressure(high, 7200, 1, 0.004, 600))) < 1e-7


def test_wav_mono_pcm_and_input_checks():
    data = wav_bytes(np.array([-1, 0, 0.5, 1]))
    with wave.open(io.BytesIO(data)) as wav:
        assert wav.getparams()[:4] == (1, 2, RATE, 4)
        assert np.frombuffer(wav.readframes(4), dtype="<i2").tolist() == [
            -32767,
            0,
            16384,
            32767,
        ]
    with pytest.raises(ValueError):
        render(np.arange(12), 2000, 1, 0, 600)
    with pytest.raises(ValueError):
        render(np.full(5, np.nan), 2000, 1, 0.025, 600)
    with pytest.raises(ValueError):
        wav_bytes(np.array([np.inf]))


@pytest.mark.parametrize("name", list(PRESETS))
def test_preset_exhaust_spectrum_under_angle_refinement(name):
    engine = PRESETS[name]

    def spectrum(resolution):
        run = Run(engine, resolution)
        signal = pressure(
            run.flow,
            engine.rpm,
            engine.pipe_length,
            engine.pipe_diameter / 2000,
            engine.exhaust_k,
            seconds=1,
        )
        return np.abs(np.fft.rfft(signal))

    coarse, fine = spectrum(4), spectrum(8)
    assert np.linalg.norm(fine) > 0
    assert np.linalg.norm(coarse - fine) / np.linalg.norm(fine) < 0.01


def test_bank_sum_preserves_equal_path_transfer():
    from benchmarks.banks import bank_signals
    from enginesim.catalog import CATALOG
    from enginesim.model import Run

    probes, mono = bank_signals(Run(CATALOG["ls3"].engine))
    np.testing.assert_allclose(probes.sum(axis=1), mono, rtol=1e-10, atol=1e-11)
    # Cross-plane bank events are unevenly spaced. The third cycle harmonic
    # must be nonzero at each probe, and cancel in the equal-path sum.
    third = abs(np.fft.rfft(probes, axis=0)[75])
    assert min(third) > 1e-5
    assert abs(np.fft.rfft(mono)[75]) < 1e-9 * min(third)
