import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import random
from dados import banco, partida, salvar_banco, salvar_partida

# ==============================================================================
# PALETA DARK SOULS / DARK FANTASY
# ==============================================================================
BG_ABISMO = "#0a0908"       # Fundo principal ultra escuro
BG_PEDRA = "#141210"        # Painéis e cartões
BG_ELEVADO = "#1f1b17"      # Hover e destaques sutis
BORDA_OURO = "#6e5838"      # Molduras estilo Elden Ring / Dark Souls
OURO_BRILHO = "#c8a365"     # Títulos, destaques ativos
OURO_TEXTO = "#e6d5b8"      # Texto claro quente
TEXTO_CINZA = "#8c8275"     # Texto secundário / legendas
SANGUE_ESCURO = "#5c1414"   # Botões de combate / perigo
SANGUE_VIVO = "#a82424"     # Hover combate / HP
ESTAMINA_VERDE = "#2d5a36"  # Barra de turno / avanço
AZUL_ALMA = "#2b4c6f"       # Turno secundário / magia

FONTE_TITULO = ("Georgia", 15, "bold")
FONTE_SUBTITULO = ("Georgia", 11, "bold")
FONTE_CORPO = ("Segoe UI", 10)
FONTE_MONO = ("Consolas", 9)


class DarkSoulsRPGApp:
    def __init__(self, root):
        self.root = root
        self.root.title("⚔️ SOMBRA & INTRIGA: O Domínio dos Reinos")
        self.root.geometry("1240x760")
        self.root.minsize(1100, 680)
        self.root.configure(bg=BG_ABISMO)

        self.configurar_estilos()
        self.container_principal = tk.Frame(self.root, bg=BG_ABISMO)
        self.container_principal.pack(fill="both", expand=True)

        self.mostrar_tela_inicial()

    def configurar_estilos(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "Souls.Horizontal.TProgressbar",
            thickness=14,
            troughcolor="#070605",
            background=OURO_BRILHO,
            bordercolor=BORDA_OURO,
            lightcolor=OURO_BRILHO,
            darkcolor=BORDA_OURO,
        )
        style.configure(
            "Combate.Horizontal.TProgressbar",
            thickness=12,
            troughcolor="#070605",
            background=SANGUE_VIVO,
            bordercolor=BORDA_OURO,
        )
        style.configure(
            "TNotebook",
            background=BG_PEDRA,
            borderwidth=0,
        )
        style.configure(
            "TNotebook.Tab",
            background=BG_ELEVADO,
            foreground=OURO_TEXTO,
            padding=[14, 6],
            font=("Georgia", 10, "bold"),
        )
        style.map(
            "TNotebook.Tab",
            background=[("selected", BORDA_OURO)],
            foreground=[("selected", "#0a0908")],
        )

    def limpar_tela(self):
        for widget in self.container_principal.winfo_children():
            widget.destroy()

    def criar_botao(self, parent, texto, comando, bg=BG_ELEVADO, fg=OURO_TEXTO, width=None, font=FONTE_SUBTITULO):
        btn = tk.Button(
            parent,
            text=texto,
            command=comando,
            bg=bg,
            fg=fg,
            activebackground=BORDA_OURO,
            activeforeground=BG_ABISMO,
            font=font,
            relief="flat",
            bd=0,
            padx=14,
            pady=8,
            cursor="hand2",
            highlightbackground=BORDA_OURO,
            highlightthickness=1,
        )
        if width:
            btn.config(width=width)
        return btn

    def criar_painel(self, parent, titulo, width=None):
        frame = tk.Frame(
            parent,
            bg=BG_PEDRA,
            highlightbackground=BORDA_OURO,
            highlightthickness=1,
        )
        if width:
            frame.config(width=width)
            frame.pack_propagate(False)

        header = tk.Label(
            frame,
            text=titulo,
            font=("Georgia", 10, "bold"),
            bg="#1b1814",
            fg=OURO_BRILHO,
            pady=8,
            anchor="w",
            padx=12,
        )
        header.pack(fill="x")
        tk.Frame(frame, bg=BORDA_OURO, height=1).pack(fill="x")
        return frame

    # ==========================================================================
    # 1. TELA INICIAL (FOGUEIRA / MENU PRINCIPAL)
    # ==========================================================================
    def mostrar_tela_inicial(self):
        self.limpar_tela()

        centro = tk.Frame(self.container_principal, bg=BG_ABISMO)
        centro.place(relx=0.5, rely=0.5, anchor="center")

        tk.Label(
            centro,
            text="SOMBRA & INTRIGA",
            font=("Georgia", 34, "bold"),
            bg=BG_ABISMO,
            fg=OURO_BRILHO,
        ).pack(pady=(0, 4))

        tk.Label(
            centro,
            text="O D O M Í N I O   D O S   R E I N O S",
            font=("Georgia", 13, "italic"),
            bg=BG_ABISMO,
            fg=TEXTO_CINZA,
        ).pack(pady=(0, 35))

        moldura_menu = tk.Frame(
            centro,
            bg=BG_PEDRA,
            highlightbackground=BORDA_OURO,
            highlightthickness=1,
            padx=40,
            pady=35,
        )
        moldura_menu.pack()

        if partida.get("ativa") and partida.get("jogadores"):
            self.criar_botao(
                moldura_menu,
                "🔥 CONTINUAR CRÔNICA SALVA",
                self.abrir_mesa_jogo,
                bg="#261f18",
                fg=OURO_BRILHO,
                width=34,
            ).pack(pady=8)

        self.criar_botao(
            moldura_menu,
            "⚔️ INICIAR NOVA PARTIDA (4 a 6 Jogadores)",
            self.abrir_modal_nova_partida,
            width=34,
        ).pack(pady=8)

        self.criar_botao(
            moldura_menu,
            "📜 GRIMÓRIO DE CADASTRO (Classes, Monstros, Mapas)",
            self.abrir_janela_cadastro,
            width=34,
        ).pack(pady=8)

        self.criar_botao(
            moldura_menu,
            "💀 SAIR DO REINO",
            self.root.quit,
            bg="#1a1111",
            fg="#b87a7a",
            width=34,
        ).pack(pady=(18, 0))

        # Resumo do banco de dados no rodapé
        qtd_c = len(banco["classes"])
        qtd_i = sum(len(v) for v in banco["inimigos"].values())
        qtd_t = len(banco["territorios"])
        tk.Label(
            centro,
            text=f"Banco de Dados: {qtd_c} Classes  •  {qtd_i} Inimigos  •  {qtd_t}/12 Territórios",
            font=FONTE_MONO,
            bg=BG_ABISMO,
            fg=TEXTO_CINZA,
        ).pack(pady=(25, 0))

    # ==========================================================================
    # MODAL: CONFIGURAR NOVA PARTIDA (4 A 6 JOGADORES)
    # ==========================================================================
    def abrir_modal_nova_partida(self):
        modal = tk.Toplevel(self.root)
        modal.title("Convocar Aventureiros")
        modal.geometry("460x480")
        modal.configure(bg=BG_PEDRA)
        modal.transient(self.root)
        modal.grab_set()

        tk.Label(
            modal,
            text="CONVOCAÇÃO PARA A MESA",
            font=FONTE_TITULO,
            bg=BG_PEDRA,
            fg=OURO_BRILHO,
        ).pack(pady=(15, 5))

        tk.Label(
            modal,
            text="O domínio exige entre 4 e 6 viajantes.",
            font=FONTE_CORPO,
            bg=BG_PEDRA,
            fg=TEXTO_CINZA,
        ).pack(pady=(0, 15))

        frame_qtd = tk.Frame(modal, bg=BG_PEDRA)
        frame_qtd.pack(pady=5)
        tk.Label(frame_qtd, text="Número de Jogadores:", font=FONTE_SUBTITULO, bg=BG_PEDRA, fg=OURO_TEXTO).pack(side="left", padx=8)

        var_qtd = tk.IntVar(value=4)
        spin_qtd = tk.Spinbox(
            frame_qtd, from_=4, to=6, textvariable=var_qtd, width=5,
            font=FONTE_SUBTITULO, bg=BG_ABISMO, fg=OURO_BRILHO, buttonbackground=BORDA_OURO
        )
        spin_qtd.pack(side="left")

        frame_inputs = tk.Frame(modal, bg=BG_PEDRA)
        frame_inputs.pack(fill="both", expand=True, padx=25, pady=15)

        entradas = []

        def renderizar_campos(*args):
            for w in frame_inputs.winfo_children():
                w.destroy()
            entradas.clear()
            qtd = max(4, min(6, int(var_qtd.get())))
            for i in range(qtd):
                row = tk.Frame(frame_inputs, bg=BG_PEDRA)
                row.pack(fill="x", pady=5)
                tk.Label(row, text=f"Viajante {i+1}:", width=10, anchor="w", bg=BG_PEDRA, fg=OURO_TEXTO, font=FONTE_CORPO).pack(side="left")
                ent_nome = tk.Entry(row, bg=BG_ABISMO, fg=OURO_TEXTO, insertbackground=OURO_BRILHO, relief="flat", highlightbackground=BORDA_OURO, highlightthickness=1)
                ent_nome.insert(0, f"Viajante {i+1}")
                ent_nome.pack(side="left", fill="x", expand=True, padx=(0, 8), ipady=3)

                tk.Label(row, text="DES:", bg=BG_PEDRA, fg=TEXTO_CINZA, font=FONTE_CORPO).pack(side="left")
                ent_des = tk.Entry(row, width=5, bg=BG_ABISMO, fg=OURO_BRILHO, insertbackground=OURO_BRILHO, relief="flat", highlightbackground=BORDA_OURO, highlightthickness=1, justify="center")
                ent_des.insert(0, "0")
                ent_des.pack(side="left", ipady=3)
                entradas.append((ent_nome, ent_des))

        var_qtd.trace_add("write", renderizar_campos)
        renderizar_campos()

        def confirmar():
            jogadores = []
            for idx, (e_nome, e_des) in enumerate(entradas):
                nome = e_nome.get().strip() or f"Viajante {idx+1}"
                try:
                    des = int(e_des.get().strip())
                except ValueError:
                    des = 0
                jogadores.append({
                    "nome": nome,
                    "des": des,
                    "nivel": 1,
                    "classe": None,
                    "movimento_max": 2,
                    "territorio_atual": "1",
                    "casa_atual": 1,
                    "casas_descobertas": {"1": [1]},
                    "cooldowns": {},
                    "barra_turno": 0,
                })

            partida["ativa"] = True
            partida["turno_global"] = 1
            partida["indice_jogador_atual"] = 0
            partida["jogadores"] = jogadores
            partida["combate_ativo"] = None
            salvar_partida()
            modal.destroy()
            self.abrir_mesa_jogo()
            self.exibir_popup_territorio("1")

        self.criar_botao(modal, "🔥 ACENDER A PRIMEIRA FOGUEIRA", confirmar, bg=SANGUE_ESCURO, fg=OURO_BRILHO).pack(pady=15)

    # ==========================================================================
    # 2. TELA PRINCIPAL DO JOGO (EXPLORAÇÃO & TABULEIRO)
    # ==========================================================================
    def abrir_mesa_jogo(self):
        if partida.get("combate_ativo"):
            self.abrir_arena_combate()
            return

        self.limpar_tela()

        # --- TOPO ---
        topo = tk.Frame(self.container_principal, bg=BG_PEDRA, highlightbackground=BORDA_OURO, highlightthickness=1)
        topo.pack(fill="x", padx=12, pady=(10, 6))

        self.lbl_turno_global = tk.Label(topo, text="TURNO GLOBAL: 1", font=FONTE_TITULO, bg=BG_PEDRA, fg=OURO_BRILHO)
        self.lbl_turno_global.pack(side="left", padx=18, pady=10)

        self.lbl_jogador_vez = tk.Label(topo, text="", font=("Georgia", 12, "bold"), bg=BG_PEDRA, fg=OURO_TEXTO)
        self.lbl_jogador_vez.pack(side="left", padx=15)

        self.criar_botao(topo, "Menu Principal", self.mostrar_tela_inicial, font=FONTE_CORPO).pack(side="right", padx=10, pady=6)
        self.criar_botao(topo, "📜 Grimório", self.abrir_janela_cadastro, font=FONTE_CORPO).pack(side="right", padx=4, pady=6)
        self.criar_botao(topo, "⏭️ PASSAR VEZ", self.passar_vez_exploracao, bg="#261f18", fg=OURO_BRILHO, font=FONTE_SUBTITULO).pack(side="right", padx=10, pady=6)

        # --- CORPO EM 3 COLUNAS ---
        corpo = tk.Frame(self.container_principal, bg=BG_ABISMO)
        corpo.pack(fill="both", expand=True, padx=12, pady=4)

        # COLUNA ESQUERDA: GRUPO
        col_esq = self.criar_painel(corpo, "🛡️ VIAJANTES DO REINO", width=285)
        col_esq.pack(side="left", fill="y", padx=(0, 6))
        self.frame_lista_grupo = tk.Frame(col_esq, bg=BG_PEDRA)
        self.frame_lista_grupo.pack(fill="both", expand=True, padx=10, pady=8)

        # COLUNA CENTRAL: MAPA DO TERRITÓRIO
        col_cen = self.criar_painel(corpo, "🗺️ DOMÍNIO & EXPLORAÇÃO")
        col_cen.pack(side="left", fill="both", expand=True, padx=6)

        self.lbl_nome_terr = tk.Label(col_cen, text="Território 1", font=FONTE_TITULO, bg=BG_PEDRA, fg=OURO_BRILHO)
        self.lbl_nome_terr.pack(pady=(12, 2))

        self.lbl_regra_terr = tk.Label(col_cen, text="", font=("Georgia", 10, "italic"), bg=BG_PEDRA, fg=TEXTO_CINZA, wraplength=500)
        self.lbl_regra_terr.pack(pady=(0, 10))

        self.frame_grid_casas = tk.Frame(col_cen, bg=BG_PEDRA)
        self.frame_grid_casas.pack(pady=8)

        # Caixa de descrição da casa atual
        self.lbl_desc_casa = tk.Label(
            col_cen,
            text="",
            font=("Georgia", 11),
            bg=BG_ABISMO,
            fg=OURO_TEXTO,
            wraplength=500,
            justify="left",
            padx=16,
            pady=14,
            highlightbackground=BORDA_OURO,
            highlightthickness=1,
        )
        self.lbl_desc_casa.pack(fill="x", padx=18, pady=10)

        # Barra de ações de movimento
        barra_mov = tk.Frame(col_cen, bg=BG_PEDRA)
        barra_mov.pack(pady=8)

        tk.Label(barra_mov, text="Passos:", font=FONTE_SUBTITULO, bg=BG_PEDRA, fg=OURO_TEXTO).pack(side="left", padx=(0, 6))
        self.var_passos = tk.IntVar(value=1)
        self.spin_passos = tk.Spinbox(
            barra_mov, from_=1, to=2, textvariable=self.var_passos, width=4,
            font=FONTE_SUBTITULO, bg=BG_ABISMO, fg=OURO_BRILHO, buttonbackground=BORDA_OURO
        )
        self.spin_passos.pack(side="left", padx=(0, 10))

        self.criar_botao(barra_mov, "👣 AVANÇAR CASAS", self.executar_movimento_visual, bg=ESTAMINA_VERDE, fg="white").pack(side="left", padx=5)
        self.criar_botao(barra_mov, "🎲 1d20 + DES", self.rolar_teste_des).pack(side="left", padx=5)

        # COLUNA DIREITA: FICHA, HABILIDADES E COMBATE
        col_dir = self.criar_painel(corpo, "⚔️ FICHA & AÇÕES DE MESA", width=320)
        col_dir.pack(side="right", fill="y", padx=(6, 0))

        self.criar_botao(
            col_dir,
            "🔥 INICIAR COMBATE",
            self.abrir_modal_config_combate,
            bg=SANGUE_ESCURO,
            fg=OURO_BRILHO,
        ).pack(fill="x", padx=14, pady=(14, 6))

        self.criar_botao(
            col_dir,
            "⬆️ EVOLUIR NÍVEL / MONTARIA / DES",
            self.abrir_modal_evolucao,
        ).pack(fill="x", padx=14, pady=6)

        tk.Label(col_dir, text="Barra de Turno Acumulada (100% = Turno Extra):", font=("Segoe UI", 9), bg=BG_PEDRA, fg=TEXTO_CINZA).pack(anchor="w", padx=14, pady=(14, 3))
        self.pb_turno_exp = ttk.Progressbar(col_dir, style="Souls.Horizontal.TProgressbar", maximum=100)
        self.pb_turno_exp.pack(fill="x", padx=14, pady=(0, 12))

        tk.Label(col_dir, text="HABILIDADES DA CLASSE:", font=("Georgia", 9, "bold"), bg=BG_PEDRA, fg=OURO_BRILHO).pack(anchor="w", padx=14, pady=(4, 6))
        self.frame_habs_exp = tk.Frame(col_dir, bg=BG_PEDRA)
        self.frame_habs_exp.pack(fill="both", expand=True, padx=14, pady=(0, 10))

        # --- RODAPÉ DE LOG ---
        self.lbl_status_bar = tk.Label(
            self.container_principal,
            text="📜 Crônica carregada. Escolha sua ação no tabuleiro.",
            font=FONTE_MONO,
            bg="#070605",
            fg=OURO_BRILHO,
            anchor="w",
            padx=16,
            pady=8,
            highlightbackground=BORDA_OURO,
            highlightthickness=1,
        )
        self.lbl_status_bar.pack(fill="x", padx=12, pady=(4, 10))

        self.atualizar_mesa_jogo()

    def log_status(self, texto):
        if hasattr(self, "lbl_status_bar") and self.lbl_status_bar.winfo_exists():
            self.lbl_status_bar.config(text=f"📜 {texto}")

    def atualizar_mesa_jogo(self):
        idx = partida["indice_jogador_atual"]
        jogador = partida["jogadores"][idx]

        self.lbl_turno_global.config(text=f"TURNO GLOBAL: {partida['turno_global']}")
        self.lbl_jogador_vez.config(
            text=f"👉 VEZ DE: {jogador['nome'].upper()}  |  Nível {jogador['nivel']} ({jogador['classe'] or 'Sem Classe'})  |  Mov: {jogador['movimento_max']}"
        )
        self.spin_passos.config(to=jogador["movimento_max"])
        if self.var_passos.get() > jogador["movimento_max"]:
            self.var_passos.set(jogador["movimento_max"])

        self.pb_turno_exp["value"] = jogador.get("barra_turno", 0)

        # Lista de jogadores
        for w in self.frame_lista_grupo.winfo_children():
            w.destroy()

        for i, j in enumerate(partida["jogadores"]):
            ativo = (i == idx)
            bg_c = "#262019" if ativo else "#110f0d"
            borda = OURO_BRILHO if ativo else "#362c1e"
            card = tk.Frame(self.frame_lista_grupo, bg=bg_c, highlightbackground=borda, highlightthickness=1, padx=10, pady=7)
            card.pack(fill="x", pady=4)

            tk.Label(
                card,
                text=f"{'▶ ' if ativo else ''}{j['nome']}  (DES {j['des']:+d})",
                font=("Georgia", 10, "bold"),
                bg=bg_c,
                fg=OURO_BRILHO if ativo else OURO_TEXTO,
            ).pack(anchor="w")

            tk.Label(
                card,
                text=f"Nv.{j['nivel']} • {j['classe'] or 'Aprendiz'} | T{j['territorio_atual']}-C{j['casa_atual']} | Mov:{j['movimento_max']}",
                font=("Segoe UI", 8),
                bg=bg_c,
                fg=TEXTO_CINZA,
            ).pack(anchor="w")

        # Mapa do Território
        t_id = str(jogador["territorio_atual"])
        terr = banco["territorios"].get(
            t_id,
            {
                "nome": f"Território {t_id} (Não cadastrado)",
                "regra_entrada": "Cadastre este território no Grimório para definir regras e casas.",
                "total_casas": 30,
                "casas": {},
            },
        )
        self.lbl_nome_terr.config(text=f"Território {t_id}: {terr['nome']}")
        self.lbl_regra_terr.config(text=f"Regra de Entrada: {terr['regra_entrada']}")

        for w in self.frame_grid_casas.winfo_children():
            w.destroy()

        total_casas = terr.get("total_casas", 30)
        descobertas = jogador.get("casas_descobertas", {}).get(t_id, [])

        for c in range(1, total_casas + 1):
            r, col = divmod(c - 1, 9)
            if c == jogador["casa_atual"]:
                bg_cell, fg_cell = OURO_BRILHO, BG_ABISMO
            elif c in descobertas:
                bg_cell, fg_cell = "#2e261d", OURO_TEXTO
            else:
                bg_cell, fg_cell = "#100e0c", "#524a3e"

            lbl_c = tk.Label(
                self.frame_grid_casas,
                text=str(c),
                width=4,
                height=2,
                bg=bg_cell,
                fg=fg_cell,
                font=("Georgia", 9, "bold"),
                highlightbackground="#2b2318",
                highlightthickness=1,
            )
            lbl_c.grid(row=r, column=col, padx=2, pady=2)

        desc_casa = terr.get("casas", {}).get(str(jogador["casa_atual"]), "Terreno livre. Nada acontece.")
        self.lbl_desc_casa.config(text=f"📍 Território {t_id} — Casa {jogador['casa_atual']}:\n\n{desc_casa}")

        # Habilidades na lateral
        for w in self.frame_habs_exp.winfo_children():
            w.destroy()

        classe = jogador.get("classe")
        if classe and classe in banco["classes"]:
            for h_nome, h_dados in banco["classes"][classe]["habilidades"].items():
                simb = {"principal": "✴️", "secundaria": "✳️", "passiva": "✡️"}[h_dados["tipo"]]
                info_cd = (
                    f"Ativa no {h_dados['vinculo']}"
                    if h_dados["tipo"] == "passiva"
                    else ("1x/batalha" if h_dados["cd_combate"] else f"CD {h_dados['cd']}")
                )
                box = tk.Frame(self.frame_habs_exp, bg="#1b1814", highlightbackground="#3d3120", highlightthickness=1, padx=8, pady=5)
                box.pack(fill="x", pady=3)
                tk.Label(box, text=f"{simb} {h_nome} ({info_cd})", font=("Segoe UI", 9, "bold"), bg="#1b1814", fg=OURO_TEXTO).pack(anchor="w")
                if h_dados.get("desc"):
                    tk.Label(box, text=h_dados["desc"], font=("Segoe UI", 8), bg="#1b1814", fg=TEXTO_CINZA, wraplength=260, justify="left").pack(anchor="w")
        else:
            tk.Label(
                self.frame_habs_exp,
                text="Nenhuma classe ativa.\nAlcance o Nível 2 em 'Evoluir' para escolher uma Classe.",
                font=FONTE_CORPO,
                bg=BG_PEDRA,
                fg=TEXTO_CINZA,
                justify="center",
            ).pack(pady=20)

    def exibir_popup_territorio(self, t_id):
        t = banco["territorios"].get(str(t_id))
        if t:
            messagebox.showinfo(
                f"🗺️ Entrada no Território {t_id}: {t['nome']}",
                f"REGRA DE ENTRADA:\n\n{t['regra_entrada']}",
            )

    def executar_movimento_visual(self):
        jogador = partida["jogadores"][partida["indice_jogador_atual"]]
        try:
            passos = int(self.var_passos.get())
        except ValueError:
            return

        if not (1 <= passos <= jogador["movimento_max"]):
            messagebox.showwarning("Movimento Inválido", f"Seu limite atual é de {jogador['movimento_max']} casas.")
            return

        t_id = jogador["territorio_atual"]
        terr = banco["territorios"].get(t_id)
        total_casas = terr["total_casas"] if terr else 45

        nova_casa = jogador["casa_atual"] + passos
        mudou_territorio = False

        if nova_casa > total_casas:
            sobra = nova_casa - total_casas
            novo_t = int(t_id) + 1
            if novo_t > 12:
                jogador["casa_atual"] = total_casas
                messagebox.showinfo("Fim da Jornada", "🎉 Você alcançou a última casa do 12º Território!")
            else:
                jogador["territorio_atual"] = str(novo_t)
                jogador["casa_atual"] = sobra
                jogador.setdefault("casas_descobertas", {}).setdefault(str(novo_t), [])
                mudou_territorio = True
        else:
            jogador["casa_atual"] = nova_casa

        t_atual = jogador["territorio_atual"]
        c_atual = jogador["casa_atual"]
        jogador.setdefault("casas_descobertas", {}).setdefault(t_atual, [])

        nova_descoberta = c_atual not in jogador["casas_descobertas"][t_atual]
        if nova_descoberta:
            jogador["casas_descobertas"][t_atual].append(c_atual)

        salvar_partida()
        self.atualizar_mesa_jogo()
        tag = "🆕 NOVA CASA DESCOBERTA!" if nova_descoberta else "Casa já conhecida."
        self.log_status(f"{jogador['nome']} moveu {passos} casa(s) -> Território {t_atual}, Casa {c_atual} ({tag})")

        if mudou_territorio:
            self.exibir_popup_territorio(t_atual)

    def rolar_teste_des(self):
        jogador = partida["jogadores"][partida["indice_jogador_atual"]]
        d20 = random.randint(1, 20)
        total = d20 + jogador["des"]
        self.log_status(f"🎲 Teste de Destreza ({jogador['nome']}): 1d20 ({d20}) + DES ({jogador['des']:+d}) = {total}")

    def passar_vez_exploracao(self):
        idx = partida["indice_jogador_atual"]
        partida["indice_jogador_atual"] = (idx + 1) % len(partida["jogadores"])
        if partida["indice_jogador_atual"] == 0:
            partida["turno_global"] += 1
        salvar_partida()
        prox = partida["jogadores"][partida["indice_jogador_atual"]]["nome"]
        self.log_status(f"Vez passada para {prox} (Turno Global {partida['turno_global']}).")
        self.atualizar_mesa_jogo()

    # ==========================================================================
    # MODAL: EVOLUIR NÍVEL / MONTARIA / DES
    # ==========================================================================
    def abrir_modal_evolucao(self):
        jogador = partida["jogadores"][partida["indice_jogador_atual"]]
        modal = tk.Toplevel(self.root)
        modal.title(f"Evolução — {jogador['nome']}")
        modal.geometry("420x380")
        modal.configure(bg=BG_PEDRA)
        modal.transient(self.root)
        modal.grab_set()

        tk.Label(modal, text=f"ASCENSÃO DE {jogador['nome'].upper()}", font=FONTE_TITULO, bg=BG_PEDRA, fg=OURO_BRILHO).pack(pady=15)

        def subir_nivel():
            jogador["nivel"] += 1
            salvar_partida()
            self.atualizar_mesa_jogo()
            self.log_status(f"⬆️ {jogador['nome']} alcançou o Nível {jogador['nivel']}!")
            if jogador["nivel"] >= 2 and not jogador["classe"]:
                if not banco["classes"]:
                    messagebox.showwarning("Sem Classes", "Nenhuma classe cadastrada no Grimório ainda!")
                else:
                    win_c = tk.Toplevel(modal)
                    win_c.title("Escolha sua Classe")
                    win_c.geometry("320x220")
                    win_c.configure(bg=BG_PEDRA)
                    tk.Label(win_c, text="DESBLOQUEIO DE CLASSE (NÍVEL 2+)", font=FONTE_SUBTITULO, bg=BG_PEDRA, fg=OURO_BRILHO).pack(pady=12)
                    combo = ttk.Combobox(win_c, values=list(banco["classes"].keys()), state="readonly")
                    combo.pack(pady=10)
                    combo.current(0)

                    def aplicar_classe():
                        esc = combo.get()
                        jogador["classe"] = esc
                        jogador["cooldowns"] = {
                            h: 0 for h, d in banco["classes"][esc]["habilidades"].items()
                            if d["tipo"] != "passiva"
                        }
                        salvar_partida()
                        self.atualizar_mesa_jogo()
                        win_c.destroy()
                        modal.destroy()

                    self.criar_botao(win_c, "Confirmar Classe", aplicar_classe, bg=ESTAMINA_VERDE, fg="white").pack(pady=10)
            else:
                modal.destroy()

        self.criar_botao(modal, f"⬆️ Subir Nível (Atual: Nível {jogador['nivel']})", subir_nivel, width=32).pack(pady=8)

        # Montaria
        f_mont = tk.Frame(modal, bg=BG_PEDRA)
        f_mont.pack(pady=10)
        tk.Label(f_mont, text="Movimentação / Montaria (2 a 6):", bg=BG_PEDRA, fg=OURO_TEXTO, font=FONTE_CORPO).pack(side="left", padx=5)
        var_mov = tk.IntVar(value=jogador["movimento_max"])
        tk.Spinbox(f_mont, from_=2, to=6, textvariable=var_mov, width=4, bg=BG_ABISMO, fg=OURO_BRILHO).pack(side="left")

        def salvar_montaria():
            val = max(2, min(6, int(var_mov.get())))
            jogador["movimento_max"] = val
            salvar_partida()
            self.atualizar_mesa_jogo()
            self.log_status(f"🐎 Movimentação de {jogador['nome']} atualizada para {val} casas.")
            modal.destroy()

        self.criar_botao(modal, "🐎 Aplicar Montaria", salvar_montaria, width=32).pack(pady=4)

        # DES
        f_des = tk.Frame(modal, bg=BG_PEDRA)
        f_des.pack(pady=10)
        tk.Label(f_des, text="Destreza (DES):", bg=BG_PEDRA, fg=OURO_TEXTO, font=FONTE_CORPO).pack(side="left", padx=5)
        ent_des = tk.Entry(f_des, width=6, bg=BG_ABISMO, fg=OURO_BRILHO, justify="center")
        ent_des.insert(0, str(jogador["des"]))
        ent_des.pack(side="left")

        def salvar_des():
            try:
                jogador["des"] = int(ent_des.get())
                salvar_partida()
                self.atualizar_mesa_jogo()
                self.log_status(f"✅ DES de {jogador['nome']} alterada para {jogador['des']:+d}.")
                modal.destroy()
            except ValueError:
                messagebox.showerror("Erro", "Digite um número inteiro válido.")

        self.criar_botao(modal, "🎯 Atualizar Destreza", salvar_des, width=32).pack(pady=4)

    # ==========================================================================
    # 3. CONFIGURAÇÃO E ARENA DE COMBATE (MOTOR COMPLETO)
    # ==========================================================================
    def abrir_modal_config_combate(self):
        modal = tk.Toplevel(self.root)
        modal.title("Configurar Encontro de Combate")
        modal.geometry("680x560")
        modal.configure(bg=BG_PEDRA)
        modal.transient(self.root)
        modal.grab_set()

        tk.Label(modal, text="⚔️ PREPARAÇÃO DE BATALHA", font=FONTE_TITULO, bg=BG_PEDRA, fg=SANGUE_VIVO).pack(pady=(12, 4))

        corpo = tk.Frame(modal, bg=BG_PEDRA)
        corpo.pack(fill="both", expand=True, padx=20, pady=8)

        # Esquerda: Jogadores
        f_jog = tk.LabelFrame(corpo, text=" 1. Viajantes no Combate ", bg=BG_PEDRA, fg=OURO_BRILHO, font=FONTE_SUBTITULO, padx=10, pady=10)
        f_jog.pack(side="left", fill="both", expand=True, padx=(0, 8))

        vars_jog = []
        idx_atual = partida["indice_jogador_atual"]
        for i, j in enumerate(partida["jogadores"]):
            v = tk.BooleanVar(value=(i == idx_atual))
            cb = tk.Checkbutton(
                f_jog,
                text=f"{j['nome']} (DES {j['des']:+d})",
                variable=v,
                bg=BG_PEDRA,
                fg=OURO_TEXTO,
                selectcolor=BG_ABISMO,
                activebackground=BG_PEDRA,
                activeforeground=OURO_BRILHO,
                font=FONTE_CORPO,
            )
            cb.pack(anchor="w", pady=3)
            vars_jog.append((i, v))

        # Direita: Inimigos
        f_ini = tk.LabelFrame(corpo, text=" 2. Cartas de Inimigos ", bg=BG_PEDRA, fg=OURO_BRILHO, font=FONTE_SUBTITULO, padx=10, pady=10)
        f_ini.pack(side="right", fill="both", expand=True, padx=(8, 0))

        var_cat = tk.StringVar(value="comuns")
        combo_cat = ttk.Combobox(f_ini, textvariable=var_cat, values=["comuns", "chefes", "boss_final"], state="readonly")
        combo_cat.pack(fill="x", pady=4)

        combo_ini = ttk.Combobox(f_ini, state="readonly")
        combo_ini.pack(fill="x", pady=4)

        def atualizar_lista_ini(*args):
            cat = var_cat.get()
            nomes = list(banco["inimigos"].get(cat, {}).keys())
            combo_ini["values"] = nomes
            if nomes:
                combo_ini.current(0)
            else:
                combo_ini.set("")

        var_cat.trace_add("write", atualizar_lista_ini)
        atualizar_lista_ini()

        inimigos_selecionados = []
        listbox_ini = tk.Listbox(f_ini, bg=BG_ABISMO, fg=OURO_TEXTO, height=8, relief="flat", highlightbackground=BORDA_OURO, highlightthickness=1)
        listbox_ini.pack(fill="both", expand=True, pady=6)

        def adicionar_inimigo():
            cat = var_cat.get()
            nome = combo_ini.get()
            if not nome:
                messagebox.showwarning("Aviso", "Nenhum inimigo cadastrado nesta categoria. Cadastre no Grimório!")
                return
            num = len(inimigos_selecionados) + 1
            apelido = f"{nome} #{num}"
            inimigos_selecionados.append((cat, nome, apelido))
            listbox_ini.insert(tk.END, f"👹 {apelido} ({cat})")

        self.criar_botao(f_ini, "+ Adicionar Carta de Inimigo", adicionar_inimigo, font=FONTE_CORPO).pack(fill="x")

        # Opção de Iniciativa
        f_op = tk.Frame(modal, bg=BG_PEDRA)
        f_op.pack(pady=8)
        var_modo_dado = tk.StringVar(value="auto")
        tk.Radiobutton(f_op, text="🎲 Rolar Iniciativa Automaticamente (1d20 + DES)", variable=var_modo_dado, value="auto", bg=BG_PEDRA, fg=OURO_TEXTO, selectcolor=BG_ABISMO).pack(anchor="w")
        tk.Radiobutton(f_op, text="✍️ Digitar Valores dos Dados da Mesa Manualmente", variable=var_modo_dado, value="manual", bg=BG_PEDRA, fg=OURO_TEXTO, selectcolor=BG_ABISMO).pack(anchor="w")

        def iniciar_batalha():
            if not inimigos_selecionados:
                messagebox.showwarning("Atenção", "Adicione pelo menos 1 inimigo ao combate.")
                return

            participantes = []
            for idx, v in vars_jog:
                if v.get():
                    j = partida["jogadores"][idx]
                    j["barra_turno"] = 0
                    participantes.append({
                        "id": f"J_{idx}",
                        "nome": j["nome"],
                        "is_jogador": True,
                        "jogador_idx": idx,
                        "des": j["des"],
                        "barra_turno": 0,
                        "ativo": True,
                    })

            if not participantes:
                messagebox.showwarning("Atenção", "Selecione pelo menos 1 jogador.")
                return

            for idx_i, (cat, nome_base, apelido) in enumerate(inimigos_selecionados, 1):
                dados_i = banco["inimigos"][cat][nome_base]
                cds_i = {
                    h: 0 for h, d in dados_i["habilidades"].items()
                    if d["tipo"] != "passiva"
                }
                participantes.append({
                    "id": f"I_{idx_i}",
                    "nome": apelido,
                    "nome_base": nome_base,
                    "categoria": cat,
                    "is_jogador": False,
                    "des": dados_i.get("des", 0),
                    "cooldowns": cds_i,
                    "barra_turno": 0,
                    "ativo": True,
                })

            for c in participantes:
                if var_modo_dado.get() == "manual":
                    val = simpledialog.askinteger(
                        "Iniciativa Manual",
                        f"Valor puro do 1d20 para {c['nome']} (DES {c['des']:+d}):",
                        parent=modal,
                        minvalue=1,
                        maxvalue=20,
                    )
                    dado = val if val is not None else random.randint(1, 20)
                else:
                    dado = random.randint(1, 20)

                c["iniciativa_dado"] = dado
                c["iniciativa_total"] = dado + c["des"]

            ranking = sorted(participantes, key=lambda x: (x["iniciativa_total"], x["des"], x["iniciativa_dado"]), reverse=True)

            partida["combate_ativo"] = {
                "rodada": 1,
                "fase": "principal",
                "indice_turno": 0,
                "ranking": ranking,
                "fila_turno_extra": [],
                "cd_global_usado": False,
                "tipo_turno_atual": "principal",
            }
            salvar_partida()
            modal.destroy()
            self.abrir_arena_combate()

        self.criar_botao(modal, "⚔️ SOAR TROMBETAS DE GUERRA", iniciar_batalha, bg=SANGUE_ESCURO, fg=OURO_BRILHO).pack(pady=12)

    # ==========================================================================
    # ARENA DE COMBATE INTERATIVA
    # ==========================================================================
    def abrir_arena_combate(self):
        self.limpar_tela()
        self.garantir_combatente_valido()
        if not partida.get("combate_ativo"):
            self.abrir_mesa_jogo()
            return

        # TOPO DO COMBATE
        topo = tk.Frame(self.container_principal, bg="#1a0d0d", highlightbackground=SANGUE_VIVO, highlightthickness=1)
        topo.pack(fill="x", padx=12, pady=(10, 6))

        self.lbl_rodada_comb = tk.Label(topo, text="RODADA 1", font=FONTE_TITULO, bg="#1a0d0d", fg=OURO_BRILHO)
        self.lbl_rodada_comb.pack(side="left", padx=18, pady=10)

        self.lbl_fase_comb = tk.Label(topo, text="✴️ TURNO PRINCIPAL", font=("Georgia", 13, "bold"), bg="#1a0d0d", fg="#ff8a80")
        self.lbl_fase_comb.pack(side="left", padx=20)

        self.criar_botao(topo, "🏁 Encerrar Combate", self.encerrar_combate_manual, bg=SANGUE_ESCURO, fg=OURO_TEXTO, font=FONTE_CORPO).pack(side="right", padx=14, pady=6)

        # CORPO EM 3 COLUNAS
        corpo = tk.Frame(self.container_principal, bg=BG_ABISMO)
        corpo.pack(fill="both", expand=True, padx=12, pady=4)

        # ESQUERDA: ORDEM DE INICIATIVA & BARRA DE TURNO
        col_esq = self.criar_painel(corpo, "🏆 ORDEM DE INICIATIVA", width=310)
        col_esq.pack(side="left", fill="y", padx=(0, 6))
        self.frame_ranking_comb = tk.Frame(col_esq, bg=BG_PEDRA)
        self.frame_ranking_comb.pack(fill="both", expand=True, padx=10, pady=8)

        # CENTRO: PAINEL DO COMBATENTE ATUAL & HABILIDADES
        col_cen = self.criar_painel(corpo, "🔥 JANELA DE TURNO ATUAL")
        col_cen.pack(side="left", fill="both", expand=True, padx=6)

        self.lbl_vez_comb = tk.Label(col_cen, text="", font=FONTE_TITULO, bg=BG_PEDRA, fg=OURO_BRILHO)
        self.lbl_vez_comb.pack(pady=(14, 4))

        self.lbl_info_cd_global = tk.Label(col_cen, text="", font=FONTE_SUBTITULO, bg=BG_PEDRA, fg=ESTAMINA_VERDE)
        self.lbl_info_cd_global.pack(pady=(0, 10))

        # Passivas ativas
        self.frame_passivas_comb = tk.Frame(col_cen, bg="#1b1814", highlightbackground="#4a3b26", highlightthickness=1, padx=12, pady=8)
        self.frame_passivas_comb.pack(fill="x", padx=18, pady=(0, 10))

        # Lista de habilidades da janela
        self.frame_habs_comb = tk.Frame(col_cen, bg=BG_PEDRA)
        self.frame_habs_comb.pack(fill="both", expand=True, padx=18, pady=4)

        # Botões de fluxo de turno
        barra_acoes = tk.Frame(col_cen, bg=BG_PEDRA)
        barra_acoes.pack(fill="x", padx=18, pady=12)

        self.criar_botao(
            barra_acoes,
            "⏭️ FINALIZAR TURNO (Passar Vez)",
            self.avancar_turno_combate,
            bg=ESTAMINA_VERDE,
            fg="white",
        ).pack(side="left", padx=(0, 10))

        self.criar_botao(
            barra_acoes,
            "💀 Remover Combatente (Derrotado/Fugiu)",
            self.remover_combatente_atual,
            bg="#2b1414",
            fg="#e57373",
            font=FONTE_CORPO,
        ).pack(side="right")

        # DIREITA: LOG DE BATALHA
        col_dir = self.criar_painel(corpo, "📜 CRÔNICA DA BATALHA", width=330)
        col_dir.pack(side="right", fill="y", padx=(6, 0))

        self.txt_log_comb = tk.Text(
            col_dir,
            bg=BG_ABISMO,
            fg=OURO_TEXTO,
            font=FONTE_MONO,
            wrap="word",
            relief="flat",
            padx=10,
            pady=10,
            state="disabled",
        )
        self.txt_log_comb.pack(fill="both", expand=True, padx=8, pady=8)

        self.log_batalha("⚔️ Combate iniciado! Iniciativas ordenadas.")
        self.atualizar_arena_combate()

    def log_batalha(self, msg):
        if hasattr(self, "txt_log_comb") and self.txt_log_comb.winfo_exists():
            self.txt_log_comb.config(state="normal")
            self.txt_log_comb.insert(tk.END, f"• {msg}\n\n")
            self.txt_log_comb.see(tk.END)
            self.txt_log_comb.config(state="disabled")

    def obter_ficha_comb(self, c):
        if c["is_jogador"]:
            j = partida["jogadores"][c["jogador_idx"]]
            if not j["classe"] or j["classe"] not in banco["classes"]:
                return {}
            return banco["classes"][j["classe"]]["habilidades"]
        return banco["inimigos"][c["categoria"]][c["nome_base"]]["habilidades"]

    def obter_cds_comb(self, c):
        if c["is_jogador"]:
            return partida["jogadores"][c["jogador_idx"]]["cooldowns"]
        return c["cooldowns"]

    def reduzir_cds_comb(self, c, filtro_tipo=None):
        ficha = self.obter_ficha_comb(c)
        cds = self.obter_cds_comb(c)
        for h_nome, val in cds.items():
            info = ficha.get(h_nome)
            if not info or info["tipo"] == "passiva" or info["cd_combate"]:
                continue
            if filtro_tipo and info["tipo"] != filtro_tipo:
                continue
            if val > 0:
                cds[h_nome] -= 1

    def limpar_cds_fim_combate(self):
        for j in partida["jogadores"]:
            for h, val in j["cooldowns"].items():
                if val == -1:
                    j["cooldowns"][h] = 0
            j["barra_turno"] = 0

    def obter_combatente_atual(self):
        comb = partida.get("combate_ativo")
        if not comb:
            return None
        if comb["fase"] == "turno_extra":
            if not comb["fila_turno_extra"]:
                return None
            cid = comb["fila_turno_extra"][0]
            return next((x for x in comb["ranking"] if x["id"] == cid), None)
        idx = comb["indice_turno"]
        if 0 <= idx < len(comb["ranking"]):
            return comb["ranking"][idx]
        return None

    def garantir_combatente_valido(self):
        comb = partida.get("combate_ativo")
        if not comb:
            return

        ativos = [c for c in comb["ranking"] if c["ativo"]]
        tem_j = any(c["is_jogador"] for c in ativos)
        tem_i = any(not c["is_jogador"] for c in ativos)
        if not tem_j or not tem_i:
            messagebox.showinfo("Fim do Combate", "🏁 Todos de um dos lados foram derrotados ou saíram da batalha!")
            self.limpar_cds_fim_combate()
            partida["combate_ativo"] = None
            salvar_partida()
            return

        if comb["fase"] in ("principal", "secundaria"):
            while comb["indice_turno"] < len(comb["ranking"]) and not comb["ranking"][comb["indice_turno"]]["ativo"]:
                comb["indice_turno"] += 1

            if comb["indice_turno"] >= len(comb["ranking"]):
                if comb["fase"] == "principal":
                    comb["fase"] = "secundaria"
                    comb["tipo_turno_atual"] = "secundaria"
                    comb["indice_turno"] = 0
                    comb["cd_global_usado"] = False
                    self.log_batalha("✳️ Iniciando FASE SECUNDÁRIA da rodada.")
                    self.garantir_combatente_valido()
                else:
                    # Fim da fase secundária -> +5% Barra de Turno
                    self.log_batalha("⚡ Fim da Fase Secundária: +5% na Barra de Turno de todos!")
                    fila = []
                    for c in comb["ranking"]:
                        if c["ativo"]:
                            c["barra_turno"] = min(100, c["barra_turno"] + 5)
                            if c["is_jogador"]:
                                partida["jogadores"][c["jogador_idx"]]["barra_turno"] = c["barra_turno"]
                            if c["barra_turno"] >= 100:
                                fila.append(c["id"])
                    comb["fila_turno_extra"] = fila
                    comb["fase"] = "turno_extra"
                    self.preparar_proximo_turno_extra()

        elif comb["fase"] == "turno_extra":
            while comb["fila_turno_extra"]:
                cid = comb["fila_turno_extra"][0]
                c = next((x for x in comb["ranking"] if x["id"] == cid), None)
                if c and c["ativo"]:
                    break
                comb["fila_turno_extra"].pop(0)

            if not comb["fila_turno_extra"]:
                # Fim da rodada geral -> reduz CDs em 1
                self.log_batalha(f"🔄 Fim da Rodada {comb['rodada']}: Cooldowns reduzidos em 1.")
                for c in comb["ranking"]:
                    if c["ativo"]:
                        self.reduzir_cds_comb(c, filtro_tipo=None)
                comb["rodada"] += 1
                comb["fase"] = "principal"
                comb["tipo_turno_atual"] = "principal"
                comb["indice_turno"] = 0
                comb["cd_global_usado"] = False
                self.garantir_combatente_valido()

    def preparar_proximo_turno_extra(self):
        comb = partida.get("combate_ativo")
        if not comb or not comb["fila_turno_extra"]:
            self.garantir_combatente_valido()
            return

        cid = comb["fila_turno_extra"][0]
        c = next((x for x in comb["ranking"] if x["id"] == cid), None)
        if not c or not c["ativo"]:
            comb["fila_turno_extra"].pop(0)
            self.preparar_proximo_turno_extra()
            return

        resp = messagebox.askyesno(
            "🌟 TURNO EXTRA OBRIGATÓRIO (100%)",
            f"A Barra de Turno de {c['nome'].upper()} atingiu 100%!\n\n"
            f"Deseja executar um TURNO PRINCIPAL EXTRA (✴️)?\n"
            f"(Clique em 'Não' para executar um TURNO SECUNDÁRIO EXTRA ✳️)",
        )
        tipo_extra = "principal" if resp else "secundaria"
        comb["tipo_turno_atual"] = tipo_extra
        comb["cd_global_usado"] = False
        self.reduzir_cds_comb(c, filtro_tipo=tipo_extra)
        self.log_batalha(f"🌟 TURNO EXTRA ({tipo_extra.upper()}) para {c['nome']}! CDs desse tipo reduzidos em 1.")

    def atualizar_arena_combate(self):
        comb = partida.get("combate_ativo")
        if not comb:
            self.abrir_mesa_jogo()
            return

        c_atual = self.obter_combatente_atual()
        if not c_atual:
            self.abrir_mesa_jogo()
            return

        tipo_turno = comb["tipo_turno_atual"]
        simb = "✴️" if tipo_turno == "principal" else "✳️"
        nome_fase = "TURNO PRINCIPAL" if tipo_turno == "principal" else "TURNO SECUNDÁRIO"
        tag_extra = " [🌟 TURNO EXTRA 100%]" if comb["fase"] == "turno_extra" else ""

        self.lbl_rodada_comb.config(text=f"RODADA {comb['rodada']}")
        self.lbl_fase_comb.config(text=f"{simb} {nome_fase}{tag_extra}")
        self.lbl_vez_comb.config(text=f"👉 VEZ DE: {c_atual['nome'].upper()}")

        if comb["cd_global_usado"]:
            self.lbl_info_cd_global.config(text="🔒 CD GLOBAL USADO NESTE TURNO (1 habilidade/turno)", fg="#e57373")
        else:
            self.lbl_info_cd_global.config(text="✅ CD GLOBAL LIVRE (Pode ativar 1 habilidade)", fg="#81c784")

        # Ranking lateral
        for w in self.frame_ranking_comb.winfo_children():
            w.destroy()

        for pos, c in enumerate(comb["ranking"], 1):
            eh_atual = (c["id"] == c_atual["id"])
            bg_card = "#2b2118" if eh_atual else ("#12100e" if c["ativo"] else "#0a0908")
            borda = OURO_BRILHO if eh_atual else ("#3d3122" if c["ativo"] else "#1f1b18")
            card = tk.Frame(self.frame_ranking_comb, bg=bg_card, highlightbackground=borda, highlightthickness=1, padx=8, pady=6)
            card.pack(fill="x", pady=3)

            icone = "🛡️" if c["is_jogador"] else "👹"
            status_morto = " [FORA]" if not c["ativo"] else ""
            tk.Label(
                card,
                text=f"{pos}º {icone} {c['nome']}{status_morto}",
                font=("Georgia", 9, "bold"),
                bg=bg_card,
                fg=OURO_BRILHO if eh_atual else (OURO_TEXTO if c["ativo"] else "#555"),
            ).pack(anchor="w")

            tk.Label(
                card,
                text=f"Inic: {c['iniciativa_total']} (d20:{c['iniciativa_dado']})  |  Barra Turno: {c['barra_turno']}%",
                font=("Segoe UI", 8),
                bg=bg_card,
                fg=TEXTO_CINZA,
            ).pack(anchor="w")

        # Passivas ativas
        for w in self.frame_passivas_comb.winfo_children():
            w.destroy()

        ficha = self.obter_ficha_comb(c_atual)
        cds = self.obter_cds_comb(c_atual)

        passivas = [(h, d) for h, d in ficha.items() if d["tipo"] == "passiva" and d["vinculo"] == tipo_turno]
        tk.Label(self.frame_passivas_comb, text=f"✡️ PASSIVAS ATIVAS ({simb}):", font=("Georgia", 9, "bold"), bg="#1b1814", fg=OURO_BRILHO).pack(anchor="w")
        if not passivas:
            tk.Label(self.frame_passivas_comb, text="Nenhuma passiva vinculada a esta janela de turno.", font=("Segoe UI", 8), bg="#1b1814", fg=TEXTO_CINZA).pack(anchor="w")
        else:
            for p_nome, p_dados in passivas:
                tk.Label(self.frame_passivas_comb, text=f"• {p_nome}: {p_dados['desc']}", font=("Segoe UI", 9), bg="#1b1814", fg=OURO_TEXTO, wraplength=480, justify="left").pack(anchor="w")

        # Habilidades disponíveis na janela
        for w in self.frame_habs_comb.winfo_children():
            w.destroy()

        habs_janela = [(h, d) for h, d in ficha.items() if d["tipo"] == tipo_turno]
        if not habs_janela:
            tk.Label(
                self.frame_habs_comb,
                text=f"Nenhuma habilidade cadastrada para {nome_fase}.",
                font=FONTE_CORPO,
                bg=BG_PEDRA,
                fg=TEXTO_CINZA,
            ).pack(pady=30)
        else:
            for h_nome, h_dados in habs_janela:
                atual_cd = cds.get(h_nome, 0)
                pode_usar = (atual_cd == 0) and (not comb["cd_global_usado"])

                if atual_cd == -1:
                    status_txt = "🚫 GASTA (CD de Combate)"
                elif atual_cd > 0:
                    status_txt = f"⏳ RECARGA ({atual_cd} rodadas)"
                elif comb["cd_global_usado"]:
                    status_txt = "🔒 BLOQUEADA (CD Global = 1)"
                else:
                    cd_info = "1x/batalha" if h_dados["cd_combate"] else f"CD {h_dados['cd']}"
                    status_txt = f"✅ PRONTA ({cd_info})"

                row = tk.Frame(self.frame_habs_comb, bg="#191612", highlightbackground=BORDA_OURO if pode_usar else "#2e261c", highlightthickness=1, padx=10, pady=8)
                row.pack(fill="x", pady=4)

                info_frame = tk.Frame(row, bg="#191612")
                info_frame.pack(side="left", fill="both", expand=True)

                tk.Label(info_frame, text=f"{simb} {h_nome}  —  {status_txt}", font=("Georgia", 10, "bold"), bg="#191612", fg=OURO_BRILHO if pode_usar else TEXTO_CINZA).pack(anchor="w")
                if h_dados.get("desc"):
                    tk.Label(info_frame, text=h_dados["desc"], font=("Segoe UI", 8), bg="#191612", fg=TEXTO_CINZA, wraplength=360, justify="left").pack(anchor="w")

                btn_usar = self.criar_botao(
                    row,
                    "ATIVAR",
                    lambda hn=h_nome, hd=h_dados: self.usar_habilidade_combate(hn, hd),
                    bg=SANGUE_ESCURO if pode_usar else "#1c1916",
                    fg=OURO_BRILHO if pode_usar else "#555",
                    font=("Georgia", 9, "bold"),
                )
                if not pode_usar:
                    btn_usar.config(state="disabled")
                btn_usar.pack(side="right", padx=(8, 0))

    def usar_habilidade_combate(self, h_nome, h_dados):
        comb = partida["combate_ativo"]
        c_atual = self.obter_combatente_atual()
        cds = self.obter_cds_comb(c_atual)

        if comb["cd_global_usado"]:
            return

        if h_dados["cd_combate"]:
            cds[h_nome] = -1
            self.log_batalha(f"🔥 {c_atual['nome']} ativou {h_nome}! (CD de Combate gasto nesta batalha)")
        else:
            cds[h_nome] = h_dados["cd"]
            self.log_batalha(f"🔥 {c_atual['nome']} ativou {h_nome}! (Recarga: {h_dados['cd']} rodadas)")

        comb["cd_global_usado"] = True
        salvar_partida()
        self.atualizar_arena_combate()

    def avancar_turno_combate(self):
        comb = partida["combate_ativo"]
        c_atual = self.obter_combatente_atual()

        if comb["fase"] == "turno_extra":
            c_atual["barra_turno"] = 0
            if c_atual["is_jogador"]:
                partida["jogadores"][c_atual["jogador_idx"]]["barra_turno"] = 0
            comb["fila_turno_extra"].pop(0)
            salvar_partida()
            if comb["fila_turno_extra"]:
                self.preparar_proximo_turno_extra()
            else:
                self.garantir_combatente_valido()
        else:
            comb["indice_turno"] += 1
            comb["cd_global_usado"] = False
            salvar_partida()
            self.garantir_combatente_valido()

        self.atualizar_arena_combate()

    def remover_combatente_atual(self):
        c_atual = self.obter_combatente_atual()
        if messagebox.askyesno("Remover da Batalha", f"Remover '{c_atual['nome']}' do combate atual?"):
            c_atual["ativo"] = False
            self.log_batalha(f"💀 {c_atual['nome']} caiu ou deixou o campo de batalha!")
            self.avancar_turno_combate()

    def encerrar_combate_manual(self):
        if messagebox.askyesno("Encerrar Combate", "Deseja encerrar o combate e voltar ao tabuleiro?"):
            self.limpar_cds_fim_combate()
            partida["combate_ativo"] = None
            salvar_partida()
            self.abrir_mesa_jogo()

    # ==========================================================================
    # 4. GRIMÓRIO DE CADASTRO VISUAL (CLASSES, INIMIGOS E TERRITÓRIOS)
    # ==========================================================================
    def abrir_janela_cadastro(self):
        win = tk.Toplevel(self.root)
        win.title("📜 Grimório do Universo — Cadastro Persistente")
        win.geometry("820x620")
        win.configure(bg=BG_PEDRA)
        win.transient(self.root)

        notebook = ttk.Notebook(win)
        notebook.pack(fill="both", expand=True, padx=12, pady=12)

        # --- ABA 1: CLASSES & HABILIDADES ---
        tab_classes = tk.Frame(notebook, bg=BG_PEDRA, padx=16, pady=14)
        notebook.add(tab_classes, text="🛡️ Classes & Habilidades")

        f_c_top = tk.Frame(tab_classes, bg=BG_PEDRA)
        f_c_top.pack(fill="x", pady=(0, 10))
        tk.Label(f_c_top, text="Nome da Classe:", font=FONTE_SUBTITULO, bg=BG_PEDRA, fg=OURO_TEXTO).pack(side="left")
        ent_classe_nome = tk.Entry(f_c_top, bg=BG_ABISMO, fg=OURO_BRILHO, font=FONTE_SUBTITULO, width=28)
        ent_classe_nome.pack(side="left", padx=10, ipady=3)

        habs_temp_classe = {}
        listbox_habs_c = tk.Listbox(tab_classes, bg=BG_ABISMO, fg=OURO_TEXTO, height=10, font=FONTE_CORPO)
        listbox_habs_c.pack(fill="both", expand=True, pady=8)

        def add_hab_classe():
            self.abrir_modal_habilidade(win, habs_temp_classe, listbox_habs_c)

        def salvar_classe_visual():
            nome = ent_classe_nome.get().strip()
            if not nome:
                messagebox.showwarning("Aviso", "Informe o nome da classe.", parent=win)
                return
            banco["classes"][nome] = {"habilidades": dict(habs_temp_classe)}
            salvar_banco()
            messagebox.showinfo("Salvo", f"✅ Classe '{nome}' salva no Grimório!", parent=win)
            ent_classe_nome.delete(0, tk.END)
            habs_temp_classe.clear()
            listbox_habs_c.delete(0, tk.END)

        f_c_btns = tk.Frame(tab_classes, bg=BG_PEDRA)
        f_c_btns.pack(fill="x", pady=6)
        self.criar_botao(f_c_btns, "+ Adicionar Habilidade (✴️ / ✳️ / ✡️)", add_hab_classe).pack(side="left")
        self.criar_botao(f_c_btns, "💾 SALVAR CLASSE", salvar_classe_visual, bg=ESTAMINA_VERDE, fg="white").pack(side="right")

        # --- ABA 2: INIMIGOS ---
        tab_ini = tk.Frame(notebook, bg=BG_PEDRA, padx=16, pady=14)
        notebook.add(tab_ini, text="👹 Cartas de Inimigos")

        f_i_top = tk.Frame(tab_ini, bg=BG_PEDRA)
        f_i_top.pack(fill="x", pady=(0, 10))

        tk.Label(f_i_top, text="Categoria:", bg=BG_PEDRA, fg=OURO_TEXTO, font=FONTE_CORPO).pack(side="left")
        combo_i_cat = ttk.Combobox(f_i_top, values=["comuns", "chefes", "boss_final"], state="readonly", width=13)
        combo_i_cat.current(0)
        combo_i_cat.pack(side="left", padx=6)

        tk.Label(f_i_top, text="Nome:", bg=BG_PEDRA, fg=OURO_TEXTO, font=FONTE_CORPO).pack(side="left", padx=(8, 4))
        ent_i_nome = tk.Entry(f_i_top, bg=BG_ABISMO, fg=OURO_BRILHO, width=22)
        ent_i_nome.pack(side="left", ipady=3)

        tk.Label(f_i_top, text="DES:", bg=BG_PEDRA, fg=OURO_TEXTO, font=FONTE_CORPO).pack(side="left", padx=(8, 4))
        ent_i_des = tk.Entry(f_i_top, bg=BG_ABISMO, fg=OURO_BRILHO, width=5, justify="center")
        ent_i_des.insert(0, "0")
        ent_i_des.pack(side="left", ipady=3)

        habs_temp_ini = {}
        listbox_habs_i = tk.Listbox(tab_ini, bg=BG_ABISMO, fg=OURO_TEXTO, height=10, font=FONTE_CORPO)
        listbox_habs_i.pack(fill="both", expand=True, pady=8)

        def salvar_ini_visual():
            nome = ent_i_nome.get().strip()
            cat = combo_i_cat.get()
            if not nome:
                messagebox.showwarning("Aviso", "Informe o nome do inimigo.", parent=win)
                return
            try:
                des = int(ent_i_des.get())
            except ValueError:
                des = 0
            banco["inimigos"][cat][nome] = {"des": des, "habilidades": dict(habs_temp_ini)}
            salvar_banco()
            messagebox.showinfo("Salvo", f"✅ Inimigo '{nome}' salvo em '{cat}'!", parent=win)
            ent_i_nome.delete(0, tk.END)
            habs_temp_ini.clear()
            listbox_habs_i.delete(0, tk.END)

        f_i_btns = tk.Frame(tab_ini, bg=BG_PEDRA)
        f_i_btns.pack(fill="x", pady=6)
        self.criar_botao(f_i_btns, "+ Adicionar Habilidade ao Inimigo", lambda: self.abrir_modal_habilidade(win, habs_temp_ini, listbox_habs_i)).pack(side="left")
        self.criar_botao(f_i_btns, "💾 SALVAR INIMIGO", salvar_ini_visual, bg=ESTAMINA_VERDE, fg="white").pack(side="right")

        # --- ABA 3: TERRITÓRIOS (1 A 12) ---
        tab_terr = tk.Frame(notebook, bg=BG_PEDRA, padx=16, pady=14)
        notebook.add(tab_terr, text="🗺️ Territórios (1 a 12)")

        f_t1 = tk.Frame(tab_terr, bg=BG_PEDRA)
        f_t1.pack(fill="x", pady=4)
        tk.Label(f_t1, text="Território (1-12):", bg=BG_PEDRA, fg=OURO_TEXTO).pack(side="left")
        spin_tid = tk.Spinbox(f_t1, from_=1, to=12, width=4, bg=BG_ABISMO, fg=OURO_BRILHO)
        spin_tid.pack(side="left", padx=6)

        tk.Label(f_t1, text="Nome:", bg=BG_PEDRA, fg=OURO_TEXTO).pack(side="left", padx=(8, 4))
        ent_tnome = tk.Entry(f_t1, bg=BG_ABISMO, fg=OURO_BRILHO, width=26)
        ent_tnome.pack(side="left", ipady=2)

        tk.Label(f_t1, text="Total Casas (30-45):", bg=BG_PEDRA, fg=OURO_TEXTO).pack(side="left", padx=(8, 4))
        spin_tcasas = tk.Spinbox(f_t1, from_=30, to=45, width=4, bg=BG_ABISMO, fg=OURO_BRILHO)
        spin_tcasas.pack(side="left")

        tk.Label(tab_terr, text="Regra de Entrada do Território:", bg=BG_PEDRA, fg=OURO_TEXTO).pack(anchor="w", pady=(8, 2))
        ent_tregra = tk.Entry(tab_terr, bg=BG_ABISMO, fg=OURO_TEXTO)
        ent_tregra.pack(fill="x", ipady=4)

        tk.Label(tab_terr, text="Editar Casa Específica (Número da Casa -> Descrição):", bg=BG_PEDRA, fg=TEXTO_CINZA).pack(anchor="w", pady=(12, 2))
        f_casa_edit = tk.Frame(tab_terr, bg=BG_PEDRA)
        f_casa_edit.pack(fill="x", pady=4)
        spin_cnum = tk.Spinbox(f_casa_edit, from_=1, to=45, width=5, bg=BG_ABISMO, fg=OURO_BRILHO)
        spin_cnum.pack(side="left", padx=(0, 8))
        ent_cdesc = tk.Entry(f_casa_edit, bg=BG_ABISMO, fg=OURO_TEXTO)
        ent_cdesc.pack(side="left", fill="x", expand=True, ipady=3)

        def salvar_territorio_visual():
            tid = str(spin_tid.get())
            nome = ent_tnome.get().strip() or f"Território {tid}"
            regra = ent_tregra.get().strip() or "Nenhuma regra especial."
            total = max(30, min(45, int(spin_tcasas.get())))

            casas = banco["territorios"].get(tid, {}).get("casas", {})
            for c in range(1, total + 1):
                if str(c) not in casas:
                    casas[str(c)] = "Terreno livre. Nada acontece."

            c_edit = str(spin_cnum.get())
            if ent_cdesc.get().strip():
                casas[c_edit] = ent_cdesc.get().strip()

            banco["territorios"][tid] = {
                "nome": nome,
                "regra_entrada": regra,
                "total_casas": total,
                "casas": casas,
            }
            salvar_banco()
            if partida.get("ativa"):
                self.atualizar_mesa_jogo()
            messagebox.showinfo("Salvo", f"✅ Território {tid} ({nome}) atualizado!", parent=win)

        self.criar_botao(tab_terr, "💾 SALVAR TERRITÓRIO / CASA", salvar_territorio_visual, bg=ESTAMINA_VERDE, fg="white").pack(pady=15)

        # --- ABA 4: RESUMO DO BANCO ---
        tab_ver = tk.Frame(notebook, bg=BG_PEDRA, padx=12, pady=12)
        notebook.add(tab_ver, text="📖 Consultar Tudo")
        txt_resumo = tk.Text(tab_ver, bg=BG_ABISMO, fg=OURO_TEXTO, font=FONTE_MONO, wrap="word")
        txt_resumo.pack(fill="both", expand=True)

        linhas = ["=== CLASSES ==="]
        for c, d in banco["classes"].items():
            linhas.append(f"• {c}: {list(d['habilidades'].keys())}")
        linhas.append("\n=== INIMIGOS ===")
        for cat, lista in banco["inimigos"].items():
            linhas.append(f"[{cat.upper()}]: {list(lista.keys())}")
        linhas.append("\n=== TERRITÓRIOS ===")
        for tid, t in sorted(banco["territorios"].items(), key=lambda x: int(x[0])):
            linhas.append(f"• T{tid}: {t['nome']} ({t['total_casas']} casas) | {t['regra_entrada']}")
        txt_resumo.insert(tk.END, "\n".join(linhas))
        txt_resumo.config(state="disabled")

    def abrir_modal_habilidade(self, parent, dict_destino, listbox_widget):
        m = tk.Toplevel(parent)
        m.title("Nova Habilidade")
        m.geometry("400x360")
        m.configure(bg=BG_PEDRA)
        m.transient(parent)
        m.grab_set()

        tk.Label(m, text="Nome da Habilidade:", bg=BG_PEDRA, fg=OURO_TEXTO).pack(anchor="w", padx=20, pady=(14, 2))
        ent_nome = tk.Entry(m, bg=BG_ABISMO, fg=OURO_BRILHO)
        ent_nome.pack(fill="x", padx=20, ipady=3)

        tk.Label(m, text="Tipo:", bg=BG_PEDRA, fg=OURO_TEXTO).pack(anchor="w", padx=20, pady=(10, 2))
        combo_tipo = ttk.Combobox(m, values=["principal", "secundaria", "passiva"], state="readonly")
        combo_tipo.current(0)
        combo_tipo.pack(fill="x", padx=20)

        tk.Label(m, text="Cooldown (0-10) ou Vínculo da Passiva:", bg=BG_PEDRA, fg=OURO_TEXTO).pack(anchor="w", padx=20, pady=(10, 2))
        f_cd = tk.Frame(m, bg=BG_PEDRA)
        f_cd.pack(fill="x", padx=20)
        spin_cd = tk.Spinbox(f_cd, from_=0, to=10, width=5, bg=BG_ABISMO, fg=OURO_BRILHO)
        spin_cd.pack(side="left")

        var_cd_comb = tk.BooleanVar(value=False)
        tk.Checkbutton(f_cd, text="CD de Combate (1x/batalha)", variable=var_cd_comb, bg=BG_PEDRA, fg=OURO_TEXTO, selectcolor=BG_ABISMO).pack(side="left", padx=10)

        tk.Label(m, text="Descrição / Efeito:", bg=BG_PEDRA, fg=OURO_TEXTO).pack(anchor="w", padx=20, pady=(10, 2))
        ent_desc = tk.Entry(m, bg=BG_ABISMO, fg=OURO_TEXTO)
        ent_desc.pack(fill="x", padx=20, ipady=3)

        def confirmar_hab():
            nome = ent_nome.get().strip()
            if not nome:
                return
            tipo = combo_tipo.get()
            cd_comb = var_cd_comb.get()
            cd = 999 if cd_comb else int(spin_cd.get())
            vinculo = "principal" if tipo == "passiva" else None

            dict_destino[nome] = {
                "tipo": tipo,
                "cd": cd,
                "cd_combate": cd_comb,
                "vinculo": vinculo,
                "desc": ent_desc.get().strip(),
            }
            simb = {"principal": "✴️", "secundaria": "✳️", "passiva": "✡️"}[tipo]
            listbox_widget.insert(tk.END, f"{simb} {nome} ({tipo} | {'1x/batalha' if cd_comb else f'CD {cd}'})")
            m.destroy()

        self.criar_botao(m, "Adicionar Habilidade", confirmar_hab, bg=ESTAMINA_VERDE, fg="white").pack(pady=18)


if __name__ == "__main__":
    root = tk.Tk()
    app = DarkSoulsRPGApp(root)
    root.mainloop()
