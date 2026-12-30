// LM Studio starts this instead of llama-server.exe. A model file called *Muse-Glimmer* goes to muse\llama-server.exe (own engine
// for the Arc 140T), everything else to the unchanged llama-server.exe of LM Studio next to this program. All arguments are passed on; for Muse, EXTRA is added and options this engine does not know are left out.
#define UNICODE
#define _UNICODE
#include <windows.h>
#include <stdio.h>
#include <wchar.h>
// --no-host: CPU-side parts in ordinary memory, otherwise 96k context does not fit in the 17 GiB the chip can use
#define EXTRA L" --no-host --spec-type ngram-mod,draft-dflash2 --spec-draft-n-max 7 --spec-draft-n-ubatch 16"
// options only LM Studio's own engines know; the second list has a value behind the name
static const wchar_t * drop[] = { L"--direct-io", L"--no-direct-io", L"--mmap", L"--no-mmap", L"--mlock", L"--fit-device-limit", L"--fit-unified-limit" };
enum { FIRST_WITH_VALUE = 5 };
static void drop_options(wchar_t * s) {
    for (int i = 0; i < (int) (sizeof(drop) / sizeof(*drop)); ++i) {
        const size_t n = wcslen(drop[i]);
        for (wchar_t * a = s; (a = wcsstr(a, drop[i])) != NULL; ) {
            if (a == s || a[-1] != L' ' || (a[n] && a[n] != L' ')) { a += n; continue; }
            wchar_t * e = a + n;
            while (*e == L' ') { ++e; }
            if (i >= FIRST_WITH_VALUE) { while (*e && *e != L' ') { ++e; } while (*e == L' ') { ++e; } }
            memmove(a, e, (wcslen(e) + 1) * sizeof(wchar_t));
        }
    }
}
static BOOL WINAPI on_ctrl(DWORD c) { (void) c; return TRUE; }   // the child gets the same signal and ends first
int wmain(int argc, wchar_t ** argv) {
    wchar_t dir[MAX_PATH], exe[MAX_PATH + 40];
    GetModuleFileNameW(NULL, dir, MAX_PATH);
    *wcsrchr(dir, L'\\') = 0;
    int muse = 0;
    for (int i = 1; i < argc; ++i) { muse |= wcsstr(argv[i], L"Muse-Glimmer") != NULL; }
    swprintf(exe, MAX_PATH + 40, muse ? L"%ls\\muse\\llama-server.exe" : L"%ls\\llama-server.exe", dir);
    // the rest of the command line, exactly as it came
    const wchar_t * p = GetCommandLineW();
    if (*p == L'"') { p = wcschr(p + 1, L'"'); p = p ? p + 1 : L""; } else { while (*p && *p != L' ' && *p != L'\t') { ++p; } }
    const size_t n = wcslen(exe) + wcslen(p) + wcslen(EXTRA) + 4;
    wchar_t * line = (wchar_t *) HeapAlloc(GetProcessHeap(), 0, n * sizeof(wchar_t));
    swprintf(line, n, L"\"%ls\"%ls%ls", exe, p, muse ? EXTRA : L"");
    if (muse) {
        drop_options(line);
        // routines compiled for the chip stay next to the engine: compiling them takes over a minute
        wchar_t cache[MAX_PATH + 40];
        swprintf(cache, MAX_PATH + 40, L"%ls\\muse\\cache", dir);
        CreateDirectoryW(cache, NULL);
        SetEnvironmentVariableW(L"SYCL_CACHE_PERSISTENT", L"1");
        SetEnvironmentVariableW(L"SYCL_CACHE_DIR", cache);
        SetEnvironmentVariableW(L"NEO_CACHE_PERSISTENT", L"1");
        SetEnvironmentVariableW(L"NEO_CACHE_DIR", cache);
    }
    // if this program is ended, the engine ends with it
    HANDLE job = CreateJobObjectW(NULL, NULL);
    JOBOBJECT_EXTENDED_LIMIT_INFORMATION j = { 0 };
    j.BasicLimitInformation.LimitFlags = JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE;
    SetInformationJobObject(job, JobObjectExtendedLimitInformation, &j, sizeof(j));
    STARTUPINFOW s = { sizeof(s) };
    PROCESS_INFORMATION q;
    s.dwFlags = STARTF_USESTDHANDLES;
    s.hStdInput = GetStdHandle(STD_INPUT_HANDLE); s.hStdOutput = GetStdHandle(STD_OUTPUT_HANDLE); s.hStdError = GetStdHandle(STD_ERROR_HANDLE);
    SetConsoleCtrlHandler(on_ctrl, TRUE);
    if (!CreateProcessW(exe, line, NULL, NULL, TRUE, CREATE_SUSPENDED, NULL, NULL, &s, &q)) { fprintf(stderr, "muse-switch: cannot start the engine, error %lu\n", GetLastError()); return 1; }
    AssignProcessToJobObject(job, q.hProcess);
    ResumeThread(q.hThread);
    WaitForSingleObject(q.hProcess, INFINITE);
    DWORD code = 1;
    GetExitCodeProcess(q.hProcess, &code);
    return (int) code;
}
