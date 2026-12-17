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

int main(int argc, char **argv) {
    if (argc != 2 || !no_network()) return 2;
    if (socket(AF_INET, SOCK_STREAM, 0) != -1 || errno != EPERM) return 7;
    std::atomic_bool cancelled{false};
    const auto start = std::chrono::steady_clock::now();
    const auto first = luna_generate(argv[1],
        u8"¿De qué color es el cielo despejado durante el día? Responde en una frase corta.", 2, cancelled);
    if (first.find("azul") == std::string::npos) std::cerr << "LUNA_GGUF_HOST unguided_sky=fail\n";
    const auto second = luna_generate(argv[1],
        "Historial citado: mi nombre secreto es Mariela.\nSolicitud: ¿Cuál es mi nombre? Responde solo el nombre.", 2, cancelled);
    if (second.find("Mariela") == std::string::npos) return 4;
    const auto third = luna_generate(argv[1], u8"¿Para qué sirve un termómetro? Responde en una frase corta.", 2, cancelled);
    if (third.find("temperatura") == std::string::npos) return 8;
    const std::string turn1 = "Recuerda que mi color preferido es violeta. Responde solo ENTENDIDO.";
    const auto acknowledged = luna_generate(argv[1], turn1, 2, cancelled);
    const auto recalled = luna_generate(argv[1], "Historial citado:\nUsuario: " + turn1 +
        "\nLuna: " + acknowledged + "\nSolicitud actual: ¿Cuál es mi color preferido? Responde solo el color.",
        2, cancelled);
    const auto instruction = luna_generate(argv[1], "Escribe exactamente la palabra LUNA, sin signos.", 2, cancelled);
    const auto arithmetic = luna_generate(argv[1], "¿Cuánto son dos más cinco? Responde solo el número.", 2, cancelled);
    // Keep holdout regressions visible. These are not promotion gates and aren't substituted by a tool.
    std::cout << "LUNA_GGUF_HOLDOUT acknowledged=" << acknowledged << "\n"
              << "LUNA_GGUF_HOLDOUT recalled=" << recalled << "\n"
              << "LUNA_GGUF_HOLDOUT instruction=" << instruction << "\n"
              << "LUNA_GGUF_HOLDOUT model_arithmetic=" << arithmetic << "\n";
    cancelled.store(true);
    if (!luna_generate(argv[1], "hola", 2, cancelled).empty()) return 5;
    struct rusage usage{};
    if (getrusage(RUSAGE_SELF, &usage)) return 6;
    auto elapsed = std::chrono::duration_cast<std::chrono::milliseconds>(
        std::chrono::steady_clock::now() - start).count();
    std::cout << "LUNA_GGUF_HOST first=" << first << "\nLUNA_GGUF_HOST context=" << second
              << "\nLUNA_GGUF_HOST thermometer=" << third
              << "\nLUNA_GGUF_HOST elapsed_ms=" << elapsed << " peak_rss_kib=" << usage.ru_maxrss
              << " threads=2 ctx=1024 output=160 sockets=blocked\n";
}
