#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/syscall.h>
#include <unistd.h>

/* Fail a single candidate-specific diagnostic write on an already open file. */
ssize_t write(int fd, const void *data, size_t length) {
    const char *wanted = getenv("NLB_ACCEPT_FAIL_PATH");
    const char marker[] = "\"event\":\"snapshot_begin\"";
    if (wanted && memmem(data, length, marker, sizeof(marker) - 1)) {
        char link[40], path[PATH_MAX];
        snprintf(link, sizeof(link), "/proc/self/fd/%d", fd);
        long n = syscall(SYS_readlinkat, AT_FDCWD, link, path, sizeof(path) - 1);
        if (n >= 0) {
            path[n] = '\0';
            if (strcmp(path, wanted) == 0) {
                const char message[] = "ACCEPT_FAULT snapshot_begin write to open diagnostic fd returned ENOSPC\n";
                syscall(SYS_write, STDERR_FILENO, message, sizeof(message) - 1);
                errno = ENOSPC;
                return -1;
            }
        }
    }
    return syscall(SYS_write, fd, data, length);
}
