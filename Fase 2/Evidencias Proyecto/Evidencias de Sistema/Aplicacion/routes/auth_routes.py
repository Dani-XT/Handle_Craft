from datetime import datetime
from email.message import EmailMessage
import smtplib

from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from sqlalchemy.exc import SQLAlchemyError
from werkzeug.security import check_password_hash, generate_password_hash

from models import Role, Usuario, db

auth_bp=Blueprint("auth",__name__,url_prefix="/auth")

VERIFICACION_EMAIL_SALT="handlekraft-verificacion-email"
VERIFICACION_EMAIL_DURACION=3600
RECUPERACION_PASSWORD_SALT="handlekraft-recuperacion-password"
RECUPERACION_PASSWORD_DURACION=3600

def normalizar_email(email):
    return email.strip().lower() if email else ""

def normalizar_texto(texto):
    return texto.strip() if texto else ""

def obtener_serializador():
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"])

def generar_url_externa(endpoint,**valores):
    base_publica=normalizar_texto(current_app.config.get("PUBLIC_BASE_URL")).rstrip("/")
    if base_publica:
        ruta=url_for(endpoint,_external=False,**valores)
        return f"{base_publica}{ruta}"
    return url_for(endpoint,_external=True,**valores)

def generar_token_verificacion(email):
    return obtener_serializador().dumps(
        {"email":email,"proposito":"verificar_email"},
        salt=VERIFICACION_EMAIL_SALT
    )

def leer_token_verificacion(token):
    datos=obtener_serializador().loads(
        token,
        salt=VERIFICACION_EMAIL_SALT,
        max_age=VERIFICACION_EMAIL_DURACION
    )
    if datos.get("proposito")!="verificar_email":
        raise BadSignature("El propósito del token no es válido.")
    return datos

def generar_token_recuperacion(email):
    return obtener_serializador().dumps(
        {"email":email,"proposito":"recuperar_password"},
        salt=RECUPERACION_PASSWORD_SALT
    )

def leer_token_recuperacion(token):
    datos=obtener_serializador().loads(
        token,
        salt=RECUPERACION_PASSWORD_SALT,
        max_age=RECUPERACION_PASSWORD_DURACION
    )
    if datos.get("proposito")!="recuperar_password":
        raise BadSignature("El propósito del token no es válido.")
    return datos

def obtener_configuracion_correo():
    servidor=current_app.config.get("MAIL_SERVER")
    puerto=current_app.config.get("MAIL_PORT",587)
    usuario=current_app.config.get("MAIL_USERNAME")
    password=current_app.config.get("MAIL_PASSWORD")
    remitente=current_app.config.get("MAIL_DEFAULT_SENDER") or usuario
    usar_tls=current_app.config.get("MAIL_USE_TLS",True)

    if not servidor:
        raise RuntimeError("MAIL_SERVER no está configurado.")
    if not usuario:
        raise RuntimeError("MAIL_USERNAME no está configurado.")
    if not password:
        raise RuntimeError("MAIL_PASSWORD no está configurado.")
    if not remitente:
        raise RuntimeError("MAIL_DEFAULT_SENDER no está configurado.")

    return {
        "servidor":servidor,
        "puerto":int(puerto),
        "usuario":usuario,
        "password":password,
        "remitente":remitente,
        "usar_tls":bool(usar_tls)
    }

def enviar_mensaje_smtp(mensaje):
    configuracion=obtener_configuracion_correo()
    with smtplib.SMTP(
        configuracion["servidor"],
        configuracion["puerto"],
        timeout=30
    ) as servidor_smtp:
        servidor_smtp.ehlo()
        if configuracion["usar_tls"]:
            servidor_smtp.starttls()
            servidor_smtp.ehlo()
        servidor_smtp.login(
            configuracion["usuario"],
            configuracion["password"]
        )
        servidor_smtp.send_message(mensaje)

def enviar_correo(destinatario,asunto,texto,html=None):
    configuracion=obtener_configuracion_correo()
    mensaje=EmailMessage()
    mensaje["Subject"]=asunto
    mensaje["From"]=f"Handle Kraft <{configuracion['remitente']}>"
    mensaje["To"]=destinatario
    mensaje.set_content(texto)

    if html:
        mensaje.add_alternative(html,subtype="html")

    enviar_mensaje_smtp(mensaje)

def plantilla_correo(titulo,nombre,contenido,boton_texto=None,boton_url=None,nota=None):
    boton=""
    if boton_texto and boton_url:
        boton=f"""
        <div style="text-align:center;margin:30px 0">
            <a href="{boton_url}" style="display:inline-block;background:#a97747;color:#fff;padding:14px 24px;border-radius:6px;text-decoration:none;font-weight:700">
                {boton_texto}
            </a>
        </div>
        """

    nota_html=f'<p style="color:#777;font-size:14px">{nota}</p>' if nota else ""

    return f"""<!DOCTYPE html>
<html lang="es">
<body style="margin:0;background:#f8f6f3;font-family:Arial,sans-serif;color:#252525">
<div style="max-width:600px;margin:30px auto;background:#fff;padding:32px">
<div style="color:#a97747;font-size:22px;font-weight:800;letter-spacing:3px">HANDLE KRAFT</div>
<p style="color:#777;font-size:12px;text-transform:uppercase;letter-spacing:2px;margin-top:4px">Packaging</p>
<hr style="border:0;border-top:1px solid #e6e2dd;margin:24px 0">
<h2 style="color:#171717">{titulo}</h2>
<p>Hola {nombre},</p>
{contenido}
{boton}
{nota_html}
<hr style="border:0;border-top:1px solid #e6e2dd;margin:28px 0 18px">
<p style="color:#888;font-size:12px;margin:0">Handle Kraft · Packaging para tu marca</p>
</div>
</body>
</html>"""

def enviar_correo_verificacion(usuario):
    token=generar_token_verificacion(usuario.email)
    enlace=generar_url_externa("auth.verificar_correo",token=token)

    texto=f"""Hola {usuario.nombre}:

Gracias por registrarte en Handle Kraft.

Para activar tu cuenta debes confirmar tu correo electrónico:

{enlace}

Este enlace es válido durante 1 hora.

Si tú no creaste esta cuenta, puedes ignorar este mensaje.

Handle Kraft
"""

    html=plantilla_correo(
        "Confirma tu correo electrónico",
        usuario.nombre,
        """
        <p>Gracias por crear una cuenta en Handle Kraft.</p>
        <p>Para activar tu cuenta y poder iniciar sesión, debes confirmar que este correo electrónico te pertenece.</p>
        """,
        "Confirmar mi cuenta",
        enlace,
        "Este enlace tiene una duración de 1 hora. Si tú no creaste esta cuenta, puedes ignorar este mensaje."
    )

    enviar_correo(
        usuario.email,
        "Confirma tu cuenta de Handle Kraft",
        texto,
        html
    )

def enviar_correo_recuperacion(usuario):
    token=generar_token_recuperacion(usuario.email)
    enlace=generar_url_externa("auth.restablecer_password",token=token)

    texto=f"""Hola {usuario.nombre}:

Recibimos una solicitud para restablecer la contraseña de tu cuenta de Handle Kraft.

Puedes crear una nueva contraseña aquí:

{enlace}

Este enlace es válido durante 1 hora.

Si tú no solicitaste este cambio, puedes ignorar este mensaje. Tu contraseña actual seguirá funcionando.

Handle Kraft
"""

    html=plantilla_correo(
        "Restablece tu contraseña",
        usuario.nombre,
        "<p>Recibimos una solicitud para cambiar la contraseña de tu cuenta de Handle Kraft.</p>",
        "Crear nueva contraseña",
        enlace,
        "Este enlace tiene una duración de 1 hora. Si tú no solicitaste este cambio, puedes ignorar este mensaje."
    )

    enviar_correo(
        usuario.email,
        "Restablece tu contraseña de Handle Kraft",
        texto,
        html
    )

@auth_bp.route("/register",methods=["GET","POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("index"))

    if request.method=="POST":
        nombre=normalizar_texto(request.form.get("nombre"))
        email=normalizar_email(request.form.get("email"))
        password=request.form.get("password","")
        confirmar_password=request.form.get("confirmar_password",password)
        nombre_marca=normalizar_texto(request.form.get("nombre_marca"))
        telefono=normalizar_texto(request.form.get("telefono"))
        rut=normalizar_texto(request.form.get("rut"))
        recibe_ofertas=request.form.get("recibe_ofertas")=="on"

        if not nombre:
            flash("Debes ingresar tu nombre.","danger")
            return redirect(url_for("auth.register"))

        if not nombre_marca:
            flash(
                "Debes ingresar el nombre de tu marca o emprendimiento.",
                "danger"
            )
            return redirect(url_for("auth.register"))

        if not email:
            flash("Debes ingresar un correo electrónico.","danger")
            return redirect(url_for("auth.register"))

        if "@" not in email or "." not in email:
            flash("Debes ingresar un correo electrónico válido.","danger")
            return redirect(url_for("auth.register"))

        if not telefono:
            flash(
                "Debes ingresar un número de teléfono o WhatsApp.",
                "danger"
            )
            return redirect(url_for("auth.register"))

        if len(password)<8:
            flash(
                "La contraseña debe tener al menos 8 caracteres.",
                "danger"
            )
            return redirect(url_for("auth.register"))

        if len(password)>128:
            flash(
                "La contraseña no puede superar los 128 caracteres.",
                "danger"
            )
            return redirect(url_for("auth.register"))

        if password!=confirmar_password:
            flash("Las contraseñas no coinciden.","danger")
            return redirect(url_for("auth.register"))

        usuario_existente=Usuario.query.filter_by(email=email).first()

        if usuario_existente:
            if not usuario_existente.email_verificado:
                try:
                    enviar_correo_verificacion(usuario_existente)
                    flash(
                        "Ya existe una cuenta con ese correo, pero todavía no está verificada. Te enviamos un nuevo enlace de confirmación.",
                        "warning"
                    )
                except Exception:
                    current_app.logger.exception(
                        "No se pudo reenviar el correo de verificación."
                    )
                    flash(
                        "Ya existe una cuenta con ese correo, pero todavía no está verificada. No fue posible enviar el correo de confirmación en este momento.",
                        "warning"
                    )

                return redirect(url_for("auth.login"))

            flash(
                "Ya existe una cuenta registrada con ese correo.",
                "danger"
            )
            return redirect(url_for("auth.register"))

        nuevo_usuario=Usuario(
            nombre=nombre,
            nombre_marca=nombre_marca,
            email=email,
            telefono=telefono,
            rut=rut or None,
            password_hash=generate_password_hash(password),
            rol=Role.CLIENTE,
            recibe_ofertas=recibe_ofertas,
            activo=True,
            email_verificado=False,
            email_verificado_en=None
        )

        try:
            db.session.add(nuevo_usuario)
            db.session.commit()
        except SQLAlchemyError:
            db.session.rollback()
            flash(
                "No fue posible crear la cuenta. Inténtalo nuevamente.",
                "danger"
            )
            return redirect(url_for("auth.register"))

        try:
            enviar_correo_verificacion(nuevo_usuario)
        except Exception:
            current_app.logger.exception(
                "La cuenta fue creada, pero no se pudo enviar el correo de verificación."
            )
            flash(
                "Tu cuenta fue creada, pero no fue posible enviar el correo de verificación. Intenta iniciar sesión para solicitar un nuevo enlace.",
                "warning"
            )
            return redirect(url_for("auth.login"))

        flash(
            "Tu cuenta fue creada correctamente. Te enviamos un correo de confirmación. Debes verificarlo antes de iniciar sesión.",
            "success"
        )
        return redirect(url_for("auth.login"))

    return render_template("register.html")

@auth_bp.route("/verificar-correo/<token>",methods=["GET"])
def verificar_correo(token):
    try:
        datos=leer_token_verificacion(token)
    except SignatureExpired:
        flash(
            "El enlace de verificación venció. Intenta iniciar sesión para recibir un nuevo enlace.",
            "warning"
        )
        return redirect(url_for("auth.login"))
    except BadSignature:
        flash("El enlace de verificación no es válido.","danger")
        return redirect(url_for("auth.login"))

    email=normalizar_email(datos.get("email"))
    usuario=Usuario.query.filter_by(email=email).first()

    if not usuario:
        flash(
            "No encontramos una cuenta asociada a este enlace.",
            "danger"
        )
        return redirect(url_for("auth.register"))

    if usuario.email_verificado:
        flash(
            "Tu correo ya se encuentra verificado. Puedes iniciar sesión.",
            "info"
        )
        return redirect(url_for("auth.login"))

    usuario.email_verificado=True
    usuario.email_verificado_en=datetime.utcnow()

    try:
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        flash(
            "No fue posible verificar tu cuenta. Inténtalo nuevamente.",
            "danger"
        )
        return redirect(url_for("auth.login"))

    flash(
        "Tu correo fue verificado correctamente. Ya puedes iniciar sesión.",
        "success"
    )
    return redirect(url_for("auth.login"))

@auth_bp.route("/login",methods=["GET","POST"])
def login():
    if current_user.is_authenticated:
        if current_user.rol in {Role.ADMIN,Role.DESARROLLADOR}:
            return redirect(url_for("admin.panel_admin"))
        return redirect(url_for("index"))

    if request.method=="POST":
        email=normalizar_email(request.form.get("email"))
        password=request.form.get("password","")

        if not email or not password:
            flash("Debes ingresar tu correo y contraseña.","danger")
            return redirect(url_for("auth.login"))

        usuario=Usuario.query.filter_by(email=email).first()

        if not usuario or not check_password_hash(
            usuario.password_hash,
            password
        ):
            flash("Correo o contraseña incorrectos.","danger")
            return redirect(url_for("auth.login"))

        if not usuario.activo:
            flash(
                "Esta cuenta se encuentra deshabilitada. Comunícate con Handle Kraft.",
                "warning"
            )
            return redirect(url_for("auth.login"))

        if not usuario.email_verificado:
            try:
                enviar_correo_verificacion(usuario)
                flash(
                    "Tu correo todavía no ha sido verificado. Te enviamos un nuevo enlace de confirmación.",
                    "warning"
                )
            except Exception:
                current_app.logger.exception(
                    "No fue posible reenviar la verificación."
                )
                flash(
                    "Tu correo todavía no ha sido verificado y no fue posible enviar un nuevo enlace en este momento.",
                    "warning"
                )

            return redirect(url_for("auth.login"))

        recordar=request.form.get("recordar")=="on"
        login_user(usuario,remember=recordar)

        siguiente_pagina=request.args.get("next")

        if (
            siguiente_pagina
            and siguiente_pagina.startswith("/")
            and not siguiente_pagina.startswith("//")
        ):
            return redirect(siguiente_pagina)

        if usuario.rol in {Role.ADMIN,Role.DESARROLLADOR}:
            return redirect(url_for("admin.panel_admin"))

        return redirect(url_for("index"))

    return render_template("login.html")

@auth_bp.route("/recuperar-password",methods=["GET","POST"])
def recuperar_password():
    if current_user.is_authenticated:
        return redirect(url_for("index"))

    if request.method=="POST":
        email=normalizar_email(request.form.get("email"))

        if not email or "@" not in email or "." not in email:
            flash("Ingresa un correo electrónico válido.","danger")
            return redirect(url_for("auth.recuperar_password"))

        usuario=Usuario.query.filter_by(email=email).first()

        if usuario and usuario.activo:
            try:
                enviar_correo_recuperacion(usuario)
            except Exception:
                current_app.logger.exception(
                    "No se pudo enviar el correo de recuperación."
                )

        flash(
            "Si existe una cuenta activa asociada a ese correo, recibirás un enlace para restablecer tu contraseña. Revisa también la carpeta de spam.",
            "info"
        )
        return redirect(url_for("auth.login"))

    return render_template("recuperar_password.html")

@auth_bp.route("/restablecer-password/<token>",methods=["GET","POST"])
def restablecer_password(token):
    if current_user.is_authenticated:
        return redirect(url_for("index"))

    try:
        datos=leer_token_recuperacion(token)
    except SignatureExpired:
        flash(
            "El enlace de recuperación venció. Solicita uno nuevo.",
            "warning"
        )
        return redirect(url_for("auth.recuperar_password"))
    except BadSignature:
        flash("El enlace de recuperación no es válido.","danger")
        return redirect(url_for("auth.recuperar_password"))

    email=normalizar_email(datos.get("email"))
    usuario=Usuario.query.filter_by(email=email).first()

    if not usuario or not usuario.activo:
        flash("El enlace de recuperación no es válido.","danger")
        return redirect(url_for("auth.recuperar_password"))

    if request.method=="POST":
        password=request.form.get("password","")
        confirmar_password=request.form.get("confirmar_password","")

        if len(password)<8:
            flash(
                "La nueva contraseña debe tener al menos 8 caracteres.",
                "danger"
            )
            return render_template(
                "restablecer_password.html",
                token=token
            )

        if len(password)>128:
            flash(
                "La nueva contraseña no puede superar los 128 caracteres.",
                "danger"
            )
            return render_template(
                "restablecer_password.html",
                token=token
            )

        if password!=confirmar_password:
            flash("Las contraseñas no coinciden.","danger")
            return render_template(
                "restablecer_password.html",
                token=token
            )

        usuario.password_hash=generate_password_hash(password)

        try:
            db.session.commit()
        except SQLAlchemyError:
            db.session.rollback()
            flash(
                "No fue posible actualizar la contraseña. Inténtalo nuevamente.",
                "danger"
            )
            return render_template(
                "restablecer_password.html",
                token=token
            )

        flash(
            "Tu contraseña fue actualizada correctamente. Ya puedes iniciar sesión.",
            "success"
        )
        return redirect(url_for("auth.login"))

    return render_template(
        "restablecer_password.html",
        token=token
    )

@auth_bp.route("/perfil")
@login_required
def perfil():
    return render_template(
        "perfil.html",
        usuario=current_user
    )

@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash(
        "Tu sesión se cerró correctamente.",
        "success"
    )
    return redirect(url_for("auth.login"))