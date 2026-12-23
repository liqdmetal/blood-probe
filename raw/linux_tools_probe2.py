#!/usr/bin/env python3
"""Second-round differential probe of Blood CLI tools against Linux references."""
import os, subprocess, sys

ROOT = os.path.expanduser("~/blood-build")
PL = os.path.join(ROOT, "pl")
TOOLS = os.path.join(ROOT, "tools")
REF = os.path.join(ROOT, "ref")
BASE_ENV = dict(os.environ, LC_ALL="C.UTF-8", LANG="C.UTF-8", TZ="UTC", HOME="/tmp/nohome")
C_ENV = dict(BASE_ENV, LC_ALL="C", LANG="C")

def run(binpath, args, stdin=b"", env=None):
    p = subprocess.run([binpath] + args, cwd=PL, input=stdin, stdout=subprocess.PIPE,
                       stderr=subprocess.PIPE, env=env or BASE_ENV, timeout=20)
    return p.returncode, p.stdout, p.stderr

CASES = []
def add(tool, ours, ref, cases, refenv=None, sort_out=False):
    CASES.append((tool, ours, ref, cases, refenv, sort_out))

BAWK2 = [os.path.join(TOOLS, "bawk2")]
GAWK = ["gawk"]
add("bawk2", BAWK2, GAWK, [
    (["BEGIN{print length(\"h\u00e9llo\")}"], b""),
    (["BEGIN{print substr(\"h\u00e9llo\",2,2)}"], b""),
    (["BEGIN{n=split(\"a::b\",a,\":\"); print n; for(i=1;i<=n;i++) print \"[\" a[i] \"]\"}"], b""),
    (["BEGIN{a[\"x\"]=1; delete a; print (\"x\" in a)}"], b""),
    (["{NF=2; print}"], b"a b c d\n"),
    (["{$5=\"e\"; print}"], b"a b c\n"),
    (["{print $0 ~ /b/ ? \"yes\":\"no\"}"], b"abc\n"),
    (["BEGIN{print 010, 0x10}"], b""),
    (["BEGIN{print 1e3, 1E-2, .5}"], b""),
    (["{printf \"%c%c\\n\", 65, \"BC\"}"], b""),
    (["BEGIN{printf \"%.3s|%5s|%-5s|\\n\", \"abcdef\", \"ab\", \"cd\"}"], b""),
    (["BEGIN{print tolower(\"ABC\"), toupper(\"abc\")}"], b""),
    (["BEGIN{print (1==1), (1<2), (\"a\"<\"b\"), (2%3), (-7%3)}"], b""),
    (["BEGIN{print 7/2, int(7/2)}"], b""),
    (["BEGIN{RS=\"\"} {print NR, NF}"], b"a b\nc d\n\ne f\n"),
    (["BEGIN{ORS=\"|\"} {print}"], b"a\nb\n"),
    (["BEGIN{OFS=\":\"} {$1=$1; print $0}"], b"a b\n"),
    (["NR%2"], b"a\nb\nc\nd\n"),
    (["/a/,/c/"], b"x\na\nb\nc\ny\n"),
    (["{print FNR, NR}", "src/a.txt", "docs/guide.md"], b""),
    (["{printf \"%d %o %x %X %g\\n\", 10, 10, 255, 255, 1234.5}"], b""),
    (["BEGIN{s=\"abc\"; gsub(/b/,\"[&]\",s); print s}"], b""),
    (["{print (NF>2 ? \"many\" : \"few\")}"], b"a b\n"),
    (["BEGIN{exit 3} END{print \"end\"}"], b""),
    (["BEGIN{print index(\"abc\",\"\")}"], b""),
    (["BEGIN{x=\"10\"; print x+0, x\"0\"}"], b""),
    (["{getline; print}"], b"a\nb\nc\n"),
    (["BEGIN{while ((getline line < \"src/a.txt\") > 0) n++; print n}"], b""),
    (["BEGIN{print system(\"true\")}"], b""),
    (["BEGIN{printf \"%i %s %s\\n\", 3.9, 0.1+0.2, 100000000000000000000}"], b""),
    (["--posix", "{print $1}"], b"a b\n"),
    (["-v", "OFS=,", "{$1=$1; print}"], b"a b\n"),
])

SED_C = dict(C_ENV)
add("bsed", [os.path.join(TOOLS, "bsed")], ["sed"], [
    (["-n", "/a/{s/a/b/p;q}", "src/a.txt"], b""),
    (["-E", "s/(a|b)+/X/g", "src/a.txt"], b""),
    (["-n", "1~2p", "src/a.txt"], b""),
    (["-n", "/one/,+1p", "src/a.txt"], b""),
    (["s/\\(alph\\)a/[\\1]/", "src/a.txt"], b""),
    (["-E", "s/a/X/; s/X/Y/; p", "src/a.txt"], b""),
    (["-n", "s/a/b/;t x; s/b/c/; :x; p", "src/a.txt"], b""),
    (["-n", "H;${x;s/\\n/,/g;p}", "src/b.txt"], b""),
    (["-E", "s/^\\s+//", "src/a.txt"], b""),
    (["-E", "s/(a)\\1//", "src/a.txt"], b""),
    (["-n", "1,3{/a/!p}", "src/a.txt"], b""),
    (["-n", "0,/alpha/p", "src/a.txt"], b""),
    (["-n", "1,+2p", "src/a.txt"], b""),
    (["-E", "s/[0-9]+/N/g", "src/sub/c.log"], b""),
    (["s|a|X|", "src/a.txt"], b""),
    (["-n", "/^$/p", "empty.txt"], b""),
    (["-s", "1p", "src/a.txt", "docs/guide.md"], b""),
    (["-n", "$=", "src/a.txt"], b""),
    (["2,1p", "src/a.txt"], b""),
    (["-n", "\\%alpha%p", "src/a.txt"], b""),
    (["-E", "s/a/\\n/g", "src/a.txt"], b""),
    (["-n", "s/alpha/&&/gp", "src/a.txt"], b""),
    (["-E", "s/(a)(l)/\\2\\1/g", "src/a.txt"], b""),
    (["-n", "y/abc/xyz/;p", "docs/guide.md"], b""),
    (["-n", "1h;2H;3H;${x;p}", "src/a.txt"], b""),
    (["-n", "N;P;D", "src/a.txt"], b""),
    (["-E", "s/(.*)/[\\1]/", "docs/guide.md"], b""),
], refenv=SED_C)

add("bgrep", [os.path.join(TOOLS, "bgrep")], [os.path.join(REF, "rg")], [
    (["-g", "*.md", "text"], b""),
    (["-g", "!*.md", "text"], b""),
    (["-t", "md", "text"], b""),
    (["-T", "md", "text"], b""),
    (["--hidden", "needle"], b""),
    (["-c", "-v", "alpha", "src/a.txt"], b""),
    (["-n", "-o", "-w", "alpha", "src/a.txt"], b""),
    (["-e", "alpha", "-e", "beta", "-v", "src/a.txt"], b""),
    (["-A", "0", "ERROR", "src/sub/c.log"], b""),
    (["--color", "never", "alpha", "src/a.txt"], b""),
    (["-a", "needle", "src"], b""),
    (["-i", "H\u00c9LLO", "src/a.txt"], b""),
    (["-w", "h\u00e9llo", "src/a.txt"], b""),
    (["-F", "alpha beta", "src/a.txt"], b""),
    (["-F", "-i", "ALPHA BETA", "src/a.txt"], b""),
    (["-o", "\\p{L}+", "docs/guide.md"], b""),
    (["--heading", "alpha", "src/a.txt"], b""),
    (["-U", "--multiline-dotall", "alpha.beta", "src/a.txt"], b""),
    (["-m", "1", "-c", "beta"], b""),
    (["-n", "-H", "alpha", "src/a.txt"], b""),
    (["--no-filename", "alpha", "src/a.txt"], b""),
    (["-l", "-0", "beta"], b""),
    (["-e", "", "empty.txt"], b""),
], sort_out=True)

add("bfd", [os.path.join(TOOLS, "bfd")], [os.path.join(REF, "fd")], [
    (["-g", "*.md"], b""),
    (["*.md"], b""),
    (["src/"], b""),
    (["-t", "x"], b""),
    (["-t", "f", "-t", "d", "-d", "1"], b""),
    (["--and", "a", "-e", "txt"], b""),
    (["-S", "0b"], b""),
    (["-S", "+4b"], b""),
    (["--prune"], b""),
    (["-C", "src", "-e", "txt"], b""),
    (["--search-path", "src", "-e", "txt"], b""),
    (["--no-ignore-vcs"], b""),
    (["-d", "0"], b""),
    (["--min-depth", "1", "-t", "f"], b""),
    (["-H", "-t", "f"], b""),
    (["-e", "TXT"], b""),
    (["-F", ".txt"], b""),
    (["--max-depth", "2", "--min-depth", "2", "-t", "d"], b""),
    (["-E", "src/**"], b""),
    (["-t", "d", "-1"], b"", True),
], sort_out=True)

add("bdiff", [os.path.join(TOOLS, "bdiff")], ["diff"], [
    (["--stat", "src/a.txt", "docs/guide.md"], b""),
    (["-r", "src", "docs"], b""),
    (["-r", "-u", "src", "docs"], b""),
    (["--color=always", "-u", "src/a.txt", "docs/guide.md"], b""),
    (["-u", "src/a.txt", "-"], b"guide\nline two\n"),
    (["-U", "5", "src/a.txt", "docs/guide.md"], b""),
    (["-b", "src/a.txt", "docs/guide.md"], b""),
    (["-r", "-q", "src", "docs"], b""),
    (["-r", "-s", "src", "src"], b""),
    (["-u", "src/a.txt", "src/b.txt", "docs/guide.md"], b""),
    (["-x", "*.md", "-r", "src", "docs"], b""),
    (["-r", "-N", "src", "docs"], b""),
    (["--label=A", "src/a.txt", "docs/guide.md"], b""),
    (["-U", "1", "empty.txt", "src/b.txt"], b""),
], sort_out=False)

add("bwc", [os.path.join(TOOLS, "bwc")], ["wc"], [
    (["-m", "crlf.txt"], b""),
    (["-m", "binary.bin"], b""),
    (["-L", "binary.bin"], b""),
    (["-w", "--", "src/a.txt"], b""),
    (["-c", "src/a.txt", "-"], b"abc\n"),
    (["-l"], b""),
    (["-L"], b"a\tb\n"),
    (["-m"], b"\xff\n"),
    (["-m"], b"\xc3\xa9\n"),
    (["-L"], "h\u00e9llo\n".encode()),
    (["-L"], b"a\r\n"),
    (["-w"], b"a,b c\n"),
    (["-w"], b"  \n"),
])

add("bsort", [os.path.join(TOOLS, "bsort")], ["sort"], [
    (["-n"], b"9999999999999999999999999999\n2\n"),
    (["-k", "2,2r", "-n"], b"x 10\ny 2\nz 1\n"),
    (["-k", "1.2,1.3"], b"ab\naa\nac\n"),
    (["--sort=version"], b"v1.2\nv1.10\n"),
    (["--check=quiet"], b"b\na\n"),
    (["-g"], b"1e2\n50\n-3.5\ninf\n"),
    (["-M"], b"feb\nJAN\ndec\n"),
    (["-f", "-u"], b"a\nA\nb\nB\n"),
    (["-n", "-s", "-u"], b"1 a\n1 b\n"),
    (["-k", "2", "-k", "1"], b"b 1\na 1\nb 2\n"),
    (["-u", "-r"], b"a\nb\na\n"),
    (["-n", "-c"], b"1\n2\n10\n4\n"),
    (["-k", "1,1", "-u"], b"x 1\nx 2\ny 3\n"),
    (["-b", "-k", "2"], b"b  x\na y\n"),
    (["-d", "-f"], b"a-b\nAB\n"),
])

def main():
    only = sys.argv[1:] or None
    for tool, ours, ref, cases, refenv, sort_out in CASES:
        if only and tool not in only:
            continue
        diffs = 0
        for case in cases:
            args, stdin = case[0], case[1]
            r_rc, r_out, r_err = run(ref[0], ref[1:] + args, stdin, refenv)
            o_rc, o_out, o_err = run(ours[0], ours[1:] + args, stdin)
            if sort_out:
                r_cmp = chr(10).join(sorted(r_out.decode("latin1").split(chr(10))))
                o_cmp = chr(10).join(sorted(o_out.decode("latin1").split(chr(10))))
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
