import os
import re
import uuid
from decimal import Decimal, ROUND_HALF_UP
from html import escape

from flask import Blueprint, abort, current_app, flash, redirect, render_template, render_template_string, request, session, url_for
from flask_login import current_user, login_required
from sqlalchemy.exc import SQLAlchemyError
from twilio.rest import Client
from werkzeug.utils import secure_filename

from models import EstadoPago, EstadoPedido, HistorialEstadoPedido, Pago, Pedido, PedidoItem, Personalizacion, TipoPago, TramoPrecio, VarianteProducto, db
from routes.auth_routes import enviar_correo, plantilla_correo

cart_bp=Blueprint("cart",__name__,url_prefix="/carrito")

def obtener_transaccion_webpay():
    try:
        from transbank.webpay.webpay_plus.transaction import Transaction
    except ImportError as error:
        raise RuntimeError("El SDK de Transbank no está instalado.") from error

    environment=str(current_app.config.get("TRANSBANK_ENVIRONMENT","integration")).strip().lower()
    commerce_code=str(current_app.config.get("TRANSBANK_COMMERCE_CODE","")).strip()
    api_key=str(current_app.config.get("TRANSBANK_API_KEY","")).strip()

    if not commerce_code or not api_key:
        raise RuntimeError("Faltan las credenciales de Transbank.")

    if environment=="integration":
        return Transaction.build_for_integration(commerce_code,api_key)

    if environment=="production":
        return Transaction.build_for_production(commerce_code,api_key)

    raise RuntimeError("TRANSBANK_ENVIRONMENT debe ser 'integration' o 'production'.")

def buy_order_webpay(pago):
    return f"HK{pago.pedido_id}P{pago.id}"

def session_id_webpay(pago):
    return f"HK-{pago.pedido_id}-{pago.id}-{pago.pedido.cliente_id}"

def formulario_redireccion_webpay(url,token):
    html="""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1.0">
<title>Redirigiendo a Webpay</title>
</head>
<body>
<form id="webpayForm" method="POST" action="{{ url }}">
<input type="hidden" name="token_ws" value="{{ token }}">
<noscript><button type="submit">Continuar a Webpay</button></noscript>
</form>
<script>document.getElementById("webpayForm").submit();</script>
</body>
</html>"""
    return render_template_string(html,url=url,token=token)

def crear_transaccion_webpay(pago):
    transaccion=obtener_transaccion_webpay()
    respuesta=transaccion.create(
        buy_order_webpay(pago),
        session_id_webpay(pago),
        int(pago.monto),
        url_for("cart.webpay_retorno",_external=True)
    )

    token=str(respuesta.get("token") or "").strip()
    url=str(respuesta.get("url") or "").strip()

    if not token or not url:
        raise RuntimeError("Transbank no devolvió una URL o token válidos.")

    pago.referencia_externa=token
    pago.estado=EstadoPago.PENDIENTE
    db.session.commit()
    return url,token

def buscar_pago_webpay_retorno(token="",buy_order=""):
    if token:
        pago=Pago.query.filter_by(
            metodo="webpay",
            referencia_externa=token
        ).first()

        if pago:
            return pago

    if buy_order:
        coincidencia=re.fullmatch(r"HK(\d+)P(\d+)",buy_order)

        if coincidencia:
            pedido_id,pago_id=map(int,coincidencia.groups())
            pago=db.session.get(Pago,pago_id)

            if pago and pago.pedido_id==pedido_id and pago.metodo=="webpay":
                return pago

    return None

def aplicar_pago_confirmado(pago,token):
    pedido=pago.pedido
    estado_anterior=pedido.estado

    pago.estado=EstadoPago.PAGADO
    pago.referencia_externa=token

    total_pagado=sum(
        (
            Decimal(str(item.monto))
            for item in pedido.pagos
            if item.estado==EstadoPago.PAGADO
        ),
        Decimal("0")
    )

    saldo_restante=dinero(
        Decimal(str(pedido.total_clp or 0))-total_pagado
    )

    if saldo_restante<0:
        saldo_restante=Decimal("0")

    pedido.saldo_pendiente=saldo_restante

    if pago.tipo==TipoPago.ABONO:
        nuevo_estado=EstadoPedido.ABONO_CONFIRMADO
    elif pago.tipo in {TipoPago.TOTAL,TipoPago.SALDO}:
        nuevo_estado=(
            EstadoPedido.PAGADO
            if saldo_restante<=0
            else EstadoPedido.SALDO_PENDIENTE
        )
    else:
        raise ValueError("El tipo de pago Webpay no es válido.")

    pedido.estado=nuevo_estado

    if estado_anterior!=nuevo_estado:
        db.session.add(
            HistorialEstadoPedido(
                pedido=pedido,
                usuario_id=pedido.cliente_id,
                estado_anterior=estado_anterior,
                estado_nuevo=nuevo_estado,
                comentario="Pago confirmado automáticamente mediante Webpay Plus."
            )
        )

    db.session.commit()

def formatear_clp(valor):
    try:
        monto=int(dinero(valor))
        return "$"+f"{monto:,}".replace(",",".")
    except (TypeError,ValueError,ArithmeticError):
        return "$0"

def obtener_nombre_cliente(usuario):
    nombre=getattr(usuario,"nombre","") or ""
    apellido=getattr(usuario,"apellido","") or ""
    nombre_completo=f"{nombre} {apellido}".strip()

    if nombre_completo:
        return nombre_completo

    email=getattr(usuario,"email","") or ""

    if email:
        return email

    return f"Cliente #{getattr(usuario,'id','-')}"

def texto_estado(valor):
    if hasattr(valor,"value"):
        valor=valor.value

    return str(valor).replace("_"," ").strip().title()

def nombre_metodo_pago(metodo):
    return {
        "webpay":"Webpay Plus",
        "transferencia":"Transferencia bancaria"
    }.get(str(metodo or "").lower(),texto_estado(metodo or "No informado"))

def nombre_transportista(transportista):
    return {
        "starken":"Starken",
        "chilexpress":"Chilexpress"
    }.get(str(transportista or "").lower(),texto_estado(transportista or "No informado"))

def construir_mensaje_nuevo_pedido(pedido,pago,items,checkout):
    cliente=pedido.cliente
    nombre_cliente=obtener_nombre_cliente(cliente)
    email_cliente=getattr(cliente,"email","") or "No disponible"
    metodo_pago=nombre_metodo_pago(checkout.get("metodo_pago"))
    tipo_entrega=(
        "Retiro en local"
        if checkout.get("tipo_entrega")=="retiro"
        else "Despacho por pagar"
        if checkout.get("tipo_entrega")=="despacho"
        else texto_estado(checkout.get("tipo_entrega") or "No informado")
    )
    personalizado="Sí" if pedido.personalizado else "No"

    lineas_productos=[]

    for item in items:
        producto=item["producto"]
        cantidad=item["cantidad"]
        detalle=" · Personalizado" if item["personalizado"] else ""
        lineas_productos.append(
            f"• {producto.nombre} · {cantidad} un.{detalle}"
        )

    productos_texto="\n".join(lineas_productos) or "• Sin detalle de productos"
    lineas_entrega=[f"Entrega: {tipo_entrega}"]

    if checkout.get("tipo_entrega")=="despacho":
        comuna=checkout.get("comuna") or ""
        region=checkout.get("region") or ""
        direccion=checkout.get("direccion") or ""
        transportista=nombre_transportista(
            checkout.get("transportista_envio")
        )

        destino=", ".join(
            valor
            for valor in [comuna,region]
            if valor
        )

        lineas_entrega.append(f"Transportista: {transportista}")
        lineas_entrega.append("Modalidad: Envío por pagar")

        if destino:
            lineas_entrega.append(f"Destino: {destino}")

        if direccion:
            lineas_entrega.append(f"Dirección: {direccion}")

    entrega_texto="\n".join(lineas_entrega)

    return (
        f"🛍️ *NUEVO PEDIDO HANDLE KRAFT*\n\n"
        f"Pedido: *{pedido.numero}*\n"
        f"Cliente: {nombre_cliente}\n"
        f"Correo: {email_cliente}\n"
        f"Estado: {texto_estado(pedido.estado)}\n"
        f"Personalizado: {personalizado}\n\n"
        f"💰 *Pago*\n"
        f"Método: {metodo_pago}\n"
        f"Total pedido: {formatear_clp(pedido.total_clp)}\n"
        f"Cobro actual: {formatear_clp(pago.monto)}\n"
        f"Saldo pendiente: {formatear_clp(pedido.saldo_pendiente)}\n\n"
        f"📦 *Productos*\n"
        f"{productos_texto}\n\n"
        f"🚚 *Entrega*\n"
        f"{entrega_texto}"
    )

def enviar_notificacion_nuevo_pedido_whatsapp(pedido,pago,items,checkout):
    account_sid=os.getenv("TWILIO_ACCOUNT_SID")
    auth_token=os.getenv("TWILIO_AUTH_TOKEN")
    whatsapp_from=os.getenv("TWILIO_WHATSAPP_FROM")
    whatsapp_to=os.getenv("HANDLEKRAFT_WHATSAPP_TO")
    content_sid=os.getenv("TWILIO_WHATSAPP_CONTENT_SID")

    faltantes=[
        nombre
        for nombre,valor in {
            "TWILIO_ACCOUNT_SID":account_sid,
            "TWILIO_AUTH_TOKEN":auth_token,
            "TWILIO_WHATSAPP_FROM":whatsapp_from,
            "HANDLEKRAFT_WHATSAPP_TO":whatsapp_to,
            "TWILIO_WHATSAPP_CONTENT_SID":content_sid
        }.items()
        if not valor
    ]

    if faltantes:
        current_app.logger.warning(
            "No se envió WhatsApp del pedido %s. Faltan variables: %s",
            pedido.numero,
            ", ".join(faltantes)
        )
        return False

    try:
        client=Client(account_sid,auth_token)
        respuesta=client.messages.create(
            to=whatsapp_to,
            from_=whatsapp_from,
            content_sid=content_sid
        )

        current_app.logger.info(
            "WhatsApp enviado correctamente. Pedido=%s SID=%s Estado=%s",
            pedido.numero,
            respuesta.sid,
            respuesta.status
        )
        return True

    except Exception:
        current_app.logger.exception(
            "No se pudo enviar el WhatsApp del nuevo pedido %s.",
            pedido.numero
        )
        return False

def enviar_correo_pedido_creado(pedido,pago,items):
    cliente=pedido.cliente

    if not cliente or not cliente.email:
        return False

    nombre=obtener_nombre_cliente(cliente)
    metodo=nombre_metodo_pago(pago.metodo)
    enlace=url_for(
        "cliente.detalle_pedido",
        pedido_id=pedido.id,
        _external=True
    )

    productos_texto=[]
    productos_html=[]

    for item in items:
        producto=item["producto"]
        cantidad=item["cantidad"]
        personalizado=" · Personalizado" if item["personalizado"] else ""

        productos_texto.append(
            f"- {producto.nombre}: {cantidad} unidades{personalizado}"
        )

        productos_html.append(
            "<li style='margin-bottom:7px'>"
            f"<strong>{escape(producto.nombre)}</strong> · "
            f"{cantidad} unidades"
            f"{' · Personalizado' if item['personalizado'] else ''}"
            "</li>"
        )

    if pedido.tipo_entrega=="despacho":
        transportista=nombre_transportista(pedido.transportista_envio)
        destino=", ".join(
            valor
            for valor in [pedido.comuna,pedido.region]
            if valor
        )
        entrega_texto=(
            f"Entrega: Despacho\n"
            f"Transportista: {transportista}\n"
            f"Modalidad: Envío por pagar\n"
            f"Destino: {destino or 'No informado'}\n"
            f"Dirección: {pedido.direccion or 'No informada'}"
        )
        entrega_html=(
            "<p><strong>Entrega:</strong> Despacho<br>"
            f"<strong>Transportista:</strong> {escape(transportista)}<br>"
            "<strong>Modalidad:</strong> Envío por pagar<br>"
            f"<strong>Destino:</strong> {escape(destino or 'No informado')}<br>"
            f"<strong>Dirección:</strong> {escape(pedido.direccion or 'No informada')}</p>"
            "<p style='color:#76502f'><strong>Importante:</strong> "
            "el valor del despacho no está incluido en el total de Handle Kraft "
            "y será pagado directamente al transportista.</p>"
        )
    else:
        entrega_texto="Entrega: Retiro en local"
        entrega_html="<p><strong>Entrega:</strong> Retiro en local</p>"

    if pedido.personalizado:
        detalle_pago_texto=(
            f"Abono inicial 10%: {formatear_clp(pago.monto)}\n"
            f"Saldo restante después del abono: {formatear_clp(pedido.saldo_pendiente)}"
        )

        detalle_pago_html=(
            "<p><strong>Abono inicial 10%:</strong> "
            f"{formatear_clp(pago.monto)}<br>"
            "<strong>Saldo restante después del abono:</strong> "
            f"{formatear_clp(pedido.saldo_pendiente)}</p>"
        )

        explicacion=(
            "Como tu pedido contiene personalización, primero debes completar "
            "el abono inicial. Después Handle Kraft preparará la propuesta de "
            "diseño para tu aprobación."
        )

    else:
        detalle_pago_texto=f"Monto a pagar: {formatear_clp(pago.monto)}"
        detalle_pago_html=(
            "<p><strong>Monto a pagar:</strong> "
            f"{formatear_clp(pago.monto)}</p>"
        )
        explicacion=(
            "Tu pedido fue registrado correctamente. "
            "Puedes revisar su estado desde tu cuenta."
        )

    estado_pago=(
        "Pendiente de pago"
        if pago.estado==EstadoPago.PENDIENTE
        else texto_estado(pago.estado)
    )

    texto=f"""Hola {nombre}:

Recibimos correctamente tu pedido {pedido.numero}.

Total del pedido: {formatear_clp(pedido.total_clp)}
Método de pago: {metodo}
Estado del pago: {estado_pago}
{detalle_pago_texto}

Productos:
{chr(10).join(productos_texto)}

{entrega_texto}

{explicacion}

Puedes revisar tu pedido aquí:
{enlace}

Handle Kraft
"""

    contenido=f"""
<p>Recibimos correctamente tu pedido <strong>{escape(pedido.numero)}</strong>.</p>
<div style="background:#f8f6f3;padding:18px;margin:20px 0">
<p style="margin-top:0"><strong>Total del pedido:</strong> {formatear_clp(pedido.total_clp)}</p>
<p><strong>Método de pago:</strong> {escape(metodo)}</p>
<p><strong>Estado del pago:</strong> {escape(estado_pago)}</p>
{detalle_pago_html}
</div>
<p><strong>Productos:</strong></p>
<ul style="padding-left:20px">
{''.join(productos_html)}
</ul>
{entrega_html}
<p>{escape(explicacion)}</p>
"""

    html=plantilla_correo(
        "Recibimos tu pedido",
        escape(nombre),
        contenido,
        "Ver mi pedido",
        enlace,
        "Conserva este correo como referencia de tu compra."
    )

    enviar_correo(
        cliente.email,
        f"Recibimos tu pedido {pedido.numero} | Handle Kraft",
        texto,
        html
    )

    return True

def enviar_correo_pago_webpay_confirmado(pedido,pago):
    cliente=pedido.cliente

    if not cliente or not cliente.email:
        return False

    nombre=obtener_nombre_cliente(cliente)
    enlace=url_for(
        "cliente.detalle_pedido",
        pedido_id=pedido.id,
        _external=True
    )

    if pago.tipo==TipoPago.ABONO:
        titulo="Abono confirmado"
        asunto=f"Abono confirmado para {pedido.numero} | Handle Kraft"
        descripcion=(
            "Tu abono inicial del 10% fue confirmado correctamente mediante Webpay Plus. "
            "Handle Kraft ya puede continuar con la preparación de tu propuesta de diseño."
        )
    elif pago.tipo==TipoPago.SALDO:
        titulo="Pago final confirmado"
        asunto=f"Pago final confirmado para {pedido.numero} | Handle Kraft"
        descripcion=(
            "Tu pago final fue confirmado correctamente mediante Webpay Plus. "
            "El saldo pendiente de tu pedido quedó en $0."
            if pedido.saldo_pendiente<=0
            else "Tu pago de saldo fue confirmado correctamente mediante Webpay Plus."
        )
    else:
        titulo="Pago confirmado"
        asunto=f"Pago confirmado para {pedido.numero} | Handle Kraft"
        descripcion="Tu pago total fue confirmado correctamente mediante Webpay Plus."

    texto=f"""Hola {nombre}:

{descripcion}

Pedido: {pedido.numero}
Pago confirmado: {formatear_clp(pago.monto)}
Total del pedido: {formatear_clp(pedido.total_clp)}
Saldo pendiente: {formatear_clp(pedido.saldo_pendiente)}
Método de pago: Webpay Plus

Puedes revisar tu pedido aquí:
{enlace}

Handle Kraft
"""

    contenido=f"""
<p>{escape(descripcion)}</p>
<div style="background:#f8f6f3;padding:18px;margin:20px 0">
<p style="margin-top:0"><strong>Pedido:</strong> {escape(pedido.numero)}</p>
<p><strong>Pago confirmado:</strong> {formatear_clp(pago.monto)}</p>
<p><strong>Total del pedido:</strong> {formatear_clp(pedido.total_clp)}</p>
<p><strong>Saldo pendiente:</strong> {formatear_clp(pedido.saldo_pendiente)}</p>
<p style="margin-bottom:0"><strong>Método de pago:</strong> Webpay Plus</p>
</div>
"""

    html=plantilla_correo(
        titulo,
        escape(nombre),
        contenido,
        "Ver mi pedido",
        enlace,
        "Gracias por comprar en Handle Kraft."
    )

    enviar_correo(
        cliente.email,
        asunto,
        texto,
        html
    )
    return True

EXTENSIONES_LOGO_PERMITIDAS={"png","jpg","jpeg","webp"}
TAMANO_MAXIMO_LOGO=5*1024*1024
CARPETA_LOGOS_RELATIVA=os.path.join("uploads","logos")

def obtener_carpeta_logos():
    static_folder=current_app.static_folder or os.path.join(
        current_app.root_path,
        "static"
    )

    carpeta=os.path.join(
        static_folder,
        CARPETA_LOGOS_RELATIVA
    )

    os.makedirs(carpeta,exist_ok=True)
    return carpeta

def detectar_tipo_imagen(archivo):
    posicion_original=archivo.stream.tell()
    archivo.stream.seek(0)
    cabecera=archivo.stream.read(12)
    archivo.stream.seek(posicion_original)

    if cabecera.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"

    if cabecera.startswith(b"\xff\xd8\xff"):
        return "jpeg"

    if (
        len(cabecera)>=12
        and cabecera[0:4]==b"RIFF"
        and cabecera[8:12]==b"WEBP"
    ):
        return "webp"

    return None

def validar_logo(archivo):
    if not archivo or not archivo.filename:
        return (
            False,
            "Debes subir el logo de tu negocio para solicitar un producto personalizado.",
            None
        )

    nombre_seguro=secure_filename(archivo.filename)

    if "." not in nombre_seguro:
        return False,"El archivo del logo no tiene una extensión válida.",None

    extension=nombre_seguro.rsplit(".",1)[1].lower()

    if extension not in EXTENSIONES_LOGO_PERMITIDAS:
        return False,"El logo debe estar en formato PNG, JPG, JPEG o WEBP.",None

    archivo.stream.seek(0,os.SEEK_END)
    tamano=archivo.stream.tell()
    archivo.stream.seek(0)

    if tamano<=0:
        return False,"El archivo del logo está vacío.",None

    if tamano>TAMANO_MAXIMO_LOGO:
        return False,"El logo no puede superar los 5 MB.",None

    tipo_real=detectar_tipo_imagen(archivo)

    if not tipo_real:
        return False,"El archivo seleccionado no corresponde a una imagen válida.",None

    if extension=="png" and tipo_real!="png":
        return False,"El contenido del archivo no coincide con su extensión PNG.",None

    if extension in {"jpg","jpeg"} and tipo_real!="jpeg":
        return False,"El contenido del archivo no coincide con su extensión JPG/JPEG.",None

    if extension=="webp" and tipo_real!="webp":
        return False,"El contenido del archivo no coincide con su extensión WEBP.",None

    return True,None,extension

def guardar_logo(archivo,extension):
    carpeta=obtener_carpeta_logos()
    nombre_archivo=f"usuario_{current_user.id}_{uuid.uuid4().hex}.{extension}"
    ruta_absoluta=os.path.join(carpeta,nombre_archivo)

    archivo.stream.seek(0)
    archivo.save(ruta_absoluta)

    return (
        CARPETA_LOGOS_RELATIVA.replace(os.sep,"/")
        + "/"
        + nombre_archivo
    )

def eliminar_logo_local(logo_url):
    if not logo_url:
        return

    prefijo_permitido=CARPETA_LOGOS_RELATIVA.replace(os.sep,"/")+"/"
    ruta_relativa=str(logo_url).replace("\\","/")

    if not ruta_relativa.startswith(prefijo_permitido):
        return

    static_folder=current_app.static_folder or os.path.join(
        current_app.root_path,
        "static"
    )

    ruta_absoluta=os.path.abspath(
        os.path.join(
            static_folder,
            *ruta_relativa.split("/")
        )
    )

    carpeta_permitida=os.path.abspath(
        obtener_carpeta_logos()
    )

    try:
        if os.path.commonpath(
            [carpeta_permitida,ruta_absoluta]
        )!=carpeta_permitida:
            return
    except ValueError:
        return

    if os.path.isfile(ruta_absoluta):
        try:
            os.remove(ruta_absoluta)
        except OSError:
            pass

def get_cart():
    return session.get("cart",{})

def save_cart(cart):
    session["cart"]=cart
    session.modified=True

def crear_clave_carrito(variante_id,personalizado,identificador=None):
    if personalizado:
        identificador=identificador or uuid.uuid4().hex[:12]
        return f"{variante_id}:1:{identificador}"

    return f"{variante_id}:0"

def interpretar_clave_carrito(clave):
    try:
        partes=clave.split(":")

        if len(partes)<2:
            return None,None

        return int(partes[0]),partes[1]=="1"
    except (ValueError,AttributeError):
        return None,None

def normalizar_valor_carrito(valor):
    if isinstance(valor,dict):
        cantidad=valor.get("cantidad",0)
        logo_url=valor.get("logo_url") or None
        observaciones=valor.get(
            "observaciones_personalizacion",
            ""
        ) or ""
    else:
        cantidad=valor
        logo_url=None
        observaciones=""

    return {
        "cantidad":cantidad,
        "logo_url":logo_url,
        "observaciones_personalizacion":str(observaciones)[:500]
    }

def dinero(valor):
    return Decimal(str(valor)).quantize(
        Decimal("1"),
        rounding=ROUND_HALF_UP
    )

def buscar_tramo_precio(variante,cantidad,personalizado):
    tramos=(
        TramoPrecio.query
        .filter_by(
            variante_id=variante.id,
            personalizado=personalizado,
            activo=True
        )
        .order_by(TramoPrecio.cantidad_desde.asc())
        .all()
    )

    for tramo in tramos:
        if cantidad<tramo.cantidad_desde:
            continue

        if tramo.cantidad_hasta is not None and cantidad>tramo.cantidad_hasta:
            continue

        return tramo

    return None

def validar_cantidad(variante,cantidad,personalizado):
    if cantidad<=0:
        return False,"La cantidad debe ser mayor a cero."

    minimo=(
        variante.cantidad_minima_con_logo
        if personalizado
        else variante.cantidad_minima_sin_logo
    )

    maximo=variante.cantidad_maxima

    if cantidad<minimo:
        if personalizado:
            return False,f"El mínimo para productos personalizados es de {minimo} unidades."

        return False,f"El mínimo de compra es de {minimo} unidades."

    if maximo and cantidad>maximo:
        return False,f"La cantidad máxima permitida es {maximo} unidades."

    if cantidad>variante.stock:
        return False,f"Solo hay {variante.stock} unidades disponibles de esta presentación."

    return True,None

def calcular_carrito():
    cart=get_cart()
    items=[]
    subtotal=Decimal("0")
    claves_invalidas=[]
    logos_invalidos=[]

    for clave,valor_guardado in cart.items():
        variante_id,personalizado=interpretar_clave_carrito(clave)
        datos_guardados=normalizar_valor_carrito(valor_guardado)
        logo_url=datos_guardados["logo_url"]
        observaciones=datos_guardados["observaciones_personalizacion"]

        if variante_id is None:
            claves_invalidas.append(clave)

            if logo_url:
                logos_invalidos.append(logo_url)

            continue

        variante=db.session.get(
            VarianteProducto,
            variante_id
        )

        if (
            not variante
            or not variante.activa
            or not variante.producto
            or not variante.producto.activo
        ):
            claves_invalidas.append(clave)

            if logo_url:
                logos_invalidos.append(logo_url)

            continue

        try:
            cantidad=int(datos_guardados["cantidad"])
        except (TypeError,ValueError):
            claves_invalidas.append(clave)

            if logo_url:
                logos_invalidos.append(logo_url)

            continue

        if personalizado and not logo_url:
            claves_invalidas.append(clave)
            continue

        valido,_=validar_cantidad(
            variante,
            cantidad,
            personalizado
        )

        if not valido:
            claves_invalidas.append(clave)

            if logo_url:
                logos_invalidos.append(logo_url)

            continue

        tramo=buscar_tramo_precio(
            variante,
            cantidad,
            personalizado
        )

        if not tramo:
            claves_invalidas.append(clave)

            if logo_url:
                logos_invalidos.append(logo_url)

            continue

        precio_unitario=dinero(tramo.precio_unitario)
        item_subtotal=dinero(precio_unitario*cantidad)
        subtotal+=item_subtotal

        items.append({
            "clave":clave,
            "producto":variante.producto,
            "variante":variante,
            "cantidad":cantidad,
            "personalizado":personalizado,
            "logo_url":logo_url,
            "observaciones_personalizacion":observaciones,
            "precio_unitario":precio_unitario,
            "subtotal":item_subtotal
        })

    if claves_invalidas:
        nuevo_cart=dict(cart)

        for clave in claves_invalidas:
            nuevo_cart.pop(clave,None)

        save_cart(nuevo_cart)

        for logo_url in logos_invalidos:
            eliminar_logo_local(logo_url)

    return items,dinero(subtotal)

@cart_bp.route("/agregar",methods=["POST"])
@login_required
def agregar_producto():
    try:
        variante_id=int(request.form.get("variante_id",""))
        cantidad=int(request.form.get("cantidad",""))
    except (TypeError,ValueError):
        flash(
            "Selecciona una presentación y una cantidad válida.",
            "danger"
        )
        return redirect(url_for("index")+"#catalogo")

    personalizado=request.form.get("personalizado") in {"1","on","true"}

    variante=db.session.get(
        VarianteProducto,
        variante_id
    )

    if (
        not variante
        or not variante.activa
        or not variante.producto
        or not variante.producto.activo
    ):
        flash(
            "La presentación seleccionada no está disponible.",
            "danger"
        )
        return redirect(url_for("index")+"#catalogo")

    producto=variante.producto

    if personalizado and not producto.personalizable:
        flash(
            "Este producto no admite personalización.",
            "danger"
        )
        return redirect(
            url_for(
                "product.detalle_producto",
                producto_id=producto.id
            )
        )

    valido,mensaje=validar_cantidad(
        variante,
        cantidad,
        personalizado
    )

    if not valido:
        flash(mensaje,"warning")
        return redirect(
            url_for(
                "product.detalle_producto",
                producto_id=producto.id
            )
        )

    if not buscar_tramo_precio(
        variante,
        cantidad,
        personalizado
    ):
        flash(
            "No existe un precio configurado para esa cantidad.",
            "warning"
        )
        return redirect(
            url_for(
                "product.detalle_producto",
                producto_id=producto.id
            )
        )

    cart=get_cart()

    if personalizado:
        archivo_logo=request.files.get("logo")
        logo_valido,mensaje_logo,extension_logo=validar_logo(archivo_logo)

        if not logo_valido:
            flash(mensaje_logo,"warning")
            return redirect(
                url_for(
                    "product.detalle_producto",
                    producto_id=producto.id
                )
            )

        observaciones=request.form.get(
            "observaciones_personalizacion",
            ""
        ).strip()[:500]

        try:
            logo_url=guardar_logo(
                archivo_logo,
                extension_logo
            )
        except OSError:
            flash(
                "No fue posible guardar el logo. Inténtalo nuevamente.",
                "danger"
            )
            return redirect(
                url_for(
                    "product.detalle_producto",
                    producto_id=producto.id
                )
            )

        clave=crear_clave_carrito(
            variante.id,
            True
        )

        cart[clave]={
            "cantidad":cantidad,
            "logo_url":logo_url,
            "observaciones_personalizacion":observaciones
        }

    else:
        clave=crear_clave_carrito(
            variante.id,
            False
        )

        datos_actuales=normalizar_valor_carrito(
            cart.get(clave,0)
        )

        try:
            cantidad_actual=int(
                datos_actuales["cantidad"]
            )
        except (TypeError,ValueError):
            cantidad_actual=0

        nueva_cantidad=cantidad_actual+cantidad

        valido,mensaje=validar_cantidad(
            variante,
            nueva_cantidad,
            False
        )

        if not valido:
            flash(mensaje,"warning")
            return redirect(
                url_for(
                    "product.detalle_producto",
                    producto_id=producto.id
                )
            )

        if not buscar_tramo_precio(
            variante,
            nueva_cantidad,
            False
        ):
            flash(
                "No existe un precio configurado para la cantidad total seleccionada.",
                "warning"
            )
            return redirect(
                url_for(
                    "product.detalle_producto",
                    producto_id=producto.id
                )
            )

        cart[clave]={
            "cantidad":nueva_cantidad,
            "logo_url":None,
            "observaciones_personalizacion":""
        }

    save_cart(cart)
    session.pop("checkout",None)
    flash("Producto agregado al carrito.","success")
    return redirect(url_for("cart.ver_carrito"))

@cart_bp.route("/",methods=["GET"])
@login_required
def ver_carrito():
    items,subtotal=calcular_carrito()

    return render_template(
        "carrito.html",
        items=items,
        subtotal=subtotal
    )

@cart_bp.route("/actualizar",methods=["POST"])
@login_required
def actualizar_carrito():
    cart=get_cart()

    if not cart:
        return redirect(url_for("cart.ver_carrito"))

    nuevo_cart=dict(cart)

    for clave in list(cart.keys()):
        campo=f"cantidad_{clave}"

        if campo not in request.form:
            continue

        try:
            cantidad=int(request.form.get(campo))
        except (TypeError,ValueError):
            flash(
                "Una de las cantidades ingresadas no es válida.",
                "danger"
            )
            return redirect(url_for("cart.ver_carrito"))

        variante_id,personalizado=interpretar_clave_carrito(clave)

        if variante_id is None:
            nuevo_cart.pop(clave,None)
            continue

        variante=db.session.get(
            VarianteProducto,
            variante_id
        )

        if not variante:
            nuevo_cart.pop(clave,None)
            continue

        valido,mensaje=validar_cantidad(
            variante,
            cantidad,
            personalizado
        )

        if not valido:
            flash(mensaje,"warning")
            return redirect(url_for("cart.ver_carrito"))

        if not buscar_tramo_precio(
            variante,
            cantidad,
            personalizado
        ):
            flash(
                "No existe un precio configurado para esa cantidad.",
                "warning"
            )
            return redirect(url_for("cart.ver_carrito"))

        datos_item=normalizar_valor_carrito(
            cart.get(clave)
        )

        if personalizado and not datos_item["logo_url"]:
            flash(
                "El producto personalizado ya no tiene un logo asociado.",
                "warning"
            )
            return redirect(url_for("cart.ver_carrito"))

        datos_item["cantidad"]=cantidad
        nuevo_cart[clave]=datos_item

    save_cart(nuevo_cart)
    session.pop("checkout",None)
    flash("Carrito actualizado.","success")
    return redirect(url_for("cart.ver_carrito"))

@cart_bp.route("/eliminar/<path:clave>",methods=["POST"])
@login_required
def eliminar_item(clave):
    cart=get_cart()

    if clave in cart:
        valor_eliminado=cart.pop(clave,None)
        datos_eliminados=normalizar_valor_carrito(valor_eliminado)

        eliminar_logo_local(
            datos_eliminados["logo_url"]
        )

        save_cart(cart)
        session.pop("checkout",None)
        flash("Producto eliminado del carrito.","success")
    else:
        flash(
            "El producto ya no se encuentra en el carrito.",
            "info"
        )

    return redirect(url_for("cart.ver_carrito"))

@cart_bp.route("/vaciar",methods=["POST"])
@login_required
def vaciar_carrito():
    cart=get_cart()

    for valor in cart.values():
        datos_item=normalizar_valor_carrito(valor)
        eliminar_logo_local(
            datos_item["logo_url"]
        )

    save_cart({})
    session.pop("checkout",None)
    flash("Carrito vaciado.","success")
    return redirect(url_for("cart.ver_carrito"))

@cart_bp.route("/resumen",methods=["GET","POST"])
@login_required
def resumen_compra():
    items,subtotal=calcular_carrito()

    if not items:
        flash("Tu carrito está vacío.","warning")
        return redirect(url_for("cart.ver_carrito"))

    if request.method=="GET":
        return render_template(
            "resumen_compra.html",
            items=items,
            subtotal=subtotal,
            checkout=None
        )

    tipo_entrega=request.form.get(
        "tipo_entrega",
        ""
    ).strip().lower()

    direccion=request.form.get(
        "direccion",
        ""
    ).strip()

    comuna=request.form.get(
        "comuna",
        ""
    ).strip()

    region=request.form.get(
        "region",
        ""
    ).strip()

    transportista_envio=request.form.get(
        "transportista_envio",
        ""
    ).strip().lower()

    metodo_pago=request.form.get(
        "metodo_pago",
        ""
    ).strip().lower()

    if tipo_entrega not in {"retiro","despacho"}:
        flash("Selecciona un tipo de entrega.","warning")
        return redirect(url_for("cart.resumen_compra"))

    if metodo_pago not in {"webpay","transferencia"}:
        flash("Selecciona un método de pago.","warning")
        return redirect(url_for("cart.resumen_compra"))

    costo_despacho=Decimal("0")
    modalidad_envio="retiro"

    if tipo_entrega=="despacho":
        if not direccion:
            flash(
                "Ingresa la dirección de despacho.",
                "warning"
            )
            return redirect(url_for("cart.resumen_compra"))

        if not comuna:
            flash(
                "Ingresa la comuna de despacho.",
                "warning"
            )
            return redirect(url_for("cart.resumen_compra"))

        if not region:
            flash(
                "Ingresa la región de despacho.",
                "warning"
            )
            return redirect(url_for("cart.resumen_compra"))

        if transportista_envio not in {"starken","chilexpress"}:
            flash(
                "Selecciona Starken o Chilexpress para el despacho.",
                "warning"
            )
            return redirect(url_for("cart.resumen_compra"))

        modalidad_envio="por_pagar"

    else:
        direccion=""
        comuna=""
        region=""
        transportista_envio=""

    total=dinero(subtotal)

    checkout={
        "tipo_entrega":tipo_entrega,
        "direccion":direccion,
        "comuna":comuna,
        "region":region,
        "transportista_envio":transportista_envio,
        "modalidad_envio":modalidad_envio,
        "metodo_pago":metodo_pago,
        "costo_despacho":str(costo_despacho),
        "subtotal":str(subtotal),
        "total":str(total)
    }

    session["checkout"]=checkout
    session.modified=True

    return render_template(
        "resumen_compra.html",
        items=items,
        subtotal=subtotal,
        checkout=checkout,
        costo_despacho=costo_despacho,
        total=total
    )

@cart_bp.route("/confirmar",methods=["POST"])
@login_required
def confirmar_pedido():
    items,subtotal=calcular_carrito()
    checkout=session.get("checkout")

    if not items or not checkout:
        flash(
            "Debes completar el resumen de compra.",
            "warning"
        )
        return redirect(url_for("cart.ver_carrito"))

    try:
        tipo_entrega=str(
            checkout.get("tipo_entrega") or ""
        ).strip().lower()

        if tipo_entrega not in {"retiro","despacho"}:
            raise ValueError("El tipo de entrega guardado no es válido.")

        transportista_envio=str(
            checkout.get("transportista_envio") or ""
        ).strip().lower()

        if (
            tipo_entrega=="despacho"
            and transportista_envio not in {"starken","chilexpress"}
        ):
            raise ValueError(
                "Debes volver al resumen y seleccionar Starken o Chilexpress."
            )

        costo_despacho=Decimal("0")
        total=dinero(subtotal)

        tiene_personalizado=any(
            item["personalizado"]
            for item in items
        )

        for item in items:
            variante=db.session.get(
                VarianteProducto,
                item["variante"].id
            )

            if not variante:
                raise ValueError(
                    "Una de las presentaciones ya no existe."
                )

            if not variante.activa:
                raise ValueError(
                    "Una de las presentaciones ya no está disponible."
                )

            if item["cantidad"]>variante.stock:
                raise ValueError(
                    f"No hay stock suficiente de {variante.producto.nombre}."
                )

        if tiene_personalizado:
            estado_inicial=EstadoPedido.ABONO_PENDIENTE
            tipo_pago=TipoPago.ABONO
            monto_pago=dinero(
                total*Decimal("0.10")
            )
            saldo_pendiente=dinero(
                total-monto_pago
            )
        else:
            estado_inicial=EstadoPedido.RECIBIDO
            tipo_pago=TipoPago.TOTAL
            monto_pago=total
            saldo_pendiente=total

        pedido=Pedido(
            cliente_id=current_user.id,
            estado=estado_inicial,
            tipo_entrega=checkout["tipo_entrega"],
            direccion=(
                checkout.get("direccion")
                if checkout["tipo_entrega"]=="despacho"
                else None
            ),
            comuna=(
                checkout.get("comuna")
                if checkout["tipo_entrega"]=="despacho"
                else None
            ),
            region=(
                checkout.get("region")
                if checkout["tipo_entrega"]=="despacho"
                else None
            ),
            transportista_envio=(
                transportista_envio
                if checkout["tipo_entrega"]=="despacho"
                else None
            ),
            modalidad_envio=(
                "por_pagar"
                if checkout["tipo_entrega"]=="despacho"
                else "retiro"
            ),
            costo_despacho=costo_despacho,
            subtotal_clp=subtotal,
            total_clp=total,
            saldo_pendiente=saldo_pendiente,
            personalizado=tiene_personalizado
        )

        db.session.add(pedido)
        db.session.flush()

        pedido.numero=f"HK-{pedido.id:06d}"

        for item_data in items:
            variante=db.session.get(
                VarianteProducto,
                item_data["variante"].id
            )

            pedido_item=PedidoItem(
                pedido_id=pedido.id,
                producto_id=item_data["producto"].id,
                variante_id=variante.id,
                cantidad=item_data["cantidad"],
                precio_unitario=item_data["precio_unitario"],
                subtotal=item_data["subtotal"],
                personalizado=item_data["personalizado"]
            )

            db.session.add(pedido_item)
            db.session.flush()

            if item_data["personalizado"]:
                logo_url=item_data.get("logo_url")

                if not logo_url:
                    raise ValueError(
                        "Falta el logo de uno de los productos personalizados."
                    )

                db.session.add(
                    Personalizacion(
                        pedido_item_id=pedido_item.id,
                        logo_url=logo_url,
                        observaciones=(
                            item_data.get(
                                "observaciones_personalizacion"
                            )
                            or None
                        ),
                        color_impresion="un color",
                        aprobada=False
                    )
                )

            variante.stock-=item_data["cantidad"]

            variante.producto.stock=sum(
                v.stock
                for v in variante.producto.variantes
                if v.activa
            )

        pago=Pago(
            pedido_id=pedido.id,
            tipo=tipo_pago,
            metodo=checkout["metodo_pago"],
            estado=EstadoPago.PENDIENTE,
            monto=monto_pago
        )

        db.session.add(pago)
        db.session.commit()

    except ValueError as error:
        db.session.rollback()
        flash(str(error),"danger")
        return redirect(url_for("cart.ver_carrito"))

    except SQLAlchemyError:
        db.session.rollback()
        flash(
            "No fue posible crear el pedido. Inténtalo nuevamente.",
            "danger"
        )
        return redirect(url_for("cart.ver_carrito"))

    try:
        enviar_correo_pedido_creado(
            pedido,
            pago,
            items
        )
    except Exception:
        current_app.logger.exception(
            "El pedido %s fue creado, pero no se pudo enviar el correo al cliente.",
            pedido.numero
        )

    enviar_notificacion_nuevo_pedido_whatsapp(
        pedido,
        pago,
        items,
        checkout
    )

    save_cart({})
    session.pop("checkout",None)

    if pago.metodo=="webpay":
        try:
            url,token=crear_transaccion_webpay(pago)
            return formulario_redireccion_webpay(
                url,
                token
            )
        except Exception:
            db.session.rollback()
            current_app.logger.exception(
                "No fue posible iniciar Webpay para el pedido %s.",
                pedido.numero
            )
            flash(
                "El pedido fue creado, pero no fue posible iniciar Webpay. Puedes intentarlo nuevamente desde el detalle del pedido.",
                "warning"
            )
    else:
        flash(
            "Pedido creado correctamente.",
            "success"
        )

    return render_template(
        "pedido_confirmado.html",
        pedido=pedido,
        pago=pago
    )

@cart_bp.route("/webpay/iniciar/<int:pago_id>",methods=["GET"])
@login_required
def iniciar_webpay(pago_id):
    pago=Pago.query.get_or_404(pago_id)
    pedido=pago.pedido

    if not pedido or pedido.cliente_id!=current_user.id:
        abort(403)

    if pago.metodo!="webpay":
        flash(
            "Este pago no corresponde a Webpay.",
            "warning"
        )
        return redirect(
            url_for(
                "cliente.detalle_pedido",
                pedido_id=pedido.id
            )
        )

    if pago.estado==EstadoPago.PAGADO:
        flash(
            "Este pago ya fue confirmado.",
            "info"
        )
        return redirect(
            url_for(
                "cliente.detalle_pedido",
                pedido_id=pedido.id
            )
        )

    try:
        url,token=crear_transaccion_webpay(pago)
        return formulario_redireccion_webpay(
            url,
            token
        )
    except Exception:
        db.session.rollback()
        current_app.logger.exception(
            "No fue posible iniciar Webpay para el pago %s.",
            pago.id
        )
        flash(
            "No fue posible conectar con Webpay. Inténtalo nuevamente.",
            "danger"
        )
        return redirect(
            url_for(
                "cliente.detalle_pedido",
                pedido_id=pedido.id
            )
        )

@cart_bp.route("/webpay/retorno",methods=["GET","POST"])
def webpay_retorno():
    token=request.values.get(
        "token_ws",
        ""
    ).strip()

    token_abortado=request.values.get(
        "TBK_TOKEN",
        ""
    ).strip()

    buy_order_abortado=request.values.get(
        "TBK_ORDEN_COMPRA",
        ""
    ).strip()

    if not token:
        pago=buscar_pago_webpay_retorno(
            token_abortado,
            buy_order_abortado
        )

        if pago and pago.estado!=EstadoPago.PAGADO:
            pago.referencia_externa=None

            try:
                db.session.commit()
            except SQLAlchemyError:
                db.session.rollback()

            flash(
                "El pago Webpay no fue completado. Puedes intentarlo nuevamente.",
                "warning"
            )

            return render_template(
                "pedido_confirmado.html",
                pedido=pago.pedido,
                pago=pago
            )

        flash(
            "No fue posible identificar la transacción de Webpay.",
            "warning"
        )
        return redirect(url_for("index"))

    pago=buscar_pago_webpay_retorno(token)

    if not pago or not pago.pedido:
        flash(
            "No encontramos el pago asociado a esta transacción.",
            "danger"
        )
        return redirect(url_for("index"))

    pedido=pago.pedido

    if pago.estado==EstadoPago.PAGADO:
        return render_template(
            "pedido_confirmado.html",
            pedido=pedido,
            pago=pago
        )

    try:
        transaccion=obtener_transaccion_webpay()

        try:
            respuesta=transaccion.commit(token)
        except Exception:
            respuesta=transaccion.status(token)

        try:
            response_code=int(
                respuesta.get("response_code")
            )
        except (TypeError,ValueError):
            response_code=-1

        monto_respuesta=dinero(
            respuesta.get("amount",0)
        )

        aprobado=(
            response_code==0
            and str(
                respuesta.get("status","")
            ).upper()=="AUTHORIZED"
            and str(
                respuesta.get("buy_order","")
            )==buy_order_webpay(pago)
            and str(
                respuesta.get("session_id","")
            )==session_id_webpay(pago)
            and monto_respuesta==dinero(pago.monto)
        )

        if not aprobado:
            pago.estado=EstadoPago.RECHAZADO
            pago.referencia_externa=None
            db.session.commit()

            flash(
                "Webpay no autorizó el pago. Puedes intentarlo nuevamente.",
                "warning"
            )

            return render_template(
                "pedido_confirmado.html",
                pedido=pedido,
                pago=pago
            )

        aplicar_pago_confirmado(
            pago,
            token
        )

        try:
            enviar_correo_pago_webpay_confirmado(
                pedido,
                pago
            )
        except Exception:
            current_app.logger.exception(
                "El pago Webpay del pedido %s fue confirmado, pero no se pudo enviar el correo al cliente.",
                pedido.numero
            )

        flash(
            "Pago Webpay confirmado correctamente.",
            "success"
        )

        return render_template(
            "pedido_confirmado.html",
            pedido=pedido,
            pago=pago
        )

    except (RuntimeError,ValueError):
        db.session.rollback()

        current_app.logger.exception(
            "No fue posible procesar el retorno de Webpay del pago %s.",
            pago.id
        )

        flash(
            "No fue posible confirmar el resultado de Webpay. El pago no se marcará como aprobado hasta validarlo correctamente.",
            "danger"
        )

        return render_template(
            "pedido_confirmado.html",
            pedido=pedido,
            pago=pago
        )

    except SQLAlchemyError:
        db.session.rollback()

        current_app.logger.exception(
            "Error de base de datos al confirmar Webpay del pago %s.",
            pago.id
        )

        flash(
            "Webpay respondió, pero no fue posible actualizar el pedido.",
            "danger"
        )

        return render_template(
            "pedido_confirmado.html",
            pedido=pedido,
            pago=pago
        )