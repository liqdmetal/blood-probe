s=open('mddiff.py').read()
a=s.index("def doc_mail():"); b=s.index("cases = od")
s=s[:a]+r'''L = ["a","b","w","ww","1","x.y",r"\_",r"\.",r"\+",r"\-","_",".","-","+","\\\\",r"\a",r"\*","é","/"]
D = ["b","c","1","b","c",".",".",r"\.",r"\-",r"\_","-","_"]
def word():
    r = R.random()
    if r < .15: return R.choice(["x", "`c`", "**b**", "*i*", "[l](u)", "[l]", "https://a.b/x", "www.a.b", r"\*", "~~s~~", "é", "&amp;", "<b>"])
    pre = R.choice(["", "", "", "", "(", "*", "**", "mailto:", "xmpp:", r"\!", "é", "~~", "[", '"'])
    s = pre + "".join(R.choice(L) for _ in range(R.randint(1, 4))) + R.choice(["@", "@", "@", "@", r"\@"]) + R.choice("bc1") + "".join(R.choice(D) for _ in range(R.randint(1, 5))) + R.choice(["", "", ".", "!", r"\!", r"\.", ")", ",", "/x", r"/x\.y"])
    return s + {"*": "*", "**": "**", "~~": "~~", "[": "]"}.get(pre, "")
def doc_mail():
    s = R.choice([" ", " ", "\n"]).join(word() for _ in range(R.randint(1, 4)))
    if R.random() < .1: s = "| h |\n|---|\n| " + s.replace("\n", " ") + " |"
    return s + "\n"
'''+s[b:]
open('mddiff.py','w').write(s)
s=open('p2760.py').read()
s=s.replace("'            if blank { p.separated = true }\\n'","'            p.separated = blank\\n'")
s=s.replace('''    assert common("1. <style>\\n1. bar\\n") ==''','''    assert common("1. <style>\\n\\n   x\\n1. bar\\n") == "<ol>\\n<li>\\n<style>\\n\\nx\\n</li>\\n<li>bar</li>\\n</ol>\\n"
    assert common("- <?php\\n\\n  ?>\\n- bar\\n") == "<ul>\\n<li>\\n<?php\\n\\n?>\\n</li>\\n<li>bar</li>\\n</ul>\\n"
    assert common("1. <style>\\n1. bar\\n") ==''')
s=s.replace("a block closed on its own line or no blank line changes nothing.","a blank line inside the block, not at its end, separates nothing.")
open('p2760.py','w').write(s)
