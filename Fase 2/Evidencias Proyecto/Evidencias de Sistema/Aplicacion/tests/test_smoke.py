from models import Producto, Usuario


def test_app_funciona(app):
    assert app.testing is True


def test_datos_iniciales(app):
    with app.app_context():
        assert Usuario.query.count() == 2
        assert Producto.query.count() == 1

        producto = Producto.query.filter_by(
            codigo="HK-TEST-001"
        ).first()

        assert producto is not None
        assert producto.nombre == "Bolsa Kraft de Prueba"


def test_inicio_carga(client):
    respuesta = client.get("/")

    assert respuesta.status_code == 200


def test_login_cliente(login_cliente):
    assert login_cliente.status_code == 200