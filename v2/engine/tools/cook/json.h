// Small read-only JSON for cooker inputs.
#pragma once
#include <cstdlib>
#include <map>
#include <stdexcept>
#include <string>
#include <vector>
struct Json {
  enum T { Null, Bool, Num, Str, Arr, Obj } type = Null;
  double num = 0; std::string str; std::vector<Json> arr; std::map<std::string, Json> obj;
  static Json parse(const std::string& s) { const char* p = s.c_str(); Json j = val(p); return j; }
  bool has(const char* k) const { return obj.count(k) > 0; }
  const Json& operator[](const char* k) const { static Json none; auto i = obj.find(k); return i == obj.end() ? none : i->second; }
  const Json& operator[](size_t i) const { return arr.at(i); }
  const Json& operator[](int i) const { return arr.at(size_t(i)); }
  const Json& operator[](uint32_t i) const { return arr.at(i); }
  size_t size() const { return arr.size(); }
  double n(double d = 0) const { return type == Num || type == Bool ? num : d; }
  std::string s(const char* d = "") const { return type == Str ? str : d; }
  void vec(float* o, int c) const { for (int i = 0; i < c && i < (int)arr.size(); i++) o[i] = float(arr[i].num); }
 private:
  static void ws(const char*& p) { while (*p == ' ' || *p == '\n' || *p == '\r' || *p == '\t') p++; }
  static Json val(const char*& p) {
    ws(p); Json j;
    if (*p == '{') { j.type = Obj; p++; ws(p);
      while (*p != '}') { ws(p); if (*p != '"') fail(p); std::string k = val(p).str; ws(p); if (*p++ != ':') fail(p); j.obj[k] = val(p); ws(p); if (*p == ',') p++; else if (*p != '}') fail(p); ws(p);} p++; }
    else if (*p == '[') { j.type = Arr; p++; ws(p); while (*p != ']') { j.arr.push_back(val(p)); ws(p); if (*p == ',') p++; else if (*p != ']') fail(p); ws(p);} p++; }
    else if (*p == '"') { j.type = Str; p++; while (*p && *p != '"') { if (*p == '\\') { p++; char c = *p++; j.str += c == 'n' ? '\n' : c == 't' ? '\t' : c; if (c == 'u') p += 4; } else j.str += *p++; } if (*p) p++; }
    else if (*p == 't') { j.type = Bool; j.num = 1; p += 4; } else if (*p == 'f') { j.type = Bool; p += 5; } else if (*p == 'n') p += 4;
    else { char* e; j.type = Num; j.num = strtod(p, &e); if (e == p) fail(p); p = e; }
    return j;
  }
  [[noreturn]] static void fail(const char* p) { throw std::runtime_error(std::string("JSON error near: ") + std::string(p).substr(0, 40)); }
};
