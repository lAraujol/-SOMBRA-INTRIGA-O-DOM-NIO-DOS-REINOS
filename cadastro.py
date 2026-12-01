from dados import banco, salvar_banco

ATRIBUTOS_CONFIG = [
    ("hp", "Vida (HP)", 20),
    ("forca", "Força (FOR)", 2),
    ("int", "Inteligência (INT)", 2),
    ("fe", "Fé (FÉ)", 2),
    ("des", "Destreza (DES)", 2),
    ("defesa", "Defesa (DEF)", 2)
]

def cadastrar_atributos(entidade_nome):
    atributos = {}
    print(f"\n📊 Cadastro dos 6 Atributos de {entidade_nome} (ENTER para usar o padrão):")
    for chave, rotulo, padrao in ATRIBUTOS_CONFIG:
        while True:
            val = input(f"  • {rotulo} [padrão {padrao}]: ").strip()
            if not val:
                atributos[chave] = padrao
                break
            try:
                atributos[chave] = int(val)
                break
            except ValueError:
                print("⚠️ Digite um número inteiro válido.")
    return atributos

def cadastrar_lista_habilidades(entidade_nome):
    habilidades = {}
    print(f"\n--- Cadastro de Habilidades para {entidade_nome} ---")
    while True:
        nome_hab = input("\nNome da habilidade (ou ENTER para finalizar): ").strip()
        if not nome_hab:
            break

        print("Classificação da Habilidade:")
        print("  [1] ✴️  Principal (Usada apenas no Turno Principal)")
        print("  [2] ✳️  Secundária (Usada apenas no Turno Secundário)")
        print("  [3] ✡️  Passiva (Gatilho automático / contínuo)")
        t_op = input("> ").strip()

        tipo_map = {"1": "principal", "2": "secundaria", "3": "passiva"}
        tipo = tipo_map.get(t_op)
        if not tipo:
            print("⚠️ Tipo inválido. Tente novamente.")
            continue

        vinculo = None
        desc = ""
        cd = 0
        cd_combate = False

        if tipo == "passiva":
            print("Regra de Vínculo da Passiva - Em qual turno ela está ativa?")
            print("  [1] Turno Principal ✴️ | [2] Turno Secundário ✳️")
            v_op = input("> ").strip()
            vinculo = "principal" if v_op == "1" else "secundaria"
            desc = input("Descrição/Efeito da passiva: ").strip()
        else:
            print("Tipo de Cooldown:")
            print("  [1] Cooldown Padrão (0 a 10 rodadas - lembrando do CD Global = 1 por turno)")
            print("  [2] CD de Combate (Uso único por batalha)")
            cd_op = input("> ").strip()
            if cd_op == "2":
                cd_combate = True
                cd = 999
            else:
                while True:
                    try:
                        cd = int(input("Valor do Cooldown Padrão (0 a 10): "))
                        if 0 <= cd <= 10:
                            break
                        print("⚠️ Digite um valor entre 0 e 10.")
                    except ValueError:
                        print("⚠️ Número inválido.")
            desc = input("Descrição curta (opcional): ").strip()

        habilidades[nome_hab] = {
            "tipo": tipo,
            "cd": cd,
            "cd_combate": cd_combate,
            "vinculo": vinculo,
            "desc": desc
        }
        simbolo = {"principal": "✴️", "secundaria": "✳️", "passiva": "✡️"}[tipo]
        print(f"✅ {simbolo} '{nome_hab}' adicionada!")

    return habilidades

def formatar_tag_hab(nome, dados):
    if dados["tipo"] == "passiva":
        v = "✴️ Principal" if dados["vinculo"] == "principal" else "✳️ Secundário"
        return f"✡️ {nome} [Passiva - Ativa no {v}]: {dados['desc']}"
    simbolo = "✴️" if dados["tipo"] == "principal" else "✳️"
    cd_txt = "CD de Combate (1x/batalha)" if dados["cd_combate"] else f"CD: {dados['cd']}"
    desc_txt = f" - {dados['desc']}" if dados.get("desc") else ""
    return f"{simbolo} {nome} ({cd_txt}){desc_txt}"

def menu_cadastro():
    while True:
        print("\n" + "="*55)
        print("🛠️  MENU DE CADASTRO DO JOGO (SALVAMENTO AUTO)")
        print("="*55)
        print("1. Cadastrar Classe e Habilidades (Nível 2+)")
        print("2. Cadastrar Carta de Monstro / Chefe / Boss Final")
        print("3. Cadastrar / Editar Território e Casas (1 a 12)")
        print("4. Listar Tudo que já está Cadastrado")
        print("0. Voltar ao Menu Principal")
        
        op = input("\nEscolha uma opção: ").strip()

        if op == "1":
            nome_classe = input("Nome da Classe: ").strip()
            if not nome_classe:
                continue

            bonus_atributos = {}
            print("\nDeseja cadastrar bônus base de atributos para esta Classe? [s/n]")
            if input("> ").lower() == "s":
                for chave, rotulo, _ in ATRIBUTOS_CONFIG:
                    try:
                        val = input(f"  Bônus em {rotulo} (padrão 0): ").strip()
                        bonus_atributos[chave] = int(val) if val else 0
                    except ValueError:
                        bonus_atributos[chave] = 0
            else:
                bonus_atributos = {chave: 0 for chave, _, _ in ATRIBUTOS_CONFIG}

            habs = cadastrar_lista_habilidades(nome_classe)
            banco["classes"][nome_classe] = {
                "bonus_atributos": bonus_atributos,
                "habilidades": habs
            }
            salvar_banco()
            print(f"✅ Classe '{nome_classe}' salva com sucesso!")

        elif op == "2":
            print("\nTipo de Carta: [1] Monstro Comum | [2] Chefe de Território | [3] Boss Final")
            tipo_op = input("Escolha: ").strip()
            categoria = {"1": "comuns", "2": "chefes", "3": "boss_final"}.get(tipo_op)
            if not categoria:
                print("⚠️ Opção inválida.")
                continue

            nome_inimigo = input("Nome do Inimigo (como na carta): ").strip()
            if not nome_inimigo:
                continue

            atributos = cadastrar_atributos(nome_inimigo)
            habs = cadastrar_lista_habilidades(nome_inimigo)

            banco["inimigos"][categoria][nome_inimigo] = {
                "atributos": atributos,
                "des": atributos["des"],  # Mantido para compatibilidade com iniciativa antiga
                "habilidades": habs
            }
            salvar_banco()
            print(f"✅ Inimigo '{nome_inimigo}' salvo em '{categoria}' com os 6 atributos!")

        elif op == "3":
            t_id = input("Número do Território (1 a 12): ").strip()
            if not t_id.isdigit() or not (1 <= int(t_id) <= 12):
                print("⚠️ Escolha um número entre 1 e 12.")
                continue

            nome_t = input(f"Nome do Território {t_id}: ").strip()
            regra = input("O que o jogador deve fazer assim que entrar neste território? \n> ").strip()
            
            while True:
                try:
                    qtd_casas = int(input("Quantas casas este território tem (30 a 45)? "))
                    if 30 <= qtd_casas <= 45:
                        break
                    print("⚠️ O território deve ter entre 30 e 45 casas.")
                except ValueError:
                    print("⚠️ Digite um número válido.")

            casas = banco["territorios"].get(t_id, {}).get("casas", {})
            print("\nDeseja preencher as descrições das casas agora? [s/n]")
            if input("> ").lower() == 's':
                for c in range(1, qtd_casas + 1):
                    desc = input(f"Descrição da Casa {c} (ou ENTER para 'Casa comum'): ").strip()
                    casas[str(c)] = desc if desc else "Terreno livre. Nada acontece."
            else:
                for c in range(1, qtd_casas + 1):
                    if str(c) not in casas:
                        casas[str(c)] = f"Descrição pendente da casa {c}."

            banco["territorios"][t_id] = {
                "nome": nome_t,
                "regra_entrada": regra,
                "total_casas": qtd_casas,
                "casas": casas
            }
            salvar_banco()
            print(f"✅ Território {t_id} ({nome_t}) salvo com {qtd_casas} casas!")

        elif op == "4":
            print("\n--- CLASSES ---")
            for c, dados in banco["classes"].items():
                b = dados.get("bonus_atributos", {})
                bonus_txt = ""
                if any(b.values()):
                    bonus_txt = f" [Bônus: HP:{b.get('hp',0):+d} FOR:{b.get('forca',0):+d} INT:{b.get('int',0):+d} FÉ:{b.get('fe',0):+d} DES:{b.get('des',0):+d} DEF:{b.get('defesa',0):+d}]"
                print(f"• {c}{bonus_txt}:")
                for h_nome, h_dados in dados["habilidades"].items():
                    print(f"    {formatar_tag_hab(h_nome, h_dados)}")

            print("\n--- INIMIGOS ---")
            for cat, lista in banco["inimigos"].items():
                print(f"[{cat.upper()}]:")
                for ini_nome, ini_dados in lista.items():
                    a = ini_dados.get("atributos", {})
                    hp = a.get("hp", 30)
                    forca = a.get("forca", 0)
                    intel = a.get("int", 0)
                    fe = a.get("fe", 0)
                    des = a.get("des", ini_dados.get("des", 0))
                    defesa = a.get("defesa", 0)
                    print(f"  • {ini_nome} | HP: {hp} | FOR: {forca:+d} | INT: {intel:+d} | FÉ: {fe:+d} | DES: {des:+d} | DEF: {defesa:+d}")
                    for h_nome, h_dados in ini_dados["habilidades"].items():
                        print(f"      {formatar_tag_hab(h_nome, h_dados)}")

            print("\n--- TERRITÓRIOS ---")
            for tid, t in sorted(banco["territorios"].items(), key=lambda x: int(x[0])):
                print(f"• Território {tid}: {t['nome']} ({t['total_casas']} casas) | Regra: {t['regra_entrada']}")

        elif op == "0":
            break
