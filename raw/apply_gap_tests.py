import os, shutil
base = os.path.expanduser("~/blood-build/src/apps/bjq")
lp = os.path.join(base, "language_tests.blood")
if not os.path.exists(lp + ".orig"):
    shutil.copy(lp, lp + ".orig")
s = open(lp, encoding="utf-8").read()
anchor = 'test "formatters @text through @base64d and @tsv NUL escape match jq" {\n    check_eval(FMT)?\n    check_null(FMT_NULL)?\n}\n'
block = '/// `@urid` (jq 1.8) percent-decodes; `_strindices` is jq\'s internal string-index builtin;\n/// type errors keep jq\'s 30-byte value preview and bsearch\'s "cannot be searched from".\npriv const GAP_CASES: [(str, str, str); 14] = [\n    ("@urid", "\\"%CE%BC\\"", "\\"μ\\""),\n    ("@urid", "\\"%61%62\\"", "\\"ab\\""),\n    ("@urid", "123", "\\"123\\""),\n    ("@urid", "true", "\\"true\\""),\n    ("\\"a%2Fb\\" | @urid", "null", "\\"a/b\\""),\n    ("_strindices(\\"aa\\")", "\\"aaa\\"", "[0,1]"),\n    ("_strindices(\\"bc\\")", "\\"abcabc\\"", "[1,4]"),\n    ("_strindices(\\"\\")", "\\"abc\\"", "[]"),\n    ("try _strindices(\\"abc\\") catch .", "123", "\\"number (123) cannot be searched, as it is not a string\\""),\n    ("try _strindices(123) catch .", "\\"abc\\"", "\\"number (123) is not a string\\""),\n    ("try (\\"aa\\" | bsearch(0)) catch .", "null", "\\"string (\\\\\\"aa\\\\\\") cannot be searched from\\""),\n    ("try (-.) catch .", "\\"very-long-long-long-long-string\\"", "\\"string (\\\\\\"very-long-long-long-long...\\\\\\") cannot be negated\\""),\n    ("try (.-.) catch .", "\\"very-long-long-long-long-string\\"", "\\"string (\\\\\\"very-long-long-long-long...\\\\\\") and string (\\\\\\"very-long-long-long-long...\\\\\\") cannot be subtracted\\""),\n    ("try join(\\",\\") catch .", "[\\"1\\",\\"2\\",{\\"a\\":{\\"b\\":{\\"c\\":33}}}]", "\\"string (\\\\\\"1,2,\\\\\\") and object ({\\\\\\"a\\\\\\":{\\\\\\"b\\\\\\":{\\\\\\"c\\\\\\":33}}}) cannot be added\\""),\n]\npriv const URID_BAD: [(str, str); 4] = [\n    ("@urid", "\\"%\\""),\n    ("@urid", "\\"%zz\\""),\n    ("@urid", "\\"%C3\\""),\n    ("@urid", "\\"a%FFb\\""),\n]\ntest "formatter @urid, _strindices, bsearch type error and 30-byte previews match jq" {\n    check_eval(GAP_CASES)?\n    check_faults(URID_BAD) { k => k is .Runtime }\n}\n'
assert s.count(anchor) == 1
if "GAP_CASES" not in s:
    s = s.replace(anchor, anchor + "\n" + block, 1)
    open(lp, "w", encoding="utf-8").write(s)
print("gap tests added")
