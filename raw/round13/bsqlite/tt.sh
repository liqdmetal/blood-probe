unset LD_LIBRARY_PATH; cd /home/a3090/blood-r13/b6/src; . ../../env.sh; L=../../lanes/bsqlite
F="pkg/bsqlite/functions/datetime.blood pkg/bsqlite/value.blood pkg/bsqlite/sql/eval.blood pkg/bsqlite/write/upsert.blood pkg/bsqlite/fts5/dml_match.blood"
run(){ for t in "julianday divides the Julian milliseconds once" "a decimal modifier is parsed with one rounding" "negating a stored zero gives 0.0, as SQLite's 0 - x" "fts5: an empty phrase inside an implicit-AND group is dropped next to an explicit AND" "subsecond is the long spelling of subsec"; do bslot blood test "bsqlite.$t" --engine native 2>&1 | grep -v libtinfo | cut -c1-200; done; }
echo GREEN; run
echo TIMEOUT-CASE; bslot blood test "bsqlite.mutation DDL preserves table class counts across CREATE TABLE and CREATE INDEX" --engine native "--timeout=bsqlite.mutation DDL preserves table class counts across CREATE TABLE and CREATE INDEX=300" 2>&1 | grep -v libtinfo | cut -c1-300
for f in $F; do cp $f $L/redbak/$(basename $f); cp ../../pristine/$f $f; done
echo RED; run
echo TIMEOUT-CASE-PRISTINE; time bslot blood test "bsqlite.mutation DDL preserves table class counts across CREATE TABLE and CREATE INDEX" --engine native "--timeout=bsqlite.mutation DDL preserves table class counts across CREATE TABLE and CREATE INDEX=300" 2>&1 | grep -v libtinfo | cut -c1-300
for f in $F; do cp $L/redbak/$(basename $f) $f; done
echo FULL; bslot blood test pkg/bsqlite 2>&1 | grep -v libtinfo
echo ALLDONE
