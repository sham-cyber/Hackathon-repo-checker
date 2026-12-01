# Local fail-before/pass-after demo

All five packages were validated on a disposable checkout of JsonCpp 1.9.8 at commit `8519b8381f3c741ad1421f88237b1deda0b11412`. The source checkout was not modified.

| Seed | Export folder | Task | Baseline reward | Reference reward | Upstream tests | Baseline seconds | Post-patch seconds | Harbor |
|---:|---|---|---:|---:|---|---:|---:|---|
| 0 | `seed-0-escape-forward-slashes` | escape-forward-slashes | 0.0 | 1.0 | pass / pass | 29.804 | 9.099 | pending |
| 1 | `seed-1-omit-null-object-members` | omit-null-object-members | 0.0 | 1.0 | pass / pass | 30.955 | 8.841 | pending |
| 2 | `seed-2-configurable-right-margin` | configurable-right-margin | 0.0 | 1.0 | pass / pass | 28.481 | 9.225 | pending |
| 3 | `seed-3-safe-integer-predicate` | safe-integer-predicate | 0.0 | 1.0 | pass / pass | 31.478 | 29.233 | pending |
| 4 | `seed-4-json-pointer-lookup` | json-pointer-lookup | 0.0 | 1.0 | pass / pass | 29.304 | 25.692 | pending |

Every baseline reward was `0.0` while the upstream suite passed; after applying `solution/solve.sh`, every feature score was `1.0` and upstream tests still passed. Each run executed all three CTest targets; the existing JsonCpp test binary reports 127 internal tests.

Coverage is `unsupported` because no `gcovr` adapter is installed/configured; baseline/post percentages and deltas remain null. Harbor `nop`, `oracle`, and model-agent trials were not started, so all Harbor statuses remain `pending`.

Commands: `cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DJSONCPP_WITH_TESTS=ON`; `cmake --build build --parallel 2`; `ctest --test-dir build --output-on-failure`; compile and run each package’s `tests/feature_test.cpp` cases. The manifest records the per-phase invocation and toolchain versions.
