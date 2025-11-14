def salvar_tabela(tabela, csv_path="tabela.csv", json_path="tabela.json"):
    """Salva a tabela em disco; suporta pandas.DataFrame ou lista de dicionários."""
    try:
        import importlib
        pd = importlib.import_module("pandas")
    except Exception:
        pd = None

    try:
        if pd is not None and isinstance(tabela, pd.DataFrame):
            # salva em CSV e JSON para compatibilidade
            try:
                tabela.to_csv(csv_path, index=False)
            except Exception:
                pass
            try:
                tabela.to_json(json_path, orient="records", force_ascii=False)
            except Exception:
                pass
        elif isinstance(tabela, list):
            import json
            try:
                with open(json_path, "w", encoding="utf-8") as f:
                    json.dump(tabela, f, ensure_ascii=False, indent=2)
            except Exception:
                pass
        else:
            # fallback: tente métodos comuns ou grave uma representação
            try:
                if hasattr(tabela, "to_csv"):
                    tabela.to_csv(csv_path, index=False)
                elif hasattr(tabela, "to_json"):
                    tabela.to_json(json_path, orient="records", force_ascii=False)
                else:
                    with open("tabela.txt", "w", encoding="utf-8") as f:
                        f.write(repr(tabela))
            except Exception:
                pass
    except Exception:
        # se qualquer coisa falhar, não interrompa o fluxo principal
        return

def gerar_id(tabela):
    """Gera um novo id inteiro único com base na tabela (DataFrame ou lista de dicionários)."""
    try:
        import importlib
        pd = importlib.import_module("pandas")
    except Exception:
        pd = None

    # Para DataFrame do pandas: usa a coluna 'id' se existir
    if pd is not None and isinstance(tabela, pd.DataFrame):
        if 'id' in tabela.columns and not tabela.empty:
            try:
                ids = tabela['id'].dropna().astype(int).tolist()
                return int(max(ids)) + 1 if ids else 1
            except Exception:
                return 1
        return 1

    # Para lista de dicionários: extrai ids válidos
    if isinstance(tabela, list):
        try:
            ids = [
                int(item.get('id'))
                for item in tabela
                if isinstance(item, dict) and 'id' in item and str(item.get('id')).isdigit()
            ]
            return max(ids) + 1 if ids else 1
        except Exception:
            return 1

    # fallback
    return 1


def cadastrar_pessoa(tabela):
    """Faz o cadastro de uma nova pessoa com validacao."""
    # validacao do nome 
    while True:
        nome = input("nome do novo cadastro:").strip().title()
        if nome == "":
            print("O nome não pode ficar em branco!")
        elif nome.isdigit():
            print("O nome não pode conter apenas números!")
        else:
                             break

    # validando a idade
    while True:
        try:
            idade = int(input("idade do novo cadastro:"))
            if idade < 0:
                print("A idade não pode ser negativa.")
            else:
                break
        except ValueError:
            print("Por favor, insira um número válido para a idade.")

    # validacao do email
    while True:
        email = input("Email:").strip().lower()
        if "@" not in email or "." not in email:
            print("Por favor, insira um email válido.")
        else:
            break

    # novo registro
    try:
        novo_id = gerar_id(tabela)
    except NameError:
        novo_id = None

    novo_dado = {
        'id': novo_id,
        'nome': nome,
        'idade': idade,
        'email': email
    }
    # adiciona o novo registro na tabela (suporta pandas.DataFrame ou lista)
    try:
        import importlib
        pd = importlib.import_module("pandas")
        if pd is not None and isinstance(tabela, pd.DataFrame):
            tabela = pd.concat([tabela, pd.DataFrame([novo_dado])], ignore_index=True)
        elif isinstance(tabela, list):
            tabela.append(novo_dado)
        else:
            # tipo desconhecido: tente usar append se disponível
            try:
                tabela.append(novo_dado)
            except Exception:
                pass
    except Exception:
        # sem pandas: trate tabela como lista
        if isinstance(tabela, list):
            tabela.append(novo_dado)
            tabela.append(novo_dado)

    # salvar se a função existir
    try:
        salvar_tabela(tabela)
    except NameError:
        pass

    print(f"cadastro de {nome} com {idade} anos realizado com sucesso!")
    return tabela

