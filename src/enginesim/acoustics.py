"""One-way exhaust acoustics. Equations in docs/acoustics.md."""

import io
import math
import wave

import numpy as np
from scipy.ndimage import map_coordinates

RATE = 48_000
_GAMMA = 1.33
_GAS_CONSTANT = 287.05
_PRANDTL = 0.71


def _reflection(ka: np.ndarray) -> np.ndarray:
    """Unflanged pressure reflection from Silva et al. (2009), exp(+iωt)."""
    x = 1j * ka
    return -(1 + 0.167 * x) / (1 + 1.393 * x + 0.457 * x**2)


def _outlet_flow(
    omega: np.ndarray, length: float, radius: float, temp: float
) -> np.ndarray:
    """Ratio of outlet to prescribed inlet mass-flow harmonics."""
    c = math.sqrt(_GAMMA * _GAS_CONSTANT * temp)
    # Sutherland air viscosity and a reference gas at one atmosphere.
    mu = 1.716e-5 * (temp / 273.15) ** 1.5 * 383.55 / (temp + 110.4)
    nu = mu * _GAS_CONSTANT * temp / 101_325
    # Lowest-order viscothermal boundary losses, including the phase correction.
    alpha = (
        (1 + (_GAMMA - 1) / math.sqrt(_PRANDTL))
        * np.sqrt(omega * nu / 2)
        / (radius * c)
    )
    delay = np.exp(-length * (1j * omega / c + (1 + 1j) * alpha))
    reflection = _reflection(omega * radius / c)
    return delay * (1 - reflection) / (1 - reflection * delay**2)


def _radiation(freq, length, radius, temp, source_nyquist):
    """Truncated pressure per unit inlet mass flow at one metre."""
    c = math.sqrt(_GAMMA * _GAS_CONSTANT * temp)
    cutoff = min(RATE / 2, source_nyquist, 1.84118 * c / (2 * np.pi * radius))
    f = freq[: np.searchsorted(freq, cutoff)]
    omega = 2 * np.pi * f
    taper = np.clip((f / cutoff - 0.8) / 0.2, 0, 1)
    gain = _outlet_flow(omega, length, radius, temp) * 1j * omega / (4 * np.pi)
    return gain * (0.5 + 0.5 * np.cos(np.pi * taper))


def pressure(
    flow: np.ndarray,
    rpm: float,
    length_m: float,
    radius_m: float,
    temperature_k: float,
    seconds: float = 4.0,
) -> np.ndarray:
    """Approximate acoustic pressure (Pa) at 1 m from a straight, open tailpipe.

    Supply signed kg/s, outward positive, uniformly spaced over [0, 720) degrees
    of crank rotation. The observer time origin omits free-space travel time.
    This signal preserves amplitude but is not a calibrated SPL prediction.
    """
    flow = np.asarray(flow, dtype=float)
    if flow.ndim != 1 or flow.size < 4 or not np.isfinite(flow).all():
        raise ValueError("Expected one finite exhaust cycle with at least four samples")
    if not all(
        math.isfinite(v) and v > 0
        for v in (rpm, length_m, radius_m, temperature_k, seconds)
    ):
        raise ValueError(
            "Speed, pipe dimensions, temperature and duration must be finite and positive"
        )
    count = round(seconds * RATE)
    if count < 1:
        raise ValueError("Duration must span at least one audio sample")

    cycle_hz = rpm / 120
    freq = np.arange(flow.size // 2 + 1) * cycle_hz
    gain = _radiation(freq, length_m, radius_m, temperature_k, flow.size * cycle_hz / 2)
    stop = gain.size
    if stop <= 1 or np.ptp(flow) == 0:
        return np.zeros(count)
    spectrum = np.fft.rfft(flow, norm="forward")[:stop] * gain

    # Oversample a single period then read it at the exact requested speed.
    # The table wraps through the spline, even for non-integral samples/cycle.
    table_size = 1 << (64 * stop - 1).bit_length()
    table = np.fft.irfft(spectrum, n=table_size, norm="forward")
    phase = np.arange(count) * (cycle_hz * table_size / RATE)
    return map_coordinates(table, [phase], mode="grid-wrap", order=3)


def render(
    flow: np.ndarray,
    rpm: float,
    length_m: float,
    radius_m: float,
    temperature_k: float,
    seconds: float = 4.0,
) -> np.ndarray:
    """Mono listening preview at RATE, independently peak scaled with headroom."""
    samples = pressure(flow, rpm, length_m, radius_m, temperature_k, seconds)
    return _preview(samples)


def _preview(samples):
    # Avoid raising numerical residue in an essentially silent trace to full scale.
    samples *= 0.8 / max(float(np.max(np.abs(samples))), 20e-6)
    return samples


def wav_bytes(audio: np.ndarray) -> bytes:
    """Encode a mono listening preview as 16-bit PCM WAV."""
    audio = np.asarray(audio, dtype=float)
    if audio.ndim != 1 or not audio.size or not np.isfinite(audio).all():
        raise ValueError("Expected a nonempty finite mono waveform")
    pcm = np.rint(np.clip(audio, -1, 1) * 32767).astype("<i2")
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as stream:
        stream.setnchannels(1)
        stream.setsampwidth(2)
        stream.setframerate(RATE)
        stream.writeframes(pcm.tobytes())
    return buffer.getvalue()


def sweep_audio(flow, pad, length, radius, temp, source_nyquist):
    """Filter non-periodic exhaust on a fixed time grid with padded ends."""
    # Smooth only the outer padding so that FFT wraparound cannot make a step.
    from scipy.fft import next_fast_len

    flow = flow.copy()
    window = np.sin(np.linspace(0, np.pi / 2, pad // 2)) ** 2
    flow[: window.size] *= window
    flow[-window.size :] *= window[::-1]
    n = next_fast_len(flow.size, real=True)
    freq = np.fft.rfftfreq(n, 1 / RATE)
    gain = _radiation(freq, length, radius, temp, source_nyquist)
    spectrum = np.fft.rfft(flow, n)
    spectrum[: gain.size] *= gain
    spectrum[gain.size :] = 0
    audio = np.fft.irfft(spectrum, n)[pad : flow.size - pad]
    return _preview(audio)
