#pragma once

#include "game/ConnectFourGame.h"

#include <array>
#include <chrono>
#include <optional>
#include <string>
#include <string_view>

/// @brief vycet moznych stavu herni mistnosti
enum class RoomState {
    WAITING, // prvni hrac ceka na pripojeni druheho
    PLAYING, // v mistnosti se hraje
    PAUSED // hra v mistnosti je pozastavena z duvodu vypadku spojeni
};

/// @brief struktura reprezentujici vysledek pokusu o znovupripojeni - informace potrebne pro zpravu typu SYNC
struct ReconnectResult {
    std::optional<int> opponent_fd; // FD soupere
    char player_disc; // disk hrace
    std::string opponent_nick; // prezdivka soupere
};

/// @brief struktura pro reprezentaci jednoho slotu v konkretni hre (mistnosti) - kazda obsahuje nejvyse dva sloty
struct RoomPlayerSlot {
    std::optional<int> fd = std::nullopt; // DF spojeni
    std::string nick; // prezdivka hrace komunikujicim pres toto FD
    char disc = ConnectFourGame::EMPTY; // jeho disk
    std::optional<std::chrono::steady_clock::time_point> disconnected_at = std::nullopt; // kdy se hrac odpojil

    bool is_occupied() const noexcept { return !nick.empty(); } // je slot zabrany nejakym hracem?
    bool is_connected() const noexcept { return fd.has_value(); } // je aktivni spojeni hrace?
};

/// @brief reprezentace hry (mistnosti) - definovana ID, obsahuje pripojovaci sloty, poskytuje verejne metody pro ziskavani informaci o hracich a stavu hry
class Room {
    /// @brief vrati index slotu, kam je pripojneny hrac komunikujici na danem FD
    int find_slot_index(int fd) const;

    int id; // ID mistnosti
    RoomState state = RoomState::WAITING; // stav mistnosti - urcuje, zda je mozno hrat, nebo se na neco ceka
    std::array<RoomPlayerSlot, 2> slots{}; // sloty pro pripojeni dvou hracu
    ConnectFourGame game; // hra, ktera v mistnosti probiha

public:
    /// @brief vytvori mistnost a slot 1 naplni daty tvurce mistnosti - tvurce je automaticky prvnim hracem
    /// @param id ID mistnosti
    /// @param creator_fd FD tvurce
    /// @param creator_nick  // prezdivka tvurce
    Room(int id, int creator_fd, const std::string& creator_nick);

    /// @return ID minstnosti
    int get_id() const noexcept;
    /// @return stav mistnosti
    RoomState get_state() const noexcept;
    /// @return pocet hracu (pocet zaplnenych slotu) v mistnosti
    int occupancy() const noexcept;

    /// @brief do druheho slotu priradi zadaneho hrace a prepne stav do aktivni hry
    /// @param fd FD druheho hrace
    /// @param nick jeho prezdivka
    /// @return true, pokud se to podarilo, false, pokud je mistnost plna
    bool join_second_player(int fd, const std::string& nick);

    /// @brief provede tah do hry v mistnosti, pokud je v souladu s pravidly
    /// @param fd FD tahnouciho hrace
    /// @param column sloupec tahu
    /// @return vysledek tahu
    MoveResult make_move(int fd, int column);

    /// @brief zpracuje odpojeni hrace se  zadanym FD - nastavi cas odpojeni, prepne hru do pozastavene
    /// @param fd FD hrace, ktery se odpojil
    /// @return FD protihrace (protoze je treba ho notifikovat), nebo nullopt, pokud zadane FD nebylo platne
    std::optional<int> handle_player_disconnect(int fd);

    /// @brief znovu pripoji hrace do hry po vypadku s novym FD, pokud jeho nick zustava stejny
    /// @param new_fd nove FD hrace
    /// @param nick puvodni nezmeneny nick
    /// @return vysledek znovupripojeni, nebo nullopt, pokud se to nepodarilo
    std::optional<ReconnectResult> reconnect_player(int new_fd, std::string_view nick);

    /// @brief zkontroluje vyprseni casoveho limitu na znovupripojeni
    /// @param limit limit v sekundách, jak dlouho drzi mistnost rezervaci pro pokus o znovupripojeni
    /// @return true, pokud nektery z hracu v mistnosti je odpojen dele nez limit
    bool is_reconnect_timed_out(std::chrono::seconds limit) const;

    /// @return true, pokud hrac s predanym nickem ma v mistnosti rezervovany slot (i  pri docasnem vypadku)
    bool contains_player_nick(std::string_view nick) const;

    /// @param index index slotu hrace v mistnosti (0 nebo 1)
    /// @return FD hrace na danem slotu, nebo nulllopt pokud na slotu neni nikdo prihlasen
    std::optional<int> get_player_fd(int index) const;

    /// @param index index slotu hrace v mistnosti (0 nebo 1)
    /// @return nick hrace na danem slotu, nebo prazdny retezec, pokud je slot volny
    std::string get_player_nick(int index) const;

    /// @param index index slotu hrace v mistnosti (0 nebo 1)
    /// @return disk hrace na danem slotu, nebo znacka prazdne bunky hraci plochy, pokud je slot volny
    char get_player_disc(int index) const;

    /// @param fd FD hrace, jehoz souper nas zajima
    /// @return FD soupere zadaneho hrace
    std::optional<int> get_opponent_fd(int fd) const;

    /// @return disk hrace, ktery je zrovna na tahu
    char current_turn_disc() const  noexcept;

    /// @brief zavola metodu pro serializaci desky zaregistrovane hry 
    /// @return hraci deska serializovana do stringu (po radcich)
    std::string serialize_board() const;
};