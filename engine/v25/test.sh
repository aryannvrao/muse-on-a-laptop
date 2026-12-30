# engine v25 candidate against the installed v24, with the add-ons, as the app starts it: chat growing to about 64,000 tokens, each version twice in turns (old new new old)
P="SCRATCH"; cd "$P"
one() { n=$1; shift; env "$@" python -X utf8 -u long_test.py "$P/v25/home" "$P/v25" 1500 > "$P/v25/$n.log" 2>&1; r=$?; echo "$n: code $r"; cut -c1-200 "$P/v25/$n.log"; sleep 6; [ $r = 0 ] || exit $r; }
OLD="MUSE_EXE=~/.muse-harness/engine/llama-server.exe"; NEW="MUSE_EXE=$P/e25/llama-server.exe MUSE_BLOCK=4096 MUSE_FAR=20 MUSE_ATTN=32 SYCL_UR_USE_LEVEL_ZERO_V2=1"
one old1 "$OLD"; one new1 $NEW; one new2 $NEW; one old2 "$OLD"
