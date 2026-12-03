#pragma once

#include "ClientConnection.h"

/// @brief rozhrani ohsluhy serveru obsahujici obsluzne metody pro ruzne udalosti serveru
class IServerHandler {
public:
    virtual ~IServerHandler() = default;

    /// @brief obsluha pripojeni noveho klienta
    /// @param client_fd FD socketu kleinta
    virtual void on_client_connected(int client_fd) = 0;

    /// @brief obsluha prijeti zpravy od klienta
    /// @param client_fd FD klienta
    /// @param msg rozparsovana prijata zprava
    virtual void on_message_recieved(int client_fd, const ParsedMessage& msg) = 0;

    /// @brief obsluha odpojeni klienta
    /// @param client_fd FD kleinta
    virtual void on_client_disconnected(int client_fd) = 0;

    /// @brief obsluha "preruseni" od zasovace
    virtual void on_tick() = 0;
};