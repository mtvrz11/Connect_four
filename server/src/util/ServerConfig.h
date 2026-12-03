#pragma once

#include <string>
#include <cstdint>

/// @brief struktura uchovavajici zakladni konfiguraci serveru
struct ServerConfig {
    std::string ip = "0.0.0.0"; // IPv4 adresa
    uint16_t port = 10000; // port
    std::size_t max_rooms = 10; // maximalni pocet mistnosti, ktere server obsluhuje
    std::size_t max_clients = 20; // maximalni pocet klientu (hracu), ktere server obsluhuje (dava smysl dvojnasobek mistnosti, popr vice)
};