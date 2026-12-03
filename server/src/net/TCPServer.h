#pragma once

#include "ClientConnection.h"
#include "IServerHandler.h"
#include "Socket.h"
#include "util/ServerConfig.h"

#include <cstddef>
#include <string_view>
#include <unordered_map>
#include <unordered_set>

/// @brief trida reprezentujici samotny server komunikujici pres TCP
class TCPServer {
    Socket listen_socket; // socket urcena k naslouchani a cekani na nove klienty
    IServerHandler& handler; // handler obsahujici sadu  obsluh na mozne udalosti na serveru
    size_t max_clients; // maximalni pocet obsluhovanych klientu
    std::unordered_map<int, ClientConnection> clients; // seznam knientu mapovanych na jejich FD
    std::unordered_set<int> to_disconnect; // mnozina klientu, kteri maji byt na konci obratky korektne odpojeni

    /// @brief zpracuje zadosti o pripojeni od vsech klientu ve fronte, pri prekroceni maximalniho poctu klientu je odmitne
    void accept_new_clients();

    /// @brief cte zpravu ze socketu klienta, preda ji k rozparsovani a v pripade validni zpravy ji preda obsluze
    /// @param client_fd FD daneho spojeni
    /// @param conn klient
    void handle_client_read(int client_fd, ClientConnection& conn);

    /// @brief posle zpravu klientovi, pri nezdaru ukonci spojeni
    /// @param client_fd FD daneho spojeni
    /// @param conn klient
    void handle_client_write(int client_fd, ClientConnection& conn);
    
    /// @brief odpoji vsechny klienty cekajici na odpojeni
    void cleanup_disconnected_clients();

public:
    /// @brief kontruktor - zacne poslouchat na adrese a portu dane konfiguraci
    /// @param config konfigurace serveru
    /// @param handler trida poskytujici obsluhu udalosti
    TCPServer(const ServerConfig& config, IServerHandler& handler);

    /// @brief spusti hlavni smycku - paralelne obsluhuje zadosti o pripojeni, zapisuje a cte ze socketu, odpojuje klienty
    void run();

    /// @brief zaradi serializovanou zpravu do odchozi fronty klienta
    /// @param client_fd FD spojeni
    /// @param raw_message serializovana zprava
    void send_to_client(int client_fd, std::string_view raw_message);

    /// @brief pripravi klienta k odpojeni a po dokonceni jedne smycky ho odpoji
    ///        (odlozi odpojeni az za dokonceni aktualni obratky poll, aby nedoslo ke  zneplatneni iteratoru)
    /// @param client_fd FD spojeni
    void disconnect_client(int client_fd);
};