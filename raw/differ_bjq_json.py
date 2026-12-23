import os, subprocess

TOOLS = r"C:\Users\Administrator\.cache\tmp\blood-tools"
BJQ = os.path.join(TOOLS, "bin-bjq", "bjq.exe")
JQ = os.path.join(TOOLS, "jq.exe")
BASE = r"C:\Users\Administrator\.cache\tmp\blood-bench\bjq-json-fuzz"
os.makedirs(BASE, exist_ok=True)

cases = [
    ("nan_lower", b'{"x": NaN}\n', ["."]),
    ("nan_caps", b'{"x": Nan}\n', ["."]),
    ("infinity", b'{"x": Infinity}\n', ["."]),
    ("neg_infinity", b'{"x": -Infinity}\n', ["."]),
    ("big_u64", b'18446744073709551615\n', ["."]),
    ("big_int_over", b'99999999999999999999999999999999999999\n', ["."]),
    ("big_float", b'1e400\n', ["."]),
    ("neg_zero", b'-0\n', ["."]),
    ("dup_keys", b'{"a":1,"a":2}\n', ["."]),
    ("dup_keys_sort", b'{"b":1,"a":2,"b":3}\n', ["-S", "."]),
    ("lone_surrogate", b'"\\ud800"\n', ["."]),
    ("surrogate_pair", b'"\\ud83d\\ude00"\n', ["."]),
    ("bad_surrogate_pair", b'"\\ud83d\\u0041"\n', ["."]),
    ("invalid_utf8", b'"\xff\xfe"\n', ["."]),
    ("bom", b'\xef\xbb\xbf{"a":1}\n', ["."]),
    ("trailing_comma", b'[1,2,]\n', ["."]),
    ("comment", b'{"a":1 /* c */}\n', ["."]),
    ("single_quote", b"{'a':1}\n", ["."]),
    ("unquoted_key", b'{a:1}\n', ["."]),
    ("trailing_garbage", b'{"a":1} x\n', ["."]),
    ("two_values", b'{"a":1}\n{"b":2}\n', ["."]),
    ("two_values_slurp", b'{"a":1}\n{"b":2}\n', ["-s", "."]),
    ("two_values_slurp_c", b'{"a":1}\n{"b":2}\n', ["-s", "-c", "."]),
    ("empty_input", b'', ["."]),
    ("empty_input_slurp", b'', ["-s", "."]),
    ("raw_null_byte", b'"a\x00b"\n', ["."]),
    ("raw_ctrl_tab", b'"a\tb"\n', ["."]),
    ("raw_newline_in_str", b'"a\nb"\n', ["."]),
    ("escaped_solidus", b'"a\\/b"\n', ["."]),
    ("leading_zeros", b'01\n', ["."]),
    ("plus_number", b'+1\n', ["."]),
    ("dot_number", b'.5\n', ["."]),
    ("exp_number", b'1E+2\n', ["."]),
    ("hex_number", b'0x1f\n', ["."]),
    ("huge_nesting_64", b'[' * 64 + b']' * 64 + b'\n', ["."]),
    ("nesting_65", b'[' * 65 + b']' * 65 + b'\n', ["."]),
    ("nesting_300", b'[' * 300 + b']' * 300 + b'\n', ["."]),
    ("deep_object", b'{"a":' * 100 + b'1' + b'}' * 100 + b'\n', ["-c", "."]),
    ("unicode_escape_case", b'"\\u00E9\\u00e9"\n', ["-a", "."]),
    ("raw_unicode", '"caf\u00e9 \u6f22\u5b57 \U0001f600"\n'.encode("utf-8"), ["."]),
    ("escape_all_ctrl", b'"\\u0000\\u001f\\u007f"\n', ["."]),
    ("tab_ws", b' \t\r\n {"a" : [ 1 , 2 ] }\r\n', ["-c", "."]),
    ("stream_pairs", b'{"a":[1,2]}\n', ["--stream", "."]),
    ("stream_docs", b'{"a":[1,2]}\n{"b":3}\n', ["--stream", "."]),
    ("seq_mode", b'\x1e{"a":1}\n\x1e{"b":2}\n', ["--seq", "."]),
    ("ascii_output", '"caf\u00e9 \U0001f600"\n'.encode("utf-8"), ["-a", "."]),
    ("raw_output", b'"a\\nb"\n', ["-r", "."]),
    ("join_output", b'"a"\n"b"\n', ["-j", "."]),
    ("raw_input", b'a\nb\n', ["-R", "."]),
    ("raw_input_slurp", b'a\nb\n', ["-R", "-s", "."]),
    ("raw_output0", b'"a"\n"b"\n', ["--raw-output0", "."]),
    ("huge_line_1mb", b'"' + b'a' * (1024 * 1024) + b'"\n', ["-r", "length"]),
    ("pair_of_numbers", b'{"a":1e-7,"b":123456789012345678}\n', ["-c", "."]),
    ("float_precision", b'0.1\n1e-5\n1.7976931348623157e308\n5e-324\n', ["-c", "."]),
    ("negative_exp", b'-1.5e-10\n', ["."]),
    ("key_with_null_char", b'{"a\\u0000b":1}\n', ["-c", "."]),
    ("keys_order_no_sort", b'{"z":1,"a":2,"m":3}\n', ["-c", "."]),
    ("unicode_key_sort", '{"é":1,"e":2,"z":3}\n'.encode("utf-8"), ["-S", "-c", "."]),
    ("args_mode", b'null\n', ["-n", "--args", "-c", "$ARGS"]),
    ("jsonargs_mode", b'null\n', ["-n", "--jsonargs", "-c", "$ARGS"]),
    ("null_input_missing", b'', ["-e", "null"]),
    ("exit_false", b'false\n', ["-e", "."]),
    ("exit_null", b'null\n', ["-e", "."]),
    ("exit_empty_out", b'{"a":1}\n', ["-e", "empty"]),
    ("no_output_rc", b'{"a":1}\n', ["empty"]),
    ("parse_error_rc", b'{bad}\n', ["."]),
    ("unknown_flag", b'{}\n', ["--no-such-flag", "."]),
    ("unknown_builtin", b'{}\n', ["nosuchfunc"]),
    ("type_error", b'1\n', [".[0]"]),
    ("divide_zero", b'null\n', ["-n", "1/0"]),
    ("bad_regex_rt", b'"a"\n', ['test("[")']),
]

def run(exe, args, data):
    try:
        p = subprocess.run([exe] + args, input=data, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=20)
        return p.returncode, p.stdout.replace(b"\r\n", b"\n"), p.stderr.replace(b"\r\n", b"\n")
    except subprocess.TimeoutExpired:
        return "TIMEOUT", b"", b""

mis = 0
for name, data, args in cases:
    rb, ob, eb = run(BJQ, args, data)
    rr, orr, er = run(JQ, args, data)
    same_rc = (rb == rr)
    same_out = (ob == orr)
    if same_rc and same_out:
        continue
    mis += 1
    print(f"DIFF {name:22s} rc bjq={rb} jq={rr} out_same={same_out}")
    print("   in :", data[:80])
    print("   bjq out:", ob[:160], "err:", eb[:160])
    print("   jq  out:", orr[:160], "err:", er[:160])
print(f"\ntotal={len(cases)} diffs={mis}")
