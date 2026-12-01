from getpass import getpass

from sqlalchemy.exc import SQLAlchemyError
from werkzeug.security import generate_password_hash

from app import create_app
from models import Categoria, Role, Usuario, db


app = create_app()


def crear_usuario_desarrollador():
    print("\n=== Crear usuario desarrollador de Handle Kraft ===\n")

    nombre = input("Nombre completo: ").strip()
    email = input("Correo electrónico: ").strip().lower()
    nombre_marca = input(
        "Nombre de marca o empresa [Handle Kraft]: "
    ).strip() or "Handle Kraft"
    telefono = input("Teléfono o WhatsApp: ").strip()

    password = getpass("Contraseña: ")
    confirmar_password = getpass("Confirmar contraseña: ")

    if not nombre:
        print("Error: debes ingresar un nombre.")
        return

    if not email or "@" not in email:
        print("Error: debes ingresar un correo válido.")
        return

    if not telefono:
        print("Error: debes ingresar un teléfono.")
        return

    if len(password) < 8:
        print("Error: la contraseña debe tener al menos 8 caracteres.")
        return

    if password != confirmar_password:
        print("Error: las contraseñas no coinciden.")
        return

    usuario_existente = Usuario.query.filter_by(email=email).first()

    if usuario_existente:
        print("Error: ya existe un usuario con ese correo.")
        return

    desarrollador = Usuario(
        nombre=nombre,
        nombre_marca=nombre_marca,
        email=email,
        telefono=telefono,
        rut=None,
        password_hash=generate_password_hash(password),
        rol=Role.DESARROLLADOR,
        recibe_ofertas=False,
        activo=True,

        # Campos antiguos conservados temporalmente.
        es_ferretero=False,
        nombre_ferreteria=None,
        rut_empresa=None,
        telefono_empresa=None,
        direccion_empresa=None,
        ferrecreditos=0,
    )

    try:
        db.session.add(desarrollador)
        db.session.commit()

    except SQLAlchemyError as error:
        db.session.rollback()
        print(f"No fue posible crear el usuario: {error}")
        return

    print("\nUsuario desarrollador creado correctamente.")
    print(f"Correo: {desarrollador.email}")
    print("La contraseña no se mostrará por seguridad.")


def crear_categorias_iniciales():
    categorias = [
        {
            "nombre": "Bolsas Kraft",
            "descripcion": "Bolsas de papel kraft natural.",
        },
        {
            "nombre": "Bolsas Blancas",
            "descripcion": "Bolsas de papel de color blanco.",
        },
        {
            "nombre": "Bolsas Negras",
            "descripcion": "Bolsas de papel de color negro.",
        },
        {
            "nombre": "Bolsas de Colores",
            "descripcion": "Bolsas disponibles en otros colores.",
        },
    ]

    nuevas = 0

    for datos in categorias:
        existe = Categoria.query.filter_by(
            nombre=datos["nombre"]
        ).first()

        if existe:
            continue

        categoria = Categoria(
            nombre=datos["nombre"],
            descripcion=datos["descripcion"],
            activa=True,
        )

        db.session.add(categoria)
        nuevas += 1

    try:
        db.session.commit()

    except SQLAlchemyError as error:
        db.session.rollback()
        print(f"No fue posible crear las categorías: {error}")
        return

    print(f"Categorías nuevas creadas: {nuevas}")


def cambiar_password_admin():
    print("\n=== Cambiar contraseña de administrador/desarrollador ===\n")

    email = input(
        "Correo del administrador o desarrollador: "
    ).strip().lower()

    if not email:
        print("Error: debes ingresar un correo.")
        return

    usuario = Usuario.query.filter_by(
        email=email
    ).first()

    if not usuario:
        print("\nError: no existe un usuario con ese correo.")
        return

    if usuario.rol not in {
        Role.ADMIN,
        Role.DESARROLLADOR,
    }:
        print(
            "\nError: ese usuario no tiene rol "
            "de administrador o desarrollador."
        )
        return

    print("\nUsuario encontrado:")
    print(f"Nombre: {usuario.nombre}")
    print(f"Correo: {usuario.email}")
    print(f"Rol: {usuario.rol}")

    password = getpass(
        "\nNueva contraseña: "
    )

    confirmar_password = getpass(
        "Confirmar nueva contraseña: "
    )

    if len(password) < 8:
        print(
            "\nError: la contraseña debe tener "
            "al menos 8 caracteres."
        )
        return

    if password != confirmar_password:
        print("\nError: las contraseñas no coinciden.")
        return

    usuario.password_hash = generate_password_hash(
        password
    )

    try:
        db.session.commit()

    except SQLAlchemyError as error:
        db.session.rollback()
        print(
            f"\nNo fue posible cambiar la contraseña: {error}"
        )
        return

    print("\nContraseña actualizada correctamente.")
    print(f"Usuario: {usuario.email}")


def listar_administradores():
    print("\n=== Administradores y desarrolladores ===\n")

    usuarios = Usuario.query.filter(
        Usuario.rol.in_([
            Role.ADMIN,
            Role.DESARROLLADOR,
        ])
    ).order_by(
        Usuario.nombre.asc()
    ).all()

    if not usuarios:
        print(
            "No existen administradores o desarrolladores registrados."
        )
        return

    for usuario in usuarios:
        estado = (
            "Activo"
            if usuario.activo
            else "Deshabilitado"
        )

        print("------------------------------")
        print(f"Nombre: {usuario.nombre}")
        print(f"Correo: {usuario.email}")
        print(f"Rol: {usuario.rol}")
        print(f"Estado: {estado}")

    print("------------------------------")


def mostrar_menu():
    while True:
        print("\n=== Inicialización Handle Kraft ===")
        print("1. Crear usuario desarrollador")
        print("2. Crear categorías iniciales")
        print("3. Crear desarrollador y categorías")
        print("4. Listar administradores/desarrolladores")
        print("5. Cambiar contraseña de administrador/desarrollador")
        print("6. Salir")

        opcion = input(
            "\nSelecciona una opción: "
        ).strip()

        if opcion == "1":
            crear_usuario_desarrollador()

        elif opcion == "2":
            crear_categorias_iniciales()

        elif opcion == "3":
            crear_usuario_desarrollador()
            crear_categorias_iniciales()

        elif opcion == "4":
            listar_administradores()

        elif opcion == "5":
            cambiar_password_admin()

        elif opcion == "6":
            print("Proceso finalizado.")
            break

        else:
            print("Opción inválida.")


if __name__ == "__main__":
    with app.app_context():
        db.create_all()
        mostrar_menu()