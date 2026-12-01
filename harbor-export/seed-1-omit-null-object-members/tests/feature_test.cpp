#include <json/json.h>
#include <string>

static Json::StreamWriterBuilder builder() {
  Json::StreamWriterBuilder result;
  result["indentation"] = "";
  result["omitNullObjectMembers"] = true;
  return result;
}

int main(int argc, char** argv) {
  if (argc != 2) return 2;
  if (std::string(argv[1]) == "top-level") {
    Json::Value value;
    value["keep"] = 1;
    value["drop"] = Json::Value(Json::nullValue);
    const std::string actual = Json::writeString(builder(), value);
    return actual == "{\"keep\":1}" ? 0 : 1;
  }
  if (std::string(argv[1]) == "nested-object") {
    Json::Value value;
    value["nested"]["keep"] = true;
    value["nested"]["drop"] = Json::Value(Json::nullValue);
    const std::string actual = Json::writeString(builder(), value);
    return actual == "{\"nested\":{\"keep\":true}}" ? 0 : 1;
  }
  if (std::string(argv[1]) == "all-null") {
    Json::Value value;
    value["drop"] = Json::Value(Json::nullValue);
    const std::string actual = Json::writeString(builder(), value);
    return actual == "{}" ? 0 : 1;
  }
  return 2;
}
