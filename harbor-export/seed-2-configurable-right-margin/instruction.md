# Make the pretty-writer margin configurable

## Repository baseline

- Repository: https://github.com/open-source-parsers/jsoncpp
- Commit: `8519b8381f3c741ad1421f88237b1deda0b11412`
- License: MIT

## Goal

Expose the existing styled-writer right margin as the StreamWriterBuilder setting rightMargin, defaulting to 74. A small configured margin must cause long arrays to wrap while the default keeps short arrays on one line.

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
