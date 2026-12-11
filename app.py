from flask import Flask, render_template, request, redirect, url_for, flash
from datetime import datetime
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from db import get_db_connection, Usuario
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = 'chave_secreta'

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

@login_manager.user_loader
def load_user(user_id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM usuarios WHERE id = %s", (int(user_id),))
    row = cursor.fetchone()
    cursor.close()
    conn.close()
    if row:
        return Usuario(row['id'], row['nome'], row['email'], row['senha'], row['curso'], row['periodo'])
    return None

@app.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/registro', methods=['GET', 'POST'])
def registro():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        curso = request.form.get('curso')
        periodo = request.form.get('periodo')
        
        if not username or not email or not password:
            flash('Preencha todos os campos!')
            return redirect(url_for('registro'))
        
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        # Verifica se o email já existe (SELECT)
        cursor.execute("SELECT id FROM usuarios WHERE email = %s", (email,))
        if cursor.fetchone():
            cursor.close()
            conn.close()
            flash("Esse email já foi registrado!")
            return redirect(url_for("registro"))

        # Insere o novo usuário (INSERT)
        senha_hash = generate_password_hash(password)
        cursor.execute(
            "INSERT INTO usuarios (nome, email, senha, curso, periodo) VALUES (%s, %s, %s, %s, %s)",
            (username, email, senha_hash, curso, periodo)
        )
        conn.commit()
        cursor.close()
        conn.close()

        flash("Registro realizado com sucesso!")
        return redirect(url_for("login"))
    return render_template("registro.html")

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM usuarios WHERE email = %s", (username,))
        row = cursor.fetchone()
        cursor.close()
        conn.close()

        if row and check_password_hash(row['senha'], password):
            usuario = Usuario(row['id'], row['nome'], row['email'], row['senha'], row['curso'], row['periodo'])
            login_user(usuario)
            flash('Seu login foi realizado com sucesso!')
            return redirect(url_for('dashboard'))

        flash('Email ou senha incorretos!')
        return redirect(url_for('login'))
    return render_template('login.html')

@app.route('/logout', methods=['POST'])
@login_required
def logout():
    logout_user()
    flash('Você saiu do sistema!')
    return redirect(url_for('login'))

@app.route('/dashboard')
@login_required
def dashboard():
    pesquisa = request.args.get('pesquisa', '').strip()
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    if pesquisa:
        termo = f"%{pesquisa}%"
        cursor.execute(
            """SELECT * FROM tarefas 
               WHERE usuario_id = %s AND concluida = FALSE 
               AND (titulo LIKE %s OR disciplina LIKE %s)""",
            (current_user.id, termo, termo)
        )
    else:
        cursor.execute(
            "SELECT * FROM tarefas WHERE usuario_id = %s AND concluida = FALSE",
            (current_user.id,)
        )

    tarefas = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('dashboard.html', user=current_user, tarefas=tarefas, pesquisa=pesquisa)

@app.route('/adicionar_tarefa', methods=['GET', 'POST'])
@login_required
def adicionar_tarefa():
    if request.method == 'POST':
        titulo = request.form.get('titulo')
        descricao = request.form.get('descricao')
        disciplina = request.form.get('disciplina')
        data_entrega = request.form.get('data_entrega') or None

        if not titulo or not descricao:
            flash('Preencha todos os campos da tarefa!')
            return redirect(url_for('adicionar_tarefa'))

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        # Verifica tarefa duplicada (SELECT)
        cursor.execute(
            "SELECT id FROM tarefas WHERE usuario_id = %s AND LOWER(titulo) = LOWER(%s)",
            (current_user.id, titulo)
        )
        if cursor.fetchone():
            cursor.close()
            conn.close()
            flash('Você já tem uma tarefa com esse título!')
            return redirect(url_for('adicionar_tarefa'))

        # Verifica e insere disciplina se não existir (SELECT + INSERT)
        cursor.execute(
            "SELECT id FROM disciplinas WHERE nome = %s AND usuario_id = %s",
            (disciplina, current_user.id)
        )
        if not cursor.fetchone():
            cursor.execute(
                "INSERT INTO disciplinas (nome, usuario_id) VALUES (%s, %s)",
                (disciplina, current_user.id)
            )

        # Insere a tarefa (INSERT)
        cursor.execute(
            """INSERT INTO tarefas (titulo, descricao, disciplina, data_entrega, concluida, usuario_id) 
               VALUES (%s, %s, %s, %s, FALSE, %s)""",
            (titulo, descricao, disciplina, data_entrega, current_user.id)
        )
        conn.commit()
        cursor.close()
        conn.close()

        flash('Sua tarefa foi adicionada com sucesso!')
        return redirect(url_for('dashboard'))
    return render_template('form_tarefa.html', user=current_user, curso=current_user.curso, periodo=current_user.periodo)

@app.route('/excluir/<int:id>')
@login_required
def excluir(id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM tarefas WHERE id = %s AND usuario_id = %s", (id, current_user.id))
    afetadas = cursor.rowcount
    conn.commit()
    cursor.close()
    conn.close()

    if afetadas > 0:
        flash('Sua tarefa foi excluída com sucesso!')
    else:
        flash('A tarefa não foi encontrada!')
    return redirect(url_for('dashboard'))

@app.route('/editar/<int:id>', methods=['GET', 'POST'])
@login_required
def editar(id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT * FROM tarefas WHERE id = %s AND usuario_id = %s", (id, current_user.id))
    tarefa = cursor.fetchone()

    if not tarefa:
        cursor.close()
        conn.close()
        flash('A tarefa não foi encontrada!')
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        titulo = request.form.get('titulo')
        descricao = request.form.get('descricao')
        disciplina = request.form.get('disciplina')
        data_entrega = request.form.get('data_entrega') or None

        cursor.execute(
            """UPDATE tarefas 
               SET titulo = %s, descricao = %s, disciplina = %s, data_entrega = %s 
               WHERE id = %s AND usuario_id = %s""",
            (titulo, descricao, disciplina, data_entrega, id, current_user.id)
        )
        conn.commit()
        cursor.close()
        conn.close()

        flash('Sua tarefa foi editada com sucesso!')
        return redirect(url_for('dashboard'))

    cursor.close()
    conn.close()
    return render_template('form_tarefa.html', user=current_user, tarefa=tarefa, id=id, curso=current_user.curso, periodo=current_user.periodo)

@app.route('/concluir/<int:id>')
@login_required
def concluir(id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE tarefas SET concluida = TRUE WHERE id = %s AND usuario_id = %s", (id, current_user.id))
    afetadas = cursor.rowcount
    conn.commit()
    cursor.close()
    conn.close()

    if afetadas > 0:
        flash('Tarefa marcada como concluída!')
    else:
        flash('Erro ao concluir tarefa!')
    return redirect(url_for('dashboard'))

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)