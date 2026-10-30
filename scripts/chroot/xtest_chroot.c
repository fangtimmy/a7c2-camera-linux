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
                const char *argv[] = {"/bin/sh", "-c",
                    "rm -f /var/log/xwin2.txt /var/log/xdpy2.txt /var/log/ps2.txt "
                    "/var/log/xfce-term2.log /var/log/xsetroot2.txt /var/log/x11vnc2.log "
                    "/var/log/icewm.log /var/log/xtest-marker.txt; "
                    "echo \"xtest $$ $(cut -d' ' -f1 /proc/uptime)\" >/var/log/xtest-marker.txt; "
                    "export DISPLAY=:0; "
                    "Xvfb :0 -screen 0 1280x720x24 -nolisten tcp >/var/log/xvfb2.log 2>&1 & "
                    "sleep 2; icewm >/var/log/icewm.log 2>&1 & "
                    "sleep 2; xsetroot -solid '#336699' 2>/var/log/xsetroot2.txt || true; "
                    "xfce4-terminal --disable-server --title=xtest -x sleep 600 >/var/log/xfce-term2.log 2>&1 & "
                    "sleep 5; xwininfo -root -tree >/var/log/xwin2.txt 2>&1; "
                    "xdpyinfo >/var/log/xdpy2.txt 2>&1; ps -ef >/var/log/ps2.txt 2>&1; "
                    "x11vnc -display :0 -forever -shared -noxdamage -rfbauth /etc/x11vnc.pass -rfbport 5900 -bg -o /var/log/x11vnc2.log", 0};
                const char *envp[] = {
                    "PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin",
                    "HOME=/root", "TERM=linux", "DISPLAY=:0", 0
                };
                sc(221, (i64)argv[0], (i64)argv, (i64)envp, 0, 0, 0); /* execve */
            }
            sc(231, 1, 0, 0, 0, 0, 0); /* exit */
        }
    }
    report(status, pid);
    sc(35, -100, (i64)"/tmp/jiritsu/libJit.so", 0, 0, 0, 0);
}

__attribute__((visibility("default"))) void _init(void) { work(); }
