# Third-party software

Vaga Local integrates python-jobspy 1.5.0 as a dependency; no upstream source
was copied into this repository.

- JobSpy: https://github.com/speedyapply/JobSpy — MIT.
- Python/Tk: Python and Tcl/Tk respective licenses.
- PyInstaller (build tool): GPL with bootloader exception; see upstream terms.

Retain upstream license files for every bundled dependency when distributing
binaries. Transitive licenses must be inventoried before a public binary release.
The root MIT license covers our own code, not all dependencies.
