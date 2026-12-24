import sys
r=sys.argv[1]+'/pkg/regex/'
f=r+'pcre/scan.blood'; s=open(f).read()
a="""                if explicit_pcre && nb == '0' && i + 2 < n {"""
assert s.count(a)==1
s=s.replace(a,"""                if nb == 'b' && i + 2 < n && pattern.byte(i + 2) == '{' {
                    // Rust's named boundaries: `\\\\b{start}`, `\\\\b{end-half}` and so on.
                    let j: u64 = i + 3
                    while j < n && ((pattern.byte(j) >= 'a' && pattern.byte(j) <= 'z') || pattern.byte(j) == '-') { j += 1 }
                    if j > i + 3 && j < n && pattern.byte(j) == '}' {
                        i = j + 1
                        continue
                    }
                }
""".replace('\\\\\\\\','\\')+a)
s=s.replace("`\\\\b{","`\\b{")
open(f,'w').write(s)
f=r+'regex_pcre_tests.blood'; s=open(f).read()
a='''    assert !needs_pcre("foo\\\\0bar")\n'''
assert s.count(a)==1
s=s.replace(a,a+'''    assert !needs_pcre("\\\\b{start}foo\\\\b{end}")
    assert !needs_pcre("\\\\b{start-half}foo\\\\b{end-half}")
    assert needs_pcre("\\\\b{start}(a)\\\\1")
    assert pcre_only_semantics("\\\\b{start}foo")
''')
open(f,'w').write(s)
