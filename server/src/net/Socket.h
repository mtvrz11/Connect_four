#pragma once

#include <optional>
#include <string>
#include <string_view>
#include <cstdint>

/// @brief reprezentace socketu definovaneho jeho FD
class Socket {
    explicit Socket(int existing_fd) noexcept;
    int fd = -1;

public:
    Socket();
    ~Socket();

    // zakazani copy semantiky
    Socket(const Socket& _) = delete;
    Socket& operator=(const Socket& _) = delete;

    // move semantika - socket s danym FD je jen jeden
    Socket(Socket&& other) noexcept;
    Socket& operator=(Socket&& other) noexcept;

    /// @brief zrusi timeout po vypadku, aby bylo mozne se znovu pripojit ze stejne adresy
    void set_reuse_addr();

    /// @brief nastavi socket jako neblokujici
    void set_non_blocking();

    /// @brief pripojeni a naslouchani na dane adrese a portu
    /// @param ip adresa
    /// @param port port
    void bind_and_listen(const std::string& ip, uint16_t port);

    /// @brief prijme noveho klienta tim, ze mu prida novy neblokujici socket
    /// @return socket noveho klienta, nebo nullopt kdyz zadny novy klient ve fronte neceka. Pri chybe vyhazuje vyjimku runtime_error
    std::optional<Socket> accept_client();

    /// @brief precte data z prichozihu bufferu a vrati je jako string
    /// @return prijata data v textove podobe, nebo nullopt pri absenci dat, nebo prazdny retezec pri chybe nebo odpojeni klienta
    std::optional<std::string> recieve();

    /// @brief pripoji data do odchoziho bufferu v jadre
    /// @param data data k odeslani
    /// @return pocet odeslanych bytu, nebo 0 dkyz je buffer plny, nebo nullopt pri chybe spojeni
    std::optional<size_t> send_some(std::string_view data);

    /// @brief vrati fd socketu
    int get_fd() const noexcept;

    /// @brief zavre socket
    void close() noexcept;
};