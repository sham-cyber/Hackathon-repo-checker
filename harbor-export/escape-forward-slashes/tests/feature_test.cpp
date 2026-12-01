#include <json/json.h>
#include <string>

int main(int argc, char** argv) {
  if (argc != 2) return 2;
  Json::StreamWriterBuilder builder;
  builder["indentation"] = "";
  builder["escapeForwardSlashes"] = true;
  if (std::string(argv[1]) == "string-value") {
    const std::string actual = Json::writeString(builder, Json::Value("https://a/b"));
    return actual == "\"https:\\/\\/a\\/b\"" ? 0 : 1;
  }
  if (std::string(argv[1]) == "object-key") {
    Json::Value value;
    value["/api/v1"] = "ok";
    const std::string actual = Json::writeString(builder, value);
    return actual == "{\"\\/api\\/v1\":\"ok\"}" ? 0 : 1;
  }
  return 2;
}
