Post the -r X / -r '' comparison gsimone asked for on #2759.

Input `/tmp/t2.txt` = `ab\ncd\n` (6 bytes), commands run with `--no-config --color never -U --vimgrep -- '\W*'` plus `-r X` / `-r ''`, against rg 16.0.0 and bgrep 0.1.9 (dev 12cb7cf5d3).

rg -U --vimgrep -r X '\W*' /tmp/t2.txt:
```
/tmp/t2.txt:1:1:XaXbXcXdX
/tmp/t2.txt:1:3:XaXbXcXdX
/tmp/t2.txt:1:5:XaXbXcXdX
/tmp/t2.txt:1:7:XaXbXcXdX
/tmp/t2.txt:1:9:XaXbXcXdX
```

bgrep same args:
```
/tmp/t2.txt:1:1:ab
/tmp/t2.txt:1:2:ab
/tmp/t2.txt:1:3:ab
/tmp/t2.txt:2:2:cd
/tmp/t2.txt:2:3:cd
```

rg -U --vimgrep -r '' '\W*' /tmp/t2.txt:
```
/tmp/t2.txt:1:2:abcd
/tmp/t2.txt:1:3:abcd
/tmp/t2.txt:1:4:abcd
```

bgrep same args: identical to bgrep's no-replace output above (`1:1:ab 1:2:ab 1:3:ab 2:2:cd 2:3:cd`).

Observations:
- bgrep's `--vimgrep` ignores `-r` entirely here (prints the original line text, not the replacement).
- rg's `-U --vimgrep -r` output looks broken on its own in this mode (row columns step by 2, `X` inserted at every match per line, `-r ''` gives `abcd` at cols 2..4). So this does not look like a clean discriminator for "row filter looks at replacement length".
- The #2759 report is with default output (no `-r`): `submatches` include the zero-length match at offset 0 and bgrep prints `<stdin>:1:1:ab` where rg prints nothing for it; both agree on the column-2 and column-3 rows (`\W*` on `ab\ncd\n`: rg `1:2 1:3 2:2 2:3`, bgrep `1:1 1:2 1:3 2:2 2:3`). That's independent of replacement length.
- Note for relation to #2700's replacement work: bgrep `-U --vimgrep -r X` yields the unreplaced line text, so bgrep's vimgrep printer is not applying `-r` at all in this mode; if #2700's fix lands, this issue's row set should still be checked for the col-1 zero-length row.
