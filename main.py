from dados import partida
from cadastro import menu_cadastro
from exploracao import iniciar_nova_partida, jogar_partida

def menu_principal():
    while True:
        print("\n" + "="*50)
        print("🐉 SISTEMA DE RPG DE TABULEIRO")
        print("="*50)
        print("1. Iniciar Nova Partida")
        if partida["ativa"]:
            print("2. Continuar Partida Salva")
        print("3. Menu de Cadastro (Classes, Inimigos, Territórios)")
        print("0. Sair")

        op = input("\nEscolha uma opção: ").strip()

        if op == "1":
            iniciar_nova_partida()
            jogar_partida()
        elif op == "2" and partida["ativa"]:
            jogar_partida()
        elif op == "3":
            menu_cadastro()
        elif op == "0":
            print("Até a próxima sessão!")
            break
        else:
            print("⚠️ Opção inválida.")

if __name__ == "__main__":
    menu_principal()
