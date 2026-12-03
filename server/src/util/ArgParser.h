#pragma once

#include "ServerConfig.h"
#include <optional>
#include <string>

/// @brief pomocka trida pro parsovani parametru z prikazove radky
class ArgParser {
    /// @brief vytiskne napovedu k programu
    static void printHelp();
    /// @brief bezpecne prevede parametr na int, pri nezdaru vyhazuje vyjimku s popisem chyby
    /// @param str textova podoba parametru k prevedeni
    /// @param param_name jmeno parametru pro popisny vypis pri pripadne chybe
    /// @return vstup prevedeny na cislo
    static int parseInt(const std::string& str, const std::string& param_name);

public:
    /// @brief rozparsuje parametry prikazove radky, v pripade chyby vyhazuje vyjimku invalid_argument s podrobnam popisem chyby
    /// @param argc
    /// @param argv 
    /// @return strukturu ServerConfig s vyplnenou parametry nebo jejimi defaultnimi hodnotami
    static std::optional<ServerConfig> parse(int argc, char* argv[]);
};