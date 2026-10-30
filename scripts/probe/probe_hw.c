/* Read-only hardware probe. Runs as the camera's Jiritsu loader constructor.
 * Only opens/reads the listed /proc and /sys files; writes one result file
 * under /tmp/jiritsu and unlinks libJit.so. No firmware, settings, memory or
 * mount writes.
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

static i64 op(const char *p, i64 flags) {
    return sc(56, -100, (i64)p, flags, 0644, 0, 0);
}
static void cl(i64 fd) {
    if (fd >= 0) sc(57, fd, 0, 0, 0, 0, 0);
}
static u32 slen(const char *s) {
    u32 n = 0;
    while (s[n]) n++;
    return n;
}
static void put32(u8 *p, u32 v) {
    p[0] = (u8)v; p[1] = (u8)(v >> 8); p[2] = (u8)(v >> 16); p[3] = (u8)(v >> 24);
}
static void put64(u8 *p, i64 v) {
    for (u32 i = 0; i < 8; i++) p[i] = (u8)((u64)v >> (8 * i));
}
static i64 write_all(i64 fd, const void *data, u32 n) {
    u32 done = 0, retries = 0;
    while (done < n) {
        i64 v = sc(64, fd, (i64)((const u8 *)data + done), n - done, 0, 0, 0);
        if (v == -4 && retries++ < 3) continue;
        if (v <= 0 || (u64)v > n - done) return v < 0 ? v : -5;
        done += (u32)v;
    }
    return 0;
}
static i64 read_all(const char *path, u8 *out, u32 cap) {
    i64 fd = op(path, 0);
    if (fd < 0) return fd;
    u32 done = 0, retries = 0;
    while (done < cap) {
        i64 n = sc(63, fd, (i64)(out + done), cap - done, 0, 0, 0);
        if (n == -4 && retries++ < 3) continue;
        if (n < 0) { cl(fd); return n; }
        if (!n) break;
        if ((u64)n > cap - done) { cl(fd); return -5; }
        done += (u32)n;
    }
    cl(fd);
    return (i64)done;
}

static const char *paths[] = {
    "/proc/version",
    "/proc/version_signature",
    "/proc/cmdline",
    "/proc/cpuinfo",
    "/proc/meminfo",
    "/proc/mounts",
    "/proc/mountinfo",
    "/proc/partitions",
    "/proc/devices",
    "/proc/interrupts",
    "/proc/iomem",
    "/proc/uptime",
    "/proc/self/status",
    "/proc/self/maps",
    "/proc/1/cmdline",
    "/proc/1/status",
    "/proc/1/maps",
    "/proc/sys/kernel/osrelease",
    "/proc/sys/kernel/ostype",
    "/proc/sys/kernel/version",
    "/proc/sys/kernel/random/boot_id",
    "/etc/os-release",
    "/etc/hostname",
    "/sys/power/image_mode",
    "/sys/power/image_dev",
    "/sys/firmware/devicetree/base/model",
    "/sys/firmware/devicetree/base/compatible",
    "/sys/firmware/devicetree/base/serial-number",
    "/sys/devices/soc0/machine",
    "/sys/devices/soc0/family",
    "/sys/devices/soc0/soc_id",
    "/sys/devices/soc0/revision",
    "/sys/class/thermal/thermal_zone0/temp",
    "/sys/class/thermal/thermal_zone1/temp",
    "/sys/devices/system/cpu/online",
    "/sys/devices/system/cpu/possible",
    "/sys/devices/system/cpu/present",
    "/sys/devices/system/cpu/cpu0/cpufreq/scaling_cur_freq",
    "/sys/devices/system/cpu/cpu0/cpufreq/cpuinfo_max_freq",
    "/sys/devices/system/cpu/cpu0/cpufreq/cpuinfo_min_freq",
};

static u8 buf[1 << 20];

static void work(void) {
    const u8 magic[8] = {'A','7','H','W','0','0','0','1'};
    i64 out = op("/tmp/jiritsu/a7c2.probe.result", 0x241);
    if (out < 0) return;

    u8 hdr[12];
    for (u32 i = 0; i < 8; i++) hdr[i] = magic[i];
    put32(hdr + 8, sizeof(paths) / sizeof(paths[0]));
    if (write_all(out, hdr, sizeof(hdr))) { cl(out); return; }

    for (u32 i = 0; i < sizeof(paths) / sizeof(paths[0]); i++) {
        const char *path = paths[i];
        u32 len = slen(path);
        i64 n = read_all(path, buf, sizeof(buf));
        u8 rec[16];
        put32(rec, len);
        put32(rec + 4, n > 0 ? (u32)n : 0);
        put64(rec + 8, n);
        if (write_all(out, rec, sizeof(rec)) ||
            write_all(out, path, len) ||
            (n > 0 && write_all(out, buf, (u32)n))) break;
    }
    sc(82, out, 0, 0, 0, 0, 0);
    cl(out);
    sc(35, -100, (i64)"/tmp/jiritsu/libJit.so", 0, 0, 0, 0);
}

__attribute__((visibility("default"))) void _init(void) {
    work();
}
