import re2
o=re2.Options();o.longest_match=True;o.posix_syntax=False;o.log_errors=False
for p,s in [(r'(([\]a]+a*)|[a-c\-](b?b|[[:alpha:]]\.{1,2}|[ab])($[[:alpha:]][a\\].|[^\]a]?[[:alpha:]]b^)?){2,}',r'aaacab]{^b1.[b]'+'\\'),
 (r'^([.]{1,2}\**[a\\]a|(^[^\]a]|[a-c\-][^\]a][a\\]{2,})|.(a{1,2}.)){2,}',r'\caa^$a-'),
 (r'([^\]a]{1,2}$[^a]?|[\]a]{2}|([[:alpha:]][^a])b)+[a\\]',r'.?-a1c[bba.aa[c'+'\\')]:
    m=re2.compile(p,o).search(s);print(m and (m.span(),m.group()))
