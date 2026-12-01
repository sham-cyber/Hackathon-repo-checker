# JsonCpp Harbor export

This folder contains five self-contained Harbor task packages, one for each
seeded feature family. Each package pins the same JsonCpp 1.9.8 commit:

`8519b8381f3c741ad1421f88237b1deda0b11412`

The local manifests and run reports record the baseline reward, reference
reward, upstream regression result, exact commands, and timings. A package is
marked locally valid only when the feature reward is `0.0` before its reference
patch and `1.0` after it, with all three upstream CTest targets passing in both
phases.

See `demo.md` for aggregate fail-before/pass-after evidence and
`seed-comparison.md` / `seed-comparison.json` for the five-seed comparison.
Coverage is explicitly unsupported in these reports because the C++ coverage
adapter is not configured.

No Harbor or model-agent trial was started during generation. Every
`harbor_status` remains `pending` until a real Harbor `nop`/`oracle` trial (and
any optional agent run) is recorded.

Run a package from the repository root with Harbor 0.25.x and Docker installed:

```sh
harbor run -p ./harbor-export/seed-0-escape-forward-slashes -a nop
harbor run -p ./harbor-export/seed-0-escape-forward-slashes -a oracle
```

The package includes its own pinned source archive and does not clone the
target during task execution. Docker image creation may still need its base
image and build dependencies from a local cache or configured package mirror.
