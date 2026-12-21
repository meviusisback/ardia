#define _GNU_SOURCE
#include <dlfcn.h>
#include <execinfo.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/syscall.h>
#include <time.h>
#include <unistd.h>
static void note(const char* what, int fd) {
  if (syscall(SYS_gettid) == getpid()) {
    char link[64], path[512]; snprintf(link, sizeof link, "/proc/self/fd/%d", fd);
    ssize_t n = readlink(link, path, sizeof path - 1); path[n < 0 ? 0 : n] = 0;
    const char* out = getenv("SLOW_LOG"); FILE* f = out ? fopen(out, "a") : 0;
    if (f) { fprintf(f, "%ld main-thread %s %s\n", (long)time(0), what, path);
      void* pc[24]; int c = backtrace(pc, 24); fflush(f); backtrace_symbols_fd(pc, c, fileno(f)); fclose(f); }
  }
  struct timespec t = {2, 0}; nanosleep(&t, 0);
}
int fsync(int fd) { static int (*r)(int); if (!r) r = dlsym(RTLD_NEXT, "fsync"); note("fsync", fd); return r(fd); }
int fdatasync(int fd) { static int (*r)(int); if (!r) r = dlsym(RTLD_NEXT, "fdatasync"); note("fdatasync", fd); return r(fd); }
