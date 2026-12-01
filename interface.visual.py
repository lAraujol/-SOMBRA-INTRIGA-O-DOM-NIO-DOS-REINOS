import random
from flask import Flask, request, jsonify, render_template_string
from dados import banco, partida, salvar_banco, salvar_partida

app = Flask(__name__)

# ==============================================================================
# FUNÇÕES AUXILIARES DE REGRAS (COMBATE E EXPLORAÇÃO)
# ==============================================================================
def obter_ficha_comb(c):
    if c["is_jogador"]:
        j = partida["jogadores"][c["jogador_idx"]]
        if not j.get("classe") or j["classe"] not in banco["classes"]:
            return {}
        return banco["classes"][j["classe"]]["habilidades"]
    return banco["inimigos"][c["categoria"]][c["nome_base"]]["habilidades"]

def obter_cds_comb(c):
    if c["is_jogador"]:
        return partida["jogadores"][c["jogador_idx"]]["cooldowns"]
    return c["cooldowns"]

def reduzir_cds_comb(c, filtro_tipo=None):
    ficha = obter_ficha_comb(c)
    cds = obter_cds_comb(c)
    for h_nome, val in cds.items():
        info = ficha.get(h_nome)
        if not info or info["tipo"] == "passiva" or info["cd_combate"]:
            continue
        if filtro_tipo and info["tipo"] != filtro_tipo:
            continue
        if val > 0:
            cds[h_nome] -= 1

def limpar_cds_fim_combate():
    for j in partida["jogadores"]:
        for h, val in j["cooldowns"].items():
            if val == -1:
                j["cooldowns"][h] = 0
        j["barra_turno"] = 0

def obter_combatente_atual():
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

def processar_fluxo_combate():
    comb = partida.get("combate_ativo")
    if not comb:
        return None

    ativos = [c for c in comb["ranking"] if c["ativo"]]
    tem_j = any(c["is_jogador"] for c in ativos)
    tem_i = any(not c["is_jogador"] for c in ativos)
    if not tem_j or not tem_i:
        limpar_cds_fim_combate()
        partida["combate_ativo"] = None
        salvar_partida()
        return "🏁 Todos de um dos lados foram derrotados ou saíram! Combate encerrado."

    if comb["fase"] in ("principal", "secundaria"):
        while comb["indice_turno"] < len(comb["ranking"]) and not comb["ranking"][comb["indice_turno"]]["ativo"]:
            comb["indice_turno"] += 1

        if comb["indice_turno"] >= len(comb["ranking"]):
            if comb["fase"] == "principal":
                comb["fase"] = "secundaria"
                comb["tipo_turno_atual"] = "secundaria"
                comb["indice_turno"] = 0
                comb["cd_global_usado"] = False
                comb["logs"].append("✳️ Iniciando FASE SECUNDÁRIA da rodada.")
                return processar_fluxo_combate()
            else:
                comb["logs"].append("⚡ Fim da Fase Secundária: +5% na Barra de Turno de todos!")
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
                comb["aguardando_escolha_extra"] = bool(fila)
                return processar_fluxo_combate()

    elif comb["fase"] == "turno_extra":
        while comb["fila_turno_extra"]:
            cid = comb["fila_turno_extra"][0]
            c = next((x for x in comb["ranking"] if x["id"] == cid), None)
            if c and c["ativo"]:
                comb["aguardando_escolha_extra"] = True
                break
            comb["fila_turno_extra"].pop(0)

        if not comb["fila_turno_extra"]:
            comb["logs"].append(f"🔄 Fim da Rodada {comb['rodada']}: Cooldowns reduzidos em 1.")
            for c in comb["ranking"]:
                if c["ativo"]:
                    reduzir_cds_comb(c, filtro_tipo=None)
            comb["rodada"] += 1
            comb["fase"] = "principal"
            comb["tipo_turno_atual"] = "principal"
            comb["indice_turno"] = 0
            comb["cd_global_usado"] = False
            comb["aguardando_escolha_extra"] = False
            return processar_fluxo_combate()

    return None

# ==============================================================================
# ROTAS DA API (BACKEND)
# ==============================================================================
@app.route("/")
def index():
    return render_template_string(HTML_TEMPLATE)

@app.route("/api/estado", methods=["GET"])
def api_estado():
    comb = partida.get("combate_ativo")
    c_atual = obter_combatente_atual() if comb else None
    ficha_atual = {}
    cds_atual = {}
    if c_atual:
        ficha_atual = obter_ficha_comb(c_atual)
        cds_atual = obter_cds_comb(c_atual)

    return jsonify({
        "banco": banco,
        "partida": partida,
        "combatente_atual": c_atual,
        "ficha_atual": ficha_atual,
        "cds_atual": cds_atual
    })

@app.route("/api/nova_partida", methods=["POST"])
def api_nova_partida():
    dados = request.get_json(force=True, silent=True) or {}
    lista = dados.get("jogadores", [])
    if not (4 <= len(lista) <= 6):
        return jsonify({"erro": "O jogo exige entre 4 e 6 jogadores."}), 400

    jogadores = []
    for idx, item in enumerate(lista):
        hp = int(item.get("hp", 20))
        atributos = {
            "hp": hp,
            "forca": int(item.get("forca", 0)),
            "int": int(item.get("int", 0)),
            "fe": int(item.get("fe", 0)),
            "des": int(item.get("des", 0)),
            "defesa": int(item.get("defesa", 0))
        }
        jogadores.append({
            "nome": item.get("nome", "").strip() or f"Viajante {idx+1}",
            "hp_max": hp,
            "hp_atual": hp,
            "atributos": atributos,
            "des": atributos["des"],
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

    t1 = banco["territorios"].get("1")
    alerta = f"Entrada no Território 1 ({t1['nome']}): {t1['regra_entrada']}" if t1 else None
    return jsonify({"ok": True, "alerta_territorio": alerta})

@app.route("/api/mover", methods=["POST"])
def api_mover():
    dados = request.get_json(force=True, silent=True) or {}
    passos = int(dados.get("passos", 1))
    jogador = partida["jogadores"][partida["indice_jogador_atual"]]

    if not (1 <= passos <= jogador["movimento_max"]):
        return jsonify({"erro": f"Movimento inválido! Limite atual: {jogador['movimento_max']}."}), 400

    t_id = str(jogador["territorio_atual"])
    terr = banco["territorios"].get(t_id)
    total_casas = terr["total_casas"] if terr else 45

    nova_casa = jogador["casa_atual"] + passos
    alerta_territorio = None

    if nova_casa > total_casas:
        sobra = nova_casa - total_casas
        novo_t = int(t_id) + 1
        if novo_t > 12:
            jogador["casa_atual"] = total_casas
            alerta_territorio = "🎉 Você chegou ao final do 12º Território!"
        else:
            jogador["territorio_atual"] = str(novo_t)
            jogador["casa_atual"] = sobra
            jogador.setdefault("casas_descobertas", {}).setdefault(str(novo_t), [])
            t_novo_obj = banco["territorios"].get(str(novo_t))
            if t_novo_obj:
                alerta_territorio = f"🗺️ Entrada no Território {novo_t} ({t_novo_obj['nome']}): {t_novo_obj['regra_entrada']}"
            else:
                alerta_territorio = f"🗺️ Você entrou no Território {novo_t}!"
    else:
        jogador["casa_atual"] = nova_casa

    t_atual = str(jogador["territorio_atual"])
    c_atual = jogador["casa_atual"]
    jogador.setdefault("casas_descobertas", {}).setdefault(t_atual, [])

    nova_descoberta = c_atual not in jogador["casas_descobertas"][t_atual]
    if nova_descoberta:
        jogador["casas_descobertas"][t_atual].append(c_atual)

    salvar_partida()
    tag = "🆕 NOVA CASA DESCOBERTA!" if nova_descoberta else "👁️ Casa já conhecida."
    return jsonify({
        "ok": True,
        "mensagem": f"{jogador['nome']} avançou {passos} casa(s) -> Território {t_atual}, Casa {c_atual} ({tag})",
        "alerta_territorio": alerta_territorio
    })

@app.route("/api/passar_vez", methods=["POST"])
def api_passar_vez():
    idx = partida["indice_jogador_atual"]
    partida["indice_jogador_atual"] = (idx + 1) % len(partida["jogadores"])
    if partida["indice_jogador_atual"] == 0:
        partida["turno_global"] += 1
    salvar_partida()
    prox = partida["jogadores"][partida["indice_jogador_atual"]]["nome"]
    return jsonify({"ok": True, "mensagem": f"Vez passada para {prox} (Turno Global {partida['turno_global']})."})

@app.route("/api/evoluir", methods=["POST"])
def api_evoluir():
    dados = request.get_json(force=True, silent=True) or {}
    acao = dados.get("acao")
    jogador = partida["jogadores"][partida["indice_jogador_atual"]]

    if acao == "nivel":
        jogador["nivel"] += 1
        msg = f"⬆️ {jogador['nome']} subiu para o Nível {jogador['nivel']}!"
    elif acao == "classe":
        esc = dados.get("classe")
        if esc in banco["classes"]:
            jogador["classe"] = esc
            jogador["cooldowns"] = {
                h: 0 for h, d in banco["classes"][esc]["habilidades"].items()
                if d["tipo"] != "passiva"
            }
            msg = f"🛡️ Classe '{esc}' atribuída a {jogador['nome']}!"
        else:
            return jsonify({"erro": "Classe inválida."}), 400
    elif acao == "montaria":
        mov = int(dados.get("movimento_max", 2))
        if 2 <= mov <= 6:
            jogador["movimento_max"] = mov
            msg = f"🐎 Movimentação de {jogador['nome']} atualizada para {mov} casas."
        else:
            return jsonify({"erro": "Limite permitido: 2 a 6 casas."}), 400
    elif acao == "atributos":
        atrs = jogador.setdefault("atributos", {
            "hp": jogador.get("hp_max", 20), "forca": 0, "int": 0,
            "fe": 0, "des": jogador.get("des", 0), "defesa": 0
        })
        for k in ["hp", "forca", "int", "fe", "des", "defesa"]:
            if k in dados and dados[k] != "":
                atrs[k] = int(dados[k])
        jogador["hp_max"] = atrs["hp"]
        if "hp_atual" in dados and dados["hp_atual"] != "":
            jogador["hp_atual"] = max(0, min(atrs["hp"], int(dados["hp_atual"])))
        else:
            jogador["hp_atual"] = min(jogador.get("hp_atual", atrs["hp"]), atrs["hp"])
        jogador["des"] = atrs["des"]
        msg = f"✅ Atributos de {jogador['nome']} atualizados!"
    else:
        return jsonify({"erro": "Ação desconhecida."}), 400

    salvar_partida()
    return jsonify({"ok": True, "mensagem": msg})

@app.route("/api/iniciar_combate", methods=["POST"])
def api_iniciar_combate():
    dados = request.get_json(force=True, silent=True) or {}
    jog_indices = dados.get("jogadores", [])
    inimigos_lista = dados.get("inimigos", [])
    dados_manuais = dados.get("dados_manuais", {})

    if not jog_indices or not inimigos_lista:
        return jsonify({"erro": "Selecione pelo menos 1 jogador e 1 inimigo."}), 400

    participantes = []
    for idx in jog_indices:
        j = partida["jogadores"][idx]
        j["barra_turno"] = 0
        atrs = j.get("atributos", {
            "hp": j.get("hp_max", 20), "forca": 0, "int": 0,
            "fe": 0, "des": j.get("des", 0), "defesa": 0
        })
        des_val = atrs.get("des", j.get("des", 0))
        hp_max = j.get("hp_max", atrs.get("hp", 20))
        hp_atual = j.get("hp_atual", hp_max)

        cid = f"J_{idx}"
        dado = int(dados_manuais[cid]) if cid in dados_manuais and dados_manuais[cid] != "" else random.randint(1, 20)
        participantes.append({
            "id": cid,
            "nome": j["nome"],
            "is_jogador": True,
            "jogador_idx": idx,
            "hp_max": hp_max,
            "hp_atual": hp_atual,
            "atributos": atrs,
            "des": des_val,
            "iniciativa_dado": dado,
            "iniciativa_total": dado + des_val,
            "barra_turno": 0,
            "ativo": True
        })

    for idx_i, item in enumerate(inimigos_lista, 1):
        cat = item["categoria"]
        nome_base = item["nome"]
        dados_i = banco["inimigos"][cat][nome_base]
        atrs_i = dados_i.get("atributos", {
            "hp": 30, "forca": 0, "int": 0, "fe": 0,
            "des": dados_i.get("des", 0), "defesa": 0
        })
        des_i = atrs_i.get("des", dados_i.get("des", 0))
        hp_i = atrs_i.get("hp", 30)

        cds_i = {h: 0 for h, d in dados_i["habilidades"].items() if d["tipo"] != "passiva"}
        cid = f"I_{idx_i}"
        dado = int(dados_manuais[cid]) if cid in dados_manuais and dados_manuais[cid] != "" else random.randint(1, 20)
        participantes.append({
            "id": cid,
            "nome": f"{nome_base} #{idx_i}",
            "nome_base": nome_base,
            "categoria": cat,
            "is_jogador": False,
            "hp_max": hp_i,
            "hp_atual": hp_i,
            "atributos": atrs_i,
            "des": des_i,
            "iniciativa_dado": dado,
            "iniciativa_total": dado + des_i,
            "cooldowns": cds_i,
            "barra_turno": 0,
            "ativo": True
        })

    ranking = sorted(participantes, key=lambda x: (x["iniciativa_total"], x["des"], x["iniciativa_dado"]), reverse=True)

    partida["combate_ativo"] = {
        "rodada": 1,
        "fase": "principal",
        "tipo_turno_atual": "principal",
        "indice_turno": 0,
        "ranking": ranking,
        "fila_turno_extra": [],
        "cd_global_usado": False,
        "aguardando_escolha_extra": False,
        "logs": ["⚔️ Combate iniciado! Iniciativas ordenadas."]
    }
    salvar_partida()
    return jsonify({"ok": True})

@app.route("/api/combate/acao", methods=["POST"])
def api_combate_acao():
    comb = partida.get("combate_ativo")
    if not comb:
        return jsonify({"erro": "Nenhum combate ativo."}), 400

    dados = request.get_json(force=True, silent=True) or {}
    acao = dados.get("acao")
    c_atual = obter_combatente_atual()
    alerta_fim = None

    if acao == "escolher_extra":
        tipo_extra = dados.get("tipo", "principal")
        comb["tipo_turno_atual"] = tipo_extra
        comb["cd_global_usado"] = False
        comb["aguardando_escolha_extra"] = False
        reduzir_cds_comb(c_atual, filtro_tipo=tipo_extra)
        comb["logs"].append(f"🌟 TURNO EXTRA ({tipo_extra.upper()}) iniciado para {c_atual['nome']}! CDs reduzidos em 1.")

    elif acao == "usar_habilidade":
        if comb["cd_global_usado"]:
            return jsonify({"erro": "Regra 8.2: CD Global = 1 já foi usado neste turno!"}), 400
        h_nome = dados.get("habilidade")
        ficha = obter_ficha_comb(c_atual)
        cds = obter_cds_comb(c_atual)
        h_dados = ficha.get(h_nome)
        if not h_dados or cds.get(h_nome, 0) != 0:
            return jsonify({"erro": "Habilidade indisponível ou em recarga."}), 400

        if h_dados["cd_combate"]:
            cds[h_nome] = -1
            comb["logs"].append(f"🔥 {c_atual['nome']} ativou {h_nome}! (CD de Combate gasto)")
        else:
            cds[h_nome] = h_dados["cd"]
            comb["logs"].append(f"🔥 {c_atual['nome']} ativou {h_nome}! (Recarga: {h_dados['cd']} rodadas)")
        comb["cd_global_usado"] = True

    elif acao == "alterar_hp":
        alvo_id = dados.get("id")
        delta = int(dados.get("delta", 0))
        alvo = next((x for x in comb["ranking"] if x["id"] == alvo_id), None)
        if alvo:
            hp_max = alvo.get("hp_max", 999)
            alvo["hp_atual"] = max(0, min(hp_max, alvo.get("hp_atual", 0) + delta))
            if alvo["is_jogador"]:
                partida["jogadores"][alvo["jogador_idx"]]["hp_atual"] = alvo["hp_atual"]
            comb["logs"].append(f"🩸 {alvo['nome']}: HP {delta:+d} (Atual: {alvo['hp_atual']}/{hp_max}).")

    elif acao == "passar_turno":
        if comb["fase"] == "turno_extra":
            c_atual["barra_turno"] = 0
            if c_atual["is_jogador"]:
                partida["jogadores"][c_atual["jogador_idx"]]["barra_turno"] = 0
            comb["fila_turno_extra"].pop(0)
            alerta_fim = processar_fluxo_combate()
        else:
            comb["indice_turno"] += 1
            comb["cd_global_usado"] = False
            alerta_fim = processar_fluxo_combate()

    elif acao == "remover_combatente":
        c_atual["ativo"] = False
        comb["logs"].append(f"💀 {c_atual['nome']} caiu ou deixou o campo de batalha!")
        if comb["fase"] == "turno_extra":
            comb["fila_turno_extra"].pop(0)
        else:
            comb["indice_turno"] += 1
            comb["cd_global_usado"] = False
        alerta_fim = processar_fluxo_combate()

    elif acao == "encerrar_combate":
        limpar_cds_fim_combate()
        partida["combate_ativo"] = None
        alerta_fim = "🏁 Combate encerrado manualmente."

    salvar_partida()
    return jsonify({"ok": True, "alerta_fim": alerta_fim})

@app.route("/api/cadastro", methods=["POST"])
def api_cadastro():
    dados = request.get_json(force=True, silent=True) or {}
    tipo = dados.get("tipo")

    if tipo == "classe":
        nome = dados.get("nome", "").strip()
        if not nome:
            return jsonify({"erro": "Nome da classe obrigatório."}), 400
        banco["classes"][nome] = {
            "bonus_atributos": dados.get("bonus_atributos", {}),
            "habilidades": dados.get("habilidades", {})
        }
        msg = f"✅ Classe '{nome}' salva!"

    elif tipo == "inimigo":
        cat = dados.get("categoria", "comuns")
        nome = dados.get("nome", "").strip()
        if not nome:
            return jsonify({"erro": "Nome do inimigo obrigatório."}), 400
        atrs_ini = {
            "hp": int(dados.get("hp", 30)),
            "forca": int(dados.get("forca", 0)),
            "int": int(dados.get("int", 0)),
            "fe": int(dados.get("fe", 0)),
            "des": int(dados.get("des", 0)),
            "defesa": int(dados.get("defesa", 0))
        }
        banco["inimigos"][cat][nome] = {
            "atributos": atrs_ini,
            "des": atrs_ini["des"],
            "habilidades": dados.get("habilidades", {})
        }
        msg = f"✅ Inimigo '{nome}' salvo em {cat}!"

    elif tipo == "territorio":
        tid = str(dados.get("tid", "1"))
        nome = dados.get("nome", "").strip() or f"Território {tid}"
        regra = dados.get("regra", "").strip() or "Nenhuma regra especial."
        total = max(30, min(45, int(dados.get("total_casas", 30))))

        casas = banco["territorios"].get(tid, {}).get("casas", {})
        for c in range(1, total + 1):
            if str(c) not in casas:
                casas[str(c)] = "Terreno livre. Nada acontece."

        casa_num = str(dados.get("casa_num", "")).strip()
        casa_desc = dados.get("casa_desc", "").strip()
        if casa_num and casa_desc:
            casas[casa_num] = casa_desc

        banco["territorios"][tid] = {
            "nome": nome,
            "regra_entrada": regra,
            "total_casas": total,
            "casas": casas
        }
        msg = f"✅ Território {tid} ({nome}) salvo!"
    else:
        return jsonify({"erro": "Tipo inválido."}), 400

    salvar_banco()
    return jsonify({"ok": True, "mensagem": msg})


# ==============================================================================
# FRONTEND COMPLETO EM HTML / CSS / JS (SEM ALERT NATIVO BLOQUEANTE)
# ==============================================================================
HTML_TEMPLATE = r"""
<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Sombra & Intriga: O Domínio dos Reinos</title>
    <style>
        :root {
            --bg-abismo: #0a0908;
            --bg-pedra: #141210;
            --bg-elevado: #1f1b17;
            --borda-ouro: #6e5838;
            --ouro-brilho: #c8a365;
            --ouro-texto: #e6d5b8;
            --texto-cinza: #8c8275;
            --sangue-escuro: #5c1414;
            --sangue-vivo: #b82929;
            --estamina-verde: #2d5a36;
        }
        * { box-sizing: border-box; margin: 0; padding: 0; }
        body {
            background: radial-gradient(circle at 50% 25%, #1c1712 0%, #070605 90%);
            color: var(--ouro-texto);
            font-family: Georgia, 'Times New Roman', serif;
            min-height: 100vh;
            display: flex;
            flex-direction: column;
            user-select: auto;
        }
        h1, h2, h3, .cinzel { font-family: Georgia, serif; letter-spacing: 1px; }

        /* Notificação Toast (substitui alert() bloqueado em iframes) */
        #toastBox {
            position: fixed;
            top: 16px;
            right: 16px;
            z-index: 9999;
            display: flex;
            flex-direction: column;
            gap: 8px;
            max-width: 380px;
            pointer-events: none;
        }
        .toast-item {
            background: #1c1712;
            border: 1px solid var(--ouro-brilho);
            color: var(--ouro-texto);
            padding: 12px 16px;
            box-shadow: 0 6px 20px rgba(0,0,0,0.9);
            font-size: 0.95rem;
            pointer-events: auto;
        }
        .toast-erro {
            background: #2b0f0f;
            border-color: var(--sangue-vivo);
            color: #ffcdd2;
        }

        /* Botões e Inputs */
        button {
            background: var(--bg-elevado);
            color: var(--ouro-texto);
            border: 1px solid var(--borda-ouro);
            padding: 9px 15px;
            font-family: Georgia, serif;
            font-size: 0.85rem;
            cursor: pointer;
            position: relative;
            z-index: 2;
        }
        button:hover:not(:disabled) {
            background: #2e261e;
            color: var(--ouro-brilho);
            border-color: var(--ouro-brilho);
        }
        button:disabled { opacity: 0.4; cursor: not-allowed; }
        .btn-sangue { background: var(--sangue-escuro); color: var(--ouro-brilho); }
        .btn-sangue:hover:not(:disabled) { background: var(--sangue-vivo); color: #fff; }
        .btn-verde { background: var(--estamina-verde); color: #fff; }
        .btn-verde:hover:not(:disabled) { background: #3b7547; color: #fff; }
        .btn-mini { padding: 3px 8px; font-size: 0.75rem; font-family: monospace; }

        input, select {
            background: #0a0908;
            color: #e6d5b8;
            border: 1px solid var(--borda-ouro);
            padding: 7px 10px;
            font-family: sans-serif;
            font-size: 0.95rem;
            position: relative;
            z-index: 5;
            pointer-events: auto;
        }
        select option {
            background: #141210;
            color: #e6d5b8;
        }

        /* Painéis */
        .panel {
            background: var(--bg-pedra);
            border: 1px solid var(--borda-ouro);
            display: flex;
            flex-direction: column;
        }
        .panel-header {
            background: #1b1814;
            border-bottom: 1px solid var(--borda-ouro);
            padding: 10px 14px;
            font-size: 0.95rem;
            color: var(--ouro-brilho);
            font-weight: bold;
        }
        .panel-body { padding: 14px; flex: 1; overflow-y: auto; }

        /* Tela Inicial */
        #telaInicial {
            flex: 1; display: flex; flex-direction: column;
            align-items: center; justify-content: center; text-align: center; padding: 20px;
        }
        #telaInicial h1 { font-size: 2.8rem; color: var(--ouro-brilho); }
        #telaInicial p.sub { font-size: 1.1rem; color: var(--texto-cinza); letter-spacing: 4px; margin-bottom: 30px; }
        .menu-box {
            background: var(--bg-pedra); border: 1px solid var(--borda-ouro);
            padding: 30px 40px; display: flex; flex-direction: column; gap: 14px; width: 100%; max-width: 440px;
        }
        .menu-box button { width: 100%; padding: 13px; font-size: 0.95rem; }

        /* Top Bar */
        .topbar {
            background: var(--bg-pedra); border-bottom: 1px solid var(--borda-ouro);
            padding: 12px 20px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px;
        }
        .topbar-combate { background: #1a0c0c; border-bottom: 1px solid var(--sangue-vivo); }

        /* Grid 3 Colunas */
        .grid-3 {
            display: grid; grid-template-columns: 320px 1fr 340px; gap: 14px;
            padding: 14px; flex: 1;
        }
        @media (max-width: 1024px) { .grid-3 { grid-template-columns: 1fr; } }

        /* Cards */
        .card {
            background: #100e0c; border: 1px solid #382e20; padding: 10px; margin-bottom: 8px;
        }
        .card.ativo { background: #262019; border-color: var(--ouro-brilho); }
        .card.fora { opacity: 0.45; }

        /* Grade de Atributos */
        .attr-strip {
            display: grid; grid-template-columns: repeat(6, 1fr); gap: 3px;
            margin-top: 6px; text-align: center; font-family: monospace; font-size: 0.78rem;
        }
        .attr-pill {
            background: #080706; border: 1px solid #3a2f21; padding: 3px 2px; color: var(--ouro-texto);
        }
        .attr-pill span { display: block; color: var(--ouro-brilho); font-weight: bold; }

        /* Grid do Tabuleiro */
        .casas-grid {
            display: grid; grid-template-columns: repeat(9, 1fr); gap: 5px; margin: 14px 0;
        }
        .casa-cell {
            background: #0f0d0b; border: 1px solid #2b2318; color: #574e42;
            text-align: center; padding: 8px 0; font-size: 0.85rem; font-weight: bold;
        }
        .casa-cell.descoberta { background: #2b231a; color: var(--ouro-texto); border-color: #54432c; }
        .casa-cell.atual { background: var(--ouro-brilho); color: var(--bg-abismo); border-color: #fff; }

        .desc-box {
            background: var(--bg-abismo); border: 1px solid var(--borda-ouro);
            padding: 14px; font-size: 1.1rem; line-height: 1.5; margin-bottom: 14px;
        }

        /* Barra de Progresso */
        .bar-bg { background: #070605; border: 1px solid var(--borda-ouro); height: 14px; width: 100%; margin: 6px 0 14px; }
        .bar-fill { background: linear-gradient(90deg, #6e5838, var(--ouro-brilho)); height: 100%; transition: width 0.3s; }

        /* Rodapé Log */
        .footer-log {
            background: #070605; border-top: 1px solid var(--borda-ouro);
            padding: 10px 20px; font-family: monospace; color: var(--ouro-brilho); font-size: 0.95rem;
        }

        /* Modais */
        .modal-backdrop {
            position: fixed; inset: 0; background: rgba(0,0,0,0.88);
            display: none; align-items: center; justify-content: center; z-index: 1000; padding: 20px;
        }
        .modal-box {
            background: var(--bg-pedra); border: 1px solid var(--ouro-brilho);
            width: 100%; max-width: 740px; max-height: 90vh; display: flex; flex-direction: column;
            position: relative; z-index: 1001;
        }
        .modal-body { padding: 20px; overflow-y: auto; flex: 1; }
        .tabs { display: flex; border-bottom: 1px solid var(--borda-ouro); background: #1b1814; }
        .tab-btn { border: none; border-right: 1px solid var(--borda-ouro); background: transparent; padding: 10px 16px; }
        .tab-btn.active { background: var(--borda-ouro); color: var(--bg-abismo); font-weight: bold; }
        .hidden { display: none !important; }
    </style>
</head>
<body>

    <div id="toastBox"></div>

    <!-- 1. TELA INICIAL -->
    <div id="telaInicial">
        <h1>SOMBRA & INTRIGA</h1>
        <p class="sub">O DOMÍNIO DOS REINOS</p>
        <div class="menu-box">
            <button type="button" id="btnContinuar" class="btn-sangue hidden" onclick="entrarNaMesa()">🔥 CONTINUAR CRÔNICA SALVA</button>
            <button type="button" onclick="abrirModalNovaPartida()">⚔️ INICIAR NOVA PARTIDA (4 a 6 Jogadores)</button>
            <button type="button" onclick="abrirModalCadastro()">📜 GRIMÓRIO DE CADASTRO (Classes, Monstros, Mapas)</button>
        </div>
        <p id="resumoBanco" style="margin-top: 20px; color: var(--texto-cinza); font-family: monospace;"></p>
    </div>

    <!-- 2. TELA DE EXPLORAÇÃO -->
    <div id="telaExploracao" class="hidden" style="flex:1; display:flex; flex-direction:column;">
        <div class="topbar">
            <div>
                <span id="lblTurnoGlobal" class="cinzel" style="color:var(--ouro-brilho); font-size:1.2rem; font-weight:bold;">TURNO GLOBAL: 1</span>
                <span id="lblVezExploracao" style="margin-left: 18px; font-size: 1.15rem;"></span>
            </div>
            <div style="display:flex; gap:8px;">
                <button type="button" class="btn-verde" onclick="passarVezExploracao()">⏭️ PASSAR VEZ</button>
                <button type="button" onclick="abrirModalCadastro()">📜 Grimório</button>
                <button type="button" onclick="voltarInicio()">Menu Principal</button>
            </div>
        </div>

        <div class="grid-3">
            <!-- Esquerda: Grupo -->
            <div class="panel">
                <div class="panel-header">🛡️ VIAJANTES DO REINO</div>
                <div class="panel-body" id="listaGrupo"></div>
            </div>

            <!-- Centro: Tabuleiro -->
            <div class="panel">
                <div class="panel-header">🗺️ DOMÍNIO & EXPLORAÇÃO</div>
                <div class="panel-body">
                    <h2 id="lblTerritorioNome" style="color:var(--ouro-brilho); text-align:center;">Território 1</h2>
                    <p id="lblTerritorioRegra" style="color:var(--texto-cinza); font-style:italic; text-align:center; margin-top:4px;"></p>
                    <div id="gridCasas" class="casas-grid"></div>
                    <div id="boxDescCasa" class="desc-box"></div>
                    <div style="display:flex; gap:8px; align-items:center; justify-content:center; flex-wrap:wrap;">
                        <label>Passos:</label>
                        <input type="number" id="inputPassos" value="1" min="1" max="2" style="width:65px; text-align:center;">
                        <button type="button" class="btn-verde" onclick="moverJogador()">👣 AVANÇAR</button>
                        <select id="selAtributoTeste">
                            <option value="forca">FOR</option>
                            <option value="int">INT</option>
                            <option value="fe">FÉ</option>
                            <option value="des" selected>DES</option>
                            <option value="defesa">DEF</option>
                        </select>
                        <button type="button" onclick="rolarTesteAtributo()">🎲 Rolar 1d20</button>
                    </div>
                </div>
            </div>

            <!-- Direita: Ficha & Ações -->
            <div class="panel">
                <div class="panel-header">⚔️ FICHA & AÇÕES DE MESA</div>
                <div class="panel-body">
                    <button type="button" class="btn-sangue" style="width:100%; padding:12px; margin-bottom:10px;" onclick="abrirModalCombate()">🔥 INICIAR COMBATE</button>
                    <button type="button" style="width:100%; margin-bottom:12px;" onclick="abrirModalEvolucao()">⬆️ EVOLUIR NÍVEL / MONTARIA / ATRIBUTOS</button>

                    <div id="fichaAtributosAtual" style="margin-bottom:14px;"></div>

                    <div style="font-size:0.9rem; color:var(--texto-cinza);">Barra de Turno (100% = Turno Extra): <span id="lblBarraExp">0%</span></div>
                    <div class="bar-bg"><div id="fillBarraExp" class="bar-fill" style="width:0%"></div></div>

                    <h3 style="font-size:0.95rem; color:var(--ouro-brilho); margin-bottom:8px;">HABILIDADES DA CLASSE</h3>
                    <div id="listaHabsExploracao"></div>
                </div>
            </div>
        </div>

        <div class="footer-log" id="footerLog">📜 Crônica carregada.</div>
    </div>

    <!-- 3. TELA DE COMBATE -->
    <div id="telaCombate" class="hidden" style="flex:1; display:flex; flex-direction:column;">
        <div class="topbar topbar-combate">
            <div>
                <span id="lblRodadaComb" class="cinzel" style="color:var(--ouro-brilho); font-size:1.25rem; font-weight:bold;">RODADA 1</span>
                <span id="lblFaseComb" class="cinzel" style="margin-left:18px; color:#ff8a80; font-size:1.1rem;">✴️ TURNO PRINCIPAL</span>
            </div>
            <button type="button" class="btn-sangue" onclick="acaoCombate('encerrar_combate')">🏁 Encerrar Combate</button>
        </div>

        <div class="grid-3">
            <div class="panel">
                <div class="panel-header">🏆 ORDEM DE INICIATIVA & HP</div>
                <div class="panel-body" id="listaRankingComb"></div>
            </div>

            <div class="panel">
                <div class="panel-header">🔥 JANELA DE TURNO ATUAL</div>
                <div class="panel-body">
                    <h2 id="lblVezComb" style="color:var(--ouro-brilho); text-align:center;"></h2>
                    <div id="atributosCombatenteAtual" style="margin:8px 0;"></div>
                    <p id="lblCdGlobal" style="text-align:center; margin:6px 0 14px; font-weight:bold;"></p>

                    <div id="boxTurnoExtra" class="hidden" style="background:#291d12; border:1px solid var(--ouro-brilho); padding:15px; text-align:center; margin-bottom:15px;">
                        <h3 style="color:var(--ouro-brilho); margin-bottom:8px;">🌟 BARRA DE TURNO EM 100%!</h3>
                        <p style="margin-bottom:12px;">O Turno Extra é obrigatório agora e reseta a barra para 0%. Escolha o tipo:</p>
                        <button type="button" class="btn-sangue" onclick="acaoCombate('escolher_extra', {tipo:'principal'})">✴️ Turno Principal Extra</button>
                        <button type="button" onclick="acaoCombate('escolher_extra', {tipo:'secundaria'})" style="margin-left:8px;">✳️ Turno Secundário Extra</button>
                    </div>

                    <div id="boxPassivasComb" style="background:#1b1814; border:1px solid #4a3b26; padding:10px; margin-bottom:12px;"></div>
                    <div id="listaHabsComb"></div>

                    <div style="display:flex; justify-content:space-between; margin-top:18px; flex-wrap:wrap; gap:8px;">
                        <button type="button" class="btn-verde" onclick="acaoCombate('passar_turno')">⏭️ FINALIZAR TURNO (Passar Vez)</button>
                        <button type="button" class="btn-sangue" onclick="acaoCombate('remover_combatente')">💀 Remover Combatente (Derrotado/Fugiu)</button>
                    </div>
                </div>
            </div>

            <div class="panel">
                <div class="panel-header">📜 CRÔNICA DA BATALHA</div>
                <div class="panel-body" id="logCombate" style="font-family:monospace; font-size:0.9rem; line-height:1.5;"></div>
            </div>
        </div>
    </div>

    <!-- MODAL NOVA PARTIDA -->
    <div id="modalNovaPartida" class="modal-backdrop">
        <div class="modal-box" style="max-width:620px;">
            <div class="panel-header">⚔️ CONVOCAÇÃO PARA A MESA (4 A 6 JOGADORES)</div>
            <div class="modal-body">
                <label>Quantidade de Jogadores:</label>
                <select id="selQtdJogadores" onchange="renderizarInputsJogadores()" style="margin-left:8px;">
                    <option value="4" selected>4 Jogadores</option>
                    <option value="5">5 Jogadores</option>
                    <option value="6">6 Jogadores</option>
                </select>
                <div id="inputsJogadores" style="margin-top:15px;"></div>
                <div style="display:flex; justify-content:flex-end; gap:10px; margin-top:20px;">
                    <button type="button" onclick="fecharModal('modalNovaPartida')">Cancelar</button>
                    <button type="button" class="btn-sangue" onclick="confirmarNovaPartida()">🔥 ACENDER PRIMEIRA FOGUEIRA</button>
                </div>
            </div>
        </div>
    </div>

    <!-- MODAL EVOLUÇÃO -->
    <div id="modalEvolucao" class="modal-backdrop">
        <div class="modal-box" style="max-width:520px;">
            <div class="panel-header">⬆️ ASCENSÃO DO VIAJANTE</div>
            <div class="modal-body">
                <button type="button" style="width:100%; margin-bottom:14px;" onclick="evoluir('nivel')">⬆️ Subir +1 Nível</button>

                <div style="margin-bottom:14px;">
                    <label>Escolher Classe (Nível 2+):</label>
                    <div style="display:flex; gap:8px; margin-top:5px;">
                        <select id="selClasseEvolucao" style="flex:1;"></select>
                        <button type="button" class="btn-verde" onclick="evoluir('classe')">Atribuir</button>
                    </div>
                </div>

                <div style="margin-bottom:14px;">
                    <label>Montaria / Movimentação (2 a 6 casas):</label>
                    <div style="display:flex; gap:8px; margin-top:5px;">
                        <input type="number" id="inpMovEvolucao" min="2" max="6" value="2" style="flex:1;">
                        <button type="button" onclick="evoluir('montaria')">Salvar</button>
                    </div>
                </div>

                <div style="margin-bottom:14px; background:#1b1814; border:1px solid var(--borda-ouro); padding:10px;">
                    <label style="color:var(--ouro-brilho); font-weight:bold;">Editar os 6 Atributos & Vida Atual:</label>
                    <div style="display:grid; grid-template-columns: repeat(3, 1fr); gap:8px; margin-top:8px;">
                        <div>HP Máx:<br><input type="number" id="inpEvoHp" style="width:100%;"></div>
                        <div>HP Atual:<br><input type="number" id="inpEvoHpAtual" style="width:100%;"></div>
                        <div>Força (FOR):<br><input type="number" id="inpEvoFor" style="width:100%;"></div>
                        <div>Inteligência (INT):<br><input type="number" id="inpEvoInt" style="width:100%;"></div>
                        <div>Fé (FÉ):<br><input type="number" id="inpEvoFe" style="width:100%;"></div>
                        <div>Destreza (DES):<br><input type="number" id="inpEvoDes" style="width:100%;"></div>
                        <div>Defesa (DEF):<br><input type="number" id="inpEvoDef" style="width:100%;"></div>
                    </div>
                    <button type="button" class="btn-verde" style="width:100%; margin-top:10px;" onclick="evoluir('atributos')">Salvar Atributos</button>
                </div>

                <button type="button" style="width:100%; margin-top:6px;" onclick="fecharModal('modalEvolucao')">Fechar</button>
            </div>
        </div>
    </div>

    <!-- MODAL CONFIGURAR COMBATE -->
    <div id="modalCombate" class="modal-backdrop">
        <div class="modal-box">
            <div class="panel-header">⚔️ PREPARAÇÃO DE BATALHA</div>
            <div class="modal-body">
                <div style="display:grid; grid-template-columns:1fr 1fr; gap:15px;">
                    <div>
                        <h3 style="color:var(--ouro-brilho); margin-bottom:8px;">1. Viajantes no Combate</h3>
                        <div id="checkJogadoresComb"></div>
                    </div>
                    <div>
                        <h3 style="color:var(--ouro-brilho); margin-bottom:8px;">2. Cartas de Inimigos</h3>
                        <select id="selCatInimigo" onchange="atualizarSelectInimigos()" style="width:100%; margin-bottom:6px;">
                            <option value="comuns">Monstros Comuns</option>
                            <option value="chefes">Chefes</option>
                            <option value="boss_final">Boss Final</option>
                        </select>
                        <div style="display:flex; gap:6px; margin-bottom:8px;">
                            <select id="selNomeInimigo" style="flex:1;"></select>
                            <button type="button" onclick="adicionarInimigoLista()">+ Add</button>
                        </div>
                        <div id="listaInimigosEscolhidos" style="background:var(--bg-abismo); border:1px solid var(--borda-ouro); padding:8px; min-height:90px;"></div>
                    </div>
                </div>

                <div style="margin-top:15px; border-top:1px solid var(--borda-ouro); padding-top:12px;">
                    <label><input type="checkbox" id="chkIniciativaManual" onchange="renderizarInputsIniciativa()"> Digitar valores do 1d20 da mesa manualmente (desmarcado = rola automático)</label>
                    <div id="boxIniciativaManual" class="hidden" style="margin-top:10px; display:grid; grid-template-columns:1fr 1fr; gap:8px;"></div>
                </div>

                <div style="display:flex; justify-content:flex-end; gap:10px; margin-top:18px;">
                    <button type="button" onclick="fecharModal('modalCombate')">Cancelar</button>
                    <button type="button" class="btn-sangue" onclick="confirmarInicioCombate()">⚔️ SOAR TROMBETAS DE GUERRA</button>
                </div>
            </div>
        </div>
    </div>

    <!-- MODAL CADASTRO (GRIMÓRIO) -->
    <div id="modalCadastro" class="modal-backdrop">
        <div class="modal-box">
            <div class="panel-header" style="display:flex; justify-content:space-between; align-items:center;">
                <span>📜 GRIMÓRIO DO UNIVERSO — CADASTRO</span>
                <button type="button" onclick="fecharModal('modalCadastro')" style="padding:4px 10px;">X</button>
            </div>
            <div class="tabs">
                <button type="button" class="tab-btn active" onclick="mudarAbaCad('abaClasses', this)">🛡️ Classes</button>
                <button type="button" class="tab-btn" onclick="mudarAbaCad('abaInimigos', this)">👹 Inimigos</button>
                <button type="button" class="tab-btn" onclick="mudarAbaCad('abaTerritorios', this)">🗺️ Territórios (1-12)</button>
                <button type="button" class="tab-btn" onclick="mudarAbaCad('abaResumo', this)">📖 Consultar Banco</button>
            </div>
            <div class="modal-body">
                <!-- ABA CLASSES -->
                <div id="abaClasses" class="aba-cad">
                    <label>Nome da Classe:</label>
                    <input type="text" id="cadClasseNome" style="width:100%; margin:5px 0 12px;">
                    <div style="background:#1b1814; border:1px solid var(--borda-ouro); padding:10px; margin-bottom:10px;">
                        <h4 style="color:var(--ouro-brilho); margin-bottom:8px;">Adicionar Habilidade</h4>
                        <div style="display:grid; grid-template-columns:1fr 1fr; gap:8px; margin-bottom:8px;">
                            <input type="text" id="cHabNome" placeholder="Nome da habilidade">
                            <select id="cHabTipo">
                                <option value="principal">✴️ Principal</option>
                                <option value="secundaria">✳️ Secundária</option>
                                <option value="passiva">✡️ Passiva</option>
                            </select>
                        </div>
                        <div style="display:grid; grid-template-columns:1fr 1fr; gap:8px; margin-bottom:8px;">
                            <input type="number" id="cHabCd" value="0" min="0" max="10" placeholder="Cooldown (0-10)">
                            <select id="cHabExtra">
                                <option value="padrao">Cooldown Padrão / Vínculo Principal</option>
                                <option value="combate">CD de Combate (1x/batalha)</option>
                                <option value="vinculo_sec">Passiva: Vínculo Turno Secundário</option>
                            </select>
                        </div>
                        <input type="text" id="cHabDesc" placeholder="Descrição ou efeito da habilidade" style="width:100%; margin-bottom:8px;">
                        <button type="button" onclick="addHabTemp('classe')">+ Incluir Habilidade na Lista</button>
                    </div>
                    <div id="listaHabsTempClasse" style="margin-bottom:12px; font-family:monospace;"></div>
                    <button type="button" class="btn-verde" onclick="salvarCadastro('classe')">💾 SALVAR CLASSE</button>
                </div>

                <!-- ABA INIMIGOS -->
                <div id="abaInimigos" class="aba-cad hidden">
                    <div style="display:grid; grid-template-columns:1fr 2fr; gap:8px; margin-bottom:8px;">
                        <select id="cadIniCat">
                            <option value="comuns">Comuns</option>
                            <option value="chefes">Chefes</option>
                            <option value="boss_final">Boss Final</option>
                        </select>
                        <input type="text" id="cadIniNome" placeholder="Nome do Inimigo">
                    </div>

                    <div style="background:#100e0c; border:1px solid #4a3b26; padding:8px; margin-bottom:10px;">
                        <div style="font-size:0.85rem; color:var(--ouro-brilho); margin-bottom:6px;">📊 6 Atributos do Inimigo:</div>
                        <div style="display:grid; grid-template-columns: repeat(6, 1fr); gap:6px; text-align:center; font-size:0.8rem;">
                            <div>HP<br><input type="number" id="cadIniHp" value="30" style="width:100%; text-align:center;"></div>
                            <div>FOR<br><input type="number" id="cadIniFor" value="0" style="width:100%; text-align:center;"></div>
                            <div>INT<br><input type="number" id="cadIniInt" value="0" style="width:100%; text-align:center;"></div>
                            <div>FÉ<br><input type="number" id="cadIniFe" value="0" style="width:100%; text-align:center;"></div>
                            <div>DES<br><input type="number" id="cadIniDes" value="0" style="width:100%; text-align:center;"></div>
                            <div>DEF<br><input type="number" id="cadIniDef" value="0" style="width:100%; text-align:center;"></div>
                        </div>
                    </div>

                    <div style="background:#1b1814; border:1px solid var(--borda-ouro); padding:10px; margin-bottom:10px;">
                        <h4 style="color:var(--ouro-brilho); margin-bottom:8px;">Adicionar Habilidade do Inimigo</h4>
                        <div style="display:grid; grid-template-columns:1fr 1fr; gap:8px; margin-bottom:8px;">
                            <input type="text" id="iHabNome" placeholder="Nome da habilidade">
                            <select id="iHabTipo">
                                <option value="principal">✴️ Principal</option>
                                <option value="secundaria">✳️ Secundária</option>
                                <option value="passiva">✡️ Passiva</option>
                            </select>
                        </div>
                        <div style="display:grid; grid-template-columns:1fr 1fr; gap:8px; margin-bottom:8px;">
                            <input type="number" id="iHabCd" value="0" min="0" max="10">
                            <select id="iHabExtra">
                                <option value="padrao">Cooldown Padrão / Vínculo Principal</option>
                                <option value="combate">CD de Combate (1x/batalha)</option>
                                <option value="vinculo_sec">Passiva: Vínculo Turno Secundário</option>
                            </select>
                        </div>
                        <input type="text" id="iHabDesc" placeholder="Descrição curta" style="width:100%; margin-bottom:8px;">
                        <button type="button" onclick="addHabTemp('inimigo')">+ Incluir Habilidade</button>
                    </div>
                    <div id="listaHabsTempInimigo" style="margin-bottom:12px; font-family:monospace;"></div>
                    <button type="button" class="btn-verde" onclick="salvarCadastro('inimigo')">💾 SALVAR INIMIGO</button>
                </div>

                <!-- ABA TERRITÓRIOS -->
                <div id="abaTerritorios" class="aba-cad hidden">
                    <div style="display:grid; grid-template-columns:90px 1fr 110px; gap:8px; margin-bottom:8px;">
                        <input type="number" id="cadTerrId" min="1" max="12" value="1" title="Território 1 a 12">
                        <input type="text" id="cadTerrNome" placeholder="Nome do Território">
                        <input type="number" id="cadTerrTotal" min="30" max="45" value="30" title="Casas (30 a 45)">
                    </div>
                    <input type="text" id="cadTerrRegra" placeholder="Regra de entrada do território..." style="width:100%; margin-bottom:12px;">
                    <h4 style="color:var(--ouro-brilho); margin-bottom:6px;">Editar Descrição de Casa Específica (Opcional)</h4>
                    <div style="display:grid; grid-template-columns:90px 1fr; gap:8px; margin-bottom:14px;">
                        <input type="number" id="cadCasaNum" min="1" max="45" placeholder="Nº Casa">
                        <input type="text" id="cadCasaDesc" placeholder="Descrição do evento nesta casa...">
                    </div>
                    <button type="button" class="btn-verde" onclick="salvarCadastro('territorio')">💾 SALVAR TERRITÓRIO</button>
                </div>

                <!-- ABA RESUMO -->
                <div id="abaResumo" class="aba-cad hidden">
                    <pre id="txtResumoBanco" style="white-space:pre-wrap; font-family:monospace; color:var(--ouro-texto);"></pre>
                </div>
            </div>
        </div>
    </div>

    <script>
        let estadoGlobal = {
            banco: { classes: {}, inimigos: { comuns: {}, chefes: {}, boss_final: {} }, territorios: {} },
            partida: { ativa: false, turno_global: 1, indice_jogador_atual: 0, jogadores: [], combate_ativo: null }
        };
        let inimigosCombateTemp = [];
        let habsTempClasse = {};
        let habsTempInimigo = {};

        function notificar(mensagem, erro = false) {
            const box = document.getElementById('toastBox');
            const div = document.createElement('div');
            div.className = 'toast-item' + (erro ? ' toast-erro' : '');
            div.innerText = mensagem;
            box.appendChild(div);
            setTimeout(() => div.remove(), 4500);
        }

        function fmtMod(v) {
            const n = parseInt(v || 0);
            return n >= 0 ? `+${n}` : `${n}`;
        }

        function obterAtributosSeguros(entidade) {
            const a = entidade.atributos || {};
            const hpMax = entidade.hp_max !== undefined ? entidade.hp_max : (a.hp !== undefined ? a.hp : 20);
            const hpAtual = entidade.hp_atual !== undefined ? entidade.hp_atual : hpMax;
            return {
                hp: hpMax,
                hp_atual: hpAtual,
                forca: a.forca || 0,
                int: a.int || 0,
                fe: a.fe || 0,
                des: a.des !== undefined ? a.des : (entidade.des || 0),
                defesa: a.defesa || 0
            };
        }

        function renderizarGradeAtributos(entidade) {
            const a = obterAtributosSeguros(entidade);
            return `
                <div class="attr-strip">
                    <div class="attr-pill">HP<span>${a.hp_atual}/${a.hp}</span></div>
                    <div class="attr-pill">FOR<span>${fmtMod(a.forca)}</span></div>
                    <div class="attr-pill">INT<span>${fmtMod(a.int)}</span></div>
                    <div class="attr-pill">FÉ<span>${fmtMod(a.fe)}</span></div>
                    <div class="attr-pill">DES<span>${fmtMod(a.des)}</span></div>
                    <div class="attr-pill">DEF<span>${fmtMod(a.defesa)}</span></div>
                </div>
            `;
        }

        async function apiCall(endpoint, options = {}) {
            const base = window.location.pathname.endsWith('/')
                ? window.location.pathname
                : window.location.pathname + '/';
            const cleanEndpoint = endpoint.startsWith('/') ? endpoint.slice(1) : endpoint;
            const url = base + cleanEndpoint;

            const config = {
                credentials: 'same-origin',
                headers: { 'Content-Type': 'application/json' },
                ...options
            };
            const res = await fetch(url, config);
            if (!res.ok) {
                const errData = await res.json().catch(() => ({}));
                throw new Error(errData.erro || `Erro HTTP ${res.status}`);
            }
            return res.json();
        }

        async function carregarEstado() {
            try {
                estadoGlobal = await apiCall('api/estado');
                renderizarTudo();
            } catch (err) {
                console.error("Falha ao sincronizar com o servidor:", err);
                document.getElementById('resumoBanco').innerText = "⚠️ Abra o link da porta 5000 no navegador externo se os botões não responderem.";
            }
        }

        function renderizarTudo() {
            const { banco, partida } = estadoGlobal;
            const qtdC = Object.keys(banco.classes || {}).length;
            const qtdI = Object.values(banco.inimigos || {}).reduce((acc, obj) => acc + Object.keys(obj).length, 0);
            const qtdT = Object.keys(banco.territorios || {}).length;
            document.getElementById('resumoBanco').innerText = `Grimório: ${qtdC} Classes • ${qtdI} Inimigos • ${qtdT}/12 Territórios`;

            if (partida.ativa && partida.jogadores && partida.jogadores.length > 0) {
                document.getElementById('btnContinuar').classList.remove('hidden');
            }

            if (!document.getElementById('telaInicial').classList.contains('hidden')) return;

            if (partida.combate_ativo) {
                mostrarTela('telaCombate');
                renderizarCombate();
            } else {
                mostrarTela('telaExploracao');
                renderizarExploracao();
            }
        }

        function mostrarTela(id) {
            ['telaInicial', 'telaExploracao', 'telaCombate'].forEach(t => {
                document.getElementById(t).classList.add('hidden');
            });
            document.getElementById(id).classList.remove('hidden');
        }

        function entrarNaMesa() {
            if (estadoGlobal.partida.combate_ativo) {
                mostrarTela('telaCombate');
                renderizarCombate();
            } else {
                mostrarTela('telaExploracao');
                renderizarExploracao();
            }
        }

        function voltarInicio() {
            mostrarTela('telaInicial');
            renderizarTudo();
        }

        // --- EXPLORAÇÃO ---
        function renderizarExploracao() {
            const { banco, partida } = estadoGlobal;
            const idx = partida.indice_jogador_atual;
            const j = partida.jogadores[idx];

            document.getElementById('lblTurnoGlobal').innerText = `TURNO GLOBAL: ${partida.turno_global}`;
            document.getElementById('lblVezExploracao').innerText = `👉 VEZ DE: ${j.nome.toUpperCase()} (Nível ${j.nivel} • ${j.classe || 'Sem Classe'})`;
            document.getElementById('inputPassos').max = j.movimento_max;
            if (parseInt(document.getElementById('inputPassos').value) > j.movimento_max) {
                document.getElementById('inputPassos').value = j.movimento_max;
            }

            document.getElementById('fichaAtributosAtual').innerHTML = renderizarGradeAtributos(j);
            document.getElementById('lblBarraExp').innerText = `${j.barra_turno || 0}%`;
            document.getElementById('fillBarraExp').style.width = `${j.barra_turno || 0}%`;

            const divGrupo = document.getElementById('listaGrupo');
            divGrupo.innerHTML = partida.jogadores.map((jog, i) => `
                <div class="card ${i === idx ? 'ativo' : ''}">
                    <div class="cinzel" style="color:${i === idx ? 'var(--ouro-brilho)' : 'var(--ouro-texto)'}; font-weight:bold;">
                        ${i === idx ? '▶ ' : ''}${jog.nome}
                    </div>
                    <div style="font-size:0.88rem; color:var(--texto-cinza);">
                        Nv.${jog.nivel} • ${jog.classe || 'Aprendiz'} | T${jog.territorio_atual}-C${jog.casa_atual} | Mov:${jog.movimento_max}
                    </div>
                    ${renderizarGradeAtributos(jog)}
                </div>
            `).join('');

            const tId = String(j.territorio_atual);
            const terr = banco.territorios[tId] || {
                nome: `Território ${tId} (Não cadastrado)`,
                regra_entrada: "Cadastre este território no Grimório para definir regras e casas.",
                total_casas: 30,
                casas: {}
            };

            document.getElementById('lblTerritorioNome').innerText = `Território ${tId}: ${terr.nome}`;
            document.getElementById('lblTerritorioRegra').innerText = `Regra de Entrada: ${terr.regra_entrada}`;

            const descobertas = (j.casas_descobertas && j.casas_descobertas[tId]) || [];
            let gridHtml = '';
            for (let c = 1; c <= terr.total_casas; c++) {
                let cls = 'casa-cell';
                if (c === j.casa_atual) cls += ' atual';
                else if (descobertas.includes(c)) cls += ' descoberta';
                gridHtml += `<div class="${cls}">${c}</div>`;
            }
            document.getElementById('gridCasas').innerHTML = gridHtml;

            const descCasa = (terr.casas && terr.casas[String(j.casa_atual)]) || "Terreno livre. Nada acontece.";
            document.getElementById('boxDescCasa').innerHTML = `<strong>📍 Território ${tId} — Casa ${j.casa_atual}:</strong><br>${descCasa}`;

            const divHabs = document.getElementById('listaHabsExploracao');
            if (j.classe && banco.classes[j.classe]) {
                const habs = banco.classes[j.classe].habilidades;
                divHabs.innerHTML = Object.entries(habs).map(([nome, h]) => {
                    const simb = {principal:'✴️', secundaria:'✳️', passiva:'✡️'}[h.tipo];
                    const info = h.tipo === 'passiva' ? `Ativa no ${h.vinculo}` : (h.cd_combate ? '1x/batalha' : `CD ${h.cd}`);
                    return `<div class="card"><strong>${simb} ${nome}</strong> (${info})<br><span style="color:var(--texto-cinza); font-size:0.9rem;">${h.desc || ''}</span></div>`;
                }).join('');
            } else {
                divHabs.innerHTML = `<p style="color:var(--texto-cinza);">Nenhuma classe ativa. Alcance o Nível 2 em 'Evoluir'.</p>`;
            }
        }

        async function moverJogador() {
            try {
                const passos = document.getElementById('inputPassos').value;
                const data = await apiCall('api/mover', { method: 'POST', body: JSON.stringify({ passos }) });
                document.getElementById('footerLog').innerText = `📜 ${data.mensagem}`;
                if (data.alerta_territorio) notificar(data.alerta_territorio);
                await carregarEstado();
            } catch (e) { notificar(e.message, true); }
        }

        function rolarTesteAtributo() {
            const j = estadoGlobal.partida.jogadores[estadoGlobal.partida.indice_jogador_atual];
            const atrs = obterAtributosSeguros(j);
            const chave = document.getElementById('selAtributoTeste').value;
            const rotulos = { forca: 'FOR', int: 'INT', fe: 'FÉ', des: 'DES', defesa: 'DEF' };
            const mod = atrs[chave] || 0;
            const d20 = Math.floor(Math.random() * 20) + 1;
            const total = d20 + mod;
            const msg = `🎲 ${j.nome} rolou 1d20 (${d20}) + ${rotulos[chave]} (${fmtMod(mod)}) = ${total}!`;
            document.getElementById('footerLog').innerText = `📜 ${msg}`;
            notificar(msg);
        }

        async function passarVezExploracao() {
            try {
                const data = await apiCall('api/passar_vez', { method: 'POST' });
                document.getElementById('footerLog').innerText = `📜 ${data.mensagem}`;
                await carregarEstado();
            } catch (e) { notificar(e.message, true); }
        }

        // --- NOVA PARTIDA ---
        function abrirModalNovaPartida() {
            document.getElementById('modalNovaPartida').style.display = 'flex';
            renderizarInputsJogadores();
        }

        function renderizarInputsJogadores() {
            const qtd = parseInt(document.getElementById('selQtdJogadores').value);
            let html = '';
            for (let i = 1; i <= qtd; i++) {
                html += `
                    <div style="background:#1b1814; border:1px solid #4a3b26; padding:10px; margin-bottom:10px;">
                        <input type="text" id="jogNome_${i}" value="Viajante ${i}" style="width:100%; margin-bottom:8px;" placeholder="Nome do Jogador">
                        <div style="display:grid; grid-template-columns: repeat(6, 1fr); gap:6px; text-align:center; font-size:0.8rem;">
                            <div>HP<br><input type="number" id="jogHp_${i}" value="20" style="width:100%; text-align:center;"></div>
                            <div>FOR<br><input type="number" id="jogFor_${i}" value="0" style="width:100%; text-align:center;"></div>
                            <div>INT<br><input type="number" id="jogInt_${i}" value="0" style="width:100%; text-align:center;"></div>
                            <div>FÉ<br><input type="number" id="jogFe_${i}" value="0" style="width:100%; text-align:center;"></div>
                            <div>DES<br><input type="number" id="jogDes_${i}" value="0" style="width:100%; text-align:center;"></div>
                            <div>DEF<br><input type="number" id="jogDef_${i}" value="0" style="width:100%; text-align:center;"></div>
                        </div>
                    </div>
                `;
            }
            document.getElementById('inputsJogadores').innerHTML = html;
        }

        async function confirmarNovaPartida() {
            try {
                const qtd = parseInt(document.getElementById('selQtdJogadores').value);
                const jogadores = [];
                for (let i = 1; i <= qtd; i++) {
                    jogadores.push({
                        nome: document.getElementById(`jogNome_${i}`).value,
                        hp: document.getElementById(`jogHp_${i}`).value,
                        forca: document.getElementById(`jogFor_${i}`).value,
                        int: document.getElementById(`jogInt_${i}`).value,
                        fe: document.getElementById(`jogFe_${i}`).value,
                        des: document.getElementById(`jogDes_${i}`).value,
                        defesa: document.getElementById(`jogDef_${i}`).value
                    });
                }
                const data = await apiCall('api/nova_partida', { method: 'POST', body: JSON.stringify({ jogadores }) });
                fecharModal('modalNovaPartida');
                await carregarEstado();
                entrarNaMesa();
                if (data.alerta_territorio) notificar(data.alerta_territorio);
            } catch (e) { notificar(e.message, true); }
        }

        // --- EVOLUÇÃO ---
        function abrirModalEvolucao() {
            const j = estadoGlobal.partida.jogadores[estadoGlobal.partida.indice_jogador_atual];
            const a = obterAtributosSeguros(j);

            document.getElementById('inpMovEvolucao').value = j.movimento_max;
            document.getElementById('inpEvoHp').value = a.hp;
            document.getElementById('inpEvoHpAtual').value = a.hp_atual;
            document.getElementById('inpEvoFor').value = a.forca;
            document.getElementById('inpEvoInt').value = a.int;
            document.getElementById('inpEvoFe').value = a.fe;
            document.getElementById('inpEvoDes').value = a.des;
            document.getElementById('inpEvoDef').value = a.defesa;

            const sel = document.getElementById('selClasseEvolucao');
            const classes = Object.keys(estadoGlobal.banco.classes || {});
            sel.innerHTML = classes.length
                ? classes.map(c => `<option value="${c}">${c}</option>`).join('')
                : '<option value="">Nenhuma classe cadastrada</option>';

            document.getElementById('modalEvolucao').style.display = 'flex';
        }

        async function evoluir(acao) {
            try {
                const payload = { acao };
                if (acao === 'classe') payload.classe = document.getElementById('selClasseEvolucao').value;
                if (acao === 'montaria') payload.movimento_max = document.getElementById('inpMovEvolucao').value;
                if (acao === 'atributos') {
                    payload.hp = document.getElementById('inpEvoHp').value;
                    payload.hp_atual = document.getElementById('inpEvoHpAtual').value;
                    payload.forca = document.getElementById('inpEvoFor').value;
                    payload.int = document.getElementById('inpEvoInt').value;
                    payload.fe = document.getElementById('inpEvoFe').value;
                    payload.des = document.getElementById('inpEvoDes').value;
                    payload.defesa = document.getElementById('inpEvoDef').value;
                }

                const data = await apiCall('api/evoluir', { method: 'POST', body: JSON.stringify(payload) });
                document.getElementById('footerLog').innerText = `📜 ${data.mensagem}`;
                notificar(data.mensagem);
                fecharModal('modalEvolucao');
                await carregarEstado();
            } catch (e) { notificar(e.message, true); }
        }

        // --- CONFIGURAR COMBATE ---
        function abrirModalCombate() {
            inimigosCombateTemp = [];
            document.getElementById('listaInimigosEscolhidos').innerHTML = '';
            const idxAtual = estadoGlobal.partida.indice_jogador_atual;

            document.getElementById('checkJogadoresComb').innerHTML = estadoGlobal.partida.jogadores.map((j, i) => {
                const a = obterAtributosSeguros(j);
                return `
                    <label style="display:block; margin-bottom:6px; cursor:pointer;">
                        <input type="checkbox" class="chk-jog-comb" value="${i}" ${i === idxAtual ? 'checked' : ''} onchange="renderizarInputsIniciativa()">
                        ${j.nome} (HP ${a.hp_atual}/${a.hp} • DES ${fmtMod(a.des)})
                    </label>
                `;
            }).join('');

            atualizarSelectInimigos();
            renderizarInputsIniciativa();
            document.getElementById('modalCombate').style.display = 'flex';
        }

        function atualizarSelectInimigos() {
            const cat = document.getElementById('selCatInimigo').value;
            const nomes = Object.keys((estadoGlobal.banco.inimigos && estadoGlobal.banco.inimigos[cat]) || {});
            document.getElementById('selNomeInimigo').innerHTML = nomes.length
                ? nomes.map(n => `<option value="${n}">${n}</option>`).join('')
                : '<option value="">(Vazio - Cadastre no Grimório)</option>';
        }

        function adicionarInimigoLista() {
            const cat = document.getElementById('selCatInimigo').value;
            const nome = document.getElementById('selNomeInimigo').value;
            if (!nome) return;
            inimigosCombateTemp.push({ categoria: cat, nome });
            document.getElementById('listaInimigosEscolhidos').innerHTML = inimigosCombateTemp
                .map((item, i) => `<div>👹 ${item.nome} #${i+1} (${item.categoria})</div>`).join('');
            renderizarInputsIniciativa();
        }

        function renderizarInputsIniciativa() {
            const manual = document.getElementById('chkIniciativaManual').checked;
            const box = document.getElementById('boxIniciativaManual');
            if (!manual) {
                box.classList.add('hidden');
                return;
            }
            box.classList.remove('hidden');
            let html = '';
            document.querySelectorAll('.chk-jog-comb:checked').forEach(cb => {
                const idx = cb.value;
                const j = estadoGlobal.partida.jogadores[idx];
                html += `<div>${j.nome} (1d20): <input type="number" class="inp-inic-manual" data-id="J_${idx}" min="1" max="20" style="width:60px;"></div>`;
            });
            inimigosCombateTemp.forEach((ini, i) => {
                html += `<div>${ini.nome} #${i+1} (1d20): <input type="number" class="inp-inic-manual" data-id="I_${i+1}" min="1" max="20" style="width:60px;"></div>`;
            });
            box.innerHTML = html;
        }

        async function confirmarInicioCombate() {
            try {
                const jogadores = Array.from(document.querySelectorAll('.chk-jog-comb:checked')).map(cb => parseInt(cb.value));
                const dados_manuais = {};
                if (document.getElementById('chkIniciativaManual').checked) {
                    document.querySelectorAll('.inp-inic-manual').forEach(inp => {
                        dados_manuais[inp.dataset.id] = inp.value;
                    });
                }

                await apiCall('api/iniciar_combate', {
                    method: 'POST',
                    body: JSON.stringify({ jogadores, inimigos: inimigosCombateTemp, dados_manuais })
                });
                fecharModal('modalCombate');
                await carregarEstado();
            } catch (e) { notificar(e.message, true); }
        }

        // --- ARENA DE COMBATE ---
        function renderizarCombate() {
            const { partida } = estadoGlobal;
            const comb = partida.combate_ativo;
            const cAtual = estadoGlobal.combatente_atual;
            const ficha = estadoGlobal.ficha_atual || {};
            const cds = estadoGlobal.cds_atual || {};

            if (!comb || !cAtual) return;

            const tipoTurno = comb.tipo_turno_atual;
            const simb = tipoTurno === 'principal' ? '✴️' : '✳️';
            const nomeFase = tipoTurno === 'principal' ? 'TURNO PRINCIPAL' : 'TURNO SECUNDÁRIO';
            const extraTag = comb.fase === 'turno_extra' ? ' [🌟 TURNO EXTRA 100%]' : '';

            document.getElementById('lblRodadaComb').innerText = `RODADA ${comb.rodada}`;
            document.getElementById('lblFaseComb').innerText = `${simb} ${nomeFase}${extraTag}`;
            document.getElementById('lblVezComb').innerText = `👉 VEZ DE: ${cAtual.nome.toUpperCase()}`;
            document.getElementById('atributosCombatenteAtual').innerHTML = renderizarGradeAtributos(cAtual);

            const lblCd = document.getElementById('lblCdGlobal');
            if (comb.cd_global_usado) {
                lblCd.innerText = "🔒 CD GLOBAL USADO NESTE TURNO (1 habilidade/turno)";
                lblCd.style.color = "#e57373";
            } else {
                lblCd.innerText = "✅ CD GLOBAL LIVRE (Pode ativar 1 habilidade)";
                lblCd.style.color = "#81c784";
            }

            const boxExtra = document.getElementById('boxTurnoExtra');
            if (comb.fase === 'turno_extra' && comb.aguardando_escolha_extra) {
                boxExtra.classList.remove('hidden');
            } else {
                boxExtra.classList.add('hidden');
            }

            document.getElementById('listaRankingComb').innerHTML = comb.ranking.map((c, i) => `
                <div class="card ${c.id === cAtual.id ? 'ativo' : ''} ${!c.ativo ? 'fora' : ''}">
                    <div style="display:flex; justify-content:space-between; align-items:center;">
                        <span class="cinzel" style="font-weight:bold; color:${c.id === cAtual.id ? 'var(--ouro-brilho)' : 'var(--ouro-texto)'};">
                            ${i+1}º ${c.is_jogador ? '🛡️' : '👹'} ${c.nome} ${!c.ativo ? '[FORA]' : ''}
                        </span>
                        <div>
                            <button type="button" class="btn-mini btn-sangue" onclick="acaoCombate('alterar_hp', {id:'${c.id}', delta:-1})">-1 HP</button>
                            <button type="button" class="btn-mini btn-verde" onclick="acaoCombate('alterar_hp', {id:'${c.id}', delta:1})">+1 HP</button>
                        </div>
                    </div>
                    <div style="font-size:0.82rem; color:var(--texto-cinza); margin-top:3px;">
                        Inic: ${c.iniciativa_total} (d20:${c.iniciativa_dado}) | Barra Turno: ${c.barra_turno}%
                    </div>
                    ${renderizarGradeAtributos(c)}
                </div>
            `).join('');

            const passivas = Object.entries(ficha).filter(([_, d]) => d.tipo === 'passiva' && d.vinculo === tipoTurno);
            document.getElementById('boxPassivasComb').innerHTML = `
                <strong style="color:var(--ouro-brilho);">✡️ PASSIVAS ATIVAS (${simb}):</strong><br>
                ${passivas.length ? passivas.map(([n, d]) => `• <b>${n}</b>: ${d.desc}`).join('<br>') : '<span style="color:var(--texto-cinza);">Nenhuma passiva vinculada a esta janela.</span>'}
            `;

            const habsJanela = Object.entries(ficha).filter(([_, d]) => d.tipo === tipoTurno);
            document.getElementById('listaHabsComb').innerHTML = habsJanela.length ? habsJanela.map(([hNome, hDados]) => {
                const cdVal = cds[hNome] || 0;
                const podeUsar = (cdVal === 0) && (!comb.cd_global_usado) && (!comb.aguardando_escolha_extra);
                let status = cdVal === -1 ? '🚫 GASTA (CD de Combate)' : (cdVal > 0 ? `⏳ Recarga (${cdVal} rodadas)` : (comb.cd_global_usado ? '🔒 Bloqueada (CD Global)' : '✅ PRONTA'));
                return `
                    <div class="card" style="display:flex; justify-content:space-between; align-items:center;">
                        <div>
                            <strong style="color:${podeUsar ? 'var(--ouro-brilho)' : 'var(--texto-cinza)'};">${simb} ${hNome}</strong> — <span>${status}</span>
                            <div style="font-size:0.9rem; color:var(--texto-cinza);">${hDados.desc || ''}</div>
                        </div>
                        <button type="button" class="${podeUsar ? 'btn-sangue' : ''}" ${!podeUsar ? 'disabled' : ''} onclick="acaoCombate('usar_habilidade', {habilidade: '${hNome.replace(/'/g, "\\'")}'})">ATIVAR</button>
                    </div>
                `;
            }).join('') : `<p style="color:var(--texto-cinza); text-align:center; padding:20px;">Nenhuma habilidade cadastrada para ${nomeFase}.</p>`;

            const divLog = document.getElementById('logCombate');
            divLog.innerHTML = comb.logs.map(l => `<div style="margin-bottom:8px;">• ${l}</div>`).join('');
            divLog.scrollTop = divLog.scrollHeight;
        }

        async function acaoCombate(acao, extra = {}) {
            try {
                const data = await apiCall('api/combate/acao', { method: 'POST', body: JSON.stringify({ acao, ...extra }) });
                if (data.alerta_fim) notificar(data.alerta_fim);
                await carregarEstado();
            } catch (e) { notificar(e.message, true); }
        }

        // --- CADASTRO ---
        function abrirModalCadastro() {
            habsTempClasse = {};
            habsTempInimigo = {};
            document.getElementById('listaHabsTempClasse').innerHTML = '';
            document.getElementById('listaHabsTempInimigo').innerHTML = '';
            atualizarResumoBanco();
            document.getElementById('modalCadastro').style.display = 'flex';
        }

        function mudarAbaCad(abaId, btn) {
            document.querySelectorAll('.aba-cad').forEach(el => el.classList.add('hidden'));
            document.getElementById(abaId).classList.remove('hidden');
            document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            if (abaId === 'abaResumo') atualizarResumoBanco();
        }

        function addHabTemp(alvo) {
            const p = alvo === 'classe' ? 'c' : 'i';
            const nome = document.getElementById(`${p}HabNome`).value.trim();
            if (!nome) return notificar("Informe o nome da habilidade.", true);
            const tipo = document.getElementById(`${p}HabTipo`).value;
            const extra = document.getElementById(`${p}HabExtra`).value;
            const cdCombate = (extra === 'combate');
            const cd = cdCombate ? 999 : parseInt(document.getElementById(`${p}HabCd`).value || 0);
            const vinculo = tipo === 'passiva' ? (extra === 'vinculo_sec' ? 'secundaria' : 'principal') : null;
            const desc = document.getElementById(`${p}HabDesc`).value.trim();

            const obj = { tipo, cd, cd_combate: cdCombate, vinculo, desc };
            const destino = alvo === 'classe' ? habsTempClasse : habsTempInimigo;
            destino[nome] = obj;

            const divLista = document.getElementById(alvo === 'classe' ? 'listaHabsTempClasse' : 'listaHabsTempInimigo');
            divLista.innerHTML = Object.entries(destino).map(([n, d]) => `<div>• ${n} [${d.tipo}]</div>`).join('');
            document.getElementById(`${p}HabNome`).value = '';
            document.getElementById(`${p}HabDesc`).value = '';
        }

        async function salvarCadastro(tipo) {
            try {
                let payload = { tipo };
                if (tipo === 'classe') {
                    payload.nome = document.getElementById('cadClasseNome').value;
                    payload.habilidades = habsTempClasse;
                } else if (tipo === 'inimigo') {
                    payload.categoria = document.getElementById('cadIniCat').value;
                    payload.nome = document.getElementById('cadIniNome').value;
                    payload.hp = document.getElementById('cadIniHp').value;
                    payload.forca = document.getElementById('cadIniFor').value;
                    payload.int = document.getElementById('cadIniInt').value;
                    payload.fe = document.getElementById('cadIniFe').value;
                    payload.des = document.getElementById('cadIniDes').value;
                    payload.defesa = document.getElementById('cadIniDef').value;
                    payload.habilidades = habsTempInimigo;
                } else if (tipo === 'territorio') {
                    payload.tid = document.getElementById('cadTerrId').value;
                    payload.nome = document.getElementById('cadTerrNome').value;
                    payload.total_casas = document.getElementById('cadTerrTotal').value;
                    payload.regra = document.getElementById('cadTerrRegra').value;
                    payload.casa_num = document.getElementById('cadCasaNum').value;
                    payload.casa_desc = document.getElementById('cadCasaDesc').value;
                }

                const data = await apiCall('api/cadastro', { method: 'POST', body: JSON.stringify(payload) });
                notificar(data.mensagem);
                if (tipo === 'classe') { habsTempClasse = {}; document.getElementById('listaHabsTempClasse').innerHTML = ''; }
                if (tipo === 'inimigo') { habsTempInimigo = {}; document.getElementById('listaHabsTempInimigo').innerHTML = ''; }
                await carregarEstado();
            } catch (e) { notificar(e.message, true); }
        }

        function atualizarResumoBanco() {
            const { banco } = estadoGlobal;
            let txt = "=== CLASSES ===\n";
            for (const [c, d] of Object.entries(banco.classes || {})) {
                txt += `• ${c}: ${Object.keys(d.habilidades || {}).join(', ') || 'Sem habilidades'}\n`;
            }
            txt += "\n=== INIMIGOS ===\n";
            for (const [cat, lista] of Object.entries(banco.inimigos || {})) {
                txt += `[${cat.toUpperCase()}]:\n`;
                for (const [iniNome, iniDados] of Object.entries(lista)) {
                    const a = obterAtributosSeguros(iniDados);
                    txt += `  • ${iniNome} (HP:${a.hp} FOR:${fmtMod(a.forca)} INT:${fmtMod(a.int)} FÉ:${fmtMod(a.fe)} DES:${fmtMod(a.des)} DEF:${fmtMod(a.defesa)})\n`;
                }
            }
            txt += "\n=== TERRITÓRIOS ===\n";
            for (const [tid, t] of Object.entries(banco.territorios || {})) {
                txt += `• T${tid}: ${t.nome} (${t.total_casas} casas) | Regra: ${t.regra_entrada}\n`;
            }
            document.getElementById('txtResumoBanco').innerText = txt;
        }

        function fecharModal(id) {
            document.getElementById(id).style.display = 'none';
        }

        carregarEstado();
    </script>
</body>
</html>
"""

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True);
