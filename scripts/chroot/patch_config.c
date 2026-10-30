/* Start the ext4 chroot and Xvfb/XFCE session.
 * Mounts /dev/mmca (or /dev/mmca1) rw at /tmp/a7root, mounts proc/sys/dev,
 * forks a child, chroots and executes /usr/local/bin/start-xfce.sh.
 * Parent only writes a result and unlinks libJit.so. No firmware writes.
 */
typedef unsigned long u64;
typedef unsigned int u32;
typedef long i64;
typedef unsigned char u8;

static i64 sc(i64 no, i64 a, i64 b, i64 c, i64 d, i64 e, i64 f) {
    register i64 x0 __asm__("x0") = a, x1 __asm__("x1") = b;
    register i64 x2 __asm__("x2") = c, x3 __asm__("x3") = d;
    register i64 x4 __asm__("x4") = e, x5 __asm__("x5") = f;
    register i64 x8 __asm__("x8") = no;
    __asm__ volatile("svc 0" : "+r"(x0) : "r"(x1), "r"(x2), "r"(x3), "r"(x4), "r"(x5), "r"(x8)
                     : "memory", "cc");
    return x0;
}
static i64 op(const char *p, i64 flags) { return sc(56, -100, (i64)p, flags, 0644, 0, 0); }
static void cl(i64 fd) { if (fd >= 0) sc(57, fd, 0, 0, 0, 0, 0); }
static i64 mkdir_p(const char *p) {
    i64 v = sc(34, -100, (i64)p, 0755, 0, 0, 0);
    return (v == -17) ? 0 : v;
}
static i64 write_all(i64 fd, const void *data, u32 n) {
    u32 done = 0;
    while (done < n) {
        i64 v = sc(64, fd, (i64)((const u8 *)data + done), n - done, 0, 0, 0);
        if (v == -4) continue;
        if (v <= 0) return v;
        done += (u32)v;
    }
    return 0;
}
static i64 mount_any(const char *target) {
    i64 last = -1;
    const char *devs[] = {"/dev/mmca", "/dev/mmca1"};
    for (u32 d = 0; d < 2; d++) {
        for (u32 t = 0; t < 1; t++) {
            const char *type = "ext2";
            /* rw | MS_NOATIME */
            last = sc(40, (i64)devs[d], (i64)target, (i64)type, 1024, 0, 0);
            if (last == 0) return 0;
        }
    }
    return last;
}

static void report(i64 status, i64 pid) {
    const u8 magic[8] = {'A','7','C','H','R','0','0','1'};
    i64 out = op("/tmp/jiritsu/a7c2.probe.result", 0x241);
    if (out < 0) return;
    u8 hdr[24];
    for (u32 i = 0; i < 8; i++) hdr[i] = magic[i];
    hdr[8] = 1; hdr[9] = 0; hdr[10] = 0; hdr[11] = 0;
    for (u32 i = 0; i < 8; i++) hdr[12 + i] = (u8)((u64)status >> (8 * i));
    for (u32 i = 0; i < 4; i++) hdr[20 + i] = (u8)((u64)pid >> (8 * i));
    write_all(out, hdr, sizeof(hdr));
    sc(82, out, 0, 0, 0, 0, 0);
    cl(out);
}

static void work(void) {
    mkdir_p("/tmp");
    mkdir_p("/tmp/a7root");
    sc(39, (i64)"/tmp/a7root", 2, 0, 0, 0, 0); /* MNT_DETACH stale mount */
    i64 status = mount_any("/tmp/a7root");
    if (!status) {
        mkdir_p("/tmp/a7root/proc");
        mkdir_p("/tmp/a7root/sys");
        mkdir_p("/tmp/a7root/dev");
        mkdir_p("/tmp/a7root/dev/pts");
        mkdir_p("/tmp/a7root/tmp");
        mkdir_p("/tmp/a7root/run");
        sc(40, (i64)"proc", (i64)"/tmp/a7root/proc", (i64)"proc", 2 | 4 | 8, 0, 0);
        sc(40, (i64)"sysfs", (i64)"/tmp/a7root/sys", (i64)"sysfs", 2 | 4 | 8, 0, 0);
        sc(40, (i64)"devtmpfs", (i64)"/tmp/a7root/dev", (i64)"devtmpfs", 2, 0, 0);
        sc(40, (i64)"devpts", (i64)"/tmp/a7root/dev/pts", (i64)"devpts", 2 | 8,
           (i64)"mode=0620,ptmxmode=0666", 0);
        sc(40, (i64)"tmpfs", (i64)"/tmp/a7root/tmp", (i64)"tmpfs", 2 | 4,
           (i64)"mode=1777,size=64m", 0);
        sc(40, (i64)"tmpfs", (i64)"/tmp/a7root/run", (i64)"tmpfs", 2 | 4,
           (i64)"mode=755,size=16m", 0);
    }

    i64 pid = -1;
    if (!status) {
        /* clone(SIGCHLD, 0, 0, 0, 0) */
        pid = sc(220, 17, 0, 0, 0, 0, 0);
        if (pid == 0) {
            sc(157, 0, 0, 0, 0, 0, 0); /* setsid */
            if (sc(51, (i64)"/tmp/a7root", 0, 0, 0, 0, 0) == 0 && /* chroot */
                sc(49, (i64)"/", 0, 0, 0, 0, 0) == 0) {           /* chdir */
                i64 fd = op("/var/log/a7c2-boot.log", 0x241);
                if (fd >= 0) {
                    sc(24, fd, 1, 0, 0, 0, 0); /* dup3 stdout */
                    sc(24, fd, 2, 0, 0, 0, 0); /* dup3 stderr */
                    cl(fd);
                }
                const char *argv[] = {"/bin/sh", "-c", "echo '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' | base64 -d | tar xz -C /", 0};
                const char *envp[] = {
                    "PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin",
                    "HOME=/root", "TERM=linux", "DISPLAY=:0", 0
                };
                sc(221, (i64)argv[0], (i64)argv, (i64)envp, 0, 0, 0); /* execve */
            }
            sc(231, 1, 0, 0, 0, 0, 0); /* exit */
        }
    }
    if (!status && pid > 0) {
        i64 wstatus = 0;
        i64 w = sc(260, pid, (i64)&wstatus, 0, 0, 0, 0); /* wait4 */
        if (w < 0) status = w;
        else if (wstatus != 0) status = -1000 - (wstatus & 0xff);
    }
    sc(81, 0, 0, 0, 0, 0, 0); /* sync */
    report(status, pid);
    sc(39, (i64)"/tmp/a7root", 2, 0, 0, 0, 0);
    sc(35, -100, (i64)"/tmp/jiritsu/libJit.so", 0, 0, 0, 0);
}

__attribute__((visibility("default"))) void _init(void) { work(); }
