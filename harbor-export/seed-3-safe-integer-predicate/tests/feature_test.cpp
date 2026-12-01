#include <json/json.h>
#include <string>

int main(int argc, char** argv) {
  if (argc != 2) return 2;
  const std::string test(argv[1]);
  if (test == "signed-boundary") {
    return Json::Value(Json::Int64(9007199254740991LL)).isSafeInteger() &&
                   Json::Value(Json::Int64(-9007199254740991LL)).isSafeInteger()
               ? 0 : 1;
  }
  if (test == "outside-boundary") {
    return !Json::Value(Json::Int64(9007199254740992LL)).isSafeInteger() &&
                   !Json::Value(Json::Int64(-9007199254740992LL)).isSafeInteger()
               ? 0 : 1;
  }
  if (test == "integral-real") {
    return Json::Value(42.0).isSafeInteger() ? 0 : 1;
  }
  if (test == "fractional-real") {
    return !Json::Value(42.5).isSafeInteger() ? 0 : 1;
  }
  if (test == "non-number") {
    return !Json::Value("42").isSafeInteger() &&
                   !Json::Value(true).isSafeInteger()
               ? 0 : 1;
  }
  return 2;
}
