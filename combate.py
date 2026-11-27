import random
from dados import banco, partida, salvar_partida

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

def configurar_novo_combate(jogador_inicial):
    print("\n" + "="*55)
    print("⚔️  CONFIGURAÇÃO DE COMBATE (INICIATIVA E PARTICIPANTES)")
    print("="*55)

    participantes_jogadores = []
    print("Jogadores na mesa:")
    for idx, j in enumerate(partida["jogadores"]):
        marca = " (Atual)" if j["nome"] == jogador_inicial["nome"] else ""
        print(f"  [{idx + 1}] {j['nome']} (DES: {j['des']}){marca}")

    escolha_j = input("Digite os números dos jogadores que entrarão no combate separados por vírgula (ex: 1 ou 1,2): ").strip()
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
        participantes_jogadores.append({
            "id": f"J_{idx}",
            "nome": j["nome"],
            "is_jogador": True,
            "jogador_idx": idx,
            "des": j["des"],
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
            "des": dados_ini.get("des", 0),
            "cooldowns": cds_ini,
            "barra_turno": 0,
            "ativo": True
        })
        contador_ini += 1
        print(f"👹 '{apelido}' adicionado ao combate!")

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
        print(f"  • {c['nome']}: {dado} (1d20) + {c['des']} (DES) = {total}")

    ranking = sorted(todos, key=lambda x: (x["iniciativa_total"], x["des"], x["iniciativa_dado"]), reverse=True)

    print("\n🏆 RANKING DE INICIATIVA:")
    for pos, c in enumerate(ranking, 1):
        print(f"  {pos}º - {c['nome']} (Iniciativa: {c['iniciativa_total']})")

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
    ficha = obter_ficha_habilidades(combatente)
    cds = obter_cds_combatente(combatente)
    simbolo = "✴️" if tipo_turno == "principal" else "✳️"
    nome_fase = "TURNO PRINCIPAL" if tipo_turno == "principal" else "TURNO SECUNDÁRIO"
    tag_extra = " [🌟 TURNO EXTRA 100%]" if is_extra else ""

    cd_global_usado = False

    while True:
        print("\n" + "-"*55)
        print(f"⚔️  RODADA {partida['combate_ativo']['rodada']} | {simbolo} {nome_fase}{tag_extra}")
        print(f"👉 VEZ DE: {combatente['nome'].upper()} | Barra de Turno: {combatente['barra_turno']}%")
        print("-"*55)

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
        print("  [3] Remover Combatente da Batalha (Derrotado / Fugiu)")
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
                cd_global_usado = True
                salvar_partida()

        elif op == "2":
            return "proximo"

        elif op == "3":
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

            print("\n" + "="*55)
            print("⚡ FIM DA FASE SECUNDÁRIA -> INCREMENTO DA BARRA DE TURNO (+5%)")
            fila_extra = []
            for c in ranking:
                if c["ativo"]:
                    c["barra_turno"] = min(100, c["barra_turno"] + 5)
                    if c["is_jogador"]:
                        partida["jogadores"][c["jogador_idx"]]["barra_turno"] = c["barra_turno"]
                    print(f"  • {c['nome']}: Barra de Turno = {c['barra_turno']}%")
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

            print("\n" + "#"*55)
            print(f"🔄 FIM DA RODADA GERAL {combate['rodada']} -> REDUZINDO COOLDOWNS EM 1 TURNO")
            print("#"*55)
            for c in ranking:
                if c["ativo"]:
                    reduzir_cds_combatente(c, filtro_tipo=None)

            combate["rodada"] += 1
            combate["fase"] = "principal"
            combate["indice_turno"] = 0
            salvar_partida()
