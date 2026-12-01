import random
from dados import banco, partida, salvar_partida
from combate import configurar_novo_combate, executar_loop_combate

ATRIBUTOS_LISTA = [
    ("hp", "Vida (HP)"),
    ("forca", "Força (FOR)"),
    ("int", "Inteligência (INT)"),
    ("fe", "Fé (FÉ)"),
    ("des", "Destreza (DES)"),
    ("defesa", "Defesa (DEF)")
]

def exibir_regra_territorio(t_id):
    t = banco["territorios"].get(str(t_id))
    if t:
        print("\n" + "!"*50)
        print(f"🗺️  ENTRADA NO TERRITÓRIO {t_id}: {t['nome'].upper()}")
        print(f"📜 O QUE FAZER: {t['regra_entrada']}")
        print("!"*50)
    else:
        print(f"\n⚠️ Território {t_id} ainda não foi cadastrado no menu.")

def iniciar_nova_partida():
    while True:
        try:
            qtd = int(input("\nQuantos jogadores vão jogar (mínimo 4, máximo 6)? "))
            if 4 <= qtd <= 6:
                break
            print("⚠️ O jogo exige entre 4 e 6 jogadores.")
        except ValueError:
            print("⚠️ Digite um número válido.")

    jogadores = []
    for i in range(1, qtd + 1):
        nome = input(f"\nNome do Jogador {i}: ").strip() or f"Jogador {i}"
        atributos = {}
        print(f"Preencha os 6 atributos de {nome}:")
        for chave, rotulo in ATRIBUTOS_LISTA:
            padrao = 20 if chave == "hp" else 0
            try:
                val = input(f"  {rotulo} (padrão {padrao}): ").strip()
                atributos[chave] = int(val) if val else padrao
            except ValueError:
                atributos[chave] = padrao

        jogadores.append({
            "nome": nome,
            "hp_max": atributos["hp"],
            "hp_atual": atributos["hp"],
            "atributos": atributos,
            "des": atributos["des"],  # Mantido para retrocompatibilidade
            "nivel": 1,
            "classe": None,
            "movimento_max": 2,
            "territorio_atual": "1",
            "casa_atual": 1,
            "casas_descobertas": {"1": [1]},
            "cooldowns": {},
            "barra_turno": 0
        })

    partida["ativa"] = True
    partida["turno_global"] = 1
    partida["indice_jogador_atual"] = 0
    partida["jogadores"] = jogadores
    partida["combate_ativo"] = None
    salvar_partida()
    print("\n🎲 Partida iniciada! Todos começam no Território 1, Casa 1.")
    exibir_regra_territorio("1")

def mover_jogador(jogador):
    t_id = jogador["territorio_atual"]
    territorio = banco["territorios"].get(t_id)
    total_casas = territorio["total_casas"] if territorio else 45

    print(f"\nVocê pode andar até {jogador['movimento_max']} casas.")
    try:
        passos = int(input(f"Quantas casas deseja andar (1 a {jogador['movimento_max']})? "))
        if not (1 <= passos <= jogador["movimento_max"]):
            print(f"⚠️ Movimento inválido! Seu limite atual é {jogador['movimento_max']}.")
            return
    except ValueError:
        print("⚠️ Digite um número.")
        return

    nova_casa = jogador["casa_atual"] + passos

    if nova_casa > total_casas:
        sobra = nova_casa - total_casas
        novo_t = int(t_id) + 1
        if novo_t > 12:
            print("🎉 Você chegou ao final do 12º Território!")
            jogador["casa_atual"] = total_casas
        else:
            jogador["territorio_atual"] = str(novo_t)
            jogador["casa_atual"] = sobra
            if str(novo_t) not in jogador["casas_descobertas"]:
                jogador["casas_descobertas"][str(novo_t)] = []
            exibir_regra_territorio(novo_t)
    else:
        jogador["casa_atual"] = nova_casa

    t_atual = jogador["territorio_atual"]
    c_atual = jogador["casa_atual"]
    
    if t_atual not in jogador["casas_descobertas"]:
        jogador["casas_descobertas"][t_atual] = []

    ja_descoberta = c_atual in jogador["casas_descobertas"][t_atual]
    if not ja_descoberta:
        jogador["casas_descobertas"][t_atual].append(c_atual)

    desc_casa = "Casa sem descrição cadastrada."
    if t_atual in banco["territorios"]:
        desc_casa = banco["territorios"][t_atual]["casas"].get(str(c_atual), desc_casa)

    print("\n" + "*"*45)
    status_descoberta = "🆕 NOVA CASA DESCOBERTA!" if not ja_descoberta else "👁️ Casa já conhecida"
    print(f"{status_descoberta} -> Território {t_atual} | Casa {c_atual}")
    print(f"📖 DESCRIÇÃO: {desc_casa}")
    print("*"*45)
    salvar_partida()

def evoluir_nivel_ou_montaria(jogador):
    print("\n1. Subir Nível (Ao atingir Nível 2, escolhe a Classe)")
    print("2. Equipar / Melhorar Montaria (Aumenta movimentação até 6 casas)")
    print("3. Atualizar Atributos (HP, FOR, INT, FÉ, DES, DEF)")
    print("4. Rolar Teste de Atributo (1d20 + Atributo)")
    op = input("> ").strip()

    if op == "1":
        jogador["nivel"] += 1
        print(f"⬆️ {jogador['nome']} subiu para o Nível {jogador['nivel']}!")
        if jogador["nivel"] >= 2 and not jogador["classe"]:
            if not banco["classes"]:
                print("⚠️ Nenhuma classe cadastrada no sistema ainda! Cadastre no Menu.")
            else:
                print("Classes disponíveis:", list(banco["classes"].keys()))
                escolha = input("Escolha sua Classe: ").strip()
                if escolha in banco["classes"]:
                    jogador["classe"] = escolha
                    jogador["cooldowns"] = {
                        h_nome: 0 for h_nome, h_dados in banco["classes"][escolha]["habilidades"].items()
                        if h_dados["tipo"] != "passiva"
                    }
                    print(f"🛡️ Classe '{escolha}' atribuída! Habilidades desbloqueadas.")
                else:
                    print("⚠️ Classe inválida.")
    elif op == "2":
        try:
            nova_mov = int(input("Qual o novo limite de movimentação da montaria (ex: 4 ou 6)? "))
            if 2 <= nova_mov <= 6:
                jogador["movimento_max"] = nova_mov
                print(f"🐎 Movimentação atualizada para até {nova_mov} casas por turno!")
            else:
                print("⚠️ O limite máximo permitido no jogo é 6 casas.")
        except ValueError:
            print("⚠️ Número inválido.")
    elif op == "3":
        atrs = jogador.setdefault("atributos", {
            "hp": jogador.get("hp_max", 20), "forca": 0, "int": 0,
            "fe": 0, "des": jogador.get("des", 0), "defesa": 0
        })
        print("\nQual atributo deseja alterar?")
        for idx, (chave, rotulo) in enumerate(ATRIBUTOS_LISTA, 1):
            print(f"  [{idx}] {rotulo}: {atrs.get(chave, 0)}")
        try:
            esc = int(input("> ")) - 1
            if 0 <= esc < len(ATRIBUTOS_LISTA):
                chave, rotulo = ATRIBUTOS_LISTA[esc]
                novo_val = int(input(f"Novo valor para {rotulo}: "))
                atrs[chave] = novo_val
                if chave == "hp":
                    jogador["hp_max"] = novo_val
                    jogador["hp_atual"] = min(jogador.get("hp_atual", novo_val), novo_val)
                elif chave == "des":
                    jogador["des"] = novo_val
                print(f"✅ {rotulo} atualizado para {novo_val}!")
        except ValueError:
            print("⚠️ Valor inválido.")
    elif op == "4":
        atrs = jogador.get("atributos", {})
        for idx, (chave, rotulo) in enumerate(ATRIBUTOS_LISTA[1:], 1):  # FOR, INT, FÉ, DES, DEF
            print(f"  [{idx}] {rotulo} ({atrs.get(chave, 0):+d})")
        try:
            esc = int(input("Escolha o atributo para o teste: "))
            if 1 <= esc <= 5:
                chave, rotulo = ATRIBUTOS_LISTA[esc]
                mod = atrs.get(chave, 0)
                dado = random.randint(1, 20)
                print(f"🎲 {jogador['nome']} rolou 1d20 ({dado}) + {rotulo} ({mod:+d}) = {dado + mod}!")
        except ValueError:
            print("⚠️ Opção inválida.")
    salvar_partida()

def jogar_partida():
    if not partida["ativa"]:
        print("\n⚠️ Nenhuma partida ativa. Inicie uma nova partida primeiro.")
        return

    while True:
        if partida.get("combate_ativo"):
            executar_loop_combate()

        idx = partida["indice_jogador_atual"]
        jogador = partida["jogadores"][idx]
        atrs = jogador.get("atributos", {})

        print("\n" + "="*65)
        print(f"🎲 TURNO GLOBAL: {partida['turno_global']} | VEZ DE: {jogador['nome'].upper()}")
        print(f"📍 Local: Território {jogador['territorio_atual']} - Casa {jogador['casa_atual']} | Nv: {jogador['nivel']} ({jogador['classe'] or 'Sem Classe'}) | Mov: {jogador['movimento_max']}")
        print(f"📊 HP: {jogador.get('hp_atual', atrs.get('hp', 20))}/{jogador.get('hp_max', atrs.get('hp', 20))} | FOR: {atrs.get('forca', 0):+d} | INT: {atrs.get('int', 0):+d} | FÉ: {atrs.get('fe', 0):+d} | DES: {atrs.get('des', jogador.get('des', 0)):+d} | DEF: {atrs.get('defesa', 0):+d}")
        print("="*65)
        print("1. Mover no Tabuleiro")
        print("2. Iniciar Combate")
        print("3. Evoluir Nível / Montaria / Atributos / Rolar Teste")
        print("4. Passar Vez para o Próximo Jogador")
        print("0. Voltar ao Menu Principal (Salva Automaticamente)")

        op = input("\nEscolha uma ação: ").strip()

        if op == "1":
            mover_jogador(jogador)
        elif op == "2":
            configurar_novo_combate(jogador)
        elif op == "3":
            evoluir_nivel_ou_montaria(jogador)
        elif op == "4":
            partida["indice_jogador_atual"] = (idx + 1) % len(partida["jogadores"])
            if partida["indice_jogador_atual"] == 0:
                partida["turno_global"] += 1
            salvar_partida()
        elif op == "0":
            salvar_partida()
            break
