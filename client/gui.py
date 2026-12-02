import queue
import tkinter as tk
import logging
import time
from collections.abc import Callable
from tkinter import messagebox

from network import NetworkClient, NetworkEvent
from protocol import DELIMITER, MAX_NICK_LEN, Opcode
from views import GameView, LoginView, LobbyView, PLAYER1_DISC, PLAYER2_DISC

AUTO_RECONNECT_INTERVAL_MS: int = 2000
AUTO_RECONNECT_MAX_SECONDS: float = 30

class ConnectFourGUI:
    """
    trida pro spravu GUI - drzi v pameti ruzne pohledy, mezi kterymi strida, stara se o uzivatelsky privetive vykresleni
    """
    root: tk.Tk
    net: NetworkClient
    status_var: tk.StringVar
    
    login_view: LoginView # pohled pro prihlaseni a zadani prezdivky
    lobby_view: LobbyView # pohled pro lobby - seznam mistnosti, vytvoreni nove, vstup do existujici
    game_view: GameView # pohled pro hru - hraci deska, tahy, informace o souperi
    
    nickname: str # prezdivka
    my_disc: str # symbol disku
    opponent_nick: str # prezdivka protihrace
    my_turn: bool # jsem na tahu?
    game_paused: bool # hra je pozastavena (pri odpojeni sopere)
    in_waiting_room: bool # cekam na zacatek hry v nove mistnosti
    
    _last_host: str # posledni pouzita adresa serveru (pro automaticke znovupripojeni)
    _last_port: int # posledni pouzity port serveru -||-
    _is_authenticated: bool # uzivatel prihlasen (dostal LRES.OK)
    _reconnecting: bool # probihaji pokusy o automaticke pripojeni
    _was_in_game: bool # byl pred odpojenim ve hre
    _reconnect_started: float # cas, kdy zacalo aut. znovupripojovani
    _waiting_for_gupd: bool # cekam na odpoved GUPD po odeslani GMOV?
    _pending_move_col: int | None # pokud bylo kliknuto pred vypadkem, po aut. znovupripojeni se tah odesle znovu
    
    _handlers: dict[str, Callable[[str], None]] # slovnik pro mapovani prijatych opcode na obsluzne metody
    
    def __init__(self, root: tk.Tk, default_host: str = "127.0.0.1", default_port: int = 10000) -> None:
        self.root = root
        self.root.title("Connect Four")
        self.root.resizable(False, False)
        
        self.net = NetworkClient()
        
        self.nickname: str = ""
        self.my_disc: str = ""
        self.opponent_nick: str = ""
        self.my_turn: bool = False
        self.game_paused: bool = False
        self.in_waiting_room: bool = False
        
        self._last_host = default_host
        self._last_port = default_port
        self._is_authenticated = False
        self._reconnecting = False
        self._was_in_game = False
        self._reconnect_started = 0.0
        self._waiting_for_gupd = False;
        self._pending_move_col = None
        
        self.status_var = tk.StringVar(value="Odpojeno od serveru")
        tk.Label(self.root, textvariable=self.status_var, bd=1, relief=tk.SUNKEN, anchor=tk.W, padx=8, pady=4).pack(
            side=tk.BOTTOM, fill=tk.X
        )
        
        container = tk.Frame(self.root, padx=16, pady=16) # hlavni kontejner pro vsechny pohledy
        container.pack(fill=tk.BOTH, expand=True)
        
        # inicializace pohledu
        self.login_view = LoginView(
            container,
            default_host,
            default_port,
            on_login=lambda: self._connect_and_auth(sync=False),
            on_sync=lambda: self._connect_and_auth(sync=True)
        )
        self.lobby_view = LobbyView(
            container,
            on_refresh=lambda: self.net.send_message(Opcode.RLST),
            on_create=lambda: self.net.send_message(Opcode.RMAK),
            on_join=self._join_selected_room,
            on_disconnect=self._disconnect_to_login
        )
        self.game_view = GameView(
            container,
            on_column_click=self._send_move,
            on_leave_room=self._leave_waiting_room
        )
        
        # naplneni mapy opcode->handler
        self._handlers = {
            Opcode.LRES: self._on_lres,
            Opcode.RINF: self._on_rinf,
            Opcode.RRES: self._on_rres,
            Opcode.GSTR: self._on_gstr,
            Opcode.GUPD: self._on_gupd,
            Opcode.GOVR: self._on_govr,
            Opcode.OSTA: self._on_osta,
            Opcode.SRES: self._on_sres,
            Opcode.ERRR: self._on_errr,
        }
        
        # na zacatku login view
        self._show_view(self.login_view)
        self.root.after(50, self._poll_network) # kazdych 50 ms kontrola stavu a zpracovani zprav
        self.root.protocol("WM_DELETE_WINDOW", self._on_close) # obsluha zavreni okna
        
    def _show_view(self, target: tk.Frame) -> None:
        """prepne na vybrany pohled

        Args:
            target (tk.Frame): pohled, na ktery ma byt prepnuto
        """
        for view in (self.login_view, self.lobby_view, self.game_view):
            view.pack_forget()
        target.pack(fill=tk.BOTH, expand=True)
        
    def _protocol_error(self, detail: str) -> None:
        """obslouzi chybu protokolu (kdyz server posle neco nevalidniho) - uklidi a odpoji se

        Args:
            detail (str): detailni popis chyby - co bylo spatne
        """
        logging.error(f"Chyba protokolu: {detail}")
        self._reconnecting = False
        self._is_authenticated = False
        self.net.disconnect()
        self.in_waiting_room = False
        self.game_paused = False
        self.status_var.set(f"Chyba protokolu: {detail}")
        self._show_view(self.login_view)
        messagebox.showerror("Chyba protokolu", f"Server poslal neplatnou zpravu:\n {detail}")
        
    def _connect_and_auth(self, sync: bool) -> None:
        """pokusi se nacist vstupy z prihlasovaciho pohledu a pripojit se pod danou prezdivkou na danou adresu

        Args:
            sync (bool): jde o synchronizaci rozehrane hry SYNC (nastav true), nebo o nove prihlaseni LGIN (nastav false)
        """
        host = self.login_view.host_entry.get().strip()
        port_str = self.login_view.port_entry.get().strip()
        nick = self.login_view.nick_entry.get().strip()
        
        if (
            not host or not nick or not nick.isascii() or not nick.isprintable()
            or " " in nick or DELIMITER in nick or len(nick) > MAX_NICK_LEN
        ):
            messagebox.showwarning("Neplatny vstup", "Zadejte platnou IP adresu a prezdivku (1-20 tisknutelnych ASCII znaku bez mezer a carek).")
            return
        
        if not port_str.isdigit() or not (1 <= int(port_str) <= 65535):
            messagebox.showwarning("Neplatny port", "Port musi byt cele cislo v rozsahu 1 az 65535")
            return
        
        port = int(port_str)
        try:
            self.status_var.set(f"Pripojovani k {host}:{port}...")
            self.root.update_idletasks()
            self.net.connect(host, port)
        except OSError as exc:
            self.status_var.set("Pripojovani selhalo.")
            messagebox.showerror("Chyba site", f"Nepodarilo se pripojit k serveru:\n{exc}")
            return
        
        # ulozeni posledni adresy a portu pro pripadne automaticke zotavovani
        self._last_host = host
        self._last_port = port
        self._reconnecting = False
        self.nickname = nick
        self.net.send_message(Opcode.SYNC if sync else Opcode.LGIN, nick)
    
    def _disconnect_to_login(self) -> None:
        """
        zaridi korektni odpojeni od serveru (prechod na prihlasovaci obrazovku) a uklid klienta (pripravu na pozdejsi znovupripojeni)
        """
        self._reconnecting = False
        self._is_authenticated = False
        self.my_disc = ""
        self.net.disconnect()
        self.in_waiting_room = False
        self.game_paused = False
        self._waiting_for_gupd = False
        self._pending_move_col = None
        self.status_var.set("Odpojeno od serveru.")
        self._show_view(self.login_view)
    
    def _start_auto_reconnect(self, reason: str) -> None:
        """_summary_

        Args:
            reason (str): duvod, proc zacalo znovupripojovani (nebo jakeho typu byl vypadek)
        """
        if self._reconnecting:
            return
        self._reconnecting = True
        self._was_in_game = bool(self.my_disc) # pokud jsem mel symbol disku, byl jsem ve hre
        self._reconnect_started = time.monotonic()
        self.game_paused = True
        self._waiting_for_gupd = False
        
        logging.info(f"Zahajuji automaticke znovupripojeni (ve hre = {self._was_in_game}): {reason}")
        self.status_var.set(f"{reason} Automaticke znovupripojeni...")
        if self._was_in_game:
            self.game_view.set_reconnecting_mode()
        self.root.update_idletasks() # vykresleni zmeny stavu pred pokusem o pripojeni
            
        self.root.after(AUTO_RECONNECT_INTERVAL_MS, self._attemp_reconnect) # skousime se pripojovat po delsim intervalu
    
    def _attemp_reconnect(self) -> None:
        """pokusi se obnovit rozehranou hru
        """
        if not self._reconnecting:
            return
        
        # pokud ubehl timeout pro auto. reconnect, tak odpojeni
        elapsed = time.monotonic() - self._reconnect_started
        if elapsed >= AUTO_RECONNECT_MAX_SECONDS:
            # nedalo by se misto toho bloku zavolat _disconnect_to_login() a pak messagebox.showwarning() ???
            logging.error("Automaticke znovupripojeni selhalo po %.1f a", elapsed)
            self._reconnecting = False
            self._is_authenticated = False
            self.in_waiting_room = False
            self.game_paused = False
            self._pending_move_col = None
            self.my_disc = ""
            self.status_var.set("Obnova spojeni selhala (vyprsel limit)")
            self._show_view(self.login_view)
            messagebox.showwarning("Odpojeno", "Nepodarilo se automaticky obnovit spojeni se serverem. Muzete se o to pokusit manualne.")
            return
        
        logging.info("Pokus o automaticke znovupripojeni (%.2f/%.0f s)", elapsed, AUTO_RECONNECT_MAX_SECONDS)
        self.status_var.set(f"Obnovuji spojeni se serverem")
        self.root.update_idletasks()
        try:
            self.net.connect(self._last_host, self._last_port, timeout=2.0)
        except OSError:
            self.root.after(AUTO_RECONNECT_INTERVAL_MS, self._attemp_reconnect)
            return
        
        # odeslani zpravy pro pripojeni (resp. znovupripojeni)
        opcode = Opcode.SYNC if self._was_in_game else Opcode.LGIN
        self.net.send_message(opcode, self.nickname)
    
    def _join_selected_room(self) -> None:
        """pokusi se pripojit do vybrane mistnosti
        """
        room_id = self.lobby_view.get_selected_room_id()
        if room_id is None:
            messagebox.showinfo("Vyber mistnosti", "Nejprve vyberte mistnost ze seznamu.")
            return
        if self.lobby_view.is_selected_room_full():
            messagebox.showwarning("Obsazena mistnost", "Tato mistnost je jiz plne obsazena. Vyberte jinou mistnost, ve ktere je jen 1 hrac.")
            return
        self.net.send_message(Opcode.RJOI, room_id)
        
    def _leave_waiting_room(self) -> None:
        """odesle zadost o opusteni mistnosti, pokud je v souladu s relacnim diagramem
        """
        if self.in_waiting_room:
            self.net.send_message(Opcode.RLEA)
        
    def _send_move(self, col: int) -> None:
        """odesle tah do zadaneho sloupce (pokud bylo kliknuto pri vypadku, tak si tah zapamatuje)

        Args:
            col (int): cislo sloupce, do ktereho ma byt odeslan tah (0-6)
        """
        if not self.in_waiting_room and not self.game_paused and self.my_turn and not self._waiting_for_gupd and not self._reconnecting:
            self._pending_move_col = col
            self._waiting_for_gupd = True
            self.my_turn = False
            self.status_var.set("Odesilam tah na server...")
            self.game_view.set_submitting_move_mode()
            self.net.send_message(Opcode.GMOV, str(col))
        
    def _poll_network(self) -> None:
        """kontroluje frontu prijatych zprav a obslouzi je
        """
        while True:
            try:
                ev: NetworkEvent = self.net.incoming_queue.get_nowait() # neblokujici ziskani zpravy z fronty
            except queue.Empty:
                break
            
            # pokud ERRR, tak to byla chyba protokolu
            if ev.kind == "ERROR":
                self._protocol_error(ev.info)
            elif ev.kind == "DISCONNECTED": # ztrata spojeni se serverem - pokousim se zotavovvat
                logging.warning(f"Odpojeni od serveru: {ev.info}")
                self.net.disconnect()
                if self._reconnecting:
                    self.root.after(AUTO_RECONNECT_INTERVAL_MS, self._attemp_reconnect)
                elif self._is_authenticated:
                    self._start_auto_reconnect(ev.info)
                else: # uzivatel neprihlasen -> odpojeni a navrat na prihlasovaci obrazovku (nedalo by se zase volat _disconnect_to_login() a pak messagebox.showwarning() ???)
                    self.in_waiting_room = False
                    self.game_paused = False
                    self.status_var.set(ev.info)
                    self._show_view(self.login_view)
                    messagebox.showwarning("Odpojeno", f"{ev.info}")
            elif ev.kind == "MESSAGE" and ev.message is not None: # zpracovani prijate zpravy
                handler = self._handlers.get(ev.message.opcode)
                if handler is None:
                    self._protocol_error(f"Neznamy opcode: {ev.message.opcode}")
                    break
                try:
                    handler(ev.message.body) # vyvolani obsluhy podle opcode
                except Exception as exc:
                    self._protocol_error(f"Chyba pri zpracovani zpravy {ev.message.opcode}: {exc}")
                    break
                    
        self.root.after(50, self._poll_network)
    
    def _on_lres(self, body: str) -> None:
        """obsluha zpravy LRES - odpoved na prihlaseni

        Args:
            body (str): telo zpravy
        """
        self._waiting_for_gupd = False
        self._pending_move_col = None
        if body == "OK": # pokud OK -> uzovatel prihlasen a muze do lobby
            was_reconnecting = self._reconnecting
            self._reconnecting = False
            self._is_authenticated = True
            self.in_waiting_room = False
            self.game_paused = False
            self.lobby_view.set_nickname(self.nickname)
            self._show_view(self.lobby_view)
            self.net.send_message(Opcode.RLST)
            self.status_var.set("Prihlaseni uspesne." if not was_reconnecting else "Spojeni automaticky obnoveno")
        elif body == "TAKN": # zabrana prezdivka
            self._reconnecting = False
            self._is_authenticated = False
            self.net.disconnect()
            self.status_var.set("Prezdivka je jiz zabrana.")
            self._show_view(self.login_view)
            messagebox.showwarning("Obsazeno", "Tuto prezdivku uz pouziva nekdo jiny. Vyberte si jinou.")
        else: # neplatna odpoved - chyba protokolu
            self._protocol_error(f"Neplatna odpoved LRES: {body}")
            
    def _on_rinf(self, body: str) -> None:
        """obsluha zpravy RINF - informace o dostupnych mistnostech

        Args:
            body (str): telo zpravy
        """
        # parsovani seznamu mistnosti - vytvoreni paru room_id-nick
        rooms: list[tuple[str, str]] = []
        if body:
            parts = body.split(DELIMITER)
            if len(parts) % 2 != 0:
                self._protocol_error("Neplatny seznam mistnosti RINF")
                return
            rooms =  [(parts[i], parts[i + 1]) for i in range(0, len(parts) - 1, 2)]
        self.lobby_view.update_rooms(rooms)
        self.status_var.set("Seznam mistnosti aktualizovan.")
        
    def _on_rres(self, body: str) -> None:
        """obsluha zpravy RRES - odpoved na vytvoreni mistnosti, pokus o pripojeni do mistnosti nebo opusteni

        Args:
            body (str): telo zpravy
        """
        if body == "FULL":
            messagebox.showwarning("Plny server", "Server dosahl maximalniho poctu mistnosti. Pripojte se do jiz existujici nebo cekejte na uvolneni.")
            return
        if body == "LEFT": # server schvalil odchod z mistnosti RLEA
            self.in_waiting_room = False
            self._show_view(self.lobby_view)
            self.net.send_message(Opcode.RLST)
            self.status_var.set("Opustili jste cekarnu.")
            return
        if not body.isdigit(): # musi tam byt cislo neve vytvorene mistnosti
            self._protocol_error(f"Neplatne ID mistnosti v RRES: {body}")
            return
        
        self.in_waiting_room = True
        self.game_paused = False
        self.my_turn = False
        self.game_view.set_waiting_mode(body)
        self._show_view(self.game_view)
        self.status_var.set(f"Vytvorena nova mistnost #{body}.")
        
    def _on_gstr(self, body: str) -> None:
        """obsluha zpravy GSTR - start hry - uz jsou oba hraci v mistnosti

        Args:
            body (str): telo zpravy
        """
        parts = body.split(DELIMITER)
        if len(parts) != 3 or parts[0] not in (PLAYER1_DISC, PLAYER2_DISC) or parts[2] not in ("0", "1"):
            self._protocol_error(f"Nepplatny format GSTR: {body}")
            return
        
        self.my_disc, self.opponent_nick, starts = parts
        self.in_waiting_room = False
        self._waiting_for_gupd = False
        self._pending_move_col = None
        self.game_paused = False
        self.my_turn = (starts == "1")
        self.game_view.reset_board()
        self.game_view.set_playing_mode(self.my_disc, self.my_turn)
        self._show_view(self.game_view)
        self.status_var.set(f"Zahajena hra proti {self.opponent_nick}.")
    
    def _on_gupd(self, body: str) -> None:
        """obsluha zpravy GUPD - aktualizace stavu herní desky

        Args:
            body (str): telo zpravy
        """
        parts = body.split(DELIMITER)
        if len(parts) != 2 or not parts[0].isdigit() or parts[1] not in (PLAYER1_DISC, PLAYER2_DISC):
            self._protocol_error(f"Neplatny format GUPD: {body}")
            return
            
        col = int(parts[0])
        next_turn_disc = parts[1]
        self.game_view.drop_disc(col) # az ted muzu vykresli disk na plochu
        self.my_turn = (next_turn_disc == self.my_disc)
        self.game_view.set_playing_mode(self.my_disc, self.my_turn)
        self._waiting_for_gupd = False
        self._pending_move_col = None

    def _on_govr(self, body: str) -> None:
        """obsluha zpravy GOVR - konec hry

        Args:
            body (str): telo zpravy
        """
        if body not in ("WIN", "LOSE", "DRAW"):
            self._protocol_error(f"Neplatny format GOVR: {body}")
            return
        
        self.my_turn = False
        self._waiting_for_gupd = False
        self._pending_move_col = None
        self.my_disc = ""
        messages = {"WIN": "Vyhrali jste!", "LOSE": "Prohrali jste.", "DRAW": "Hra skoncila remizou."}
        text =  messages.get(body, "Konec hry.")
        messagebox.showinfo("Konec hry", text)
        self._show_view(self.lobby_view)
        self.net.send_message(Opcode.RLST)
        self.status_var.set(f"Konec hry: {text}")
        
    def _on_osta(self, body: str) -> None:
        """obsluha zpravy OSTA - informace o protihraci - ma vypadek, byl odpojen, podarilo se mu zotavit

        Args:
            body (str): _description_
        """
        self._waiting_for_gupd = False
        self._pending_move_col = None
        if body == "DISC": # disconnected
            self.game_paused = True
            self.game_view.set_paused_mode()
            self.status_var.set("Hra pozastavena.")
        elif body == "CONN": # connected
            self.game_paused = False
            self.game_view.set_playing_mode(self.my_disc, self.my_turn)
            self.status_var.set("Souper se znovu pripojil. Hra pokracuje.")
        elif body == "DROP": # definitivni odpojeni po ochrannem timeoutu pro obnoveni
            self.game_paused = False
            self.my_disc = ""
            messagebox.showinfo("Konec hry", "Souper se nevratil v casovem limitu a byl odpojen. Vyhral jste kontumacne!")
            self._show_view(self.lobby_view)
            self.net.send_message(Opcode.RLST)
        else:
            self._protocol_error(f"Neplatny format OSTA: {body}")
            
    def _on_sres(self, body: str) -> None:
        """obsluha zpravy SRES - odpoved na SYNC

        Args:
            body (str): telo zpravy
        """
        if body == "NOTF": # mistnost nebyla nalezena - trvalo to moc dlouho (nebo vubec neexistovala)
            was_reconnecting = self._reconnecting
            self._disconnect_to_login() # zmena - bude to fungovat ???
            if was_reconnecting:
                self.status_var.set("Hru se nepodarilo obnovit (vyprsel limit)")
                messagebox.showinfo("Obnova hry", "Rozehrana hra jiz vyprsela")
            else:
                self.status_var.set("Rozehrana hra nenalezena.")
                messagebox.showinfo("Obnova hry", "Pro tuto prezdivku neexistuje zadna rozehrana hra.")
            return
        
        # obnoveni se podarilo - informace o stavu hry
        parts = body.split(DELIMITER)
        if (len(parts) != 4 or len(parts[0]) != GameView.ROWS * GameView.COLS
            or parts[1] not in (PLAYER1_DISC, PLAYER2_DISC) or parts[2] not in (PLAYER1_DISC, PLAYER2_DISC) or not parts[3]
        ):
            self._protocol_error(f"Neplatny format SRES: {body}")
            return
        
        board_str, turn_disc, my_disc, opponent_nick = parts
        pending_col = self._pending_move_col
        self._pending_move_col = None
        self._waiting_for_gupd = False
        self._reconnecting = False
        self._is_authenticated = True
        self.my_disc = my_disc
        self.opponent_nick = opponent_nick
        self.in_waiting_room = False
        self.game_paused = False
        self.my_turn = (turn_disc == self.my_disc)
        self.game_view.load_serialized_board(board_str)
        self.game_view.set_playing_mode(self.my_disc, self.my_turn)
        self._show_view(self.game_view)
        self.status_var.set("Hra uspesne obnovenapo vypadku!")
        
        # pokud bylo kliknuto behem vypadku a byl to validni tah, provede se
        if pending_col is not None and self.my_turn and self.game_view._get_drop_row(pending_col) is not None:
            logging.info(f"Odesilam predchozi tah {pending_col} po obnove spojeni.")
            self._send_move(pending_col)
    
    def _on_errr(self, body: str) -> None:
        """obsluha zpravy ERRR - chyba protokolu ze strany klienta

        Args:
            body (str): telo zpravy
        """
        if self._waiting_for_gupd:
            self._waiting_for_gupd = False
            self._pending_move_col = None
            self.my_turn = True
            self.game_view.set_playing_mode(self.my_disc, self.my_turn)
        self.status_var.set(f"Server odmitl pozadavek (chyba: {body})")
        messagebox.showwarning("Chyba protokolu", f"Server vratil chybu: {body}")
    
    def _on_close(self) -> None:
        """korektni ukonceni pri zavreni okna
        """
        self._reconnecting = False
        self._is_authenticated = False
        self.net.disconnect()
        self.root.destroy()