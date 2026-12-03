#pragma once

#include <array>
#include <string>

/// @brief vycet moznych vysledku pokusu o provedeni tahu
enum class MoveResult {
    OK, // tah probehl, hra pokracuje
    WIN, // hrac vyhral
    DRAW, // remiza
    NOT_YOUR_TURN, // hrac se pokousi tahnout, i kdyz neni na tahu
    OUT_OF_BOUNDS, // tah mimo hraci desku
    COLUMN_FULL // tah do plneho sloupce
};

/// @brief trida definujici pravidla hry Connect Four
class ConnectFourGame {
public:
     // velikost hraci plochy
    static constexpr int ROWS = 6;
    static constexpr int COLS = 7;

    // znaky pro reprezentaci stavu herni plochy
    static constexpr char EMPTY = '.';
    static constexpr char PLAYER_1 = 'R';
    static constexpr char PLAYER_2 = 'B';

    /// @brief konstruktor vytvori prazdnou hraci plochu a nastavi prvniho hrace v mistnosti jako zacinajiciho
    ConnectFourGame();

    /// @brief vyprazdni hraci plochu a nastavi predaneho hrace jako zacinajiciho
    /// @param starting_player zacinajici hrac - vychozi nastaveni je, ze zacina hrac, tery mistnost vytvoril
    void reset(char starting_player = PLAYER_1);

    /// @brief umisti disk daneho hrace na hraci plochu do daneho sloupce, pokud je to v souladu s pravidly hry
    /// @param col sloupec, do ktereho ma byt umisten tah
    /// @param player hrac, ktery tahne
    /// @return vysledek pokusu o tah
    MoveResult drop_disc(int col, char player);

    /// @return znak hrace, ktery je prave na tahu
    char get_current_turn() const noexcept;

    /// @brief prevede hraci plochu do jednorozmerneho pole znaku reprezentujicich prazdne policko a disky obou hracu
    /// @return serializovana hraci plocha
    std::string serialize_board() const;

private:
    /// @brief zkontroluje, jestli v nekterem ze ctyr smeru od posledniho tahu nejdou ctyri disky stejne barvy v rade
    /// @param last_row radek posledniho tahu
    /// @param last_col sloupec posledniho tahu
    /// @return true, pokud hra skoncila vyhrou  jendoho z hracu, jinak false
    bool check_win(int last_row, int last_col) const;

    /// @brief spocita disky stejne barvy v rade v zadanem smeru od zadaneho pocatku
    /// @param row pocatecni radek
    /// @param col pocatecni sloupec
    /// @param d_row smer v ose y
    /// @param d_col smer v ose x
    /// @param player znak hrace, ktery pocitam
    /// @return kolik disku zadane barvy bylo v rade v zadanem smeru BEZ POCATECNIHO DISKI
    int count_in_direction(int row, int col, int d_row, int d_col, char player) const;
    
    /// @brief overi, zda je hraci plocha uplne plna
    /// @return tru, pokud je plna, jinak false
    bool is_board_full() const;

    std::array<std::array<char, COLS>, ROWS> board{}; // hraci plocha
    char current_turn = PLAYER_1; // hrac aktualne na tahu
};