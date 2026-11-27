import json
import os

ARQUIVO_BANCO = "dados_jogo.json"
ARQUIVO_SAVE = "save_partida.json"

def carregar_json(caminho, padrao):
    if os.path.exists(caminho):
        with open(caminho, "r", encoding="utf-8") as f:
            return json.load(f)
    return padrao

def salvar_json(caminho, dados):
    with open(caminho, "w", encoding="utf-8") as f:
        json.dump(dados, f, indent=4, ensure_ascii=False)

banco_padrao = {
    "classes": {},
    "inimigos": {
        "comuns": {},
        "chefes": {},
        "boss_final": {}
    },
    "territorios": {}
}

partida_padrao = {
    "ativa": False,
    "turno_global": 1,
    "indice_jogador_atual": 0,
    "jogadores": [],
    "combate_ativo": None
}

# Estado compartilhado entre os módulos
banco = carregar_json(ARQUIVO_BANCO, banco_padrao)
partida = carregar_json(ARQUIVO_SAVE, partida_padrao)

def salvar_banco():
    salvar_json(ARQUIVO_BANCO, banco)

def salvar_partida():
    salvar_json(ARQUIVO_SAVE, partida)
