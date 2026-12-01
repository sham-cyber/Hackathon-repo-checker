# Run report: Expose a JSON safe-integer predicate

- Local validation: **valid**
- Baseline reward: `0.0`
- Reference reward: `1.0`
- Baseline regressions passed: `True`
- Post-patch regressions passed: `True`
- Coverage: `unsupported` — No native gcovr adapter is configured in this build.
- Toolchain: cmake=cmake version 3.31.6, c++=g++ (GCC) 16.2.0, ctest=ctest version 3.31.6, python3=Python 3.13.11
- Baseline check time: `31.478` seconds
- Post-patch check time: `29.233` seconds
- Harbor nop/oracle/agent trials: `pending` (not started)
- Target commit: `8519b8381f3c741ad1421f88237b1deda0b11412`
- Target files: `include/json/value.h`, `src/lib_json/json_value.cpp`

## Commands

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DJSONCPP_WITH_TESTS=ON && cmake --build build --parallel 2 && ctest --test-dir build --output-on-failure && c++ -std=c++11 -Iinclude tests/feature_test.cpp -Lbuild/lib -ljsoncpp
```

The validation ran in a disposable clone of the target repository. It did not
modify the target checkout. A task is marked valid only when baseline reward is
0, upstream regressions pass, and the reference implementation scores 1.
