#pragma once

#include <fstream>
#include <string>
#include <string_view>

/// @brief ciste staticka trida zastitujici vypisovani logu do souboru a na stdout a stderr - spravuje soubor a poskytuje funkce pro zapis do nej
class Logger {
    static inline std::ofstream log_file;

    /// @brief urovne zapisu - informace, varovani, chyba
    enum class Level { INFO, WARN, ERROR };

    /// @brief zapise do souboru log dane urovne, vypise log na standardni (chybovy) vystup
    /// @param level informace, varovani, chyba
    /// @param message sdeleni logu
    static void log(Level level, std::string_view message);

    /// @brief vrati casovou znacku v textovem formatu
    /// @return 
    static std::string currentTimestamp();

public:
    Logger() = delete;

    /// @brief otevre logovaci soubor, nebo vypise hlasku o tom, ze to zhavarovalo
    /// @param file_path cesta k souboru, do ktereho se maji vypisovat logy
    static void init(const std::string& file_path = "server.log");

    /// @brief prida zaznam na urovni informace
    /// @param msg sdeleni zaznamu
    static void info(std::string_view msg);

    /// @brief prida zaznam urovne varovani
    /// @param msg sdeleni zaznamu
    static void warn(std::string_view msg);

    /// @brief prida zaznam urovne chyba
    /// @param msg sdeleni zaznamu (popis chyby)
    static void error(std::string_view msg);
};