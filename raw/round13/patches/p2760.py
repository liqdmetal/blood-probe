import sys
R=sys.argv[1]
p=R+'/pkg/md/scan.blood'; s=open(p,encoding='utf-8').read()
a='''            if blank && kind is .UntilBlank { return false }
            append_line(mut p, s, pos)
'''
assert s.count(a)==1
open(p,'w',encoding='utf-8').write(s.replace(a,a+'            p.separated = blank\n'))
p=R+'/pkg/md/block_tests.blood'; s=open(p,encoding='utf-8').read()
s=s.rstrip('\n')+r'''

test "a blank line inside an unterminated HTML block still separates list items" {
    for opener in ["<style>", "<pre>", "<script>", "<?php", "<![CDATA["] {
        let want: str = "<li>\n$opener\n\n</li>\n<li>\n<p>bar</p>\n</li>\n"
        assert common("1. $opener\n\n1. bar\n") == "<ol>\n$want</ol>\n"
        assert common("- $opener\n\n- bar\n") == "<ul>\n$want</ul>\n"
    }
    // Every item of the list turns loose; a blank line inside the block, not at its end, separates nothing.
    assert common("1. a\n2. <style>\n\n3. bar\n") == "<ol>\n<li>\n<p>a</p>\n</li>\n<li>\n<style>\n\n</li>\n<li>\n<p>bar</p>\n</li>\n</ol>\n"
    assert common("1. <style>\n\n   x\n1. bar\n") == "<ol>\n<li>\n<style>\n\nx\n</li>\n<li>bar</li>\n</ol>\n"
    assert common("- <?php\n\n  ?>\n- bar\n") == "<ul>\n<li>\n<?php\n\n?>\n</li>\n<li>bar</li>\n</ul>\n"
    assert common("1. <style>\n1. bar\n") == "<ol>\n<li>\n<style>\n</li>\n<li>bar</li>\n</ol>\n"
}
'''
open(p,'w',encoding='utf-8').write(s)
