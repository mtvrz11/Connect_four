#pragma once

#include <string>
#include <string_view>

/// @brief jmenny prostro obsahujici definici protokolu - povolene opcody, delky jednotlivych casti, ufunkci pro serializaci zpravy apod.
namespace protocol {
    constexpr std::string_view MAGIC = "MTVRZ";
    constexpr size_t MAGIC_LEN = MAGIC.size();
    constexpr size_t OPCODE_LEN = 4;
    constexpr size_t LENGTH_FIELD_LEN = 3;
    constexpr size_t HEADER_LEN = MAGIC_LEN + OPCODE_LEN + LENGTH_FIELD_LEN;
    constexpr size_t MAX_BODY_LEN = 999;
    constexpr char DELIMITER = ','; // jediny znak pouzity jako oddelovac ve zpravach, nesmi byt pouzit v zadnem jinem kontextu v zadne zprave
    constexpr size_t MAX_INVALID_MSGS = 3;

    /// @brief vycet povolenych hodnot pole opcode (+ interni identifikator neplatneho opcodu)
    enum class Opcode {
        LGIN, LRES,
        RLST, RINF, RJOI, RMAK, RRES, RLEA,
        GSTR, GMOV, GUPD, GOVR,
        PING, PONG, OSTA, SYNC, SRES,
        ERRR,
        UNKNOWN // pokud prisel opcode, ktery se nepodari namapovat na zadny platny
    };

    /// @brief vycet povolenych tvaru tela zpravy ERRR
    enum class ErrorCode {
        RULE,
        BNDS,
        TURN,
        INVL
    };

    /// @brief namapuje textovou reprezentaci na polozku vyctu Opcode
    /// @param code textova reprezentace opcodu
    /// @return polozka vyctu Opcode
    Opcode parse_opcode(std::string_view code);

    /// @brief namapuje polozku vyctu Opcode na textovou reprezentaci daneho opcodu
    /// @param op opcode k prevedeni
    /// @return textova podoba opcodu
    std::string_view opcode_to_str(Opcode op);

    /// @brief namapuje polozku vyctu ErrorCode na jeho textovou reprezentaci (pro serializaci zprav)
    /// @param err chybovy kod k prevedeni
    /// @return textova reprezentace kodu
    std::string_view error_to_str(ErrorCode err);

    /// @brief serializuje zpravu podle pravidel protokolu
    /// @param op opcode zpravy
    /// @param body telo zpravy
    /// @return serializovana zprava pripravena k odeslani
    /// @throws std::invalid_argument, pokud delka tela prekracuje maximalni delku danou protokolem
    std::string build_message(Opcode op, std::string_view body = "");
}