import os
import sys
from datetime import datetime

PROJECT_ROOT=os.path.abspath(
    os.path.join(os.path.dirname(__file__),"..")
)

if PROJECT_ROOT not in sys.path:
    sys.path.insert(0,PROJECT_ROOT)

import pytest
from werkzeug.security import generate_password_hash

from app import create_app
from models import Categoria, Producto, Role, Usuario, db


@pytest.fixture()
def app():
    """
    Crea una aplicación exclusiva para pruebas.

    Utiliza una base SQLite temporal en memoria para no modificar
    la base PostgreSQL real de Handle Kraft.
    """

    app=create_app({
        "TESTING":True,
        "SQLALCHEMY_DATABASE_URI":"sqlite:///:memory:",
        "SQLALCHEMY_TRACK_MODIFICATIONS":False,
        "SECRET_KEY":"clave-pruebas-handlekraft",
        "WTF_CSRF_ENABLED":False,
    })

    with app.app_context():
        db.drop_all()
        db.create_all()

        categoria=Categoria(
            nombre="Bolsas Kraft",
            descripcion="Bolsas kraft para pruebas automatizadas.",
            activa=True,
        )

        db.session.add(categoria)
        db.session.flush()

        producto=Producto(
            codigo="HK-TEST-001",
            nombre="Bolsa Kraft de Prueba",
            descripcion="Producto utilizado exclusivamente en pruebas.",
            imagen_url="img/bolsa_kraft_test.jpg",
            categoria_id=categoria.id,
            personalizable=True,
            activo=True,
            destacado=False,
            marca="Handle Kraft",
            precio=500,
            stock=100,
        )

        cliente=Usuario(
            nombre="Cliente Test",
            nombre_marca="Marca Test",
            email="cliente@test.cl",
            telefono="+56911111111",
            rut=None,
            email_verificado=True,
            email_verificado_en=datetime.utcnow(),
            password_hash=generate_password_hash("12345678"),
            rol=Role.CLIENTE,
            recibe_ofertas=True,
            activo=True,
        )

        desarrollador=Usuario(
            nombre="Desarrollador Test",
            nombre_marca="Handle Kraft",
            email="desarrollador@test.cl",
            telefono="+56922222222",
            rut=None,
            email_verificado=True,
            email_verificado_en=datetime.utcnow(),
            password_hash=generate_password_hash("12345678"),
            rol=Role.DESARROLLADOR,
            recibe_ofertas=False,
            activo=True,
        )

        db.session.add_all([
            producto,
            cliente,
            desarrollador,
        ])

        db.session.commit()

        yield app

        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def login_cliente(client):
    return client.post(
        "/auth/login",
        data={
            "email":"cliente@test.cl",
            "password":"12345678",
        },
        follow_redirects=True,
    )


@pytest.fixture()
def login_desarrollador(client):
    return client.post(
        "/auth/login",
        data={
            "email":"desarrollador@test.cl",
            "password":"12345678",
        },
        follow_redirects=True,
    )