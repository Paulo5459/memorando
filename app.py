import flet as ft
import os
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

# --- CONFIGURAÇÃO DO BANCO DE DADOS ---
# O Railway injeta a Connection String do PostgreSQL na variável de ambiente DATABASE_URL.
# Se estiver rodando localmente e usando o PostgreSQL, defina essa variável ou use uma string local.
# Exemplo local (Mude para sua URL local): 
# DATABASE_URL = "postgresql://user:password@localhost:5432/database_name"
DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    print("ERRO: DATABASE_URL não definida. Use uma variável de ambiente ou configure uma string de conexão local.")
    # Fallback/Debug local (ajuste conforme necessário para testar localmente)
    # ft.app(target=main) não será chamado se DATABASE_URL for None

def inicializar_db():
    """Cria a tabela de memorandos se ela não existir."""
    if not DATABASE_URL:
        return None
        
    engine = create_engine(DATABASE_URL)
    
    # Criar a tabela se ela não existir
    create_table_sql = """
    CREATE TABLE IF NOT EXISTS memorandos_usados (
        numero INTEGER PRIMARY KEY
    );
    """
    try:
        with engine.connect() as connection:
            connection.execute(text(create_table_sql))
            connection.commit()
        return engine
    except Exception as e:
        print(f"Erro ao conectar ou inicializar o DB: {e}")
        return None

# Variável global para o motor do BD
DB_ENGINE = inicializar_db()

def carregar_usados_db():
    """Carrega os números de memorandos usados do banco de dados."""
    if not DB_ENGINE:
        return set()
        
    with Session(DB_ENGINE) as session:
        # Consulta para obter todos os números
        result = session.execute(text("SELECT numero FROM memorandos_usados"))
        # Converte a lista de tuplas em um conjunto de inteiros
        usados = {row[0] for row in result}
        return usados

def marcar_no_db(numero, usado):
    """Adiciona ou remove um número no banco de dados."""
    if not DB_ENGINE:
        return
        
    with Session(DB_ENGINE) as session:
        if usado:
            # Adiciona (INSERT)
            sql = text("INSERT INTO memorandos_usados (numero) VALUES (:num) ON CONFLICT (numero) DO NOTHING")
        else:
            # Remove (DELETE)
            sql = text("DELETE FROM memorandos_usados WHERE numero = :num")
            
        session.execute(sql, {"num": numero})
        session.commit()

# --- FUNÇÃO PRINCIPAL FLET ---
def main(page: ft.Page):
    if not DB_ENGINE:
        page.add(ft.Text("Erro Crítico: Falha na conexão com o banco de dados.", color=ft.Colors.RED, size=20))
        page.update()
        return

    page.title = "Controle de Memorandos"
    page.theme_mode = ft.ThemeMode.DARK
    page.window_maximized = True
    page.scroll = ft.ScrollMode.AUTO

    # Carrega os usados do banco de dados na inicialização
    usados = carregar_usados_db()

    def marcar_memorando(e):
        nonlocal usados # Permite alterar o conjunto 'usados' dentro da função

        numero = int(e.control.data)
        if numero not in usados:
            usados.add(numero)
            marcar_no_db(numero, usado=True)
            e.control.bgcolor = ft.Colors.RED
        else:
            usados.remove(numero)
            marcar_no_db(numero, usado=False)
            e.control.bgcolor = ft.Colors.BLUE_GREY_900
        
        page.update()

    grid = ft.GridView(
        expand=True,
        runs_count=0,
        max_extent=100,
        spacing=10,
        run_spacing=10,
        padding=20,
    )

    for numero in range(1, 201):
        cor = ft.Colors.RED if numero in usados else ft.Colors.BLUE_GREY_900
        bloco = ft.Container(
            content=ft.Text(str(numero), size=16, color=ft.Colors.WHITE),
            width=100,
            height=100,
            alignment=ft.alignment.center,
            bgcolor=cor,
            border_radius=12,
            on_click=marcar_memorando,
            data=numero
        )
        grid.controls.append(bloco)

    page.add(
        ft.Row(
            controls=[ft.Text("Número de Memorando", size=30)],
            alignment="center"
        ),
        grid
    )


# A aplicação só é iniciada se a conexão com o banco de dados for bem-sucedida.
if DB_ENGINE:
    ft.app(target=main)