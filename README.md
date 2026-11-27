# -SOMBRA-INTRIGA-O-DOM-NIO-DOS-REINOS

# 🐉 Sistema de RPG de Tabuleiro

Um gerenciador de partidas e motor de regras via terminal desenvolvido em Python para auxiliar mesas de RPG de tabuleiro. O sistema automatiza o cadastro de fichas, exploração de territórios, controle de iniciativa, cooldowns de habilidades e a mecânica de barra de turno.

---

## ✨ Funcionalidades Principais

* **🛠️ Cadastro Persistente (`dados_jogo.json`):** Criação e edição de Classes, Habilidades (✴️ Principal, ✳️ Secundária e ✡️ Passiva), Cartas de Inimigos (Comuns, Chefes e Boss Final) e até 12 Territórios com suas respectivas casas.
* **🗺️ Exploração e Tabuleiro:** Suporte para partidas de **4 a 6 jogadores**, controle de movimentação, progressão automática entre territórios, registro de casas descobertas e evolução de nível/montarias.
* **⚔️ Motor de Combate Automatizado:**
  * Rolagem de iniciativa ($1\text{d}20 + \text{DES}$) automática ou manual.
  * Gerenciamento de fases de turno (**Turno Principal** $\rightarrow$ **Turno Secundário** $\rightarrow$ **Turno Extra**).
  * Controle de **Cooldown Global** (limite de 1 habilidade por janela de turno), recargas por rodada e habilidades de uso único por batalha (`CD de Combate`).
  * **Barra de Turno:** Incremento de $+5\%$ ao fim de cada fase secundária, disparando um **Turno Extra obrigatório** ao atingir $100\%$.
* **💾 Salvamento Automático (`save_partida.json`):** Todas as ações são salvas em tempo real, permitindo fechar o programa no meio de uma exploração ou combate e retomar exatamente de onde parou.

---

## 📂 Estrutura do Projeto

O código foi modularizado por responsabilidade para facilitar a leitura e manutenção:

```text
meu_jogo/
├── main.py             # Ponto de entrada da aplicação e menu principal
├── dados.py            # Leitura/escrita de JSON e gerenciamento de estado global
├── cadastro.py         # Menus e lógica de criação de classes, monstros e mapas
├── combate.py          # Iniciativa, loop de batalha, cooldowns e barra de turno
├── exploracao.py       # Movimentação no tabuleiro, regras de entrada e evolução
├── dados_jogo.json     # (Gerado automaticamente) Banco de dados do universo
└── save_partida.json   # (Gerado automaticamente) Progresso da mesa atual
