/* Linux-only launcher for the fixed analyzer commands in app/analysis.py.
 * Refuse to execute a parser if any mandatory restriction cannot be applied. */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <linux/landlock.h>
#include <seccomp.h>
#include <sched.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/prctl.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <unistd.h>

static void fail(void) {
    fputs("Parser isolation unavailable\n", stderr);
    _exit(125);
}

static const uint64_t read_access = LANDLOCK_ACCESS_FS_READ_FILE |
    LANDLOCK_ACCESS_FS_READ_DIR;
static const uint64_t write_access = LANDLOCK_ACCESS_FS_WRITE_FILE |
    LANDLOCK_ACCESS_FS_TRUNCATE | LANDLOCK_ACCESS_FS_REMOVE_FILE |
    LANDLOCK_ACCESS_FS_REMOVE_DIR | LANDLOCK_ACCESS_FS_MAKE_REG |
    LANDLOCK_ACCESS_FS_MAKE_DIR;

static void allow_path(int rules, const char *path, uint64_t access) {
    int fd = open(path, O_PATH | O_CLOEXEC);
    if (fd == -1) {
        if (errno == ENOENT) return;
        fail();
    }
    struct stat st;
    if (fstat(fd, &st)) fail();
    if (!S_ISDIR(st.st_mode)) access &= ~LANDLOCK_ACCESS_FS_READ_DIR;
    struct landlock_path_beneath_attr entry = {
        .allowed_access = access, .parent_fd = fd
    };
    if (syscall(SYS_landlock_add_rule, rules, LANDLOCK_RULE_PATH_BENEATH, &entry, 0))
        fail();
    close(fd);
}

static void restrict_files(void) {
    /* ABI 3 adds truncate protection. Handle every file access bit through it. */
    if (syscall(SYS_landlock_create_ruleset, NULL, 0, LANDLOCK_CREATE_RULESET_VERSION) < 3)
        fail();
    struct landlock_ruleset_attr attr = {
        .handled_access_fs = (LANDLOCK_ACCESS_FS_TRUNCATE << 1) - 1
    };
    int rules = syscall(SYS_landlock_create_ruleset, &attr, sizeof(attr), 0);
    if (rules < 0) fail();
    const char *runtime[] = {"/usr", "/lib", "/lib64", "/bin", NULL};
    for (int i = 0; runtime[i]; ++i)
        allow_path(rules, runtime[i], read_access | LANDLOCK_ACCESS_FS_EXECUTE);
    const char *inputs[] = {
        "/app/app", "/app/analyze.cjs", "/app/node_modules", "/app/pmd-bin-7.17.0",
        "/etc/ld.so.cache", "/etc/java-21-openjdk", "/etc/localtime",
        "/etc/ssl/certs/java", "/etc/ssl/openssl.cnf",
        "/dev/random", "/dev/urandom", NULL
    };
    for (int i = 0; inputs[i]; ++i) allow_path(rules, inputs[i], read_access);
    allow_path(rules, "/dev/null", LANDLOCK_ACCESS_FS_READ_FILE | LANDLOCK_ACCESS_FS_WRITE_FILE);
    allow_path(rules, ".", read_access | write_access);
    if (syscall(SYS_landlock_restrict_self, rules, 0)) fail();
    close(rules);
}

static void restrict_calls(void) {
    scmp_filter_ctx ctx = seccomp_init(SCMP_ACT_ALLOW);
    if (!ctx) fail();
    const int denied[] = {
        SCMP_SYS(socket), SCMP_SYS(connect), SCMP_SYS(bind), SCMP_SYS(listen),
        SCMP_SYS(accept), SCMP_SYS(accept4), SCMP_SYS(io_uring_setup),
        SCMP_SYS(ptrace), SCMP_SYS(process_vm_readv), SCMP_SYS(process_vm_writev),
        SCMP_SYS(pidfd_getfd), SCMP_SYS(pidfd_send_signal), SCMP_SYS(kill),
        SCMP_SYS(keyctl), SCMP_SYS(add_key), SCMP_SYS(request_key),
        SCMP_SYS(mount), SCMP_SYS(unshare), SCMP_SYS(setns), SCMP_SYS(bpf)
    };
    for (size_t i = 0; i < sizeof(denied)/sizeof(*denied); ++i)
        if (seccomp_rule_add(ctx, SCMP_ACT_ERRNO(EPERM), denied[i], 0)) fail();
    /* Permit runtime threads, but never start extra processes. */
    if (seccomp_rule_add(ctx, SCMP_ACT_ERRNO(ENOSYS), SCMP_SYS(clone3), 0) ||
        seccomp_rule_add(ctx, SCMP_ACT_ERRNO(EPERM), SCMP_SYS(clone), 1,
            SCMP_A0(SCMP_CMP_MASKED_EQ, CLONE_THREAD, 0)) ||
        seccomp_rule_add(ctx, SCMP_ACT_ERRNO(EPERM), SCMP_SYS(fork), 0) ||
        seccomp_rule_add(ctx, SCMP_ACT_ERRNO(EPERM), SCMP_SYS(vfork), 0) ||
        seccomp_load(ctx)) fail();
    seccomp_release(ctx);
}

int main(int argc, char **argv) {
    if (argc < 2 || geteuid() == 0 || prctl(PR_SET_NO_NEW_PRIVS, 1, 0, 0, 0)) fail();
    umask(0077);
    restrict_files();
    restrict_calls();
    execvp(argv[1], argv + 1);
    fail();
}
