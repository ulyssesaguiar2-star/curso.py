def soma (a,b):
    return a + b
def subtrai (a,b):
    return a - b
def multiplica (a,b):
    return a * b
def divide (a,b):
    if b != 0:
        return a / b
    else:
        return "Erro: divisão por zero não é permitida."
    def calculadora():
        print("Selecione a operação:")
        print("1. Soma")
        print("2. Subtração")
        print("3. Multiplicação")
        print("4. Divisão")
        
        escolha = input("Digite sua escolha (1/2/3/4): ")
        
        num1 = float(input("Digite o primeiro número: "))
        num2 = float(input("Digite o segundo número: "))
        
        if escolha == '1':
            print(num1, "+", num2, "=", soma(num1, num2))
        elif escolha == '2':
            print(num1, "-", num2, "=", subtrai(num1, num2))
        elif escolha == '3':
            print(num1, "*", num2, "=", multiplica(num1, num2))
        elif escolha == '4':
            print(num1, "/", num2, "=", divide(num1, num2))
        else:
            print("Opção inválida")
            