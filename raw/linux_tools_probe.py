#!/usr/bin/env python3
"""Differential probe of Blood's CLI tools (built from dev) against Linux reference tools."""
import os, subprocess, sys

ROOT = os.path.expanduser("~/blood-build")
PL = os.path.join(ROOT, "pl")
TOOLS = os.path.join(ROOT, "tools")
REF = os.path.join(ROOT, "ref")
ENV = dict(os.environ, LC_ALL="C.UTF-8", LANG="C.UTF-8", TZ="UTC", HOME="/tmp/nohome")

def run(binpath, args, stdin=b""):
    p = subprocess.run([binpath] + args, cwd=PL, input=stdin, stdout=subprocess.PIPE,
                       stderr=subprocess.PIPE, env=ENV, timeout=20)
    return p.returncode, p.stdout, p.stderr

CASES = []

def add(tool, ours, ref, cases):
    CASES.append((tool, ours, ref, cases))

add("bgrep", [os.path.join(TOOLS, "bgrep")], [os.path.join(REF, "rg")], [
    (["alpha"], b""),
    (["-c", "alpha"], b""),
    (["-n", "-w", "beta"], b""),
    (["-i", "alpha"], b""),
    (["-S", "alpha"], b""),
    (["-o", "alpha"], b""),
    (["-l", "beta"], b""),
    (["-m", "2", "beta"], b""),
    (["-A", "1", "ERROR"], b""),
    (["-B", "1", "ERROR"], b""),
    (["-C", "1", "ERROR"], b""),
    (["-F", "héllo"], b""),
    (["-i", "héllo"], b""),
    (["-v", "alpha", "src/a.txt"], b""),
    (["-x", "beta", "src/b.txt"], b""),
    (["-e", "alpha|gamma", "src/a.txt"], b""),
    (["-w", "café", "src/sub/deep/d.md"], b""),
    (["needle", "space dir"], b""),
    (["needle", "binary.bin"], b""),
    (["-a", "needle", "binary.bin"], b""),
    (["needle", "crlf.txt"], b""),
    (["alpha", "empty.txt"], b""),
    (["needle", "unreadable.txt"], b""),
    (["--files"], b""),
    (["--files", "src"], b""),
    (["-g", "*.md", "text"], b""),
    (["-t", "md", "text"], b""),
    (["alpha", "src"], b""),
    (["-U", "alpha\\nbeta", "src/a.txt"], b""),
    (["-P", "(\\w+)\\1", "src/b.txt"], b""),
    (["(\\w+)\\1", "src/b.txt"], b""),
    (["[", "src/a.txt"], b""),
    (["alpha", "nosuchfile"], b""),
    (["-m", "0", "alpha"], b""),
    (["-H", "alpha"], b""),
    (["-H", "needle", ".hidden"], b""),
    (["needle", "--hidden"], b""),
    (["beta", "src/b.txt", "src/a.txt"], b""),
    (["--sort", "path", "alpha"], b""),
    (["beta", "."], b""),
])

add("bfd", [os.path.join(TOOLS, "bfd")], [os.path.join(REF, "fd")], [
    ([], b""),
    (["-H"], b""),
    (["-I"], b""),
    (["-I", "-H"], b""),
    (["-e", "txt"], b""),
    (["-e", "txt", "-e", "md"], b""),
    (["-t", "d"], b""),
    (["-t", "f"], b""),
    (["-t", "l"], b""),
    (["-t", "e"], b""),
    (["-d", "1"], b""),
    (["--min-depth", "2"], b""),
    (["--exact-depth", "2"], b""),
    (["beta"], b""),
    (["-F", "beta"], b""),
    (["-g", "*.md"], b""),
    (["-S", "+1k"], b""),
    (["-S", "-10b"], b""),
    (["-E", "*.md"], b""),
    (["-L"], b""),
    (["-u"], b""),
    (["--no-ignore"], b""),
    (["--no-require-git"], b""),
    (["-1"], b""),
    (["--max-results", "3"], b""),
    (["-0"], b""),
    (["--print0"], b""),
    (["-x", "echo", "{}"], b""),
    (["-X", "echo", "{}"], b""),
    (["--changed-within", "1y"], b""),
    (["-t", "f", "src"], b""),
    (["-d", "1", "--hidden"], b""),
])

add("bawk2", [os.path.join(TOOLS, "bawk2")], ["gawk"], [
    (["{print}"], b"a b c\nd e f\n"),
    (["{print $2}"], b"one two three\nfour five six\n"),
    (["-F", ",", "{print $2}"], b"a,b,c\n1,2,3\n"),
    (["-v", "x=5", "BEGIN{print x+1}"], b""),
    (["{n++} END{print n}"], b"a\nb\nc\n"),
    (["{s+=$1} END{print s}"], b"1\n2\n3.5\n"),
    (["NR==2{print}"], b"a\nb\nc\n"),
    (["/^a/{c++} END{print c+0}"], b"abc\naxx\nbbb\n"),
    (["{gsub(/a/,\"A\"); print}"], b"banana\n"),
    (["{sub(/b/,\"B\"); print}"], b"abcb\n"),
    (["BEGIN{n=split(\"x:y:z\",a,\":\")} END{print n, a[1], a[3]}"], b""),
    (["{printf \"%s=%d\\n\", $1, $2}"], b"a 1\nb 2\n"),
    (["{print length($0)}"], "abc\nh\u00e9llo\n".encode()),
    (["{print toupper($0)}"], b"abc\n"),
    (["{print substr($0,2,3)}"], b"abcdef\n"),
    (["{print index($0,\"c\")}"], b"abcd\n"),
    (["BEGIN{OFS=\"-\"} {$1=$1; print}"], b"a b c\n"),
    (["BEGIN{FS=\",\"} {print NF}"], b"a,b,c\n"),
    (["{print $NF}"], b"a b c\n"),
    (["{\"echo hi\" | getline x; print x}"], b"one\n"),
    (["function f(x){return x*2} BEGIN{print f(4)}"], b""),
    (["{a[$1]=$2} END{for (k in a) print k, a[k]}"], b"x 1\ny 2\n"),
    (["{print > \"/dev/null\"} END{print \"done\"}"], b"a\n"),
    (["BEGIN{print 1/3, 2^10}"], b""),
    (["BEGIN{print int(3.9), int(-3.9)}"], b""),
    (["BEGIN{print \"a\" > \"b\" ? 1 : 2}"], b""),
    (["{print; next; print \"no\"}"], b"a\nb\n"),
    (["{ if ($1 ~ /^a/) print \"A\"; else print \"B\" }"], b"abc\nbbb\n"),
    (["BEGIN{ printf \"%5.2f|%-4s|\\n\", 3.14159, \"x\" }"], b""),
    (["{ x = $0; print x x }"], b"ab\n"),
    (["BEGIN{ print (1,2) > \"/dev/stderr\" }"], b""),
    (["{ while (match($0, /a+/)) { print RSTART, RLENGTH; $0 = substr($0, RSTART+RLENGTH) } }"], b"baaacaaad\n"),
])

add("bdu", [os.path.join(TOOLS, "bdu")], ["du"], [
    (["-s", "."], b""),
    (["-s", "src"], b""),
    (["-s", "src/a.txt"], b""),
    (["-b", "-s", "."], b""),
    (["-b", "-a", "src"], b""),
    (["-k", "-s", "."], b""),
    (["-m", "-s", "."], b""),
    (["--inodes", "-s", "."], b""),
    (["--inodes", "-s", "-l", "."], b""),
    (["-s", "-l", "."], b""),
    (["-d", "1", "."], b""),
    (["-d", "1", "-b", "."], b""),
    (["-s", "-L", "."], b""),
    (["-s", "-P", "link_src"], b""),
    (["-s", "-H", "link_src"], b""),
    (["-s", "link_src"], b""),
    (["-s", "-c", "src", "docs"], b""),
    (["-a", "docs"], b""),
    (["-s", "-S", "."], b""),
    (["--si", "-s", "."], b""),
    (["-h", "-s", "."], b""),
])

add("bsed", [os.path.join(TOOLS, "bsed")], ["sed"], [
    (["s/a/A/", "src/a.txt"], b""),
    (["s/a/A/g", "src/a.txt"], b""),
    (["-n", "/alpha/p", "src/a.txt"], b""),
    (["-E", "s/(alpha|beta)/X/g", "src/a.txt"], b""),
    (["-n", "2,3p", "src/a.txt"], b""),
    (["-n", "$p", "src/a.txt"], b""),
    (["-n", "2p", "src/a.txt"], b""),
    (["-n", "1!d;p", "src/a.txt"], b""),
    (["-e", "s/a/X/g", "-e", "s/e/Y/g", "src/a.txt"], b""),
    (["-E", "s/(\\w+) (\\w+)/\\2 \\1/", "src/a.txt"], b""),
    (["y/ab/AB/", "src/a.txt"], b""),
    (["-n", "=;p", "docs/guide.md"], b""),
    (["2q", "src/a.txt"], b""),
    (["2Q", "src/a.txt"], b""),
    (["-n", "1,2{p;n;p}", "src/a.txt"], b""),
    (["-n", "h;n;G;p", "src/a.txt"], b""),
    (["1a\\\nADDED", "src/a.txt"], b""),
    (["1i\\\nBEFORE", "src/a.txt"], b""),
    (["1c\\\nCHANGED", "src/a.txt"], b""),
    (["-s", "-n", "$p", "src/a.txt", "docs/guide.md"], b""),
    (["-n", "$p", "src/a.txt", "docs/guide.md"], b""),
    (["s/x*/Y/", "docs/guide.md"], b""),
    (["-n", "/a/{p}", "src/a.txt"], b""),
    (["-n", "s/a/X/p", "src/a.txt"], b""),
    (["-n", "s/a/X/gp", "src/a.txt"], b""),
    (["l", "src/a.txt"], b""),
    (["-n", "l 20", "src/a.txt"], b""),
    (["-E", "s/^/X/;s/$/Y/", "src/a.txt"], b""),
    (["-E", "s/[[:digit:]]/N/g", "src/sub/c.log"], b""),
    (["--posix", "s/a/X/", "src/a.txt"], b""),
    (["-n", "1N;N;p", "src/a.txt"], b""),
    (["s/one/ONE/w /dev/stdout", "src/a.txt"], b""),
    (["-n", "/alpha/,/beta/p", "src/a.txt"], b""),
    (["s/a/X/2", "src/a.txt"], b""),
    (["-n", "M;P;D", "src/a.txt"], b""),
])

add("bsort", [os.path.join(TOOLS, "bsort")], ["sort"], [
    (["src/a.txt"], b""),
    (["-r", "src/a.txt"], b""),
    (["-n"], b"10\n2\n1\n03\n-5\n"),
    (["-nr"], b"10\n2\n1\n03\n-5\n"),
    (["-h"], b"1K\n2M\n500\n1G\n"),
    (["-V"], b"v1.2\nv1.10\nv1.9\nv2.0\n"),
    (["-u"], b"b\na\nb\nc\na\n"),
    (["-f"], b"b\nA\na\nB\n"),
    (["-k", "2", "-n"], b"x 10\ny 2\nz 1\n"),
    (["-k", "2,2", "-n", "-t", ","], b"a,10\nb,2\nc,1\n"),
    (["-t", ":", "-k", "2n"], b"a:10\nb:2\nc:1\n"),
    (["-g"], b"1e2\n50\n-3.5\n"),
    (["-M"], b"FEB\nJAN\nDEC\nMAR\n"),
    (["-c"], b"a\nb\nc\n"),
    (["-c"], b"a\nc\nb\n"),
    (["-C"], b"a\nc\nb\n"),
    (["-s", "-k", "1,1"], b"b 2\na 1\nb 1\na 2\n"),
    (["-b"], b" b\n a\n"),
    (["-d"], b"a-b\nab\na b\n"),
    (["-i"], b"a\nB\nb\n"),
    (["-z"], b"b\x00a\x00"),
    (["-o", "/dev/stdout", "src/b.txt"], b""),
    (["--batch-size=2", "-S", "1M", "src/a.txt"], b""),
])

add("bwc", [os.path.join(TOOLS, "bwc")], ["wc"], [
    (["src/a.txt"], b""),
    (["-l", "src/a.txt"], b""),
    (["-w", "src/a.txt"], b""),
    (["-c", "src/a.txt"], b""),
    (["-m", "src/a.txt"], b""),
    (["-L", "src/a.txt"], b""),
    (["-l", "-w", "-c", "src/a.txt", "docs/guide.md"], b""),
    (["-L", "src/sub/deep/d.md"], b""),
    (["-c", "binary.bin"], b""),
    (["-m", "binary.bin"], b""),
    (["-L", "crlf.txt"], b""),
    (["-l", "-w", "src/a.txt", "nosuch"], b""),
    (["-l"], b"a b\nc\n"),
    (["-m"], "héllo\n".encode()),
    (["-L"], "ab\tc\n".encode()),
    (["-w"], "a\u00a0b\n".encode()),
    (["-l", "src/a.txt", "-w", "src/b.txt"], b""),
    (["-wl", "src/a.txt"], b""),
])

add("bhash", [os.path.join(TOOLS, "bhash"), "-a", "sha256"], ["sha256sum"], [
    (["src/a.txt"], b""),
    (["src/a.txt", "docs/guide.md"], b""),
    (["empty.txt"], b""),
    (["binary.bin"], b""),
    (["-"], b"hello\n"),
    (["--tag", "src/a.txt"], b""),
    (["nosuch"], b""),
    (["src/a.txt", "nosuch"], b""),
])

add("bdiff", [os.path.join(TOOLS, "bdiff")], ["diff"], [
    (["src/a.txt", "crlf.txt"], b""),
    (["-u", "src/a.txt", "docs/guide.md"], b""),
    (["-U", "1", "src/a.txt", "docs/guide.md"], b""),
    (["-q", "src/a.txt", "docs/guide.md"], b""),
    (["-s", "src/a.txt", "src/a.txt"], b""),
    (["src/a.txt", "src/a.txt"], b""),
    (["-i", "src/a.txt", "src/b.txt"], b""),
    (["-w", "src/a.txt", "src/b.txt"], b""),
    (["-B", "src/a.txt", "src/b.txt"], b""),
    (["-r", "src", "docs"], b""),
    (["-r", "-q", "src", "docs"], b""),
    (["-u", "-L", "A", "-L", "B", "src/a.txt", "docs/guide.md"], b""),
    (["-c", "src/a.txt", "docs/guide.md"], b""),
    (["-y", "src/a.txt", "docs/guide.md"], b""),
    (["-e", "src/a.txt", "docs/guide.md"], b""),
    (["-n", "src/a.txt", "docs/guide.md"], b""),
    (["--strip-trailing-cr", "crlf.txt", "src/a.txt"], b""),
    (["binary.bin", "empty.txt"], b""),
    (["-a", "binary.bin", "empty.txt"], b""),
    (["-N", "src/a.txt", "nosuch"], b""),
    (["nosuch1", "nosuch2"], b""),
    (["-U", "0", "src/a.txt", "docs/guide.md"], b""),
    (["-Z", "src/a.txt", "docs/guide.md"], b""),
    (["-t", "-u", "src/a.txt", "docs/guide.md"], b""),
])

def main():
    only = sys.argv[1:] or None
    for tool, ours, ref, cases in CASES:
        if only and tool not in only:
            continue
        diffs = 0
        for args, stdin in cases:
            r_rc, r_out, r_err = run(ref[0], ref[1:] + args, stdin)
            o_rc, o_out, o_err = run(ours[0], ours[1:] + args, stdin)
            if tool in ("bgrep", "bfd"):
                r_cmp = b"\n".join(sorted(r_out.split(b"\n")))
                o_cmp = b"\n".join(sorted(o_out.split(b"\n")))
                same = (r_rc == o_rc) and (r_cmp == o_cmp)
            else:
                same = (r_rc == o_rc) and (r_out == o_out)
            if not same:
                diffs += 1
                print("DIFF %s %s" % (tool, args))
                print("   ref rc=%d out=%r err=%r" % (r_rc, r_out[:220], r_err[:120]))
                print("   our rc=%d out=%r err=%r" % (o_rc, o_out[:220], o_err[:120]))
        print("== %s: %d/%d same" % (tool, len(cases) - diffs, len(cases)))

main()
