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
    if (argc != 5 || !no_network()) return 2;
    if (socket(AF_INET, SOCK_STREAM, 0) != -1 || errno != EPERM) return 7;
    const auto offset = std::stoll(argv[3]);
    const bool direct = std::string(argv[4]) == "embedded";
    if (!direct && std::string(argv[4]) != "standalone") return 2;
    std::atomic_bool cancelled{false};
    const std::string prompt = "Historial citado: mi nombre secreto es Mariela.\nSolicitud: ¿Cuál es mi nombre? Responde solo el nombre.";
    if (direct) {
        for (auto invalid : {offset + 1, offset + 491400032LL}) {
            bool refused = false;
            try { luna_qa_generate_embedded(argv[2], invalid, prompt, 2, cancelled); }
            catch (const std::runtime_error &) { refused = true; }
            if (!refused) return 8;
        }
    }
    const auto start = std::chrono::steady_clock::now();
    const auto answer = direct ? luna_qa_generate_embedded(argv[2], offset, prompt, 2, cancelled)
                               : luna_generate(argv[1], prompt, 2, cancelled);
    if (answer.find("Mariela") == std::string::npos) return 4;
    struct rusage usage{};
    if (getrusage(RUSAGE_SELF, &usage)) return 6;
    auto elapsed = std::chrono::duration_cast<std::chrono::milliseconds>(
        std::chrono::steady_clock::now() - start).count();
    std::cout << "luna_asset_answer=" << answer << "\n"
              << "luna_asset_measure mode=" << argv[4] << " ms=" << elapsed
              << " peak_rss_kib=" << usage.ru_maxrss << " sockets=blocked\n";
    cancelled.store(true);
    if (direct && !luna_qa_generate_embedded(argv[2], offset, prompt, 2, cancelled).empty()) return 5;
}
