#pragma once

#include <chrono>
#include <optional>
#include <string>

/// @brief vycet moznych stavu hrace vzhledem ke stavovemu diagramu
enum class ClientState {
    UNAUTHORIZED, // neprihlasen, nema prideleny nick
    LOBBY, // v lobby, nema vybranou mistnost
    WAITING_IN_ROOM, // je v nove mistnosti a ceka na spoluhrace
    ACTIVE_GAME, // v probihajici hre
    GAME_PAUSED // v rozehrane hre (zaplnene mistnosti), ale ceka na obnoveni spojeni se serverem nebo na zotaveni souperova spojeni
};

/// @brief struktura popisujici komplexni stav hrace
struct PlayerSession
{
    int fd = -1; // FD klienta
    ClientState state = ClientState::UNAUTHORIZED; // stav ve stavovem diagramu
    std::string nick; // prezdivka klienta

    std::optional<int> room_id = std::nullopt; // id mistnosti, ve ktere hrac hraje

    size_t invalid_msgs_count = 0; // pocet zprav ERRR zaslanych klientovi

    std::chrono::steady_clock::time_point last_activity = std::chrono::steady_clock::now(); // kdy byl klient naposledy aktivni (abych vedel, jestli posilat PING)
    bool waiting_for_pong = false; // byl poslany PING, ale jeste nebyla prijata odpoved
    std::chrono::steady_clock::time_point ping_sent_at{}; // cas odeslani PING - inicializovano na "nulu"
};