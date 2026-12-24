from lib import *
import hpack
for bl in ["3f702014825520"]:
  print(run(['HP\t'+bl]))
print(open('/dev/null').read())
