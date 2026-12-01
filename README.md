<div align="center">

# 🐉 Sombra & Intriga: O Domínio dos Reinos

**Gerenciador de Partidas, Motor de Regras e VTT Web/Terminal para RPG de Tabuleiro**

![Python](https://img.shields.io/badge/Python-3.8+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-Web_Interface-000000?style=for-the-badge&logo=flask&logoColor=white)
![JSON](https://img.shields.io/badge/Persistência-JSON_AutoSave-c8a365?style=for-the-badge)
![Jogadores](https://img.shields.io/badge/Mesa-4_a_6_Jogadores-5c1414?style=for-the-badge)

*Automatize o controle de fichas, exploração de territórios, iniciativa, cooldowns de habilidades e a mecânica de barra de turno em tempo real — tanto pelo navegador quanto via terminal.*

</div>

---

## 📖 Sobre o Projeto

**Sombra & Intriga: O Domínio dos Reinos** é um sistema completo de apoio para mesas de RPG de tabuleiro desenvolvido em **Python**. O projeto oferece **duas interfaces integradas** que compartilham o mesmo banco de dados e arquivo de salvamento:

1. **Interface Web Visual (`interface.visual.py`):** Um painel completo em HTML/CSS/JS servido via **Flask**, com tema de fantasia sombria, tabuleiro interativo de casas descobertas, fichas visuais de atributos, notificações em tempo real e arena de combate completa.
2. **Interface via Terminal (`main.py`):** Modo clássico em linha de comando (CLI) leve e direto ao ponto, ideal para execução rápida sem dependências externas.

---

## ✨ Funcionalidades Principais

### 🛠️ Grimório & Cadastro Persistente (`dados_jogo.json`)
* **Classes (Nível 2+):** Cadastro de classes com bônus base de atributos e listas personalizadas de habilidades.
* **Sistema de Habilidades Categorizadas:**
  * ✴️ **Principal:** Executada exclusivamente na janela de *Turno Principal*.
  * ✳️ **Secundária:** Executada exclusivamente na janela de *Turno Secundário*.
  * ✡️ **Passiva:** Gatilho contínuo vinculado especificamente ao Turno Principal ou Secundário.
* **Bestiário Completo:** Cadastro de cartas divididas em **Monstros Comuns**, **Chefes de Território** e **Boss Final**, com suporte aos 6 atributos base.
* **Construtor de Mundo (Territórios 1 a 12):** Configuração de até 12 territórios, cada um contendo de **30 a 45 casas**, regras especiais de entrada e eventos individuais por casa.

### 🗺️ Exploração & Progressão de Mesa
* **Suporte para 4 a 6 Jogadores:** Criação rápida de grupo com os 6 atributos fundamentais: **Vida (`HP`)**, **Força (`FOR`)**, **Inteligência (`INT`)**, **Fé (`FÉ`)**, **Destreza (`DES`)** e **Defesa (`DEF`)**.
* **Movimentação & Névoa de Guerra:** Controle de passos (base de 2 casas, expansível até **6 casas** via montarias), transição automática entre territórios e registro visual das casas já descobertas por cada jogador.
* **Evolução & Testes:** Subida de nível, escolha de classe no Nível 2, ajuste dinâmico de atributos/HP e rolagem integrada de testes ($1\text{d}20 + \text{Atributo}$).

### ⚔️ Motor de Combate Tático
* **Iniciativa Flexível:** Cálculo automático de $1\text{d}20 + \text{DES}$ (com desempate por Destreza e dado puro) ou inserção manual dos dados rolados fisicamente na mesa.
* **Estrutura de Fases da Rodada:**
  1. ✴️ **Fase Principal:** Todos os combatentes ativos agem na ordem de iniciativa usando habilidades Principais.
  2. ✳️ **Fase Secundária:** Todos os combatentes ativos agem novamente usando habilidades Secundárias.
  3. 🌟 **Fase de Turno Extra:** Disparo automático para quem atingir $100\%$ na Barra de Turno.
* **Controle Rigoroso de Cooldowns:**
  * **CD Global:** Limite automático de **1 habilidade ativada por janela de turno**.
  * **Recarga por Rodada:** Cooldowns padrão de `0` a `10` rodadas decrementados automaticamente ao fim de cada rodada geral.
  * **CD de Combate:** Habilidades de uso único por batalha (`1x/batalha`), restauradas apenas ao encerrar o confronto.
* **Mecânica de Barra de Turno:** Ao final de cada Fase Secundária, todos os combatentes ativos recebem **$+5\%$** na Barra de Turno. Ao atingir **$100\%$**, o combatente ganha um **Turno Extra obrigatório** (Principal ou Secundário à escolha, reduzindo em 1 turno os CDs daquele tipo) e tem sua barra zerada.
* **Gestão de Dano e Cura:** Ajuste rápido de HP em tempo real com sincronização automática na ficha do jogador e remoção de combatentes derrotados.

### 💾 Salvamento Automático (`save_partida.json`)
* Toda ação executada na exploração ou no meio de uma batalha salva o estado instantaneamente. É possível fechar o servidor ou o terminal a qualquer momento e retomar a crônica exatamente do ponto onde parou.

---

## 📂 Estrutura do Projeto

```text
SOMBRA-INTRIGA-O-DOMINIO-DOS-REINOS/
│
├── interface.visual.py   # Servidor Flask + Interface Web completa (HTML/CSS/JS)
├── main.py               # Ponto de entrada para o modo Terminal (CLI)
├── dados.py              # Persistência em JSON e gerenciamento do estado global
├── cadastro.py           # Lógica e menus de cadastro de classes, monstros e mapas
├── exploracao.py         # Regras de tabuleiro, movimentação, evolução e testes
├── combate.py            # Motor de iniciativa, fases de turno, cooldowns e barra de turno
├── README.md             # Documentação do projeto
│
├── dados_jogo.json       # [Gerado automaticamente] Banco de dados do universo
└── save_partida.json     # [Gerado automaticamente] Save da partida em andamento
