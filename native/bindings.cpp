#include "cycle.hpp"
#include <cmath>
#include <pybind11/numpy.h>
#include <pybind11/pybind11.h>
#include <utility>

namespace py = pybind11;

lab::Engine read_engine(const py::dict &values) {
    auto get = [&](const char *name) {
        double value = py::cast<double>(values[name]);
        if (!std::isfinite(value))
            throw py::value_error(name);
        return value;
    };
    return {get("bore"),          get("stroke"),       get("rod"),
            get("compression"),   get("rpm"),          get("intake_pa"),
            get("intake_k"),      get("exhaust_pa"),   get("exhaust_k"),
            get("inlet_area"),    get("outlet_area"),  get("intake_close"),
            get("exhaust_open"),  get("heat_per_kg"),  get("burn_start"),
            get("burn_duration"), get("wall_k"),       py::cast<bool>(values["heat_transfer"]),
            get("intake_ratio"),  get("exhaust_ratio")};
}

py::tuple run(const py::dict &values, int resolution, py::object initial) {
    auto e = read_engine(values);
    if (resolution < 1 || resolution > 32)
        throw py::value_error("Use 1–32 steps per degree");
    lab::Result result;
    if (initial.is_none()) {
        py::gil_scoped_release release;
        result = lab::periodic(e, resolution);
    } else {
        auto get = [&](const char *name) { return py::cast<double>(initial[name]); };
        double start = get("start"), end = get("end");
        if (!(start >= -360 && end <= 360 && end > start))
            throw py::value_error("Invalid angle interval");
        result =
            lab::closed(e, resolution, start, end, get("mass"), get("pressure"), get("heat"));
    }

    py::array_t<double> trace({static_cast<int>(result.trace.size()), 12});
    auto buf = trace.mutable_unchecked<2>();
    int i = 0;
    for (const auto &s : result.trace) {
        int j = 0;
        for (double x : {s.angle, s.volume, s.pressure, s.temperature, s.mass, s.energy,
                         s.intake, s.exhaust, s.work, s.heat, s.wall, s.enthalpy}) {
            buf(i, j++) = x;
        }
        ++i;
    }
    return py::make_tuple(std::move(trace), result.cycles, result.closure);
}

PYBIND11_MODULE(_core, m) {
    m.def("run", &run);
    m.def("cp", &lab::cp);
    m.def("enthalpy", &lab::enthalpy);
    m.def("flux", &lab::flux);
    m.def("volume", [](const py::dict &values, double angle) {
        return lab::volume(read_engine(values), angle);
    });
}
