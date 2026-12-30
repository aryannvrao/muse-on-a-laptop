"""Writes the hearing rule into a copy of llama-kv-cache.cpp (engine v24/v25 source). python edit.py FILE
MUSE_HEAR = a text file with one number per lane: the lanes it hears, as bits (0 = deaf, 14 = lanes 1, 2, 3). It is read again for every round, so that a test can switch it. Without MUSE_HEAR nothing changes.
Only the 13 far layers hear: they carry no positions, so another lane's notes need no rebuilding. The 39 near layers stay private."""
import sys
f = sys.argv[1]; s = open(f, encoding='utf-8', newline='').read(); crlf = '\r\n' in s; s = s.replace('\r\n', '\n'); assert 'hear_mask' not in s


def put(old, new):
    global s; assert s.count(old) == 1, old; s = s.replace(old, new)


put('''                if (!cells.seq_has(j, seq_id)) {
                    goto skip;
                }

                p0 = cells.pos_get(j);
''', '''                if (!cells.seq_has(j, seq_id)) {
                    // far notes of the lanes this one listens to, without the words of the running round, which are not settled yet
                    if (hear && seq_id < 32 && hear[seq_id]) {
                        const llama_pos p_other = cells.pos_get(j);
                        for (llama_seq_id o = 0; o < 32; ++o) {
                            if ((hear[seq_id] >> o & 1) && cells.seq_has(j, o) && p_other < seq_pos_min[o]) {
                                data[idst + c] = mask_keep;
                                goto next;
                            }
                        }
                    }
                    goto skip;
                }

                p0 = cells.pos_get(j);
''')
put('    const int32_t * rows_all = args.rows;\n', '    const int32_t * rows_all = args.rows;\n\n    const uint32_t * hear = causal && !swa && !alibi && args.hparams.n_swa > 0 ? hear_mask() : nullptr;\n')
put('skip:\n                data[idst + c] = mask_drop;\n', 'skip:\n                data[idst + c] = mask_drop;\nnext:;\n')
i = s.index('template<typename T, bool causal, bool swa, bool is_2d, bool alibi>')
s = s[:i] + '''// MUSE_HEAR: which lanes a lane listens to, bits per lane, read again for every round
static const uint32_t * hear_mask() {
    static const char * path = getenv("MUSE_HEAR");
    static uint32_t m[32];
    if (!path) {
        return nullptr;
    }
    if (FILE * f = fopen(path, "r")) {
        for (uint32_t & x : m) {
            x = 0;
        }
        for (int i = 0; i < 32 && fscanf(f, "%u", &m[i]) == 1; ++i) {
        }
        fclose(f);
    }
    return m;
}

''' + s[i:]
if '#include <cstdio>' not in s: s = s.replace('#include <cstring>\n', '#include <cstdio>\n#include <cstring>\n', 1)
open(f, 'w', encoding='utf-8', newline='').write(s.replace('\n', '\r\n') if crlf else s)
