import xgrammar as xg, llguidance as lg, json
from llguidance import LLMatcher, LLTokenizer
class T:
    eos_token_id=256;bos_token_id=None;tokens=[bytes([i]) for i in range(256)]+[b'</s>'];special_token_ids=[256]
    def __call__(s,x): return list(x.encode() if isinstance(x,str) else x)
from llguidance import TokenizerWrapper
tk=LLTokenizer(TokenizerWrapper(T()))
S='{"type":"object","properties":{"a":{"type":"integer"}},"additionalProperties":{"type":"string"},"required":["a"]}'
for s in ['{"a":1,"\\u0061":"x"}','{"a":1,"b":"x"}','{"a":1,"a":"x"}','{"a":1, "a":"x"}']:
    m=LLMatcher(tk,LLMatcher.grammar_from_json_schema(S)); ok=m.validate_tokens(list(s.encode()))==len(s.encode())
    g=xg.Grammar.from_json_schema(S)
    from xgrammar.testing import _is_grammar_accept_string as acc
    print(s,'llg',ok,m.get_error(),'xg',acc(g,s))
