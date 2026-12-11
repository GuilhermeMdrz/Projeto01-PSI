import mysql.connector
from flask_login import UserMixin

def get_db_connection():
    return mysql.connector.connect(
        host="localhost",
        user="admin",          # Usuário criado no MySQL da VM
        password="123456",     # Senha do usuário MySQL
        database="meusistema"
    )

class Usuario(UserMixin):
    def __init__(self, id, nome, email, senha, curso, periodo):
        self.id = id
        self.nome = nome
        self.email = email
        self.senha = senha
        self.curso = curso
        self.periodo = periodo