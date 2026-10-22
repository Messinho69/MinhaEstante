# -*- coding: utf-8 -*-
"""
Aplicação Principal — Minha Estante
Gerenciador de HQs, Livros e Séries

Ponto de entrada Flask com Application Factory pattern.
"""
import os
from flask import Flask, jsonify
from flask_login import LoginManager
from config import Config
from models import db
from models.usuario import Usuario

login_manager = LoginManager()


def create_app(config_class=Config):
    """Factory para criação e configuração da aplicação Flask."""
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Garantir existência da pasta instance
    os.makedirs(os.path.join(app.root_path, 'instance'), exist_ok=True)

    # Inicializar extensões
    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Por favor, faça login para acessar esta página.'
    login_manager.login_message_category = 'warning'

    @login_manager.user_loader
    def load_user(user_id):
        return Usuario.query.get(int(user_id))

    # Registrar Blueprints
    from routes.auth import auth_bp
    from routes.itens import itens_bp
    from routes.listas import listas_bp
    from services.catalogo import catalogo_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(itens_bp)
    app.register_blueprint(listas_bp)
    app.register_blueprint(catalogo_bp)

    # Endpoint de Monitoramento / Health Check
    @app.route('/health')
    def health_check():
        """Endpoint de saúde para monitoramento (ex: UptimeRobot)."""
        try:
            # Testa consulta simples no banco
            db.session.execute(db.text('SELECT 1'))
            db_status = 'ok'
        except Exception as e:
            db_status = f'erro: {str(e)}'

        status = 'healthy' if db_status == 'ok' else 'unhealthy'
        http_code = 200 if status == 'healthy' else 500

        return jsonify({
            'status': status,
            'database': db_status,
            'app': 'Minha Estante',
            'version': '1.0.0'
        }), http_code

    # Criar tabelas se não existirem
    with app.app_context():
        db.create_all()

    return app


if __name__ == '__main__':
    app = create_app()
    app.run(debug=True, host='0.0.0.0', port=5000)
