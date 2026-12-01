#!/usr/bin/env bash
set -uo pipefail

WORKSPACE_ROOT="${WORKSPACE_ROOT:-/workspace}"
TESTS_DIR="${TESTS_DIR:-/tests}"
REWARD_FILE="${HARBOR_REWARD_FILE:-/logs/verifier/reward.txt}"
mkdir -p "$(dirname "$REWARD_FILE")"
printf '0\n' > "$REWARD_FILE"

cd "$WORKSPACE_ROOT" || exit 0
if ! cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DJSONCPP_WITH_TESTS=ON; then
  echo "Environment preflight failed during CMake configure."
  exit 0
fi
if ! cmake --build build --parallel 2; then
  echo "Environment preflight failed during build."
  exit 0
fi
if ! ctest --test-dir build --output-on-failure; then
  echo "Upstream regression suite failed; reward remains 0."
  exit 0
fi

FEATURE_BIN="$(mktemp)"
trap 'rm -f "$FEATURE_BIN"' EXIT
if ! c++ -std=c++11 -I"$WORKSPACE_ROOT/include" \
    "$TESTS_DIR/feature_test.cpp" -L"$WORKSPACE_ROOT/build/lib" \
    -Wl,-rpath,"$WORKSPACE_ROOT/build/lib" -ljsoncpp -o "$FEATURE_BIN"; then
  echo "Feature tests did not compile; reward remains 0."
  exit 0
fi

passed=0
total=0
for case_name in root escaped-object-keys array-index invalid-escape invalid-index missing-path; do
  total=$((total + 1))
  if "$FEATURE_BIN" "$case_name"; then
    passed=$((passed + 1))
    echo "PASS $case_name"
  else
    echo "FAIL $case_name"
  fi
done
if [ "$total" -gt 0 ]; then
  score="$(awk -v passed="$passed" -v total="$total" 'BEGIN { printf "%.4f", passed / total }')"
  printf '%s\n' "$score" > "$REWARD_FILE"
  echo "Feature score: $passed/$total = $score"
fi
