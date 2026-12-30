// Start-up for Muse Glimmer on this laptop (Arc 140T, 32 GB): only acts when the model file is called *Muse-Glimmer*.
// Every setting can be overridden from outside: environment variables that exist are kept, MUSE_SETUP=0 turns all of it off.
#pragma once
#include "common.h"
#include <cstdlib>
#include <cstring>
#include <string>
#include <vector>
#ifdef _WIN32
#    define WIN32_LEAN_AND_MEAN
#    ifndef NOMINMAX
#        define NOMINMAX
#    endif
#    include <windows.h>
#endif

static bool muse_setup_wanted(int argc, char ** argv) {
    const char * off = getenv("MUSE_SETUP");
    if (off && atoi(off) == 0) { return false; }
    for (int i = 1; i < argc; ++i) {
        if (strstr(argv[i], "Muse-Glimmer")) { return true; }
    }
    return false;
}

#ifdef _WIN32
// The driver places weights in fast large pages only if enough clean memory is free. Claims most of the available memory for a
// moment and gives it back, which turns old file cache into free memory. MUSE_SWEEP=0 turns it off.
static void muse_sweep() {
    const char * off = getenv("MUSE_SWEEP");
    if (off && atoi(off) == 0) { return; }
    const size_t        block = 256u << 20;
    const ULONGLONG     t0    = GetTickCount64();
    std::vector<void *> got;
    while (GetTickCount64() - t0 < 30000) {
        MEMORYSTATUSEX m;
        m.dwLength = sizeof(m);
        if (!GlobalMemoryStatusEx(&m) || m.ullAvailPhys < (2ull << 30) || m.ullAvailPageFile < (2ull << 30)) { break; }
        void * p = VirtualAlloc(nullptr, block, MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE);
        if (!p) { break; }
        for (size_t i = 0; i < block; i += 4096) { ((volatile char *) p)[i] = 1; }
        got.push_back(p);
    }
    for (void * p : got) { VirtualFree(p, 0, MEM_RELEASE); }
    fprintf(stderr, "muse: made %.1f GB of memory clean in %.1f s\n", got.size() * block / 1e9, (GetTickCount64() - t0) / 1e3);
    Sleep(500);
}
#endif

static void muse_setup_env() {
#ifdef _WIN32
    const char * set[][2] = {
        { "GGML_SYCL_NO_PINNED", "1" },    // pinned host memory counts towards the 17 GiB the chip can use
        { "GGML_SYCL_ENABLE_VMM", "0" },
        { "SYCL_CACHE_PERSISTENT", "1" },  // compile the kernels once, not at every start
        { "MUSE_XMX_COLS", "512" },        // own kernels for every batch size, so that weights are never unpacked to a larger format
        { "MUSE_ATTN", "128" },
    };
    for (auto & s : set) {
        if (!getenv(s[0])) { _putenv_s(s[0], s[1]); }
    }
#endif
}

static void muse_setup_params(common_params & params) {
    params.load_mode = LLAMA_LOAD_MODE_DIRECT_IO;
    params.n_ubatch  = std::min(params.n_ubatch, 128);
#ifdef _WIN32
    muse_sweep();
#endif
}
