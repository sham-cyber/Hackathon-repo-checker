#include <json/json.h>
#include <string>

static Json::Value sampleArray() {
  Json::Value value(Json::arrayValue);
  value.append("alpha");
  value.append("beta");
  return value;
}

static Json::Value longArray() {
  Json::Value value(Json::arrayValue);
  for (int i = 0; i < 10; ++i) value.append("abcdef");
  return value;
}

int main(int argc, char** argv) {
  if (argc != 2) return 2;
  Json::StreamWriterBuilder builder;
  builder["indentation"] = "  ";
  builder["commentStyle"] = "None";
  if (std::string(argv[1]) == "small-margin") {
    builder["rightMargin"] = 5;
    const std::string actual = Json::writeString(builder, sampleArray());
    return actual.find('\n') < actual.size() - 1 ? 0 : 1;
  }
  if (std::string(argv[1]) == "raised-margin") {
    builder["rightMargin"] = 120;
    const std::string actual = Json::writeString(builder, longArray());
    return actual.find('\n') == std::string::npos ? 0 : 1;
  }
  return 2;
}
