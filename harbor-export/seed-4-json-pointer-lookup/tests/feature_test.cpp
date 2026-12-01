#include <json/json.h>
#include <string>

int main(int argc, char** argv) {
  if (argc != 2) return 2;
  Json::Value root;
  root["a/b"]["~key"] = 7;
  root["items"] = Json::Value(Json::arrayValue);
  root["items"].append("first");
  root["items"].append("second");
  const std::string test(argv[1]);
  if (test == "root") return root.findByJsonPointer("") == &root ? 0 : 1;
  if (test == "escaped-object-keys") {
    const Json::Value* found = root.findByJsonPointer("/a~1b/~0key");
    return found && found->asInt() == 7 ? 0 : 1;
  }
  if (test == "array-index") {
    const Json::Value* found = root.findByJsonPointer("/items/1");
    return found && found->asString() == "second" ? 0 : 1;
  }
  if (test == "invalid-escape") {
    return root.findByJsonPointer("/a~2b") == nullptr ? 0 : 1;
  }
  if (test == "invalid-index") {
    return root.findByJsonPointer("/items/01") == nullptr ? 0 : 1;
  }
  if (test == "missing-path") {
    return root.findByJsonPointer("/missing") == nullptr &&
                   root.findByJsonPointer("/items/0/child") == nullptr
               ? 0 : 1;
  }
  return 2;
}
