from pybind11.setup_helpers import Pybind11Extension, build_ext
from setuptools import setup

setup(
    package_data={"enginesim": ["icons/*.svg"]},
    ext_modules=[
        Pybind11Extension(
            "enginesim._core",
            ["native/bindings.cpp", "native/cycle.cpp"],
            depends=["native/cycle.hpp"],
            cxx_std=20,
        )
    ],
    cmdclass={"build_ext": build_ext},
)
