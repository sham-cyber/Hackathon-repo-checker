"""Seeded JsonCpp feature tasks for the Innodata Track 1 example."""

from __future__ import annotations

from dataclasses import dataclass


BASE_COMMIT = "8519b8381f3c741ad1421f88237b1deda0b11412"
REPOSITORY_URL = "https://github.com/open-source-parsers/jsoncpp"
TARGET_LICENSE = "MIT"


@dataclass(frozen=True)
class TaskDefinition:
    task_id: str
    family: str
    title: str
    goal: str
    target_files: tuple[str, ...]
    test_cases: tuple[tuple[str, str], ...]
    feature_test_cpp: str


TASKS = (
    TaskDefinition(
        task_id="escape-forward-slashes",
        family="writer-encoding",
        title="Add configurable forward-slash escaping",
        goal=(
            "Add a StreamWriterBuilder setting named escapeForwardSlashes. "
            "When true, escape every forward slash in JSON string values and "
            "object member names as \\/; when false or omitted, preserve the "
            "existing unescaped output."
        ),
        target_files=("src/lib_json/json_writer.cpp",),
        test_cases=(
            ("string-value", "Escapes forward slashes inside string values."),
            ("object-key", "Escapes forward slashes inside object member names."),
        ),
        feature_test_cpp=r'''#include <json/json.h>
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
''',
    ),
    TaskDefinition(
        task_id="omit-null-object-members",
        family="writer-filtering",
        title="Add optional omission of null object members",
        goal=(
            "Add a StreamWriterBuilder setting named omitNullObjectMembers. "
            "When enabled, omit object members whose values are null at every "
            "nesting level; preserve array nulls and the existing default "
            "behavior when the setting is disabled."
        ),
        target_files=("src/lib_json/json_writer.cpp",),
        test_cases=(
            ("top-level", "Omits null members from a top-level object."),
            ("nested-object", "Omits null members from nested objects."),
            ("all-null", "Writes an object with only null members as an empty object."),
        ),
        feature_test_cpp=r'''#include <json/json.h>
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
''',
    ),
    TaskDefinition(
        task_id="configurable-right-margin",
        family="writer-layout",
        title="Make the pretty-writer margin configurable",
        goal=(
            "Expose the existing styled-writer right margin as the "
            "StreamWriterBuilder setting rightMargin, defaulting to 74. A "
            "small configured margin must cause long arrays to wrap while "
            "the default keeps short arrays on one line."
        ),
        target_files=("src/lib_json/json_writer.cpp",),
        test_cases=(
            ("small-margin", "Wraps an array when the configured margin is short."),
            ("raised-margin", "Keeps a long array compact when the configured margin is wider."),
        ),
        feature_test_cpp=r'''#include <json/json.h>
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
''',
    ),
    TaskDefinition(
        task_id="safe-integer-predicate",
        family="value-numeric-safety",
        title="Expose a JSON safe-integer predicate",
        goal=(
            "Add Value::isSafeInteger() for JSON numbers that are finite, "
            "integral, and within the inclusive JavaScript safe-integer range "
            "[-(2^53-1), 2^53-1]. Reject fractional values, non-finite values, "
            "strings, booleans, and integers outside the range."
        ),
        target_files=("include/json/value.h", "src/lib_json/json_value.cpp"),
        test_cases=(
            ("signed-boundary", "Accepts the positive and negative safe-integer limits."),
            ("outside-boundary", "Rejects integers immediately beyond the safe range."),
            ("integral-real", "Accepts an exactly integral real within the safe range."),
            ("fractional-real", "Rejects a fractional real value."),
            ("non-number", "Rejects strings and booleans."),
        ),
        feature_test_cpp=r'''#include <json/json.h>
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
''',
    ),
    TaskDefinition(
        task_id="json-pointer-lookup",
        family="value-navigation",
        title="Add RFC 6901 JSON Pointer lookup",
        goal=(
            "Add const and mutable Value::findByJsonPointer(const String&) "
            "lookups. Support the empty root pointer, object names with RFC "
            "6901 ~0/~1 escapes, and canonical array indexes. Return nullptr "
            "for invalid escapes, malformed indexes, missing members, "
            "out-of-range indexes, and traversal through scalars."
        ),
        target_files=("include/json/value.h", "src/lib_json/json_value.cpp"),
        test_cases=(
            ("root", "Resolves the empty pointer to the root value."),
            ("escaped-object-keys", "Decodes slash and tilde escapes in object keys."),
            ("array-index", "Resolves a canonical array index."),
            ("invalid-escape", "Rejects malformed tilde escapes."),
            ("invalid-index", "Rejects leading-zero array indexes."),
            ("missing-path", "Returns nullptr for missing members and scalar traversal."),
        ),
        feature_test_cpp=r'''#include <json/json.h>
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
''',
    ),
)


TASKS_BY_ID = {task.task_id: task for task in TASKS}
