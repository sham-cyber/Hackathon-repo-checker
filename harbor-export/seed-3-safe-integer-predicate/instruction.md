# Expose a JSON safe-integer predicate

## Repository baseline

- Repository: https://github.com/open-source-parsers/jsoncpp
- Commit: `8519b8381f3c741ad1421f88237b1deda0b11412`
- License: MIT

## Goal

Add Value::isSafeInteger() for JSON numbers that are finite, integral, and within the inclusive JavaScript safe-integer range [-(2^53-1), 2^53-1]. Reject fractional values, non-finite values, strings, booleans, and integers outside the range.

## Requirements

- Keep existing public behavior unless the requested setting/API is used.
- Add tests for the listed behavior and preserve all upstream regression tests.
- Do not add external runtime services, credentials, or network-dependent tests.
- The verifier gives partial credit only for passing feature cases after all upstream regression tests pass.

## Verification

Run the native test command:

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DJSONCPP_WITH_TESTS=ON
cmake --build build --parallel 2
ctest --test-dir build --output-on-failure
```

The Harbor verifier also compiles `tests/feature_test.cpp` and runs the cases in
`tests/fail_to_pass.json`. Do not change the test contract or reward file.
