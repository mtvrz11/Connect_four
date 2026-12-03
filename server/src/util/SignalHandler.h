#pragma once

#include <atomic>
#include <csignal>

/// @brief jmenny prostor obsahujici funkce pro zachytavani systemovych signalu
namespace signal_handler {

    inline std::atomic<bool> g_running{true};

    inline void handle_stop_signal(int) {
        g_running = false;
    }

    /// @brief nastavi obsluhy (ignorovani) nekterym signalum
    inline void setup() {
        std::signal(SIGPIPE, SIG_IGN); // ignorovani signalu SIGPIPE (pokus o zapisovani do socketu, ktery byl uzavren na druhem konci), aby konec jednoho klienta neshodil cely server
        std::signal(SIGINT, handle_stop_signal);
        std::signal(SIGTERM, handle_stop_signal);
    }
}