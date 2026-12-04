#pragma once

#include "PlayerSession.h"
#include "Room.h"
#include "net/IServerHandler.h"
#include "net/TCPServer.h"
#include "protocol/Protocol.h"
#include "util/ServerConfig.h"

#include <chrono>
#include <cstddef>
#include <optional>
#include <string>
#include <string_view>
#include <unordered_map>
#include <functional>

class GameController final : public IServerHandler {
    // obsluhy vsech moznych zprav prijatych od klienta
    void handle_ping(PlayerSession& session, std::string_view body);
    void handle_pong(PlayerSession& session, std::string_view body);
    void handle_login(PlayerSession& session, std::string_view body);
    void handle_room_list(PlayerSession& session, std::string_view body);
    void handle_room_make(PlayerSession& session, std::string_view body);
    void handle_room_join(PlayerSession& session, std::string_view body);
    void handle_room_leave(PlayerSession& session, std::string_view body);
    void handle_game_move(PlayerSession& session, std::string_view body);
    void handle_sync(PlayerSession& session, std::string_view body);

    /// @brief pozada server o zaslani zpravy s danym opcodem a telem klientovi na zadane FD
    /// @param client_fd FD spojeni s klientem
    /// @param op opcode zpravy
    /// @param body telo zpravy
    void send(int client_fd, protocol::Opcode op, std::string_view body = "");

    /// @brief pozada server o zaslani zpravy s opcodem ERRR
    /// @param session session daneho hrace, aby bylo mozne zvysit citac chyb
    /// @param code chybovy kod v souladu s protokolem
    void send_error(PlayerSession& session, protocol::ErrorCode code);

    /// @brief dokonci hru v dane mistnosti - posle hracum informace o vysledku hry a odpoji je
    /// @param room mistnost, ve ktere skoncila hra
    /// @param winner_disc ktery hrac vyhral
    void finish_game(Room& room, std::optional<char> winner_disc);

    /// @param nick prezdivka ke zkontrolovani
    /// @return true, pokud je prezdivka zaregistrovana jinemu pripojenemu hraci nebo pokud je rezervovana pro hrace, kteremu jeste
    ///         nevyprsel timeout na znovupripojeni, jinak false
    bool is_nick_in_use(std::string_view nick) const;

    /// @brief prevede string na int znak po znaku
    /// @param text "cislo" v textove podobe k prevedeni
    /// @return prevedene cislo, nebo nullopt pri chybe
    std::optional<int> parse_strict_int(std::string_view text) const;
    
    /// @brief naplni mapu opcode->handler
    void register_handlers();

    TCPServer* server = nullptr; // kvuli krizove referenci TCPServer a GameController
    size_t max_rooms; // maximalni pocet rozehranych her

    std::unordered_map<int, PlayerSession> sessions; // mapa FD->session
    std::unordered_map<int, Room> rooms; // mapa ID->mistnost
    std::unordered_map<protocol::Opcode, std::function<void(PlayerSession&, std::string)>> handlers; // mapa opcode->obsluha zpravy

    static constexpr auto PING_INTERVAL = std::chrono::seconds(10); // po takove dobe necinnosti se posle PING
    static constexpr auto PONG_TIMEOUT = std::chrono::seconds(5); // timeout pro odpoved klienta
    static constexpr auto RECONNECT_TIMEOUT = std::chrono::seconds(60); // jak dlouho se drzi zarezervovany nick klienta a popr jeho rozehrana hra v pripade vypadku
    static constexpr int MAX_NICK_LENGTH = 20; // maximalni delka prezdivky

public:
    /// @brief konstruktor - vyplni pole max_rooms a zaregistruje handlery do mapy
    /// @param config konfigurace serveru (pro ziskani maximalniho poctu mistnosti)
    explicit GameController(const ServerConfig& config);

    /// @brief priradi hre jeji server - kvuli kruhove zavislosti serveru a game controlleru
    /// @param srv server
    void set_server(TCPServer* srv) noexcept { server = srv; }

    // implementace metod rozhrani IServerHandler
    void on_client_connected(int client_fd) override;
    void on_message_recieved(int client_fd, const ParsedMessage& msg) override;
    void on_client_disconnected(int client_fd) override;
    void on_tick() override;
};