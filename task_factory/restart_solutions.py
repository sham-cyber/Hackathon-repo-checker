"""Reference transformations for the JsonCpp 1.9.8 starter baseline."""

from __future__ import annotations

from pathlib import Path


class SolutionTransformError(RuntimeError):
    pass


def _replace_once(root: Path, relative_path: str, old: str, new: str) -> None:
    path = root / relative_path
    text = path.read_text(encoding="utf-8")
    count = text.count(old)
    if count != 1:
        raise SolutionTransformError(
            f"expected one anchor in {relative_path}, found {count}"
        )
    path.write_text(text.replace(old, new, 1), encoding="utf-8", newline="\n")


def _replace_once_in_region(
    root: Path,
    relative_path: str,
    region_start: str,
    region_end: str,
    old: str,
    new: str,
) -> None:
    path = root / relative_path
    text = path.read_text(encoding="utf-8")
    start = text.find(region_start)
    end = text.find(region_end, start + len(region_start))
    if start < 0 or end < 0:
        raise SolutionTransformError(f"could not locate region in {relative_path}")
    region = text[start:end]
    count = region.count(old)
    if count != 1:
        raise SolutionTransformError(
            f"expected one anchor in {relative_path} region, found {count}"
        )
    updated = region.replace(old, new, 1)
    path.write_text(text[:start] + updated + text[end:], encoding="utf-8", newline="\n")


def escape_forward_slashes(root: Path) -> None:
    source = "src/lib_json/json_writer.cpp"
    _replace_once(
        root,
        source,
        """static String valueToQuotedStringN(const char* value, size_t length,
                                   bool emitUTF8 = false) {""",
        """static String valueToQuotedStringN(const char* value, size_t length,
                                   bool emitUTF8 = false,
                                   bool escapeForwardSlashes = false) {""",
    )
    _replace_once(
        root,
        source,
        "  if (!doesAnyCharRequireEscaping(value, length))",
        "  if (!escapeForwardSlashes && !doesAnyCharRequireEscaping(value, length))",
    )
    _replace_once(
        root,
        source,
        """    // case '/':
    // Even though \\/ is considered a legal escape in JSON, a bare
    // slash is also legal, so I see no reason to escape it.
    // (I hope I am not misunderstanding something.)
    // blep notes: actually escaping \\/ may be useful in javascript to avoid </
    // sequence.
    // Should add a flag to allow this compatibility mode and prevent this
    // sequence from occurring.
    default: {""",
        """    case '/':
      if (escapeForwardSlashes)
        result += "\\\\/";
      else
        appendRaw(result, '/');
      break;
    default: {""",
    )
    _replace_once(
        root,
        source,
        """                          bool emitUTF8, unsigned int precision,
                          PrecisionType precisionType);""",
        """                          bool emitUTF8, bool escapeForwardSlashes,
                          unsigned int precision, PrecisionType precisionType);""",
    )
    _replace_once(
        root,
        source,
        """  bool emitUTF8_ : 1;
  unsigned int precision_;""",
        """  bool emitUTF8_ : 1;
  bool escapeForwardSlashes_ : 1;
  unsigned int precision_;""",
    )
    _replace_once(
        root,
        source,
        """    bool emitUTF8, unsigned int precision, PrecisionType precisionType)
    : rightMargin_(74), indentation_(std::move(indentation)), cs_(cs),""",
        """    bool emitUTF8, bool escapeForwardSlashes, unsigned int precision,
    PrecisionType precisionType)
    : rightMargin_(74), indentation_(std::move(indentation)), cs_(cs),""",
    )
    _replace_once(
        root,
        source,
        """      useSpecialFloats_(useSpecialFloats), emitUTF8_(emitUTF8),
      precision_(precision), precisionType_(precisionType) {}""",
        """      useSpecialFloats_(useSpecialFloats), emitUTF8_(emitUTF8),
      escapeForwardSlashes_(escapeForwardSlashes), precision_(precision),
      precisionType_(precisionType) {}""",
    )
    _replace_once(
        root,
        source,
        "valueToQuotedStringN(str, static_cast<size_t>(end - str), emitUTF8_)",
        """valueToQuotedStringN(str, static_cast<size_t>(end - str), emitUTF8_,
                                     escapeForwardSlashes_)""",
    )
    _replace_once(
        root,
        source,
        "valueToQuotedStringN(name.data(), name.length(), emitUTF8_)",
        """valueToQuotedStringN(name.data(), name.length(), emitUTF8_,
                             escapeForwardSlashes_)""",
    )
    _replace_once(
        root,
        source,
        """  const bool emitUTF8 = settings_["emitUTF8"].asBool();
  unsigned int pre = settings_["precision"].asUInt();""",
        """  const bool emitUTF8 = settings_["emitUTF8"].asBool();
  const bool escapeForwardSlashes =
      settings_["escapeForwardSlashes"].asBool();
  unsigned int pre = settings_["precision"].asUInt();""",
    )
    _replace_once(
        root,
        source,
        """                                     endingLineFeedSymbol, usf, emitUTF8, pre,
                                     precisionType);""",
        """                                     endingLineFeedSymbol, usf, emitUTF8,
                                     escapeForwardSlashes, pre, precisionType);""",
    )
    _replace_once(
        root,
        source,
        """      "emitUTF8",
      "precision",""",
        """      "emitUTF8",
      "escapeForwardSlashes",
      "precision",""",
    )
    _replace_once(
        root,
        source,
        """  (*settings)["emitUTF8"] = false;
  (*settings)["precision"] = 17;""",
        """  (*settings)["emitUTF8"] = false;
  (*settings)["escapeForwardSlashes"] = false;
  (*settings)["precision"] = 17;""",
    )


def omit_null_object_members(root: Path) -> None:
    source = "src/lib_json/json_writer.cpp"
    _replace_once(
        root,
        source,
        """                          bool emitUTF8, unsigned int precision,
                          PrecisionType precisionType);""",
        """                          bool emitUTF8, bool omitNullObjectMembers,
                          unsigned int precision, PrecisionType precisionType);""",
    )
    _replace_once(
        root,
        source,
        """  bool emitUTF8_ : 1;
  unsigned int precision_;""",
        """  bool emitUTF8_ : 1;
  bool omitNullObjectMembers_ : 1;
  unsigned int precision_;""",
    )
    _replace_once(
        root,
        source,
        """    bool emitUTF8, unsigned int precision, PrecisionType precisionType)
    : rightMargin_(74), indentation_(std::move(indentation)), cs_(cs),""",
        """    bool emitUTF8, bool omitNullObjectMembers, unsigned int precision,
    PrecisionType precisionType)
    : rightMargin_(74), indentation_(std::move(indentation)), cs_(cs),""",
    )
    _replace_once(
        root,
        source,
        """      useSpecialFloats_(useSpecialFloats), emitUTF8_(emitUTF8),
      precision_(precision), precisionType_(precisionType) {}""",
        """      useSpecialFloats_(useSpecialFloats), emitUTF8_(emitUTF8),
      omitNullObjectMembers_(omitNullObjectMembers), precision_(precision),
      precisionType_(precisionType) {}""",
    )
    _replace_once_in_region(
        root,
        source,
        "void BuiltStyledStreamWriter::writeValue(Value const& value)",
        "void BuiltStyledStreamWriter::writeArrayValue",
        """  case objectValue: {
    Value::Members members(value.getMemberNames());
    if (members.empty())""",
        """  case objectValue: {
    Value::Members members;
    for (const auto& name : value.getMemberNames()) {
      if (!omitNullObjectMembers_ || !value[name].isNull())
        members.push_back(name);
    }
    if (members.empty())""",
    )
    _replace_once(
        root,
        source,
        """  const bool emitUTF8 = settings_["emitUTF8"].asBool();
  unsigned int pre = settings_["precision"].asUInt();""",
        """  const bool emitUTF8 = settings_["emitUTF8"].asBool();
  const bool omitNullObjectMembers =
      settings_["omitNullObjectMembers"].asBool();
  unsigned int pre = settings_["precision"].asUInt();""",
    )
    _replace_once(
        root,
        source,
        """                                     endingLineFeedSymbol, usf, emitUTF8, pre,
                                     precisionType);""",
        """                                     endingLineFeedSymbol, usf, emitUTF8,
                                     omitNullObjectMembers, pre, precisionType);""",
    )
    _replace_once(
        root,
        source,
        """      "emitUTF8",
      "precision",""",
        """      "emitUTF8",
      "omitNullObjectMembers",
      "precision",""",
    )
    _replace_once(
        root,
        source,
        """  (*settings)["emitUTF8"] = false;
  (*settings)["precision"] = 17;""",
        """  (*settings)["emitUTF8"] = false;
  (*settings)["omitNullObjectMembers"] = false;
  (*settings)["precision"] = 17;""",
    )


def configurable_right_margin(root: Path) -> None:
    source = "src/lib_json/json_writer.cpp"
    _replace_once(
        root,
        source,
        """                          bool emitUTF8, unsigned int precision,
                          PrecisionType precisionType);""",
        """                          bool emitUTF8, unsigned int rightMargin,
                          unsigned int precision, PrecisionType precisionType);""",
    )
    _replace_once(
        root,
        source,
        """    bool emitUTF8, unsigned int precision, PrecisionType precisionType)
    : rightMargin_(74), indentation_(std::move(indentation)), cs_(cs),""",
        """    bool emitUTF8, unsigned int rightMargin, unsigned int precision,
    PrecisionType precisionType)
    : rightMargin_(rightMargin), indentation_(std::move(indentation)), cs_(cs),""",
    )
    _replace_once(
        root,
        source,
        """  const bool emitUTF8 = settings_["emitUTF8"].asBool();
  unsigned int pre = settings_["precision"].asUInt();""",
        """  const bool emitUTF8 = settings_["emitUTF8"].asBool();
  unsigned int rightMargin = settings_["rightMargin"].asUInt();
  unsigned int pre = settings_["precision"].asUInt();""",
    )
    _replace_once(
        root,
        source,
        """                                     endingLineFeedSymbol, usf, emitUTF8, pre,
                                     precisionType);""",
        """                                     endingLineFeedSymbol, usf, emitUTF8,
                                     rightMargin, pre, precisionType);""",
    )
    _replace_once(
        root,
        source,
        """      "emitUTF8",
      "precision",""",
        """      "emitUTF8",
      "rightMargin",
      "precision",""",
    )
    _replace_once(
        root,
        source,
        """  (*settings)["emitUTF8"] = false;
  (*settings)["precision"] = 17;""",
        """  (*settings)["emitUTF8"] = false;
  (*settings)["rightMargin"] = 74;
  (*settings)["precision"] = 17;""",
    )


def safe_integer_predicate(root: Path) -> None:
    header = "include/json/value.h"
    source = "src/lib_json/json_value.cpp"
    _replace_once(
        root,
        header,
        """  bool isNumeric() const;
  bool isString() const;""",
        """  bool isNumeric() const;
  /// Return true when this number is exactly representable as a JavaScript safe integer.
  bool isSafeInteger() const;
  bool isString() const;""",
    )
    _replace_once(
        root,
        source,
        """bool Value::isNumeric() const { return isDouble(); }

bool Value::isString() const""",
        """bool Value::isNumeric() const { return isDouble(); }

bool Value::isSafeInteger() const {
  static constexpr LargestInt maxSafe = 9007199254740991LL;
  switch (type()) {
  case intValue:
    return value_.int_ >= -maxSafe && value_.int_ <= maxSafe;
  case uintValue:
    return value_.uint_ <= static_cast<LargestUInt>(maxSafe);
  case realValue:
    return std::isfinite(value_.real_) && std::trunc(value_.real_) == value_.real_ &&
           value_.real_ >= -static_cast<double>(maxSafe) &&
           value_.real_ <= static_cast<double>(maxSafe);
  default:
    return false;
  }
}

bool Value::isString() const""",
    )


def json_pointer_lookup(root: Path) -> None:
    header = "include/json/value.h"
    source = "src/lib_json/json_value.cpp"
    _replace_once(
        root,
        header,
        """  bool isMember(const String& key) const;
  /// Same as isMember(String const& key)const""",
        """  bool isMember(const String& key) const;
  /// Find a value using an RFC 6901 JSON Pointer; return nullptr if absent or invalid.
  Value* findByJsonPointer(const String& pointer);
  const Value* findByJsonPointer(const String& pointer) const;
  /// Same as isMember(String const& key)const""",
    )
    _replace_once(
        root,
        source,
        """#include <iostream>
#include <sstream>""",
        """#include <iostream>
#include <limits>
#include <sstream>""",
    )
    _replace_once(
        root,
        source,
        """bool Value::isMember(String const& key) const {
  return isMember(key.data(), key.data() + key.length());
}

Value::Members Value::getMemberNames() const {""",
        """bool Value::isMember(String const& key) const {
  return isMember(key.data(), key.data() + key.length());
}

static bool decodePointerToken(const String& encoded, String& decoded) {
  decoded.clear();
  for (size_t i = 0; i < encoded.size(); ++i) {
    if (encoded[i] != '~') {
      decoded += encoded[i];
      continue;
    }
    if (++i == encoded.size())
      return false;
    if (encoded[i] == '0')
      decoded += '~';
    else if (encoded[i] == '1')
      decoded += '/';
    else
      return false;
  }
  return true;
}

static bool parsePointerIndex(const String& token, ArrayIndex& index) {
  if (token.empty() || (token.size() > 1 && token[0] == '0'))
    return false;
  size_t value = 0;
  for (char digit : token) {
    if (digit < '0' || digit > '9')
      return false;
    const size_t number = static_cast<size_t>(digit - '0');
    if (value > (std::numeric_limits<ArrayIndex>::max() - number) / 10)
      return false;
    value = value * 10 + number;
  }
  index = static_cast<ArrayIndex>(value);
  return true;
}

const Value* Value::findByJsonPointer(const String& pointer) const {
  if (pointer.empty())
    return this;
  if (pointer[0] != '/')
    return nullptr;

  const Value* current = this;
  size_t start = 1;
  while (true) {
    const size_t separator = pointer.find('/', start);
    const String encoded = pointer.substr(
        start, separator == String::npos ? String::npos : separator - start);
    String token;
    if (!decodePointerToken(encoded, token))
      return nullptr;

    if (current->isObject()) {
      if (!current->isMember(token))
        return nullptr;
      current = &(*current)[token];
    } else if (current->isArray()) {
      ArrayIndex index = 0;
      if (!parsePointerIndex(token, index) || !current->isValidIndex(index))
        return nullptr;
      current = &(*current)[index];
    } else {
      return nullptr;
    }

    if (separator == String::npos)
      return current;
    start = separator + 1;
  }
}

Value* Value::findByJsonPointer(const String& pointer) {
  return const_cast<Value*>(
      static_cast<const Value*>(this)->findByJsonPointer(pointer));
}

Value::Members Value::getMemberNames() const {""",
    )


SOLUTIONS = {
    "escape-forward-slashes": escape_forward_slashes,
    "omit-null-object-members": omit_null_object_members,
    "configurable-right-margin": configurable_right_margin,
    "safe-integer-predicate": safe_integer_predicate,
    "json-pointer-lookup": json_pointer_lookup,
}


def apply_solution(task_id: str, target_root: str | Path) -> None:
    try:
        solution = SOLUTIONS[task_id]
    except KeyError as exc:
        raise SolutionTransformError(f"unknown task id: {task_id}") from exc
    solution(Path(target_root))
