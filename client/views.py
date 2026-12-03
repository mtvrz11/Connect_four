import tkinter as tk
from collections.abc import Callable

PLAYER1_DISC: str = "R" # znak disku prideleny hraci, ktery byl v mistnosti prvni (cervena)
PLAYER2_DISC: str = "B" # disk druheho hrace (modra)
EMPTY_CELL = "."

# definice barev
PLAYER1_COLOR: str = "#D60D0D"
PLAYER2_COLOR: str = "#156CD7"
PLAYER1_GHOST: str = "#C28B8B"
PLAYER2_GHOST: str = "#799CC8"

BOARD_BG_COLOR: str = "#7A7C7B"
HOVER_BG_COLOR: str = "#565857"
GRID_LINE_COLOR: str = "#333534"

class LoginView(tk.Frame):
    """reprezentace prihlasovaci obrazovky obsahujici textove vstupy pro prihlaseni a dve tlacitka
        poskytuje verejne informace o vstupech (adresa, port, nick)
    """
    host_entry: tk.Entry
    port_entry: tk.Entry
    nick_entry: tk.Entry
    
    def __init__(
        self,
        parent: tk.Widget,
        default_host: str,
        default_port: int,
        on_login: Callable[[], None],
        on_sync: Callable[[], None]
    ) -> None:
        """konstruktor - vytvori obrazovku se dvema tlacitky (k nimz priradi dane obsluhy) a vstupy

        Args:
            parent (tk.Widget): nadrazeny kontejner
            default_host (str): defaultni hodnota IPv4 adresy
            default_port (int): defaultni hodnota portu
            on_login (Callable[[], None]): handler udalosti kliknuti na tlacitko prihlasit
            on_sync (Callable[[], None]): handler udalosti kliknuti na tlacitko pro synchronizaci po znovupripojeni po vypadku
        """
        super().__init__(parent)
        
        tk.Label(self, text="Connect FOur - pripojeni", font=("Arial", 14, "bold")).grid(
            row=0, column=0, columnspan=2, pady=(0, 12)
        )

        tk.Label(self, text="IP adresa serveru:").grid(row=1, column=0, sticky=tk.W, pady=4)
        self.host_entry = tk.Entry(self, width=22)
        self.host_entry.insert(0, default_host)
        self.host_entry.grid(row=1, column=1, pady=4)
        
        tk.Label(self, text="Port:").grid(row=2, column=0, sticky=tk.W, pady=4)
        self.port_entry = tk.Entry(self, width=22)
        self.port_entry.insert(0, str(default_port))
        self.port_entry.grid(row=2, column=1, pady=4)
        
        tk.Label(self, text="Prezdivka (max 20 znaku):").grid(row=3, column=0, sticky=tk.W, pady=4)
        self.nick_entry = tk.Entry(self, width=22)
        self.nick_entry.grid(row=3, column=1, pady=4)
        
        btns = tk.Frame(self)
        btns.grid(row=4, column=0, columnspan=2, pady=(14, 0))
        tk.Button(btns, text="Prihlasit do lobby", width=16, command=on_login).pack(side=tk.LEFT, padx=4)
        tk.Button(btns, text="Obnovit hru (SYNC)", width=16, command=on_sync).pack(side=tk.LEFT, padx=4)
        
class LobbyView(tk.Frame):
    """obrazovka lobby - obsahuje pole pro vypis mistnosti a tlacitka pro pripojeni do mistnosti, vytvoreni mistnosti, navrat na prihlaseni
    zobrazuje dostupne mistnosti a informuje uzivatele o jejich obsazenosti a stavu pripojeni
    vola predane obsluhy kliknuti na ruzna tlacitka
    """
    header_label: tk.Label
    rooms_listbox: tk.Listbox
    _room_occupancy: dict[str, int]
    
    def __init__(
        self,
        parent: tk.Widget,
        on_refresh: Callable[[], None],
        on_create: Callable[[], None],
        on_join: Callable[[], None],
        on_disconnect: Callable[[],None]
    ) -> None:
        """konstruktor - vytvori obrazovku pripravenou k vypisu mistnosti

        Args:
            parent (tk.Widget): nadrazeny kontejner
            on_refresh (Callable[[], None]): obsluha kliknuti na tlacitko obnovit seznam mistnosti
            on_create (Callable[[], None]): obsluha kliknuti na tlacitko vytvoreni mistnosti
            on_join (Callable[[], None]): obsluha kliknuti na tlacitko pripojeni do vybrane mistnosti
            on_disconnect (Callable[[],None]): obsluha kliknuti na tlacitko pro odhlaseni
        """
        super().__init__(parent)
        
        self.header_label = tk.Label(self, text="Lobby", font=("Arial", 13, "bold"))
        self.header_label.pack(pady=(0, 8))
        
        self.rooms_listbox = tk.Listbox(self, width=38, height=10, font=("Courier", 10))
        self.rooms_listbox.pack(pady=6)
        
        self._room_occupancy = {}
        
        btns = tk.Frame(self)
        btns.pack(pady=8)
        tk.Button(btns, text="Obnovit seznam", command=on_refresh).pack(side=tk.LEFT, padx=4)
        tk.Button(btns, text="Vytvorit mistnost", command=on_create).pack(side=tk.LEFT, padx=4)
        tk.Button(btns, text="Pripojit se", command=on_join).pack(side=tk.LEFT, padx=4)
        
        tk.Button(self, text="Odpojit od serveru", command=on_disconnect).pack(pady=(6, 0))
        
    def set_nickname(self, nickname: str) -> None:
        """vypise hlasku o pripojeni (informaci o aktualni platne prezdivce)

        Args:
            nickname (str): prezdivka
        """
        self.header_label.config(text=f"Lobby - prihlasen jako {nickname}")
        
    def update_rooms(self, rooms: list[tuple[str, str]]) -> None:
        """vypise predane mistnosti do pripraveneho pole s informaci o jejich obsazenosti

        Args:
            rooms (list[tuple[str, str]]): seznam mistnosti a jejich obsazenosti jako dvojice (id, <1|2>)
        """
        self.rooms_listbox.delete(0, tk.END)
        self._room_occupancy.clear()
        for room_id, occupancy in rooms:
            self._room_occupancy[room_id] = int(occupancy if occupancy.isdigit() else 0)
            self.rooms_listbox.insert(tk.END, f"Mistnost #{room_id} ({occupancy}/2 hracu)")
            
    def get_selected_room_id(self) -> str | None:
        """vrati ID mistnosti, ktera je vybrana (oznacena)

        Returns:
            str | None: ID nebo nic, pokud neni oznacena zadna mistnost
        """
        selection = self.rooms_listbox.curselection()
        if not selection:
            return None
        line: str = self.rooms_listbox.get(selection[0])
        return line.split("#")[1].split(" ")[0] # ziskani ID z popisu
    
    def is_selected_room_full(self) -> bool:
        """vrati informaci o tom, jestli dana mistnost neni plna (ziskanou z informace o obsazenosti)

        Returns:
            bool: true, pokud je plna (2/2)
        """
        room_id = self.get_selected_room_id()
        if room_id is None:
            return False
        return self._room_occupancy.get(room_id, 0) >= 2

class GameView(tk.Frame):
    """obrazovka pro hru - hraci pole a tlacitko pro odhlaseni
    zachytává udalosti kliknuti na sloupec nebo na tlacitko opusteni mistnosti a vola jejich obsluhu
    """
    ROWS: int = 6
    COLS: int = 7
    CELL_SIZE: int = 70
    
    info_var: tk.StringVar
    canvas: tk.Canvas
    leave_btn: tk.Button
    board: list[list[str]]
    _on_column_click: Callable[[int], None]
    _my_disc: str
    _can_play: bool
    _hover_col: int | None
    
    def __init__(
        self,
        parent: tk.Widget,
        on_column_click: Callable[[int], None],
        on_leave_room: Callable[[], None]
    ) -> None:
        """konstruktor - vytvori obrazovku pro hru

        Args:
            parent (tk.Widget): nadrazeny kontejner
            on_column_click (Callable[[int], None]): obsluha kliknuti na sloupec
            on_leave_room (Callable[[], None]): obsluha kliknuti na tlacitko pro opusteni mistnosti
        """
        super().__init__(parent)
        
        self._on_column_click = on_column_click
        self.board = [["." for _ in range(self.COLS)] for _ in range(self.ROWS)]
        self._my_disc = ""
        self._can_play = False
        self._hover_col = None
        
        self.info_var = tk.StringVar(value="Cekani na soupere...")
        tk.Label(self, textvariable=self.info_var, font=("Arial", 12, "bold")).pack(pady=(0, 8))
        
        self.canvas = tk.Canvas(
            self,
            width=self.COLS * self.CELL_SIZE,
            height=self.ROWS * self.CELL_SIZE,
            bg=BOARD_BG_COLOR,
            highlightthickness=2,
            highlightbackground=GRID_LINE_COLOR
        )
        self.canvas.pack()
        self.canvas.bind("<Button-1>", self._handle_click) # navazani leveho tlacitka mysi na platno
        self.canvas.bind("<Motion>", self._handle_mouse_move)
        self.canvas.bind("<Leave>", self._handle_mouse_leave)
        
        self.leave_btn = tk.Button(self, text="Opustit cekarnu", command=on_leave_room)
        self.leave_btn.pack(pady=(10, 0))
        
    def reset_board(self) -> None:
        """vyprazdni hraci plochu
        """
        self.board = [["." for _ in range(self.COLS)] for _ in range(self.ROWS)]
        self._redraw()
        
    def load_serialized_board(self, flat: str) -> None:
        """zobrazi serializovanou hraci plochu v designu hry

        Args:
            flat (str): serializovana hraci plocha

        Raises:
            ValueError: pokud serializovana plocha obsahuje neplatny znak
        """
        for r in range(self.ROWS):
            for c in range(self.COLS):
                ch = flat[r * self.COLS + c]
                if ch not in (PLAYER1_DISC, PLAYER2_DISC, EMPTY_CELL):
                    raise ValueError(f"Neplatny znak v serializovane desce: {ch}")
                self.board[r][c] = ch
        self._redraw()
        
    def drop_disc(self, col: int) -> None:
        """vykresli polozeni disku aktualne hrajiciho hrace

        Args:
            col (int): do jakeho sloupce ma byt polozen
        """
        target_row = self._get_drop_row(col)
        if target_row is None:
            return
        
        total_discs = sum(cell != "." for row in self.board for cell in row)
        disc = PLAYER1_DISC if (total_discs % 2 == 0) else PLAYER2_DISC
        self.board[target_row][col] = disc
        self._redraw()
        
    def set_waiting_mode(self, room_id: str) -> None:
        """hrac je v mistnosti a ceka na soupere

        Args:
            room_id (str): cislo mistnosti, ve ktere se nachazi
        """
        self._my_disc = ""
        self._can_play = False
        self._hover_col = None
        self.reset_board()
        self.info_var.set(f"Mistnost #{room_id} - cekani na pripojeni soupere...")
        self.leave_btn.config(state=tk.NORMAL)
        
    def set_playing_mode(self, my_disc: str, my_turn: bool) -> None:
        """oba hraci jsou v mistnosti, vse funguje a hraje se - zobrazuje hlasku o tom, kdo je na tahu

        Args:
            my_disc (str): jakou ma hrac barvu
            my_turn (bool): je na tahu?
        """
        self._my_disc = my_disc
        self._can_play = my_turn
        self.leave_btn.config(state=tk.DISABLED)
        
        color_name = "CERVENY" if my_disc == PLAYER1_DISC else "MODRY"
        turn_text = "JSTE NA TAHU!" if my_turn else "Taha souper..."
        self.info_var.set(f"Na tahu: {color_name} ({turn_text})")
        self._redraw()
                
    def set_paused_mode(self) -> None:
        """souper ma vypadek - zobrazuje hlasku a vypina moznost tahnout
        """
        self._can_play = False
        self.info_var.set(f"Souper ma vypadek spojeni! Cekame na jeho navrat...")
        self._redraw()
        
    def set_submitting_move_mode(self) -> None:
        """tah byl odeslan na server a ceka se na odpoved - slouzi hlavne k informaci o pripadne nedostupnosti serveru
        """
        self._can_play = False
        self.info_var.set("Odesilani tahu na server...")
        self._redraw()
        
    def set_reconnecting_mode(self) -> None:
        """informuje uzivatele o tom, ze spojeni se serverem bylo ztraceno a snazi se jej obnovit
        """
        self._can_play = False
        self.info_var.set("Obnovovani spojeni se serverem...")
        self._redraw()
        
    def _get_drop_row(self, col: int) -> int | None:
        """vrati radek, na ktery spadne kamen pri tahu do sloupce col

        Args:
            col (int): sloupec, do ktereho bylo tazeno

        Returns:
            int | None: cislo radku, na ktery kamen padne
        """
        if not (0 <= col < self.COLS):
            return None
        for r in range(self.ROWS - 1, -1, -1):
            if self.board[r][col] == EMPTY_CELL:
                return r
        return None
    
    def _handle_click(self, event: tk.Event) -> None:
        """obslouzi udalosti kliknuti - pokud to bylo do desky a hrac smi hrat, umisti kamen

        Args:
            event (tk.Event): udalost kliknuti mysi
        """
        if not self._can_play:
            return
        col = event.x // self.CELL_SIZE # celociselne deleni
        if 0 <= col < self.COLS and self._get_drop_row(col) is not None:
            self._on_column_click(col)
            
    def _handle_mouse_move(self, event: tk.Event) -> None:
        """zvyrazni sloupec v hraci plose, na ktery je najeto mysi

        Args:
            event (tk.Event): udalost pohybu mysi
        """
        col = event.x // self.CELL_SIZE
        new_hover = col if (0 <= col < self.COLS) else None
        if new_hover != self._hover_col:
            self._hover_col = new_hover
            self._redraw()
            
    def _handle_mouse_leave(self, _event: tk.Event) -> None:
        """zpracuje udalost tazeni mysi mimo okno - odzvyrazni pripadne zvyrazneny sloupec

        Args:
            _event (tk.Event): udalost odjeti mysi
        """
        if self._hover_col is not None:
            self._hover_col = None
            self._redraw()
            
    def _redraw(self) -> None:
        """prekresli hraci plochu
        """
        self.canvas.delete("all")
        width = self.COLS * self.CELL_SIZE
        height = self.ROWS * self.CELL_SIZE
        
        ghost_row: int | None = None # radek pro zobrazeni napovedy, kam kamen padne
        if self._can_play and self._hover_col is not None:
            ghost_row = self._get_drop_row(self._hover_col)
            
        # zvyrezneni sloupce
        if ghost_row is not None and self._hover_col is not None:
            hx0 = self._hover_col * self.CELL_SIZE
            hx1 = (self._hover_col + 1) * self.CELL_SIZE
            self.canvas.create_rectangle(hx0, 0, hx1, height, fill=HOVER_BG_COLOR, outline="")
            self.canvas.config(cursor="hand2")
        else:
            self.canvas.config(cursor="")
            
        # vykresleni mrizky
        for c in range(1, self.COLS):
            x = c * self.CELL_SIZE
            self.canvas.create_line(x, 0, x, height, fill=GRID_LINE_COLOR, width=1)
        for r in range(1, self.ROWS):
            y = r * self.CELL_SIZE
            self.canvas.create_line(0, y, width, y, fill=GRID_LINE_COLOR, width=1)
                
        pad = 8
        for r in range(self.ROWS):
            for c in range(self.COLS):
                x0 = c * self.CELL_SIZE + pad
                y0 = r * self.CELL_SIZE + pad
                x1 = (c + 1) * self.CELL_SIZE - pad
                y1 = (r + 1) * self.CELL_SIZE - pad
                
                cell = self.board[r][c]
                if cell == PLAYER1_DISC or cell == PLAYER2_DISC: # vykresleni kamenu
                    fill = PLAYER1_COLOR if cell == PLAYER1_DISC else PLAYER2_COLOR
                    self.canvas.create_oval(x0, y0, x1, y1, fill=fill, outline="#848484", width=2)
                elif r == ghost_row and c == self._hover_col: # vykresleni polopruhlednych kamenu - napovedy
                    ghost_fill = PLAYER1_GHOST if self._my_disc == PLAYER1_DISC else PLAYER2_GHOST
                    self.canvas.create_oval(x0, y0, x1, y1, fill=ghost_fill, outline="#848484", width=2)
        