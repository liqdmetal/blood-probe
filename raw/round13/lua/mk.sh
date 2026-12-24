cd /home/a3090/blood-r13; . ./env21.sh; cd c1/src
bslot blood build apps/pr_lua -o /home/a3090/blood-r13/lanes/lua/${1:-pr_lua} > ../../lanes/lua/build.log 2>&1; echo "exit $?" >> ../../lanes/lua/build.log
