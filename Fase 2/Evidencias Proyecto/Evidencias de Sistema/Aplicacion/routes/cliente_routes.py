from datetime import datetime
from decimal import Decimal
from html import escape

from flask import Blueprint, abort, current_app, flash, redirect, render_template, url_for
from flask_login import current_user, login_required
from sqlalchemy.exc import SQLAlchemyError

from models import EstadoPago, EstadoPedido, HistorialEstadoPedido, Pago, Pedido, Personalizacion, Role, TipoPago, db
from routes.auth_routes import enviar_correo, plantilla_correo

cliente_bp=Blueprint("cliente",__name__,url_prefix="/mi-cuenta")

def formatear_clp(valor):
    try:
        return "$"+f"{int(Decimal(str(valor or 0))):,}".replace(",",".")
    except (TypeError,ValueError,ArithmeticError):
        return "$0"

def nombre_metodo_pago(metodo):
    return {
        "webpay":"Webpay Plus",
        "transferencia":"Transferencia bancaria"
    }.get(str(metodo or "").lower(),"No informado")

def enviar_correo_diseno_aprobado(pedido,saldo_restante):
    cliente=pedido.cliente

    if not cliente or not cliente.email:
        return False

    nombre=(getattr(cliente,"nombre","") or cliente.email).strip()
    enlace=url_for(
        "cliente.detalle_pedido",
        pedido_id=pedido.id,
        _external=True
    )

    total_pedido=Decimal(str(pedido.total_clp or 0))
    total_pagado=total_pedido-Decimal(str(saldo_restante or 0))

    if total_pagado<0:
        total_pagado=Decimal("0")

    pago_saldo=next(
        (
            pago
            for pago in pedido.pagos
            if pago.tipo==TipoPago.SALDO
            and pago.estado not in {
                EstadoPago.RECHAZADO,
                EstadoPago.REEMBOLSADO
            }
        ),
        None
    )

    metodo=nombre_metodo_pago(
        pago_saldo.metodo
        if pago_saldo
        else None
    )

    if saldo_restante>0:
        titulo="Diseño aprobado · saldo pendiente"
        asunto=f"Diseño aprobado para {pedido.numero} | Handle Kraft"

        if pago_saldo and pago_saldo.metodo=="webpay":
            descripcion=(
                "Tu diseño fue aprobado correctamente. "
                "Ahora puedes completar el saldo restante mediante Webpay Plus "
                "para que Handle Kraft pueda continuar con la producción."
            )
            boton_texto="Pagar saldo"
        elif pago_saldo and pago_saldo.metodo=="transferencia":
            descripcion=(
                "Tu diseño fue aprobado correctamente. "
                "Ahora debes completar el saldo restante mediante transferencia bancaria "
                "para que Handle Kraft pueda continuar con la producción."
            )
            boton_texto="Ver datos de pago"
        else:
            descripcion=(
                "Tu diseño fue aprobado correctamente. "
                "Ahora debes completar el saldo restante para que Handle Kraft "
                "pueda continuar con la producción."
            )
            boton_texto="Ver mi pedido"

        texto=f"""Hola {nombre}:

{descripcion}

Pedido: {pedido.numero}
Total del pedido: {formatear_clp(total_pedido)}
Total pagado: {formatear_clp(total_pagado)}
Saldo pendiente: {formatear_clp(saldo_restante)}
Método de pago del saldo: {metodo}

Puedes continuar con tu pedido aquí:
{enlace}

Handle Kraft
"""

        contenido=f"""
<p>{escape(descripcion)}</p>
<div style="background:#f8f6f3;padding:18px;margin:20px 0">
<p style="margin-top:0"><strong>Pedido:</strong> {escape(pedido.numero)}</p>
<p><strong>Total del pedido:</strong> {formatear_clp(total_pedido)}</p>
<p><strong>Total pagado:</strong> {formatear_clp(total_pagado)}</p>
<p><strong>Saldo pendiente:</strong> {formatear_clp(saldo_restante)}</p>
<p style="margin-bottom:0"><strong>Método del saldo:</strong> {escape(metodo)}</p>
</div>
<p>Una vez confirmado el saldo pendiente, Handle Kraft podrá continuar con la siguiente etapa de tu pedido.</p>
"""

        html=plantilla_correo(
            titulo,
            escape(nombre),
            contenido,
            boton_texto,
            enlace,
            "El diseño ya quedó aprobado y no requiere otra confirmación."
        )

    else:
        titulo="Diseño aprobado"
        asunto=f"Diseño aprobado para {pedido.numero} | Handle Kraft"
        descripcion=(
            "Tu diseño fue aprobado correctamente y tu pedido ya se encuentra "
            "completamente pagado."
        )

        texto=f"""Hola {nombre}:

{descripcion}

Pedido: {pedido.numero}
Total del pedido: {formatear_clp(total_pedido)}
Saldo pendiente: $0

Puedes revisar tu pedido aquí:
{enlace}

Handle Kraft
"""

        contenido=f"""
<p>{escape(descripcion)}</p>
<div style="background:#f8f6f3;padding:18px;margin:20px 0">
<p style="margin-top:0"><strong>Pedido:</strong> {escape(pedido.numero)}</p>
<p><strong>Total del pedido:</strong> {formatear_clp(total_pedido)}</p>
<p style="margin-bottom:0"><strong>Saldo pendiente:</strong> $0</p>
</div>
"""

        html=plantilla_correo(
            titulo,
            escape(nombre),
            contenido,
            "Ver mi pedido",
            enlace,
            "Handle Kraft continuará con las siguientes etapas de tu pedido."
        )

    enviar_correo(
        cliente.email,
        asunto,
        texto,
        html
    )

    return True

@cliente_bp.route("/pedidos")
@login_required
def mis_pedidos():
    pedidos=(
        Pedido.query
        .filter_by(cliente_id=current_user.id)
        .order_by(Pedido.creado_en.desc())
        .all()
    )

    return render_template(
        "mis_pedidos.html",
        pedidos=pedidos
    )

@cliente_bp.route("/pedidos/<int:pedido_id>")
@login_required
def detalle_pedido(pedido_id):
    pedido=Pedido.query.get_or_404(pedido_id)
    puede_administrar=current_user.rol in {
        Role.ADMIN,
        Role.DESARROLLADOR
    }

    if pedido.cliente_id!=current_user.id and not puede_administrar:
        abort(403)

    etapas=construir_etapas_seguimiento(pedido)

    total_pagado=sum(
        (
            Decimal(str(pago.monto))
            for pago in pedido.pagos
            if pago.estado==EstadoPago.PAGADO
        ),
        Decimal("0")
    )

    return render_template(
        "detalle_pedido.html",
        pedido=pedido,
        etapas=etapas,
        total_pagado=total_pagado
    )

@cliente_bp.route(
    "/personalizaciones/<int:personalizacion_id>/aprobar",
    methods=["POST"]
)
@login_required
def aprobar_diseno(personalizacion_id):
    personalizacion=Personalizacion.query.get_or_404(
        personalizacion_id
    )

    item=personalizacion.pedido_item

    if not item or not item.pedido:
        abort(404)

    pedido=item.pedido

    if pedido.cliente_id!=current_user.id:
        abort(403)

    if not personalizacion.propuesta_url:
        flash(
            "Handle Kraft todavía no ha enviado una propuesta para aprobar.",
            "warning"
        )

        return redirect(
            url_for(
                "cliente.detalle_pedido",
                pedido_id=pedido.id
            )
        )

    if personalizacion.aprobada:
        flash(
            "Esta propuesta ya fue aprobada anteriormente.",
            "info"
        )

        return redirect(
            url_for(
                "cliente.detalle_pedido",
                pedido_id=pedido.id
            )
        )

    estado_anterior=pedido.estado
    personalizacion.aprobada=True
    personalizacion.aprobada_en=datetime.utcnow()
    todos_aprobados=False
    saldo_restante=Decimal("0")

    try:
        db.session.flush()

        items_personalizados=[
            pedido_item
            for pedido_item in pedido.items
            if pedido_item.personalizado
        ]

        todos_aprobados=(
            bool(items_personalizados)
            and all(
                pedido_item.personalizacion
                and pedido_item.personalizacion.aprobada
                for pedido_item in items_personalizados
            )
        )

        if todos_aprobados:
            if estado_anterior!=EstadoPedido.DISENO_APROBADO:
                db.session.add(
                    HistorialEstadoPedido(
                        pedido=pedido,
                        usuario_id=current_user.id,
                        estado_anterior=estado_anterior,
                        estado_nuevo=EstadoPedido.DISENO_APROBADO,
                        comentario="El cliente aprobó todas las propuestas de diseño del pedido."
                    )
                )

            pedido.estado=EstadoPedido.DISENO_APROBADO

            total_pagado=sum(
                (
                    Decimal(str(pago.monto))
                    for pago in pedido.pagos
                    if pago.estado==EstadoPago.PAGADO
                ),
                Decimal("0")
            )

            total_pedido=Decimal(
                str(pedido.total_clp or 0)
            )

            saldo_restante=total_pedido-total_pagado

            if saldo_restante<0:
                saldo_restante=Decimal("0")

            pedido.saldo_pendiente=saldo_restante

            if saldo_restante>0:
                pago_saldo_existente=next(
                    (
                        pago
                        for pago in pedido.pagos
                        if pago.tipo==TipoPago.SALDO
                        and pago.estado not in {
                            EstadoPago.RECHAZADO,
                            EstadoPago.REEMBOLSADO
                        }
                    ),
                    None
                )

                if pago_saldo_existente is None:
                    pago_origen=next(
                        (
                            pago
                            for pago in pedido.pagos
                            if pago.tipo==TipoPago.ABONO
                        ),
                        None
                    )

                    if pago_origen is None:
                        pago_origen=next(
                            iter(pedido.pagos),
                            None
                        )

                    if pago_origen is None:
                        db.session.rollback()

                        flash(
                            "No fue posible determinar el método de pago del pedido.",
                            "danger"
                        )

                        return redirect(
                            url_for(
                                "cliente.detalle_pedido",
                                pedido_id=pedido.id
                            )
                        )

                    db.session.add(
                        Pago(
                            pedido_id=pedido.id,
                            tipo=TipoPago.SALDO,
                            metodo=pago_origen.metodo,
                            estado=EstadoPago.PENDIENTE,
                            monto=saldo_restante
                        )
                    )

                db.session.add(
                    HistorialEstadoPedido(
                        pedido=pedido,
                        usuario_id=current_user.id,
                        estado_anterior=EstadoPedido.DISENO_APROBADO,
                        estado_nuevo=EstadoPedido.SALDO_PENDIENTE,
                        comentario="Las propuestas fueron aprobadas. Se generó el pago correspondiente al saldo restante del pedido."
                    )
                )

                pedido.estado=EstadoPedido.SALDO_PENDIENTE

            else:
                db.session.add(
                    HistorialEstadoPedido(
                        pedido=pedido,
                        usuario_id=current_user.id,
                        estado_anterior=EstadoPedido.DISENO_APROBADO,
                        estado_nuevo=EstadoPedido.PAGADO,
                        comentario="El diseño fue aprobado y el pedido ya se encontraba completamente pagado."
                    )
                )

                pedido.estado=EstadoPedido.PAGADO
                pedido.saldo_pendiente=Decimal("0")

        db.session.commit()

    except SQLAlchemyError:
        db.session.rollback()

        flash(
            "No fue posible aprobar la propuesta. Inténtalo nuevamente.",
            "danger"
        )

        return redirect(
            url_for(
                "cliente.detalle_pedido",
                pedido_id=pedido.id
            )
        )

    if todos_aprobados:
        try:
            enviar_correo_diseno_aprobado(
                pedido,
                saldo_restante
            )
        except Exception:
            current_app.logger.exception(
                "El diseño del pedido %s fue aprobado, pero no se pudo enviar el correo al cliente.",
                pedido.numero
            )

        if saldo_restante>0:
            flash(
                f"Diseño aprobado correctamente. Ahora debes completar el saldo pendiente de ${saldo_restante:,.0f} antes de que Handle Kraft inicie la producción.",
                "success"
            )
        else:
            flash(
                "Diseño aprobado correctamente. Tu pedido ya se encuentra completamente pagado.",
                "success"
            )

    else:
        flash(
            "Propuesta aprobada correctamente. Todavía queda otra propuesta del pedido por aprobar.",
            "success"
        )

    return redirect(
        url_for(
            "cliente.detalle_pedido",
            pedido_id=pedido.id
        )
    )

def construir_etapas_seguimiento(pedido):
    if pedido.personalizado:
        estados=[
            ("recibido","Pedido recibido"),
            ("abono_pendiente","Abono pendiente"),
            ("abono_confirmado","Abono confirmado"),
            ("en_revision","Diseño en revisión"),
            ("esperando_aprobacion","Esperando aprobación del diseño"),
            ("diseno_aprobado","Diseño aprobado"),
            ("saldo_pendiente","Saldo pendiente"),
            ("pagado","Pago completado"),
            ("en_produccion","En producción"),
            ("listo_para_retiro","Listo para retiro"),
            ("en_camino","En camino"),
            ("entregado","Entregado")
        ]
    else:
        estados=[
            ("recibido","Pedido recibido"),
            ("pagado","Pago confirmado"),
            ("en_produccion","Preparando pedido"),
            ("listo_para_retiro","Listo para retiro"),
            ("en_camino","En camino"),
            ("entregado","Entregado")
        ]

    if pedido.estado==EstadoPedido.CANCELADO:
        return [{
            "codigo":"cancelado",
            "nombre":"Pedido cancelado",
            "estado":"cancelado"
        }]

    codigos=[
        codigo
        for codigo,_ in estados
    ]

    try:
        indice_actual=codigos.index(
            pedido.estado
        )
    except ValueError:
        indice_actual=0

    etapas=[]

    for indice,(codigo,nombre) in enumerate(estados):
        if indice<indice_actual:
            estado_visual="completado"
        elif indice==indice_actual:
            estado_visual="actual"
        else:
            estado_visual="pendiente"

        etapas.append({
            "codigo":codigo,
            "nombre":nombre,
            "estado":estado_visual
        })

    return etapas