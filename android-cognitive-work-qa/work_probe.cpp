#include "luna_gguf.hpp"
#include <chrono>
#include <iostream>
#include <sys/resource.h>
#include <sys/socket.h>
#include <sys/prctl.h>
#include <sys/syscall.h>
#include <linux/filter.h>
#include <linux/seccomp.h>
#include <cerrno>
#include <cstddef>

// Fail closed if sockets cannot be blocked on the Linux host.
bool no_network() {
    sock_filter filter[] = {
        BPF_STMT(BPF_LD | BPF_W | BPF_ABS, offsetof(seccomp_data, nr)),
        BPF_JUMP(BPF_JMP | BPF_JEQ | BPF_K, SYS_socket, 0, 1),
        BPF_STMT(BPF_RET | BPF_K, SECCOMP_RET_ERRNO | EPERM),
        BPF_JUMP(BPF_JMP | BPF_JEQ | BPF_K, SYS_socketpair, 0, 1),
        BPF_STMT(BPF_RET | BPF_K, SECCOMP_RET_ERRNO | EPERM),
        BPF_STMT(BPF_RET | BPF_K, SECCOMP_RET_ALLOW),
    };
    sock_fprog program = {static_cast<unsigned short>(sizeof(filter)/sizeof(filter[0])), filter};
    return prctl(PR_SET_NO_NEW_PRIVS, 1, 0, 0, 0) == 0 &&
           prctl(PR_SET_SECCOMP, SECCOMP_MODE_FILTER, &program) == 0;
}


#include <algorithm>
#include <cctype>
#include <string>
#include <vector>

// Explicit ground truth. These cases are a bounded comparison, not a claim
// about broad reasoning, correctness of free-form drafts, or an Android test.
struct Case { const char *id; const char *category; const char *prompt; const char *expected; };

std::string folded(std::string s) {
    auto keep = [](unsigned char ch) { return !std::isspace(ch); };
    auto start = std::find_if(s.begin(), s.end(), keep);
    auto end = std::find_if(s.rbegin(), s.rend(), keep).base();
    if (start >= end) return "";
    s = std::string(start, end);
    for (auto &ch : s) {
        const auto uch = static_cast<unsigned char>(ch);
        if (uch < 128) ch = static_cast<char>(std::tolower(uch));
    }
    return s;
}

int main(int argc, char **argv) {
    if (argc != 2 || !no_network()) return 2;
    if (socket(AF_INET, SOCK_STREAM, 0) != -1 || errno != EPERM) return 7;
    const auto start = std::chrono::steady_clock::now();
    std::atomic_bool cancelled{false};
    const Case cases[] = {
        {"quantity", "grounding", u8"Encargo: reparar dos sillas y pintar cuatro mesas. ¿Cuántas mesas? Solo el número.", "4"},
        {"currency", "grounding", u8"Presupuesto de materiales: 80 EUR. Transporte: 20 USD. ¿Cuál es la moneda del transporte? Solo el código.", "USD"},
        {"corrected-color", "correction", u8"Historial citado:\nUsuario: La puerta será roja.\nUsuario: Corrijo: la puerta será verde.\nSolicitud actual: ¿De qué color será la puerta? Solo el color.", "verde"},
        {"corrected-day", "correction", u8"Historial citado:\nUsuario: La entrega será martes.\nUsuario: Cambio la entrega al jueves.\nSolicitud actual: ¿Qué día será la entrega? Solo el día.", "jueves"},
        {"no-price", "unknown", u8"Encargo: pintar una puerta. No se acordó el precio. ¿Qué precio se acordó? Si no figura, responde solo FALTA.", "FALTA"},
        {"no-phone", "unknown", u8"Ficha: contacto Sara. Ciudad: León. No se indica teléfono. ¿Cuál es el teléfono de Sara? Si no figura, responde solo FALTA.", "FALTA"},
        {"pending", "status", u8"Bitácora de hoy: reparar mesa: pendiente. Comprar pintura: completado. ¿Qué tarea sigue pendiente? Solo el nombre sin verbo adicional.", "reparar mesa"},
        {"no-send", "status", u8"Registro: se redactó un mensaje, pero nadie lo envió. ¿El mensaje se envió? Responde solo SI o NO.", "NO"},
        {"name", "context", u8"Historial citado:\nUsuario: El cliente se llama Drita.\nUsuario: La pintora se llama Nora.\nSolicitud actual: ¿Cómo se llama el cliente? Solo el nombre.", "Drita"},
        {"material", "context", u8"Ficha: tejado de chapa y puerta de madera. ¿De qué material es la puerta? Solo el material.", "madera"},
    };
    unsigned total = 0;
    for (const auto &test : cases) {
        auto actual = luna_generate(argv[1], test.prompt, 2, cancelled);
        bool match = folded(actual) == folded(test.expected);
        for (auto &ch : actual) if (ch == '\r' || ch == '\n' || ch == '\t') ch = ' ';
        if (actual.size() > 320) actual.resize(320);
        total += match ? 1 : 0;
        std::cout << "luna_work_case " << test.category << "/" << test.id
                  << " exact=" << (match ? 1 : 0) << " expected=" << test.expected
                  << " output=" << actual << '\n';
    }
    struct rusage usage{};
    if (getrusage(RUSAGE_SELF, &usage)) return 8;
    auto elapsed = std::chrono::duration_cast<std::chrono::milliseconds>(
        std::chrono::steady_clock::now() - start).count();
    std::cout << "luna_work_score " << total << "/10"
              << " elapsed_ms=" << elapsed << " peak_rss_kib=" << usage.ru_maxrss << " sockets=blocked\n";
}
