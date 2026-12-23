#pragma once
#include <vector>

namespace lab {
struct Engine {
    double bore, stroke, rod, compression, rpm;
    double intake_pa, intake_k, exhaust_pa, exhaust_k;
    double inlet_area, outlet_area, intake_close, exhaust_open;
    double heat_per_kg, burn_start, burn_duration, wall_k;
    bool heat_transfer;
    // Peak curtain / seat ratio. The legacy effective-area law uses unity.
    double intake_ratio, exhaust_ratio;
};

struct Sample {
    double angle, volume, pressure, temperature, mass, energy;
    // Interval averages / integrals from this boundary to the next.
    double intake, exhaust, work, heat, wall, enthalpy;
};
struct Result {
    std::vector<Sample> trace;
    int cycles;
    double closure;
};

double volume(const Engine &, double degrees);
double cp(double temperature);
double enthalpy(double temperature);
double flux(double upstream, double downstream, double temperature);
Result periodic(const Engine &, int steps_per_degree);
Result closed(const Engine &, int steps_per_degree, double start_deg, double end_deg,
              double mass, double pressure, double heat);
} // namespace lab
