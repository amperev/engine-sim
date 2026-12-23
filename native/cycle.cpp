#include "cycle.hpp"
#include <algorithm>
#include <array>
#include <cmath>
#include <numbers>
#include <stdexcept>

namespace lab {
using std::numbers::pi;
constexpr double R = 8314.46261815324 / (0.79 * 28.014 + 0.21 * 31.998);

// NASA/TP-2002-211556 via airNASA9.yaml. Mole fractions held constant.
// cp/R uses a0..a6; h/R also uses the integration constant a7.
using Coeff = std::array<double, 8>;
constexpr Coeff air(Coeff n, Coeff o) {
    for (int i = 0; i < 8; ++i)
        n[i] = 0.79 * n[i] + 0.21 * o[i];
    return n;
}
constexpr auto low = air({2.210371497e4, -381.846182, 6.08273836, -8.53091441e-3,
                          1.384646189e-5, -9.62579362e-9, 2.519705809e-12, 710.846086},
                         {-3.42556342e4, 484.700097, 1.119010961, 4.29388924e-3, -6.83630052e-7,
                          -2.0233727e-9, 1.039040018e-12, -3391.45487});
constexpr auto high = air({5.87712406e5, -2239.249073, 6.06694922, -6.1396855e-4,
                           1.491806679e-7, -1.923105485e-11, 1.061954386e-15, 1.283210415e4},
                          {-1.037939022e6, 2344.830282, 1.819732036, 1.267847582e-3,
                           -2.188067988e-7, 2.053719572e-11, -8.19346705e-16, -1.689010929e4});

double cp(double t) {
    const auto &a = t < 1000 ? low : high;
    return R * ((a[0] / t + a[1]) / t + a[2] + t * (a[3] + t * (a[4] + t * (a[5] + t * a[6]))));
}
double enthalpy(double t) {
    const auto &a = t < 1000 ? low : high;
    return R * (-a[0] / t + a[1] * std::log(t) + a[7] +
                t * (a[2] + t * (a[3] / 2 + t * (a[4] / 3 + t * (a[5] / 4 + t * a[6] / 5)))));
}
double internal(double t) { return enthalpy(t) - R * t; }

double temperature(double u, double t) {
    for (int i = 0; i < 10; ++i) {
        double delta = (u - internal(t)) / (cp(t) - R);
        t += delta;
        if (std::abs(delta) < 1e-6 && t >= 200 && t <= 6000)
            return t;
        if (!(t > 0))
            break;
    }
    throw std::domain_error(
        "Gas state outside 200–6000 K or inversion failed. Check geometry, speed and ports.");
}

double volume(const Engine &e, double degrees) {
    double theta = degrees * pi / 180, r = e.stroke / 2;
    double y = r * std::sin(theta);
    double x = r * (1 - std::cos(theta)) + e.rod - std::sqrt(e.rod * e.rod - y * y);
    return pi * e.bore * e.bore / 4 * (e.stroke / (e.compression - 1) + x);
}

// Isentropic nozzle mass flux in kg/(m² s), including sonic choking.
double flux(double upstream, double downstream, double t) {
    double g = cp(t) / (cp(t) - R);
    double q = std::max(downstream / upstream, std::pow(2 / (g + 1), g / (g - 1)));
    double z = std::pow(q, 1 / g);
    return upstream * std::sqrt(2 * g / (g - 1) * (z * z - q * z) / (R * t));
}

namespace {
struct State {
    double mass, energy, t;
};

double burned(const Engine &e, double deg) {
    double x = std::clamp((deg - e.burn_start) / e.burn_duration, 0., 1.);
    return std::expm1(-5 * x * x * x) / std::expm1(-5.);
}

double port_fraction(double x, double ratio) {
    if (x <= 0 || x >= 1)
        return 0;
    double s = std::sin(pi * x);
    // The input area already includes Cd and the peak-flow restriction.
    // A valve reaching the seat-area limit does so before peak lift.
    return std::min(1., s * s * std::max(1., ratio));
}

// Solve for signed transported mass, not an unconstrained explicit rate.
// Midpoint cylinder pressure is linearized in transported mass. This
// prevents a square-root nozzle oscillating across pressure equilibrium.
double exchange(double p, double t, double v, double boundary, double supply,
                double area_time) {
    if (area_time == 0 || p == boundary)
        return 0;
    const bool into = boundary > p;
    double upstream_t = into ? supply : t;
    double slope = (R * t + R * (enthalpy(upstream_t) - internal(t)) / (cp(t) - R)) / (2 * v);
    if (!(slope > 0))
        throw std::domain_error("Invalid gas exchange state");
    auto transported = [&](double delta) {
        double mid = p + slope * delta;
        return area_time * (into ? flux(boundary, std::min(mid, boundary), supply)
                                 : -flux(std::max(mid, boundary), boundary, t));
    };
    double lo = 0, hi = transported(0);
    if (std::abs(hi * slope) > std::abs(boundary - p))
        hi = (boundary - p) / slope;
    for (int i = 0; i < 26; ++i) {
        double dm = (lo + hi) / 2;
        if (std::abs(dm) < std::abs(transported(dm)))
            lo = dm;
        else
            hi = dm;
    }
    return (lo + hi) / 2;
}

double loss(const Engine &e, double v, double p, double t, double dt) {
    if (!e.heat_transfer)
        return 0;
    double area = pi * e.bore * e.bore / 2 + 4 * v / e.bore;
    double speed = e.stroke * e.rpm / 30;
    double h = 130 * std::pow(v, -0.06) * std::pow((p * 1e-5) * (speed + 1.4), 0.8) *
               std::pow(t, -0.4);
    return h * area * (t - e.wall_k) * dt;
}

void integrate(Result &out, const Engine &e, State &s, int resolution, double begin, double end,
               bool ports, double event_heat) {
    const int n = static_cast<int>(std::round((end - begin) * resolution));
    if (n < 1 || n > 720 * 32)
        throw std::invalid_argument("Invalid integration interval");
    out.trace.resize(n + 1);
    double fresh = 0;
    const double step = (end - begin) / n, dt = step / (6 * e.rpm);
    for (int i = 0; i <= n; ++i) {
        double a = begin + i * step;
        double v = volume(e, a), p = s.mass * R * s.t / v;
        auto &row = out.trace[i];
        row = {a, v, p, s.t, s.mass, s.energy, 0, 0, 0, 0, 0, 0};
        if (i == n)
            break;

        double mid = a + step / 2, dv = volume(e, a + step) - v, vm = v + dv / 2;
        double heat =
            (ports ? fresh * e.heat_per_kg : event_heat) * (burned(e, a + step) - burned(e, a));
        double cv = cp(s.t) - R;
        double tm = s.t + (heat - p * dv - loss(e, v, p, s.t, dt)) / (2 * s.mass * cv);
        double pm = s.mass * R * tm / vm;
        double dm = 0;
        if (ports && mid < e.intake_close) {
            double area = e.inlet_area *
                          port_fraction((mid + 360) / (360 + e.intake_close), e.intake_ratio);
            dm = exchange(pm, tm, vm, e.intake_pa, e.intake_k, area * dt);
            fresh += dm >= 0 ? dm : dm * fresh / s.mass;
            row.intake = dm / dt;
        } else if (ports && mid > e.exhaust_open) {
            double area =
                e.outlet_area *
                port_fraction((mid - e.exhaust_open) / (360 - e.exhaust_open), e.exhaust_ratio);
            dm = exchange(pm, tm, vm, e.exhaust_pa, e.exhaust_k, area * dt);
            row.exhaust = -dm / dt;
        }
        const double incoming = mid < e.intake_close ? e.intake_k : e.exhaust_k;
        tm += dm * ((dm > 0 ? enthalpy(incoming) : enthalpy(tm)) - internal(tm)) /
              (2 * s.mass * cv);
        pm = (s.mass + dm / 2) * R * tm / vm;
        row.heat = heat;
        row.enthalpy = dm * enthalpy(dm > 0 ? incoming : tm);
        row.wall = loss(e, vm, pm, tm, dt);
        row.work = pm * dv;
        s.energy += heat + row.enthalpy - row.wall - row.work;
        s.mass += dm;
        if (!(s.mass > 0))
            throw std::domain_error("Mass depleted. Refine the angular step.");
        s.t = temperature(s.energy / s.mass, tm);
    }
}
} // anonymous namespace

Result periodic(const Engine &e, int resolution) {
    double m = e.exhaust_pa * volume(e, -360) / (R * e.exhaust_k);
    State s{m, m * internal(e.exhaust_k), e.exhaust_k};
    Result out{};
    for (int i = 1; i <= 50; ++i) {
        State old = s;
        integrate(out, e, s, resolution, -360, 360, true, 0);
        out.cycles = i;
        out.closure = std::max(std::abs(s.mass / old.mass - 1), std::abs(s.t / old.t - 1));
        if (out.closure < 1e-7)
            return out;
    }
    throw std::runtime_error("No periodic solution within 50 cycles. Check gas exchange.");
}

Result closed(const Engine &e, int resolution, double start, double end, double mass,
              double pressure, double heat) {
    double t = pressure * volume(e, start) / (mass * R);
    if (!(t >= 200 && t <= 6000))
        throw std::invalid_argument("Invalid initial temperature");
    State s{mass, mass * internal(t), t};
    Result out{};
    integrate(out, e, s, resolution, start, end, false, heat);
    out.cycles = 1;
    return out;
}
} // namespace lab
