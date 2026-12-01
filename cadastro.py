import random
from dados import banco, partida, salvar_partida

ATRIBUTOS_TESTE = [
    ("forca", "Força (FOR)"),
    ("int", "Inteligência (INT)"),
    ("fe", "Fé (FÉ)"),
    ("des", "Destreza (DES)"),
    ("defesa", "Defesa (DEF)")
]

def normalizar_atributos(entidade_dados):
    """Garante compatibilidade com fichas antigas que só tinham 'des'."""
    atrs_existentes = entidade_dados.get("atributos", {})
    des_fallback = entidade_dados.get("des", 0)
    hp_padrao = entidade_dados.get("hp_max", atrs_existentes.get("hp", 20))
    return {
        "hp": int(atrs_existentes.get("hp", hp_padrao)),
        "forca": int(atrs_existentes.get("forca", 0)),
        "int": int(atrs_existentes.get("int", 0)),
        "fe": int(atrs_existentes.get("fe", 0)),
        "des": int(atrs_existentes.get("des", des_fallback)),
        "defesa": int(atrs_existentes.get("defesa", 0))
    }

def formatar_barra_atributos(combatente):
    a = combatente["atributos"]
    return (
        f"❤️ HP: {combatente['hp_atual']}/{combatente['hp_max']} | "
        f"⚔️ FOR: {a['forca']:+d} | 📖 INT: {a['int']:+d} | "
        f"✨ FÉ: {a['fe']:+d} | 🏹 DES: {a['des']:+d} | 🛡️ DEF: {a['defesa']:+d}"
    )

def obter_ficha_habilidades(combatente):
    if combatente["is_jogador"]:
        j = partida["jogadores"][combatente["jogador_idx"]]
        if not j["classe"] or j["classe"] not in banco["classes"]:
            return {}
        return banco["classes"][j["classe"]]["habilidades"]
    else:
        cat = combatente["categoria"]
        nome_base = combatente["nome_base"]
        return banco["inimigos"][cat][nome_base]["habilidades"]

def obter_cds_combatente(combatente):
    if combatente["is_jogador"]:
        return partida["jogadores"][combatente["jogador_idx"]]["cooldowns"]
    return combatente["cooldowns"]

def reduzir_cds_combatente(combatente, filtro_tipo=None):
    ficha = obter_ficha_habilidades(combatente)
    cds = obter_cds_combatente(combatente)
    for hab_nome, valor in cds.items():
        hab_info = ficha.get(hab_nome)
        if not hab_info or hab_info["tipo"] == "passiva" or hab_info["cd_combate"]:
            continue
        if filtro_tipo and hab_info["tipo"] != filtro_tipo:
            continue
        if valor > 0:
            cds[hab_nome] -= 1

def limpar_cds_combate_fim_batalha():
    for j in partida["jogadores"]:
        for h, val in j["cooldowns"].items():
            if val == -1:
                j["cooldowns"][h] = 0
        j["barra_turno"] = 0

def sincronizar_hp_jogador(combatente):
    if combatente["is_jogador"]:
        j = partida["jogadores"][combatente["jogador_idx"]]
        j["hp_atual"] = combatente["hp_atual"]
        j["hp_max"] = combatente["hp_max"]

def gerenciar_hp_batalha(ranking):
    ativos = [c for c in ranking if c["ativo"]]
    if not ativos:
        return

    print("\n🩸 AJUSTE DE VIDA (HP) EM COMBATE:")
    for idx, c in enumerate(ativos, 1):
        print(f"  [{idx}] {c['nome']} -> HP: {c['hp_atual']}/{c['hp_max']} (DEF: {c['atributos']['defesa']:+d})")

    try:
        esc = int(input("Escolha o número do alvo (0 para cancelar): ")) - 1
        if esc == -1 or not (0 <= esc < len(ativos)):
            return
        alvo = ativos[esc]
        alteracao = int(input(f"Digite o valor para {alvo['nome']} (negativo = dano, ex: -8 | positivo = cura, ex: 5): "))
    except ValueError:
        print("⚠️ Valor inválido.")
        return

    alvo["hp_atual"] = max(0, min(alvo["hp_max"], alvo["hp_atual"] + alteracao))
    sincronizar_hp_jogador(alvo)

    tipo_evt = "sofreu dano" if alteracao < 0 else "recuperou HP"
    print(f"💥 {alvo['nome']} {tipo_evt} ({alteracao:+d})! HP Atual: {alvo['hp_atual']}/{alvo['hp_max']}")

    if alvo["hp_atual"] == 0:
        print(f"💀 O HP de {alvo['nome']} chegou a 0! Deseja removê-lo do combate agora? [s/n]")
        if input("> ").strip().lower() == "s":
            alvo["ativo"] = False
            print(f"⚰️ {alvo['nome']} foi removido do combate!")

    salvar_partida()

def rolar_teste_atributo_combate(combatente):
    a = combatente["atributos"]
    print(f"\n🎲 ROLAGEM DE ATRIBUTO PARA {combatente['nome'].upper()}:")
    for idx, (chave, rotulo) in enumerate(ATRIBUTOS_TESTE, 1):
        print(f"  [{idx}] {rotulo}: {a[chave]:+d}")

    try:
        esc = int(input("Escolha o atributo (1 a 5): ")) - 1
        if not (0 <= esc < len(ATRIBUTOS_TESTE)):
            print("⚠️ Opção inválida.")
            return
    except ValueError:
        print("⚠️ Digite um número.")
        return

    chave, rotulo = ATRIBUTOS_TESTE[esc]
    mod = a[chave]
    dado = random.randint(1, 20)
    print(f"🎯 Resultado: {dado} (1d20) + {mod:+d} ({rotulo}) = {dado + mod}")

def configurar_novo_combate(jogador_inicial):
    print("\n" + "="*65)
    print("⚔️  CONFIGURAÇÃO DE COMBATE (INICIATIVA E PARTICIPANTES)")
    print("="*65)

    participantes_jogadores = []
    print("Jogadores na mesa:")
    for idx, j in enumerate(partida["jogadores"]):
        marca = " (Atual)" if j["nome"] == jogador_inicial["nome"] else ""
        atrs = normalizar_atributos(j)
        hp_atual = j.get("hp_atual", atrs["hp"])
        print(f"  [{idx + 1}] {j['nome']} | HP: {hp_atual}/{atrs['hp']} | DES: {atrs['des']:+d} | DEF: {atrs['defesa']:+d}{marca}")

    escolha_j = input("\nDigite os números dos jogadores que entrarão no combate separados por vírgula (ex: 1 ou 1,2): ").strip()
    indices_escolhidos = set()
    for parte in escolha_j.split(","):
        if parte.strip().isdigit():
            i = int(parte.strip()) - 1
            if 0 <= i < len(partida["jogadores"]):
                indices_escolhidos.add(i)

    if not indices_escolhidos:
        indices_escolhidos.add(partida["indice_jogador_atual"])

    for idx in sorted(indices_escolhidos):
        j = partida["jogadores"][idx]
        j["barra_turno"] = 0
        atrs = normalizar_atributos(j)
        hp_max = j.get("hp_max", atrs["hp"])
        hp_atual = j.get("hp_atual", hp_max)

        participantes_jogadores.append({
            "id": f"J_{idx}",
            "nome": j["nome"],
            "is_jogador": True,
            "jogador_idx": idx,
            "hp_max": hp_max,
            "hp_atual": hp_atual,
            "atributos": atrs,
            "des": atrs["des"],
            "barra_turno": 0,
            "ativo": True
        })

    participantes_inimigos = []
    contador_ini = 1
    while True:
        print("\nAdicionar Carta de Inimigo ao combate:")
        print("  [1] Monstro Comum | [2] Chefe | [3] Boss Final | [0] Concluir seleção de inimigos")
        cat_op = input("> ").strip()
        if cat_op == "0":
            if participantes_inimigos:
                break
            print("⚠️ Adicione pelo menos 1 inimigo para iniciar o combate.")
            continue

        cat = {"1": "comuns", "2": "chefes", "3": "boss_final"}.get(cat_op)
        if not cat or not banco["inimigos"][cat]:
            print("⚠️ Categoria inválida ou sem inimigos cadastrados.")
            continue

        print(f"Disponíveis em {cat.upper()}: {list(banco['inimigos'][cat].keys())}")
        nome_ini = input("Nome exato do inimigo da carta: ").strip()
        if nome_ini not in banco["inimigos"][cat]:
            print("⚠️ Inimigo não encontrado.")
            continue

        dados_ini = banco["inimigos"][cat][nome_ini]
        atrs_ini = normalizar_atributos(dados_ini)
        cds_ini = {
            h_nome: 0 for h_nome, h_dados in dados_ini["habilidades"].items()
            if h_dados["tipo"] != "passiva"
        }
        apelido = f"{nome_ini} #{contador_ini}"
        participantes_inimigos.append({
            "id": f"I_{contador_ini}",
            "nome": apelido,
            "nome_base": nome_ini,
            "categoria": cat,
            "is_jogador": False,
            "hp_max": atrs_ini["hp"],
            "hp_atual": atrs_ini["hp"],
            "atributos": atrs_ini,
            "des": atrs_ini["des"],
            "cooldowns": cds_ini,
            "barra_turno": 0,
            "ativo": True
        })
        contador_ini += 1
        print(f"👹 '{apelido}' adicionado! ({formatar_barra_atributos(participantes_inimigos[-1])})")

    todos = participantes_jogadores + participantes_inimigos
    print("\n🎲 ROLAGEM DE INICIATIVA (1d20 + DES):")
    modo_dado = input("Deseja rolar os dados [1] Automaticamente ou [2] Digitar os valores da mesa? ").strip()

    for c in todos:
        if modo_dado == "2":
            while True:
                try:
                    dado = int(input(f"Valor puro do 1d20 para {c['nome']} (DES {c['des']:+d}): "))
                    break
                except ValueError:
                    print("⚠️ Número inválido.")
        else:
            dado = random.randint(1, 20)

        total = dado + c["des"]
        c["iniciativa_total"] = total
        c["iniciativa_dado"] = dado
        print(f"  • {c['nome']}: {dado} (1d20) + {c['des']:+d} (DES) = {total}")

    ranking = sorted(todos, key=lambda x: (x["iniciativa_total"], x["des"], x["iniciativa_dado"]), reverse=True)

    print("\n🏆 RANKING DE INICIATIVA:")
    for pos, c in enumerate(ranking, 1):
        print(f"  {pos}º - {c['nome']} (Inic: {c['iniciativa_total']}) | {formatar_barra_atributos(c)}")

    partida["combate_ativo"] = {
        "rodada": 1,
        "fase": "principal",
        "indice_turno": 0,
        "ranking": ranking,
        "fila_turno_extra": []
    }
    salvar_partida()
    executar_loop_combate()

def executar_turno_individual(combatente, tipo_turno, is_extra=False):
    # Garante compatibilidade caso carregue um save antigo no meio do combate
    if "atributos" not in combatente:
        combatente["atributos"] = normalizar_atributos(combatente)
    combatente.setdefault("hp_max", combatente["atributos"]["hp"])
    combatente.setdefault("hp_atual", combatente["hp_max"])

    ficha = obter_ficha_habilidades(combatente)
    cds = obter_cds_combatente(combatente)
    simbolo = "✴️" if tipo_turno == "principal" else "✳️"
    nome_fase = "TURNO PRINCIPAL" if tipo_turno == "principal" else "TURNO SECUNDÁRIO"
    tag_extra = " [🌟 TURNO EXTRA 100%]" if is_extra else ""

    cd_global_usado = False

    while True:
        if not combatente["ativo"]:
            return "proximo"

        print("\n" + "-"*65)
        print(f"⚔️  RODADA {partida['combate_ativo']['rodada']} | {simbolo} {nome_fase}{tag_extra}")
        print(f"👉 VEZ DE: {combatente['nome'].upper()} | Barra de Turno: {combatente['barra_turno']}%")
        print(f"📊 {formatar_barra_atributos(combatente)}")
        print("-"*65)

        passivas_ativas = [
            (h_nome, h_dados) for h_nome, h_dados in ficha.items()
            if h_dados["tipo"] == "passiva" and h_dados["vinculo"] == tipo_turno
        ]
        if passivas_ativas:
            print(f"✡️  PASSIVAS ATIVAS NESTE TURNO ({simbolo}):")
            for p_nome, p_dados in passivas_ativas:
                print(f"   • {p_nome}: {p_dados['desc']}")

        habs_janela = [
            (h_nome, h_dados) for h_nome, h_dados in ficha.items()
            if h_dados["tipo"] == tipo_turno
        ]

        print(f"\nHabilidades disponíveis para {simbolo} {nome_fase} (CD Global: {'USADO' if cd_global_usado else 'LIVRE'}):")
        if not habs_janela:
            print("  (Nenhuma habilidade cadastrada para este tipo de turno)")
        else:
            for idx, (h_nome, h_dados) in enumerate(habs_janela, 1):
                atual_cd = cds.get(h_nome, 0)
                if atual_cd == -1:
                    status = "🚫 GASTA (CD de Combate)"
                elif atual_cd > 0:
                    status = f"⏳ Recarga ({atual_cd} rodadas)"
                elif cd_global_usado:
                    status = "🔒 Bloqueada (CD Global = 1 no turno)"
                else:
                    cd_info = "1x/batalha" if h_dados["cd_combate"] else f"CD {h_dados['cd']}"
                    status = f"✅ PRONTA ({cd_info})"
                print(f"  [{idx}] {simbolo} {h_nome} -> {status}")

        print("\nAções:")
        print("  [1] Ativar uma Habilidade")
        print(f"  [2] Finalizar {nome_fase} (Passar a vez)")
        print("  [3] Aplicar Dano / Cura (Alterar HP)")
        print("  [4] Rolar Teste de Atributo (FOR, INT, FÉ, DES, DEF)")
        print("  [5] Remover Combatente da Batalha (Derrotado / Fugiu)")
        print("  [9] Encerrar Todo o Combate")

        op = input("> ").strip()

        if op == "1":
            if cd_global_usado:
                print("⚠️ REGRA 8.2 (CD Global = 1): Você já ativou 1 habilidade neste turno!")
                continue
            if not habs_janela:
                print("⚠️ Não há habilidades deste tipo para usar.")
                continue
            try:
                escolha = int(input("Número da habilidade: ")) - 1
                if not (0 <= escolha < len(habs_janela)):
                    print("⚠️ Número inválido.")
                    continue
            except ValueError:
                print("⚠️ Digite um número.")
                continue

            h_nome, h_dados = habs_janela[escolha]
            atual_cd = cds.get(h_nome, 0)

            if atual_cd == -1:
                print(f"⚠️ '{h_nome}' possui CD de Combate e já foi usada nesta batalha!")
            elif atual_cd > 0:
                print(f"⚠️ '{h_nome}' ainda está em recarga por {atual_cd} rodada(s)!")
            else:
                if h_dados["cd_combate"]:
                    cds[h_nome] = -1
                    print(f"🔥 {combatente['nome']} ativou {simbolo} {h_nome}! (CD de Combate gasto)")
                else:
                    cds[h_nome] = h_dados["cd"]
                    print(f"🔥 {combatente['nome']} ativou {simbolo} {h_nome}! (CD definido para {h_dados['cd']})")
                if h_dados.get("desc"):
                    print(f"   📜 Efeito: {h_dados['desc']}")
                cd_global_usado = True
                salvar_partida()

        elif op == "2":
            return "proximo"

        elif op == "3":
            gerenciar_hp_batalha(partida["combate_ativo"]["ranking"])

        elif op == "4":
            rolar_teste_atributo_combate(combatente)

        elif op == "5":
            combatente["ativo"] = False
            print(f"💀 {combatente['nome']} saiu do combate!")
            salvar_partida()
            return "proximo"

        elif op == "9":
            return "encerrar_combate"

def executar_loop_combate():
    combate = partida["combate_ativo"]
    if not combate:
        return

    while partida["combate_ativo"]:
        ranking = combate["ranking"]
        ativos = [c for c in ranking if c["ativo"]]

        tem_jogador = any(c["is_jogador"] for c in ativos)
        tem_inimigo = any(not c["is_jogador"] for c in ativos)
        if not tem_jogador or not tem_inimigo:
            print("\n🏁 Todos de um dos lados foram derrotados ou saíram! Encerrando combate.")
            limpar_cds_combate_fim_batalha()
            partida["combate_ativo"] = None
            salvar_partida()
            break

        if combate["fase"] == "principal":
            while combate["indice_turno"] < len(ranking):
                c = ranking[combate["indice_turno"]]
                if c["ativo"]:
                    res = executar_turno_individual(c, "principal")
                    if res == "encerrar_combate":
                        limpar_cds_combate_fim_batalha()
                        partida["combate_ativo"] = None
                        salvar_partida()
                        return
                combate["indice_turno"] += 1
                salvar_partida()

            combate["fase"] = "secundaria"
            combate["indice_turno"] = 0
            salvar_partida()

        elif combate["fase"] == "secundaria":
            while combate["indice_turno"] < len(ranking):
                c = ranking[combate["indice_turno"]]
                if c["ativo"]:
                    res = executar_turno_individual(c, "secundaria")
                    if res == "encerrar_combate":
                        limpar_cds_combate_fim_batalha()
                        partida["combate_ativo"] = None
                        salvar_partida()
                        return
                combate["indice_turno"] += 1
                salvar_partida()

            print("\n" + "="*65)
            print("⚡ FIM DA FASE SECUNDÁRIA -> INCREMENTO DA BARRA DE TURNO (+5%)")
            fila_extra = []
            for c in ranking:
                if c["ativo"]:
                    c["barra_turno"] = min(100, c["barra_turno"] + 5)
                    if c["is_jogador"]:
                        partida["jogadores"][c["jogador_idx"]]["barra_turno"] = c["barra_turno"]
                    print(f"  • {c['nome']}: Barra de Turno = {c['barra_turno']}% | HP: {c.get('hp_atual', 0)}/{c.get('hp_max', 0)}")
                    if c["barra_turno"] >= 100:
                        fila_extra.append(c["id"])

            combate["fila_turno_extra"] = fila_extra
            combate["fase"] = "turno_extra"
            salvar_partida()

        elif combate["fase"] == "turno_extra":
            while combate["fila_turno_extra"]:
                cid = combate["fila_turno_extra"][0]
                c = next((x for x in ranking if x["id"] == cid), None)
                if c and c["ativo"]:
                    print("\n" + "🌟"*25)
                    print(f"⚡ BARRA DE TURNO EM 100% PARA: {c['nome'].upper()}!")
                    print("Regra 8.4.2: O Turno Extra é obrigatório agora e reseta a barra para 0%.")
                    print("Escolha qual Turno Extra deseja executar:")
                    print("  [1] ✴️  Turno Principal Extra")
                    print("  [2] ✳️  Turno Secundário Extra")
                    esc = input("> ").strip()
                    tipo_extra = "secundaria" if esc == "2" else "principal"

                    reduzir_cds_combatente(c, filtro_tipo=tipo_extra)
                    print(f"⏳ CDs ativos de habilidades '{tipo_extra}' de {c['nome']} reduzidos em 1 turno!")

                    res = executar_turno_individual(c, tipo_extra, is_extra=True)
                    c["barra_turno"] = 0
                    if c["is_jogador"]:
                        partida["jogadores"][c["jogador_idx"]]["barra_turno"] = 0

                    if res == "encerrar_combate":
                        limpar_cds_combate_fim_batalha()
                        partida["combate_ativo"] = None
                        salvar_partida()
                        return

                combate["fila_turno_extra"].pop(0)
                salvar_partida()

            print("\n" + "#"*65)
            print(f"🔄 FIM DA RODADA GERAL {combate['rodada']} -> REDUZINDO COOLDOWNS EM 1 TURNO")
            print("#"*65)
            for c in ranking:
                if c["ativo"]:
                    reduzir_cds_combate(c, filtro_tipo=None)

            combate["rodada"] += 1
            combate["fase"] = "principal"
            combate["indice_turno"] = 0
            salvar_partida()
