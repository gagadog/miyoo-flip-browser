/*
 * miyoo-inputd —— 手柄 → 浏览器（Unix 数据报 socket）
 *
 * 协议（发到 /tmp/qtbrowser.sock，一条消息一行）：
 *   m <dx> <dy>        鼠标移动
 *   b <0|1> <0|1>      0=左键 1=右键，第二列按下/松开
 *   w <steps>          滚轮（正=下）
 *   k <key>            Up/Down/Left/Right/Return/BackSpace/F1/F11/Escape/
 *                      ctrl+plus/ctrl+minus/ctrl+0/QUIT
 *
 * 组合键：SELECT+START 同时按 = 全局强制退出（发 k QUIT）
 * 映射文件：/mnt/SDCARD/App/QtBrowser/input.map
 * 用法: miyoo-inputd [-d /dev/input/eventX] [-v]
 */
#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <stdarg.h>
#include <string.h>
#include <unistd.h>
#include <fcntl.h>
#include <dirent.h>
#include <poll.h>
#include <sys/ioctl.h>
#include <sys/socket.h>
#include <sys/un.h>
#include <linux/input.h>

#define SOCK_PATH "/tmp/qtbrowser.sock"
#define MAP_PATH  "/mnt/SDCARD/App/QtBrowser/input.map"

static int verbose = 0;
static int sock = -1;
static struct sockaddr_un addr;

static void logmsg(const char *fmt, ...)
{
    va_list ap;
    va_start(ap, fmt);
    vfprintf(stderr, fmt, ap);
    va_end(ap);
}

static void send_line(const char *fmt, ...)
{
    if (sock < 0) return;
    char buf[128];
    va_list ap;
    va_start(ap, fmt);
    int n = vsnprintf(buf, sizeof buf, fmt, ap);
    va_end(ap);
    if (n > 0)
        sendto(sock, buf, n, 0, (struct sockaddr *)&addr, sizeof addr);
}

/* 任天堂布局默认：A 在右(EAST)，B 在下(SOUTH) */
static int m_abs_lx = ABS_X, m_abs_ly = ABS_Y;
static int m_abs_rx = ABS_RX, m_abs_ry = ABS_RY;
static int m_btn_a = BTN_EAST, m_btn_b = BTN_SOUTH;
static int m_btn_sel = BTN_SELECT, m_btn_start = BTN_START;
static int m_btn_l1 = BTN_TL, m_btn_r1 = BTN_TR;
static int m_btn_x = BTN_NORTH, m_btn_y = BTN_WEST;
static int m_btn_l2 = BTN_TL2, m_btn_r2 = BTN_TR2;
/* 0 = 未绑定 */
#define UNBOUND (-1)

static int name2code(const char *n, int fallback)
{
    if (!n) return fallback;
    if (!strcasecmp(n, "ABS_X")) return ABS_X;
    if (!strcasecmp(n, "ABS_Y")) return ABS_Y;
    if (!strcasecmp(n, "ABS_Z")) return ABS_Z;
    if (!strcasecmp(n, "ABS_RX")) return ABS_RX;
    if (!strcasecmp(n, "ABS_RY")) return ABS_RY;
    if (!strcasecmp(n, "ABS_RZ")) return ABS_RZ;
    if (!strcasecmp(n, "ABS_MISC")) return ABS_MISC;
    if (!strcasecmp(n, "BTN_SOUTH") || !strcasecmp(n, "BTN_A")) return BTN_SOUTH;
    if (!strcasecmp(n, "BTN_EAST") || !strcasecmp(n, "BTN_B")) return BTN_EAST;
    if (!strcasecmp(n, "BTN_NORTH") || !strcasecmp(n, "BTN_X")) return BTN_NORTH;
    if (!strcasecmp(n, "BTN_WEST") || !strcasecmp(n, "BTN_Y")) return BTN_WEST;
    if (!strcasecmp(n, "BTN_TL")) return BTN_TL;
    if (!strcasecmp(n, "BTN_TR")) return BTN_TR;
    if (!strcasecmp(n, "BTN_TL2")) return BTN_TL2;
    if (!strcasecmp(n, "BTN_TR2")) return BTN_TR2;
    if (!strcasecmp(n, "BTN_SELECT")) return BTN_SELECT;
    if (!strcasecmp(n, "BTN_START")) return BTN_START;
    if (!strcasecmp(n, "NONE")) return UNBOUND;
    return fallback;
}

static void load_map(void)
{
    FILE *f = fopen(MAP_PATH, "r");
    if (!f) return;
    char line[128];
    while (fgets(line, sizeof line, f)) {
        char *eq = strchr(line, '=');
        if (!eq) continue;
        *eq = 0;
        char *k = line, *v = eq + 1;
        while (*v == ' ' || *v == '\t') v++;
        char *nl = strpbrk(v, "\r\n");
        if (nl) *nl = 0;
        while (*k == ' ' || *k == '\t') k++;
        if (!strcmp(k, "left_x"))  m_abs_lx = name2code(v, m_abs_lx);
        else if (!strcmp(k, "left_y"))  m_abs_ly = name2code(v, m_abs_ly);
        else if (!strcmp(k, "right_x")) m_abs_rx = name2code(v, m_abs_rx);
        else if (!strcmp(k, "right_y")) m_abs_ry = name2code(v, m_abs_ry);
        else if (!strcmp(k, "btn_a"))   m_btn_a = name2code(v, m_btn_a);
        else if (!strcmp(k, "btn_b"))   m_btn_b = name2code(v, m_btn_b);
        else if (!strcmp(k, "btn_select")) m_btn_sel = name2code(v, m_btn_sel);
        else if (!strcmp(k, "btn_start"))  m_btn_start = name2code(v, m_btn_start);
        else if (!strcmp(k, "btn_l1"))  m_btn_l1 = name2code(v, m_btn_l1);
        else if (!strcmp(k, "btn_r1"))  m_btn_r1 = name2code(v, m_btn_r1);
        else if (!strcmp(k, "btn_x"))   m_btn_x = name2code(v, m_btn_x);
        else if (!strcmp(k, "btn_y"))   m_btn_y = name2code(v, m_btn_y);
        else if (!strcmp(k, "btn_l2"))  m_btn_l2 = name2code(v, m_btn_l2);
        else if (!strcmp(k, "btn_r2"))  m_btn_r2 = name2code(v, m_btn_r2);
    }
    fclose(f);
    logmsg("map: L=%d/%d R=%d/%d A=%d B=%d SEL=%d STA=%d L1=%d R1=%d\n",
           m_abs_lx, m_abs_ly, m_abs_rx, m_abs_ry,
           m_btn_a, m_btn_b, m_btn_sel, m_btn_start, m_btn_l1, m_btn_r1);
}

static int find_pad(char *out, size_t n)
{
    DIR *d = opendir("/dev/input");
    if (!d) return -1;
    struct dirent *de;
    while ((de = readdir(d))) {
        if (strncmp(de->d_name, "event", 5)) continue;
        char path[128];
        snprintf(path, sizeof path, "/dev/input/%s", de->d_name);
        int fd = open(path, O_RDONLY | O_NONBLOCK);
        if (fd < 0) continue;
        char name[256] = {0};
        if (ioctl(fd, EVIOCGNAME(sizeof name), name) >= 0 &&
            (strcasestr(name, "MIYOO") || strcasestr(name, "Player1"))) {
            snprintf(out, n, "%s", path);
            logmsg("手柄: %s (%s)\n", path, name);
            closedir(d);
            return fd;
        }
        close(fd);
    }
    closedir(d);
    return -1;
}

static int absinfo_of(int fd, int code, struct input_absinfo *ai)
{
    memset(ai, 0, sizeof *ai);
    if (code < 0) return -1;
    if (ioctl(fd, EVIOCGABS(code), ai) < 0) return -1;
    return (ai->maximum > ai->minimum) ? 0 : -1;
}

static int axis_pct(int v, const struct input_absinfo *ai)
{
    int span = ai->maximum - ai->minimum;
    if (span <= 0) return 0;
    return 200 * (v - ai->minimum) / span - 100;
}

int main(int argc, char **argv)
{
    const char *dev = NULL;
    int opt;
    while ((opt = getopt(argc, argv, "d:v")) != -1) {
        switch (opt) {
            case 'd': dev = optarg; break;
            case 'v': verbose = 1; break;
            default: fprintf(stderr, "用法: %s [-d eventN] [-v]\n", argv[0]); return 1;
        }
    }

    load_map();

    int pfd;
    char path[128];
    if (dev) { pfd = open(dev, O_RDONLY | O_NONBLOCK); snprintf(path, sizeof path, "%s", dev); }
    else pfd = find_pad(path, sizeof path);
    if (pfd < 0) { logmsg("找不到手柄\n"); return 2; }

    sock = socket(AF_UNIX, SOCK_DGRAM, 0);
    if (sock < 0) { perror("socket"); return 3; }
    memset(&addr, 0, sizeof addr);
    addr.sun_family = AF_UNIX;
    snprintf(addr.sun_path, sizeof addr.sun_path, "%s", SOCK_PATH);

    struct input_absinfo lx, ly, rx, ry;
    absinfo_of(pfd, m_abs_lx, &lx);
    absinfo_of(pfd, m_abs_ly, &ly);
    absinfo_of(pfd, m_abs_rx, &rx);
    absinfo_of(pfd, m_abs_ry, &ry);
    logmsg("LX[%d..%d] LY[%d..%d] RX[%d..%d] RY[%d..%d]\n",
           lx.minimum, lx.maximum, ly.minimum, ly.maximum,
           rx.minimum, rx.maximum, ry.minimum, ry.maximum);

    int px = 0, py = 0, srx = 0, sry = 0;
    int last_vx = 999, last_vy = 999, v_age = 0;
    int hatx = 0, haty = 0, phatx = 0, phaty = 0;
    int sel_down = 0, sta_down = 0, quit_sent = 0;

    struct pollfd pv = { .fd = pfd, .events = POLLIN };

    while (1) {
        int pr = poll(&pv, 1, 8);
        if (pr > 0 && (pv.revents & POLLIN)) {
            struct input_event ev;
            while (read(pfd, &ev, sizeof ev) == sizeof ev) {
                if (ev.type == EV_ABS) {
                    if (ev.code == m_abs_lx) px = axis_pct(ev.value, &lx);
                    else if (ev.code == m_abs_ly) py = axis_pct(ev.value, &ly);
                    else if (ev.code == m_abs_rx) srx = axis_pct(ev.value, &rx);
                    else if (ev.code == m_abs_ry) sry = axis_pct(ev.value, &ry);
                    else if (ev.code == ABS_HAT0X) hatx = ev.value;
                    else if (ev.code == ABS_HAT0Y) haty = ev.value;
                    else if (verbose)
                        logmsg("ABS code=%d val=%d\n", ev.code, ev.value);
                } else if (ev.type == EV_KEY) {
                    if (verbose) logmsg("KEY code=%d val=%d\n", ev.code, ev.value);

                    if (ev.code == m_btn_sel) {
                        sel_down = ev.value ? 1 : 0;
                    } else if (ev.code == m_btn_start) {
                        sta_down = ev.value ? 1 : 0;
                    }

                    /* SELECT+START 组合：强制退出 */
                    if (sel_down && sta_down && !quit_sent) {
                        send_line("k QUIT");
                        quit_sent = 1;
                        logmsg("SELECT+START -> QUIT\n");
                    }
                    if (!sel_down && !sta_down) quit_sent = 0;

                    if (ev.code == m_btn_a) send_line("b 0 %d", ev.value ? 1 : 0);
                    else if (ev.code == m_btn_b) send_line("b 1 %d", ev.value ? 1 : 0);
                    else if (ev.code == m_btn_sel && ev.value && !sta_down) send_line("k F1");
                    else if (ev.code == m_btn_start && ev.value && !sel_down) send_line("k F11");
                    else if (ev.code == m_btn_l1 && ev.value) send_line("k ctrl+minus");
                    else if (ev.code == m_btn_r1 && ev.value) send_line("k ctrl+plus");
                    else if (ev.code == m_btn_x && ev.value) send_line("k TAB_CLOSE");
                    else if (ev.code == m_btn_y && ev.value) send_line("k TAB_NEW");
                    else if (ev.code == m_btn_l2 && ev.value) send_line("k NAV_BACK");
                    else if (ev.code == m_btn_r2 && ev.value) send_line("k NAV_FORWARD");
                }
            }
        }

        if (hatx != phatx) {
            if (hatx > 0) send_line("k Right");
            else if (hatx < 0) send_line("k Left");
            phatx = hatx;
        }
        if (haty != phaty) {
            if (haty > 0) send_line("k Down");
            else if (haty < 0) send_line("k Up");
            phaty = haty;
        }

        int dx = 0, dy = 0;
        if (abs(px) > 18) dx = px / 9;
        if (abs(py) > 18) dy = py / 9;
        if (dx || dy) {
            send_line("m %d %d", dx, dy);
            if (verbose) logmsg("move %d,%d (px=%d py=%d)\n", dx, dy, px, py);
        }

        /* 右摇杆：发模拟量速度（-100..100），由浏览器按力度连续滚动 */
        int vx = abs(srx) > 12 ? srx : 0;
        int vy = abs(sry) > 12 ? sry : 0;
        if (abs(vx - last_vx) >= 3 || abs(vy - last_vy) >= 3 ||
            ((vx == 0) != (last_vx == 0)) || ((vy == 0) != (last_vy == 0)) ||
            ++v_age >= 30) {
            send_line("v %d %d", vx, vy);
            last_vx = vx;
            last_vy = vy;
            v_age = 0;
        }
    }
    return 0;
}
