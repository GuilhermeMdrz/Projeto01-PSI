import mysql.connector
from flask_login import UserMixin

def get_db_connection():
    return mysql.connector.connect(
        host="localhost",
        user="guilherme",
        password="05082008",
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
