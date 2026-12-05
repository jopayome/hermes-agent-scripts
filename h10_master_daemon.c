#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <fcntl.h>
#include <time.h>
#include <poll.h>
#include <sys/mman.h>
#include <sys/time.h>
#include "/tmp/linux_openvfd/driver/openvfd_drv.h"

#define PIPE_PATH "/tmp/openvfd_service"
#define TEMP_PATH "/sys/class/thermal/thermal_zone0/temp"
#define CASTIGO_STATE "/opt/castigo_state.json"
#define LED_ON_PATH "/sys/class/leds/openvfd/led_on"
#define LED_OFF_PATH "/sys/class/leds/openvfd/led_off"
#define BRIGHTNESS_PATH "/sys/class/leds/openvfd/brightness"

#define STATE_CAROUSEL 0
#define STATE_MENU     1

#define MENU_DISP 0
#define MENU_CAST 1
#define MENU_LINK 2
#define MENU_MM4  3
#define MENU_IP   4
#define MENU_COUNT 5

static int fd_lirc = -1;
static int fd_ev = -1;
static int current_brightness = 7;
static int manual_castigo_override = -1;
static time_t override_expire = 0;

static void update_castigo_led();

static int is_castigo_active() {
    if (manual_castigo_override >= 0 && time(NULL) < override_expire) {
        return manual_castigo_override;
    }
    manual_castigo_override = -1;

    FILE *f = fopen(CASTIGO_STATE, "r");
    if (!f) return 0;
    char buf[1024];
    size_t n = fread(buf, 1, sizeof(buf) - 1, f);
    buf[n] = '\0';
    fclose(f);
    if (strstr(buf, "\"samuel\": true") ||
        strstr(buf, "\"santiago\": true") ||
        strstr(buf, "\"switch\": true")) {
        return 1;
    }
    return 0;
}

static const char *get_menu_title(int idx) {
    if (idx == MENU_DISP) return "dISP";
    if (idx == MENU_CAST) return is_castigo_active() ? "C-On" : "C-OF";
    if (idx == MENU_LINK) return "LInK";
    if (idx == MENU_MM4)  return "M-M4";
    if (idx == MENU_IP)   return "IP  ";
    return "----";
}

static void write_pipe(const void *buf, size_t len) {
    int fd = open(PIPE_PATH, O_WRONLY | O_NONBLOCK);
    if (fd >= 0) {
        ssize_t ret = write(fd, buf, len);
        (void)ret;
        close(fd);
    }
}

static void show_text(const char *text) {
    struct vfd_display_data data;
    memset(&data, 0, sizeof(data));
    data.mode = DISPLAY_MODE_TITLE;
    snprintf(data.string_main, sizeof(data.string_main), "%s", text);
    write_pipe(&data, sizeof(data));
    update_castigo_led();
}

static void show_clock() {
    unsigned char reset_cmd = 0;
    write_pipe(&reset_cmd, 1);
    update_castigo_led();
}

static void update_castigo_led() {
    int castigo_activo = is_castigo_active();

    int led_fd = open(castigo_activo ? LED_ON_PATH : LED_OFF_PATH, O_WRONLY);
    if (led_fd >= 0) {
        ssize_t ret = write(led_fd, "eth", 3);
        (void)ret;
        close(led_fd);
    }
}

static void toggle_castigo() {
    int active = is_castigo_active();
    int target = !active;

    manual_castigo_override = target;
    override_expire = time(NULL) + 4; // Override por 4 segundos mientras Python procesa en background

    // 1. Control inmediato de icono de alarma en hardware VFD
    int led_fd = open(target ? LED_ON_PATH : LED_OFF_PATH, O_WRONLY);
    if (led_fd >= 0) {
        ssize_t ret = write(led_fd, "eth", 3);
        (void)ret;
        close(led_fd);
    }

    // 2. Feedback visual claro
    show_text(target ? "C-On" : "C-OF");

    // 3. Ejecutar backend Python
    if (target) {
        system("python3 /opt/gestor_castigo.py set todos on >/dev/null 2>&1 &");
    } else {
        system("python3 /opt/gestor_castigo.py set todos off >/dev/null 2>&1 &");
    }
    usleep(800000);
}

static void cycle_brightness() {
    int next_br = 7;
    if (current_brightness >= 7) next_br = 5;
    else if (current_brightness >= 5) next_br = 3;
    else if (current_brightness >= 3) next_br = 1;
    else next_br = 7;
    current_brightness = next_br;

    FILE *f = fopen(BRIGHTNESS_PATH, "w");
    if (f) {
        fprintf(f, "%d\n", next_br);
        fclose(f);
    }

    char buf[16];
    snprintf(buf, sizeof(buf), "br %d", next_br);
    show_text(buf);
}

static void check_link() {
    show_text("CH-L");
    int ret = system("tailscale status | grep -q vmi3327863");
    if (ret == 0) {
        show_text("tS-OP");
    } else {
        int ret_eth = system("ping -c 1 -W 1 192.168.1.1 >/dev/null 2>&1");
        if (ret_eth == 0) {
            show_text("no-tS");
        } else {
            show_text("no-Et");
        }
    }
    usleep(2000000);
}

static void check_m4() {
    show_text("CH-M");
    int ret = system("ping -c 1 -W 1 192.168.1.9 >/dev/null 2>&1");
    if (ret == 0) {
        show_text("M4-On");
    } else {
        show_text("M4-SL");
    }
    usleep(2000000);
}

static void scroll_ip() {
    show_text("192.");
    usleep(800000);
    show_text("168.");
    usleep(800000);
    show_text("1.  ");
    usleep(800000);
    show_text("17  ");
    usleep(1500000);
}

static int get_cpu_temp() {
    int temp = 55;
    FILE *f = fopen(TEMP_PATH, "r");
    if (f) {
        int raw = 0;
        if (fscanf(f, "%d", &raw) == 1) temp = raw / 1000;
        fclose(f);
    }
    return temp;
}

static int get_used_ram_mb() {
    FILE *f = fopen("/proc/meminfo", "r");
    if (!f) return 400;
    char line[128];
    long total_kb = 0, avail_kb = 0;
    while (fgets(line, sizeof(line), f)) {
        if (strncmp(line, "MemTotal:", 9) == 0) sscanf(line + 9, "%ld", &total_kb);
        if (strncmp(line, "MemAvailable:", 13) == 0) sscanf(line + 13, "%ld", &avail_kb);
    }
    fclose(f);
    if (total_kb > avail_kb) return (int)((total_kb - avail_kb) / 1024);
    return 400;
}

static void setup_hw_pullup() {
    int fd_mem = open("/dev/mem", O_RDWR | O_SYNC);
    if (fd_mem < 0) return;
    void *mem = mmap(NULL, 4096, PROT_READ | PROT_WRITE, MAP_SHARED, fd_mem, 0x0300b000);
    if (mem != MAP_FAILED) {
        volatile unsigned int *p_pull0 = (volatile unsigned int *)((char *)mem + 0x118);
        *p_pull0 = (*p_pull0 & ~(0x3 << 20)) | (0x1 << 20);
        volatile unsigned int *p_cfg1 = (volatile unsigned int *)((char *)mem + 0x100);
        *p_cfg1 = (*p_cfg1 & ~(0xf << 8)) | (0x3 << 8);
        munmap(mem, 4096);
    }
    close(fd_mem);
}

// Decodificador NEC directo para buffers LIRC
#define MAX_LIRC 256
static unsigned int lirc_buf[MAX_LIRC];
static int lirc_head = 0;

static int decode_lirc_nec(int *out_cmd) {
    if (lirc_head < 67) return 0;
    for (int i = 0; i <= lirc_head - 66; i++) {
        unsigned int raw_p1 = lirc_buf[i];
        unsigned int raw_p2 = lirc_buf[i+1];
        int is_p1 = (raw_p1 & 0x01000000) != 0;
        unsigned int dur_1 = raw_p1 & 0x00FFFFFF;
        int is_p2 = (raw_p2 & 0x01000000) != 0;
        unsigned int dur_2 = raw_p2 & 0x00FFFFFF;

        if (is_p1 && (dur_1 > 3000 && dur_1 < 11000) && (!is_p2) && (dur_2 > 3000 && dur_2 < 6000)) {
            unsigned int bits = 0;
            int valid = 1;
            for (int b = 0; b < 32; b++) {
                int idx = i + 2 + b * 2;
                if (idx + 1 >= lirc_head) { valid = 0; break; }
                unsigned int pb = lirc_buf[idx];
                unsigned int sb = lirc_buf[idx+1];
                int is_pb = (pb & 0x01000000) != 0;
                unsigned int d_pb = pb & 0x00FFFFFF;
                int is_sb = (sb & 0x01000000) != 0;
                unsigned int d_sb = sb & 0x00FFFFFF;

                if (!is_pb || is_sb || d_pb < 250 || d_pb > 1100) { valid = 0; break; }
                if (d_sb > 250 && d_sb < 950) {
                    // bit 0
                } else if (d_sb > 1050 && d_sb < 2400) {
                    bits |= (1 << b);
                } else {
                    valid = 0;
                    break;
                }
            }
            if (valid) {
                // Verificar que pertenezca a Apple (Vendor 0x87EE en primeros 16 bits)
                unsigned int vendor = bits & 0xFFFF;
                if (vendor == 0x87ee || vendor == 0xee87) {
                    *out_cmd = (bits >> 16) & 0xFF;
                    lirc_head = 0; // reset
                    return 1;
                }
            }
        }
    }
    return 0;
}

// Devuelve codigo de tecla: 1=MENU, 2=CENTRO, 3=PLAY, 4=ARRIBA, 5=ABAJO, 6=IZQ, 7=DER
static int poll_ir_key(int timeout_ms) {
    struct pollfd pfd[2];
    pfd[0].fd = fd_ev;
    pfd[0].events = POLLIN;
    pfd[1].fd = fd_lirc;
    pfd[1].events = POLLIN;

    int ret = poll(pfd, 2, timeout_ms);
    if (ret <= 0) return 0;

    int detected_cmd = -1;

    // 1. Revisar event1
    if (pfd[0].revents & POLLIN) {
        char ev_buf[24 * 8];
        ssize_t n = read(fd_ev, ev_buf, sizeof(ev_buf));
        if (n >= 24) {
            for (ssize_t i = 0; i <= n - 24; i += 24) {
                unsigned short ev_type = *(unsigned short *)(ev_buf + i + 16);
                unsigned short ev_code = *(unsigned short *)(ev_buf + i + 18);
                unsigned int ev_val = *(unsigned int *)(ev_buf + i + 20);
                if (ev_type == 4 && ev_code == 4) {
                    detected_cmd = ev_val & 0xFF;
                }
            }
        }
    }

    // 2. Revisar lirc0 (alta precision de pulso)
    if (pfd[1].revents & POLLIN) {
        unsigned int raw[64];
        ssize_t n = read(fd_lirc, raw, sizeof(raw));
        if (n > 0) {
            int count = n / 4;
            for (int i = 0; i < count; i++) {
                if (lirc_head < MAX_LIRC) {
                    lirc_buf[lirc_head++] = raw[i];
                } else {
                    memmove(lirc_buf, lirc_buf + 32, (MAX_LIRC - 32) * sizeof(unsigned int));
                    lirc_head = MAX_LIRC - 32;
                    lirc_buf[lirc_head++] = raw[i];
                }
            }
            int lirc_cmd = -1;
            if (decode_lirc_nec(&lirc_cmd)) {
                detected_cmd = lirc_cmd;
            }
        }
    }

    if (detected_cmd >= 0) {
        int key_type = 0;
        if (detected_cmd == 0x02 || detected_cmd == 0x03) key_type = 1; // MENU
        else if (detected_cmd == 0x5c || detected_cmd == 0x5d) key_type = 2; // CENTRO
        else if (detected_cmd == 0x04 || detected_cmd == 0x05 || detected_cmd == 0x5e || detected_cmd == 0x5f) key_type = 3; // PLAY
        else if (detected_cmd == 0x0a || detected_cmd == 0x0b) key_type = 4; // ARRIBA
        else if (detected_cmd == 0x0c || detected_cmd == 0x0d) key_type = 5; // ABAJO
        else if (detected_cmd == 0x08 || detected_cmd == 0x09) key_type = 6; // IZQ
        else if (detected_cmd == 0x06 || detected_cmd == 0x07) key_type = 7; // DER

        if (key_type > 0) {
            static unsigned long long last_key_ms = 0;
            static int last_key_type = 0;
            struct timeval tv;
            gettimeofday(&tv, NULL);
            unsigned long long now_ms = (unsigned long long)tv.tv_sec * 1000ULL + (unsigned long long)tv.tv_usec / 1000ULL;

            // Debounce: 160ms entre teclas distintas, 320ms para la misma tecla
            if (now_ms - last_key_ms < 160) {
                return 0;
            }
            if (key_type == last_key_type && (now_ms - last_key_ms < 320)) {
                return 0;
            }
            last_key_ms = now_ms;
            last_key_type = key_type;
            return key_type;
        }
    }

    return 0;
}

int main() {
    printf("=== H10 Master Telemetry & IR Daemon Iniciado ===\n");
    setup_hw_pullup();

    fd_ev = open("/dev/input/event1", O_RDONLY | O_NONBLOCK);
    fd_lirc = open("/dev/lirc0", O_RDONLY | O_NONBLOCK);

    int app_state = STATE_CAROUSEL;
    int menu_idx = 0;
    time_t menu_timeout = 0;

    int carousel_phase = 0; // 0=Clock, 1=Temp, 2=RAM
    time_t next_carousel_switch = time(NULL) + 10;

    show_clock();

    while (1) {
        time_t now = time(NULL);
        update_castigo_led();

        // 1. Manejo de timeouts en modo Menu (retorna a carrusel por inactividad)
        if (app_state == STATE_MENU && now >= menu_timeout) {
            app_state = STATE_CAROUSEL;
            carousel_phase = 0;
            next_carousel_switch = now + 10;
            show_clock();
        }

        // 2. Transiciones del Carrusel en reposo
        if (app_state == STATE_CAROUSEL) {
            if (now >= next_carousel_switch) {
                if (carousel_phase == 0) {
                    // Pasar a Temperatura
                    int temp = get_cpu_temp();
                    struct vfd_display_data data;
                    memset(&data, 0, sizeof(data));
                    data.mode = DISPLAY_MODE_TEMPERATURE;
                    data.temperature = (u_int8)temp;
                    write_pipe(&data, sizeof(data));
                    carousel_phase = 1;
                    next_carousel_switch = now + 3;
                } else if (carousel_phase == 1) {
                    // Pasar a RAM
                    int ram_mb = get_used_ram_mb();
                    char buf[16];
                    snprintf(buf, sizeof(buf), "%3dM", ram_mb);
                    show_text(buf);
                    carousel_phase = 2;
                    next_carousel_switch = now + 3;
                } else {
                    // Volver a Reloj
                    show_clock();
                    carousel_phase = 0;
                    next_carousel_switch = now + 10;
                }
            }
        }

        // 3. Escuchar pulsaciones IR con timeout dinamico
        int wait_ms = 100;
        if (app_state == STATE_CAROUSEL) {
            int remaining_sec = (int)(next_carousel_switch - now);
            if (remaining_sec > 0 && remaining_sec < 10) wait_ms = remaining_sec * 1000;
            if (wait_ms > 1000) wait_ms = 1000; // Sondeo maximo 1s
        } else {
            wait_ms = 250;
        }

        int key = poll_ir_key(wait_ms);
        if (key > 0) {
            // Tecla detectada!
            if (key == 1) { // BOTON MENU
                if (app_state == STATE_CAROUSEL) {
                    app_state = STATE_MENU;
                    menu_idx = 0; // Primer item seguro: dISP (Brillo)
                } else {
                    menu_idx = (menu_idx + 1) % MENU_COUNT;
                }
                show_text(get_menu_title(menu_idx));
                menu_timeout = time(NULL) + 8;
            } else if (key == 4 || key == 6) { // ARRIBA o IZQUIERDA (Item anterior en menu)
                if (app_state == STATE_MENU) {
                    menu_idx = (menu_idx + MENU_COUNT - 1) % MENU_COUNT;
                    show_text(get_menu_title(menu_idx));
                    menu_timeout = time(NULL) + 8;
                }
            } else if (key == 5) { // ABAJO (Item siguiente en menu)
                if (app_state == STATE_MENU) {
                    menu_idx = (menu_idx + 1) % MENU_COUNT;
                    show_text(get_menu_title(menu_idx));
                    menu_timeout = time(NULL) + 8;
                }
            } else if (key == 2 || key == 7 || (key == 3 && app_state == STATE_MENU)) { // SELECT (CENTRO, DERECHA o PLAY dentro de menu)
                if (app_state == STATE_MENU) {
                    if (menu_idx == MENU_DISP) {
                        cycle_brightness();
                        menu_timeout = time(NULL) + 8; // Mantiene el menú activo para seguir ajustando
                        continue;
                    } else if (menu_idx == MENU_CAST) {
                        toggle_castigo();
                        show_text(get_menu_title(MENU_CAST)); // Actualiza y muestra C-On / C-OF
                        menu_timeout = time(NULL) + 6;        // Permanece en el menú visible
                        continue;
                    } else if (menu_idx == MENU_LINK) {
                        check_link();
                    } else if (menu_idx == MENU_MM4) {
                        check_m4();
                    } else if (menu_idx == MENU_IP) {
                        scroll_ip();
                    }

                    // Tras ejecutar herramientas informativas, volver a reposo
                    app_state = STATE_CAROUSEL;
                    carousel_phase = 0;
                    next_carousel_switch = time(NULL) + 10;
                    show_clock();
                }
            } else if (key == 3) { // PLAY / PAUSA en reposo (Acceso directo TOGGLE inmediato, sin validación)
                toggle_castigo();
                app_state = STATE_CAROUSEL;
                carousel_phase = 0;
                next_carousel_switch = time(NULL) + 10;
                show_clock();
            }
        }
    }

    if (fd_ev >= 0) close(fd_ev);
    if (fd_lirc >= 0) close(fd_lirc);
    return 0;
}
