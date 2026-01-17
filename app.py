from flask import Flask, render_template, request, redirect, session
import sqlite3

from flask import redirect

app = Flask(__name__)
app.secret_key = "segredo_fatima_lanches"

USUARIO = "fatimalanches"
SENHA = "fatima2008"

BANCO = "banco.db"

# =============================
# BANCO DE DADOS
# =============================
def conectar():
    return sqlite3.connect(BANCO)

def criar_tabela():
    with conectar() as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS pedidos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                telefone TEXT,
                nome TEXT,
                pedido TEXT,
                tipo_pedido TEXT,
                endereco TEXT,
                complemento TEXT,
                taxa TEXT,
                mesa TEXT,
                obs TEXT
            )
        """)

criar_tabela()

# =============================
# LOGIN
# =============================
@app.route("/login", methods=["GET", "POST"])
def login():
    erro = None
    if request.method == "POST":
        usuario = request.form.get("usuario")
        senha = request.form.get("senha")

        if usuario == USUARIO and senha == SENHA:
            session["logado"] = True
            return redirect("/menu")
        else:
            erro = "Usuário ou senha inválidos"

    return render_template("login.html", erro=erro)

# =============================
# MENU
# =============================
@app.route("/menu")
def menu():
    if not session.get("logado"):
        return redirect("/login")
    return render_template("menu.html")

# =============================
# CRIAR PEDIDOS
# =============================
@app.route("/pedidosfatima", methods=["GET", "POST"])
def pedidosfatimas():

    if not session.get("logado"):
        return redirect("/login")

    if request.method == "POST":
        tipo = request.form.get("tipo_pedido")
        if not tipo:
            return redirect("/pedidosfatima")

        telefone = request.form.get("telefone")
        nome = request.form.get("nome")
        pedido_txt = request.form.get("pedido")
        obs = request.form.get("obs")

        endereco = request.form.get("endereco")
        complemento = request.form.get("complemento")
        taxa = request.form.get("taxa")
        mesa = request.form.get("mesa")

        if tipo == "balcao":
            endereco = "BALCÃO"
            complemento = ""
            taxa = "0.00"
            mesa = ""

        elif tipo == "mesa":
            endereco = "MESA"
            complemento = ""
            taxa = "0.00"

        elif tipo == "entrega":
            mesa = ""

        with conectar() as con:
            con.execute("""
                INSERT INTO pedidos
                (telefone, nome, pedido, tipo_pedido, endereco, complemento, taxa, mesa, obs)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (telefone, nome, pedido_txt, tipo, endereco, complemento, taxa, mesa, obs))

        if tipo == "mesa" and mesa:
            return redirect(f"/pedidos/mesa/{mesa}")

        return redirect("/menu")

    return render_template("index.html")

# =============================
# LISTAR ENTREGA
# =============================
@app.route("/pedidos/entrega")
def pedidos_entrega():
    if not session.get("logado"):
        return redirect("/login")

    with conectar() as con:
        pedidos = con.execute(
            "SELECT * FROM pedidos WHERE tipo_pedido='entrega' ORDER BY id DESC"
        ).fetchall()

    return render_template("lista_pedidos.html", pedidos=pedidos, titulo="🚚 Pedidos de Entrega")

# =============================
# LISTAR BALCÃO
# =============================
@app.route("/pedidos/balcao")
def pedidos_balcao():
    if not session.get("logado"):
        return redirect("/login")

    with conectar() as con:
        pedidos = con.execute(
            "SELECT * FROM pedidos WHERE tipo_pedido='balcao' ORDER BY id DESC"
        ).fetchall()

    return render_template("lista_pedidos.html", pedidos=pedidos, titulo="🏪 Pedidos de Balcão")

# =============================
# LISTA DE MESAS
# =============================
@app.route("/pedidos/mesa")
def mesas():
    if not session.get("logado"):
        return redirect("/login")

    with conectar() as con:
        resultado = con.execute(
            "SELECT DISTINCT mesa FROM pedidos WHERE tipo_pedido='mesa' AND mesa != ''"
        ).fetchall()

    mesas_ocupadas = {int(r[0]) for r in resultado}

    return render_template("mesas.html", mesas_ocupadas=mesas_ocupadas)

# =============================
# PEDIDOS POR MESA
# =============================
@app.route("/pedidos/mesa/<int:numero>")
def pedidos_por_mesa(numero):
    if not session.get("logado"):
        return redirect("/login")

    with conectar() as con:
        pedidos = con.execute(
            "SELECT * FROM pedidos WHERE tipo_pedido='mesa' AND mesa=? ORDER BY id DESC",
            (str(numero),)
        ).fetchall()

    return render_template("lista_pedidos.html", pedidos=pedidos, titulo=f"🍽️ Mesa {numero}")

# =============================
# LIMPAR MESA
# =============================
@app.route("/limpar_mesa", methods=["POST"])
def limpar_mesa():
    if not session.get("logado"):
        return redirect("/login")

    mesa = request.form.get("mesa")

    with conectar() as con:
        con.execute(
            "DELETE FROM pedidos WHERE tipo_pedido='mesa' AND mesa=?",
            (mesa,)
        )

    return redirect(f"/pedidos/mesa/{mesa}")

# =============================
# EDITAR ENTREGA
# =============================
@app.route("/pedido/<int:pedido_id>/editar", methods=["GET", "POST"])
def editar_pedido(pedido_id):
    if not session.get("logado"):
        return redirect("/login")

    if request.method == "POST":
        telefone = request.form.get("telefone")
        nome = request.form.get("nome")
        pedido_txt = request.form.get("pedido")
        endereco = request.form.get("endereco")
        complemento = request.form.get("complemento")
        taxa = request.form.get("taxa")
        obs = request.form.get("obs")

        with conectar() as con:
            con.execute("""
                UPDATE pedidos
                SET telefone=?, nome=?, pedido=?, endereco=?, complemento=?, taxa=?, obs=?
                WHERE id=? AND tipo_pedido='entrega'
            """, (telefone, nome, pedido_txt, endereco, complemento, taxa, obs, pedido_id))

        return redirect("/pedidos/entrega")

    with conectar() as con:
        p = con.execute(
            "SELECT * FROM pedidos WHERE id=? AND tipo_pedido='entrega'",
            (pedido_id,)
        ).fetchone()

    if not p:
        return redirect("/pedidos/entrega")

    return render_template("editar_pedido.html", p=p)

# =============================
# IMPRIMIR ENTREGA (DETALHADO)
# =============================
@app.route("/pedido/<int:pedido_id>/imprimir")
def imprimir_pedido(pedido_id):
    if not session.get("logado"):
        return redirect("/login")

    with conectar() as con:
        p = con.execute(
            "SELECT * FROM pedidos WHERE id=? AND tipo_pedido='entrega'",
            (pedido_id,)
        ).fetchone()

    if not p:
        return redirect("/pedidos/entrega")

    return render_template("imprimir_pedido.html", p=p)

# =============================
# IMPRIMIR SIMPLES (BALCÃO / MESA)
# =============================
@app.route("/pedido/<int:pedido_id>/imprimir_simples")
def imprimir_pedido_simples(pedido_id):
    if not session.get("logado"):
        return redirect("/login")

    with conectar() as con:
        p = con.execute("SELECT * FROM pedidos WHERE id=?", (pedido_id,)).fetchone()

    if not p:
        return redirect("/menu")

    return render_template("imprimir_simples.html", p=p)

# =============================
# LOGOUT
# =============================
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")

@app.route("/")
def index():
    return redirect("/login")

if __name__ == "__main__":
    app.run()

