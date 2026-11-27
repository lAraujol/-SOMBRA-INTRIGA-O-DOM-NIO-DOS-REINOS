import tkinter as tk
from tkinter import ttk, messagebox
from dados import banco, partida, salvar_partida

# Paleta de Cores Dark Fantasy
COR_FUNDO = "#12141d"
COR_PAINEL = "#1c202e"
COR_BORDA = "#2e344b"
COR_OURO = "#e0a96d"
COR_TEXTO = "#e6e8f0"
COR_TEXTO_DIM = "#8b92a8"
COR_VERDE = "#4caf50"
COR_VERMELHO = "#e53935"
COR_AZUL = "#2196f3"

class RPGVisualApp:
    def __init__(self, root):
        self.root = root
        self.root.title("🐉 Crônicas do Tabuleiro - Painel do Mestre & Jogadores")
        self.root.geometry("1100x680")
        self.root.configure(bg=COR_FUNDO)

        self.configurar_estilos()
        self.construir_layout()
        self.atualizar_tela()

    def configurar_estilos(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TProgressbar", thickness=18, troughcolor="#0d0f14", background=COR_OURO, bordercolor=COR_BORDA)
        style.configure("Verde.Horizontal.TProgressbar", background=COR_VERDE)
        style.configure("Azul.Horizontal.TProgressbar", background=COR_AZUL)

    def construir_layout(self):
        # --- TOPO: Cabeçalho Global ---
        header = tk.Frame(self.root, bg=COR_PAINEL, height=60, highlightbackground=COR_BORDA, highlightthickness=1)
        header.pack(fill="x", padx=10, pady=(10, 5))

        self.lbl_turno = tk.Label(header, text="TURNO GLOBAL: 1", font=("Georgia", 14, "bold"), bg=COR_PAINEL, fg=COR_OURO)
        self.lbl_turno.pack(side="left", padx=20, pady=12)

        self.lbl_vez = tk.Label(header, text="VEZ DE: ---", font=("Segoe UI", 13, "bold"), bg=COR_PAINEL, fg=COR_TEXTO)
        self.lbl_vez.pack(side="left", padx=20)

        btn_prox = tk.Button(header, text="⏭️ Passar Vez", font=("Segoe UI", 10, "bold"), bg=COR_OURO, fg="#12141d",
                             relief="flat", padx=15, pady=5, cursor="hand2", command=self.passar_vez)
        btn_prox.pack(side="right", padx=20)

        # --- CORPO PRINCIPAL (3 Colunas) ---
        corpo = tk.Frame(self.root, bg=COR_FUNDO)
        corpo.pack(fill="both", expand=True, padx=10, pady=5)

        # COLUNA 1: Grupo / Jogadores
        self.painel_grupo = self.criar_painel(corpo, "🛡️ GRUPO DE AVENTUREIROS", width=280)
        self.painel_grupo.pack(side="left", fill="y", padx=(0, 5))
        self.lista_jogadores_frame = tk.Frame(self.painel_grupo, bg=COR_PAINEL)
        self.lista_jogadores_frame.pack(fill="both", expand=True, padx=10, pady=5)

        # COLUNA 2: Mapa & Território Visual
        self.painel_mapa = self.criar_painel(corpo, "🗺️ EXPLORAÇÃO & TERRITÓRIO")
        self.painel_mapa.pack(side="left", fill="both", expand=True, padx=5)

        self.lbl_territorio = tk.Label(self.painel_mapa, text="Território 1", font=("Georgia", 16, "bold"), bg=COR_PAINEL, fg=COR_OURO)
        self.lbl_territorio.pack(pady=(10, 2))

        self.lbl_regra_t = tk.Label(self.painel_mapa, text="", font=("Segoe UI", 9, "italic"), bg=COR_PAINEL, fg=COR_TEXTO_DIM, wraplength=430)
        self.lbl_regra_t.pack(pady=(0, 10))

        # Grid visual das casas do território
        self.grid_casas = tk.Frame(self.painel_mapa, bg=COR_PAINEL)
        self.grid_casas.pack(pady=10)

        # Descrição da casa atual
        self.box_desc = tk.Label(self.painel_mapa, text="", font=("Segoe UI", 11), bg="#151822", fg=COR_TEXTO,
                                 wraplength=420, justify="left", padx=15, pady=15, relief="solid", bd=1)
        self.box_desc.pack(fill="x", padx=15, pady=10)

        # Controles de Movimento
        ctrl_mov = tk.Frame(self.painel_mapa, bg=COR_PAINEL)
        ctrl_mov.pack(pady=10)
        tk.Button(ctrl_mov, text="🎲 Rolar Dado (1d20)", font=("Segoe UI", 10, "bold"), bg="#2d344d", fg=COR_TEXTO,
                  relief="flat", padx=12, pady=6, command=self.rolar_dado_rapido).pack(side="left", padx=5)
        tk.Button(ctrl_mov, text="👣 Avançar 1 Casa", font=("Segoe UI", 10, "bold"), bg=COR_VERDE, fg="white",
                  relief="flat", padx=12, pady=6, command=lambda: self.mover_visual(1)).pack(side="left", padx=5)

        # COLUNA 3: Habilidades & Barra de Turno
        self.painel_acoes = self.criar_painel(corpo, "⚔️ FICHA & HABILIDADES", width=310)
        self.painel_acoes.pack(side="right", fill="y", padx=(5, 0))

        tk.Label(self.painel_acoes, text="Barra de Turno (100% = Turno Extra)", font=("Segoe UI", 9), bg=COR_PAINEL, fg=COR_TEXTO_DIM).pack(anchor="w", padx=15, pady=(10, 2))
        self.barra_turno = ttk.Progressbar(self.painel_acoes, style="Azul.Horizontal.TProgressbar", length=270, mode="determinate", maximum=100)
        self.barra_turno.pack(padx=15, pady=(0, 15))

        self.frame_habs = tk.Frame(self.painel_acoes, bg=COR_PAINEL)
        self.frame_habs.pack(fill="both", expand=True, padx=15)

        # --- RODAPÉ: Log de Eventos ---
        self.lbl_log = tk.Label(self.root, text="📜 Bem-vindo ao painel visual! Carregando estado da partida...",
                                font=("Consolas", 10), bg="#0d0f14", fg=COR_OURO, anchor="w", padx=15, pady=8)
        self.lbl_log.pack(fill="x", padx=10, pady=(5, 10))

    def criar_painel(self, parent, titulo, width=None):
        frame = tk.Frame(parent, bg=COR_PAINEL, highlightbackground=COR_BORDA, highlightthickness=1)
        if width:
            frame.config(width=width)
            frame.pack_propagate(False)
        lbl = tk.Label(frame, text=titulo, font=("Segoe UI", 10, "bold"), bg="#24293b", fg=COR_OURO, pady=8)
        lbl.pack(fill="x")
        return frame

    def log(self, mensagem):
        self.lbl_log.config(text=f"📜 {mensagem}")

    def atualizar_tela(self):
        if not partida.get("ativa") or not partida.get("jogadores"):
            self.lbl_vez.config(text="NENHUMA PARTIDA ATIVA (Inicie pelo main.py primeiro)")
            return

        idx = partida["indice_jogador_atual"]
        jogador = partida["jogadores"][idx]

        self.lbl_turno.config(text=f"TURNO GLOBAL: {partida['turno_global']}")
        self.lbl_vez.config(text=f"👉 VEZ DE: {jogador['nome'].upper()} (Nível {jogador['nivel']} • {jogador['classe'] or 'Sem Classe'})")
        self.barra_turno["value"] = jogador.get("barra_turno", 0)

        # Atualiza lista lateral de jogadores
        for w in self.lista_jogadores_frame.winfo_children():
            w.destroy()

        for i, j in enumerate(partida["jogadores"]):
            ativo = (i == idx)
            bg_card = "#282e42" if ativo else "#161924"
            borda = COR_OURO if ativo else COR_BORDA
            card = tk.Frame(self.lista_jogadores_frame, bg=bg_card, highlightbackground=borda, highlightthickness=1, pady=6, padx=8)
            card.pack(fill="x", pady=4)

            tk.Label(card, text=f"{'▶ ' if ativo else ''}{j['nome']} (DES {j['des']:+d})",
                     font=("Segoe UI", 10, "bold"), bg=bg_card, fg=COR_OURO if ativo else COR_TEXTO).pack(anchor="w")
            tk.Label(card, text=f"Nível {j['nivel']} • {j['classe'] or 'Aprendiz'} | T{j['territorio_atual']}-C{j['casa_atual']}",
                     font=("Segoe UI", 8), bg=bg_card, fg=COR_TEXTO_DIM).pack(anchor="w")

        # Atualiza Mapa Visual (Grid de Casas)
        t_id = str(jogador["territorio_atual"])
        terr = banco["territorios"].get(t_id, {"nome": f"Território {t_id}", "regra_entrada": "Sem regra cadastrada.", "total_casas": 30, "casas": {}})
        self.lbl_territorio.config(text=f"Território {t_id}: {terr['nome']}")
        self.lbl_regra_t.config(text=f"Regra: {terr['regra_entrada']}")

        for w in self.grid_casas.winfo_children():
            w.destroy()

        total_casas = terr.get("total_casas", 30)
        descobertas = jogador.get("casas_descobertas", {}).get(t_id, [])

        for c in range(1, total_casas + 1):
            row, col = divmod(c - 1, 8)
            if c == jogador["casa_atual"]:
                cor_c, fg_c = COR_OURO, "#12141d"
            elif c in descobertas:
                cor_c, fg_c = "#2e3856", COR_TEXTO
            else:
                cor_c, fg_c = "#161924", "#4a5168"

            celula = tk.Label(self.grid_casas, text=str(c), width=4, height=2, bg=cor_c, fg=fg_c,
                              font=("Segoe UI", 9, "bold"), relief="flat")
            celula.grid(row=row, column=col, padx=2, pady=2)

        desc_atual = terr.get("casas", {}).get(str(jogador["casa_atual"]), "Terreno inexplorado.")
        self.box_desc.config(text=f"📍 Casa {jogador['casa_atual']}:\n{desc_atual}")

        # Atualiza Habilidades do Jogador Atual
        for w in self.frame_habs.winfo_children():
            w.destroy()

        classe = jogador.get("classe")
        if classe and classe in banco["classes"]:
            habs = banco["classes"][classe]["habilidades"]
            for h_nome, h_dados in habs.items():
                simbolo = {"principal": "✴️", "secundaria": "✳️", "passiva": "✡️"}[h_dados["tipo"]]
                cd_atual = jogador.get("cooldowns", {}).get(h_nome, 0)
                status_txt = "Passiva" if h_dados["tipo"] == "passiva" else ("Pronta" if cd_atual == 0 else f"CD: {cd_atual}")

                btn = tk.Button(self.frame_habs, text=f"{simbolo} {h_nome} [{status_txt}]",
                                font=("Segoe UI", 9, "bold"), bg="#252b3d", fg=COR_TEXTO,
                                anchor="w", padx=10, pady=6, relief="flat",
                                command=lambda n=h_nome: self.log(f"{jogador['nome']} selecionou {n}!"))
                btn.pack(fill="x", pady=3)
        else:
            tk.Label(self.frame_habs, text="Nenhuma classe/habilidade ativa.\nSuba para o Nível 2 para desbloquear!",
                     font=("Segoe UI", 9), bg=COR_PAINEL, fg=COR_TEXTO_DIM, justify="center").pack(pady=20)

    def mover_visual(self, passos):
        if not partida.get("ativa"):
            return
        jogador = partida["jogadores"][partida["indice_jogador_atual"]]
        t_id = str(jogador["territorio_atual"])
        total_casas = banco["territorios"].get(t_id, {}).get("total_casas", 30)

        if jogador["casa_atual"] + passos <= total_casas:
            jogador["casa_atual"] += passos
            jogador.setdefault("casas_descobertas", {}).setdefault(t_id, [])
            if jogador["casa_atual"] not in jogador["casas_descobertas"][t_id]:
                jogador["casas_descobertas"][t_id].append(jogador["casa_atual"])
            salvar_partida()
            self.log(f"{jogador['nome']} avançou para a Casa {jogador['casa_atual']}!")
            self.atualizar_tela()
        else:
            messagebox.showinfo("Fim do Território", "Você chegou ao limite deste território! Avance para o próximo.")

    def rolar_dado_rapido(self):
        import random
        d20 = random.randint(1, 20)
        jogador = partida["jogadores"][partida["indice_jogador_atual"]]
        total = d20 + jogador["des"]
        self.log(f"🎲 {jogador['nome']} rolou 1d20 ({d20}) + DES ({jogador['des']}) = {total}!")

    def passar_vez(self):
        if not partida.get("ativa"):
            return
        idx = partida["indice_jogador_atual"]
        partida["indice_jogador_atual"] = (idx + 1) % len(partida["jogadores"])
        if partida["indice_jogador_atual"] == 0:
            partida["turno_global"] += 1
        salvar_partida()
        self.log("Turno passado para o próximo jogador.")
        self.atualizar_tela()

if __name__ == "__main__":
    root = tk.Tk()
    app = RPGVisualApp(root)
    root.mainloop()
