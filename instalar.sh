#!/bin/bash
set -e

PROJETO_DIR="/var/www/Projeto01-PSI"
REPO_URL="https://github.com/GuilhermeMdrz/Projeto01-PSI.git"
DB_USER="guilherme"
DB_PASS="05082008"
DB_NAME="meusistema"

echo "=== 1. Atualizando pacotes e instalando dependencias ==="
apt update
apt install -y git apache2 mysql-server python3-pip python3-flask python3-flask-login python3-werkzeug
pip3 install mysql-connector-python --break-system-packages

echo "=== 2. Baixando ou atualizando o projeto ==="
mkdir -p /var/www
if [ ! -d "$PROJETO_DIR" ]; then
    git clone "$REPO_URL" "$PROJETO_DIR"
else
    cd "$PROJETO_DIR" && git pull
fi
cd "$PROJETO_DIR"

echo "=== 3. Ajustando credenciais no db.py ==="
cat << 'EOF' > "$PROJETO_DIR/db.py"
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
EOF

echo "=== 4. Configurando MySQL e importando banco.sql ==="
systemctl start mysql

if [ -f /etc/mysql/debian.cnf ]; then
    MYSQL_CMD="mysql --defaults-file=/etc/mysql/debian.cnf"
else
    MYSQL_CMD="mysql -u root"
fi

$MYSQL_CMD -e "DROP USER IF EXISTS '$DB_USER'@'localhost';"
$MYSQL_CMD -e "CREATE USER '$DB_USER'@'localhost' IDENTIFIED BY '$DB_PASS';"
$MYSQL_CMD -e "GRANT ALL PRIVILEGES ON *.* TO '$DB_USER'@'localhost' WITH GRANT OPTION;"
$MYSQL_CMD -e "FLUSH PRIVILEGES;"

mysql -u "$DB_USER" -p"$DB_PASS" < "$PROJETO_DIR/banco.sql"

echo "=== 5. Criando servico em segundo plano para o Flask ==="
cat << EOF > /etc/systemd/system/meusistema.service
[Unit]
Description=Sistema de Estudos IFRN (Flask)
After=network.target mysql.service

[Service]
User=root
WorkingDirectory=$PROJETO_DIR
ExecStart=/usr/bin/python3 $PROJETO_DIR/app.py
Restart=always

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable meusistema
systemctl restart meusistema

echo "=== 6. Configurando Apache (www.meusistema.local) ==="
a2enmod proxy proxy_http

cat << 'EOF' > /etc/apache2/sites-available/meusistema.conf
<VirtualHost *:80>
    ServerName www.meusistema.local
    ServerAlias meusistema.local

    ProxyPreserveHost On
    ProxyPass / http://127.0.0.1:5000/
    ProxyPassReverse / http://127.0.0.1:5000/
</VirtualHost>
EOF

a2ensite meusistema.conf
systemctl restart apache2

if ! grep -q "www.meusistema.local" /etc/hosts; then
    echo "127.0.0.1   www.meusistema.local meusistema.local" >> /etc/hosts
fi

echo "====================================================="
echo "CONCLUIDO! Acesse http://www.meusistema.local"
echo "IP da VM para acessar pelo Windows: $(hostname -I)"
echo "====================================================="
