#pragma once

#include "Socket.h"
#include "protocol/Protocol.h"

#include <string>
#include <string_view>
#include <cstdint>

/// @brief struktura reprezentujici rozparsovanou (deserializovanou) zpravu
struct ParsedMessage {
    protocol::Opcode opcode = protocol::Opcode::UNKNOWN; // opcode (typ) zpravy
    std::string body; // telo zpravy
};

/// @brief vycet moznych vysledku pokusu o deserializaci zpravy
enum class ExtractStatus {
    NEED_MORE_DATA, // zprava nebyla prijata cela, je treba pockat na dalsi fragment
    OK, // parsovani se podarilo
    INVALID_HEADER // byla prijata zprava zjevne neodpovidajici protokolu
};

/// @brief trida reprezentujici spojeni s jednik klientem - drzi otevreny socket, buffery pro odchozi a prichozi zpravy
class ClientConnection {
    Socket socket;
    std::string rx_buffer; // prichozi buffer
    std::string tx_buffer; // odchozi buffer

public:
    explicit ClientConnection(Socket&& skt);

    /// @brief vrati FD identifikujici daneho klienta (FD jeho socketu)
    int fd() const noexcept;

    /// @brief pokusi se precist data ze socketu
    /// @return true, pokud byla data nactena, nebo pokud tam zadna data nebyla, false v pripade chyby nebo odpojeni kleinta
    bool recieve_from_socket();

    /// @brief pokusi se rozparsovat zpravu
    /// @param out_message reference, kam bude ulozena rozparsovana zprava
    /// @return vysledek parsovani
    ExtractStatus extract_message(ParsedMessage& out_message);

    /// @brief prida zpravu do bufferu k odeslani
    /// @param raw_message serializovana zprava
    void queue_message(std::string_view raw_message);

    /// @return true, pokud v bufferu k odeslani jeste zbyvaji nejaka data k odeslani
    bool has_pending_output() const noexcept;

    /// @brief odesle data z odchozihu bufferu klientovi (odeslana data z bufferu odebere)
    /// @return true, pokud se podarilo odeslat, false pri chybe spojeni
    bool flush_to_socket();
};