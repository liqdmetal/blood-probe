import sys
from tt import tt
E='\x1b'
for R,C,s in [(1,8,'D\x1b[2J'),(1,8,'\x1b[?69hD\x1b[2J'),(1,8,'\x1b[?69h\x1b[3;5sD\x1b[2J'),(1,8,'\x1b[?69h\x1b[3;5sabcd\x1b[2J'),(1,8,'\x1b[?69h\x1b[3;5sabcd\x1b[1K'),(1,8,'\x1b[?69h\x1b[3;5sab\x1b[1K'),(2,8,'\x1b[?69h\x1b[3;5sab\x1b[1;1H\x1b[J'),(2,8,'\x1b[?69h\x1b[7;9sab\x1b[2K'),(2,8,'\x1b[?69h\x1b[7;8sab\x1b[2K')]:
    o=tt([f'v {s.encode().hex()} {R} {C} 0 d'])[0].split('|')
    print(repr(s),R,C,o[0],[''.join(bytes.fromhex(c.split(',')[0]).decode() or '.' for c in r.split(';')[:-1]) for r in o[1].split('/')[:-1]])
