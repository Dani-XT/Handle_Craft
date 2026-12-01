import os
import uuid
from datetime import datetime
from html import escape
from decimal import Decimal, InvalidOperation
from functools import wraps
from flask import Blueprint, abort, current_app, flash, jsonify, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy.exc import SQLAlchemyError
from werkzeug.utils import secure_filename
from routes.auth_routes import enviar_correo, plantilla_correo
from models import Categoria, EstadoPago, EstadoPedido, HistorialEstadoPedido, Pago, Pedido, Personalizacion, Producto, Role, TipoPago, TramoPrecio, VarianteProducto, db

admin_bp=Blueprint('admin',__name__,url_prefix='/admin')
EXTENSIONES_PROPUESTA_PERMITIDAS={'png','jpg','jpeg','webp','pdf'}
TAMANO_MAXIMO_PROPUESTA=10*1024*1024
CARPETA_PROPUESTAS_RELATIVA=os.path.join('uploads','propuestas')
EXTENSIONES_IMAGEN_PRODUCTO_PERMITIDAS={'png','jpg','jpeg','webp'}
TAMANO_MAXIMO_IMAGEN_PRODUCTO=5*1024*1024
CARPETA_PRODUCTOS_RELATIVA=os.path.join('uploads','productos')

def admin_required(func):
    @wraps(func)
    @login_required
    def decorated_view(*args,**kwargs):
        if current_user.rol not in {Role.ADMIN,Role.DESARROLLADOR}:
            abort(403)
        return func(*args,**kwargs)
    return decorated_view

def limpiar_texto(valor):
    if valor is None:
        return ''
    return valor.strip()

def convertir_entero(valor,valor_predeterminado=0):
    try:
        return int(valor)
    except (TypeError,ValueError):
        return valor_predeterminado

def convertir_decimal(valor,valor_predeterminado='0'):
    if valor is None:
        return Decimal(valor_predeterminado)
    texto=str(valor).strip()
    if not texto:
        return Decimal(valor_predeterminado)
    texto=texto.replace('$','').replace(' ','')
    if '.' in texto and ',' in texto:
        texto=texto.replace('.','').replace(',','.')
    elif ',' in texto:
        texto=texto.replace(',','.')
    elif texto.count('.')==1:
        parte_entera,parte_decimal=texto.split('.')
        if len(parte_decimal)==3:
            texto=parte_entera+parte_decimal
    try:
        return Decimal(texto)
    except InvalidOperation:
        return Decimal(valor_predeterminado)

def convertir_booleano(nombre_campo):
    return request.form.get(nombre_campo)=='on'

def formatear_clp(valor):
    try:
        return '$'+f'{int(Decimal(str(valor or 0))):,}'.replace(',','.')
    except (TypeError,ValueError,InvalidOperation):
        return '$0'

def nombre_transportista(valor):
    return {'starken':'Starken','chilexpress':'Chilexpress'}.get(str(valor or '').strip().lower(),'No informado')

def enviar_correo_pago_transferencia_confirmado(pedido,pago):
    cliente=pedido.cliente
    if not cliente or not cliente.email:
        return False
    nombre=(getattr(cliente,'nombre','') or cliente.email).strip()
    enlace=url_for('cliente.detalle_pedido',pedido_id=pedido.id,_external=True)
    if pago.tipo==TipoPago.ABONO:
        titulo='Abono confirmado'
        asunto=f'Abono confirmado para {pedido.numero} | Handle Kraft'
        descripcion='Confirmamos correctamente tu abono inicial del 10%. Handle Kraft ya puede continuar con la preparación de tu propuesta de diseño.'
    elif pago.tipo==TipoPago.SALDO:
        titulo='Saldo confirmado'
        asunto=f'Saldo confirmado para {pedido.numero} | Handle Kraft'
        descripcion='Confirmamos correctamente el pago del saldo de tu pedido.' if pedido.saldo_pendiente>0 else 'Confirmamos correctamente el pago final de tu pedido. Tu saldo pendiente quedó en $0.'
    else:
        titulo='Pago confirmado'
        asunto=f'Pago confirmado para {pedido.numero} | Handle Kraft'
        descripcion='Confirmamos correctamente el pago total de tu pedido.'
    texto=f'''Hola {nombre}:

{descripcion}

Pedido: {pedido.numero}
Pago confirmado: {formatear_clp(pago.monto)}
Total del pedido: {formatear_clp(pedido.total_clp)}
Saldo pendiente: {formatear_clp(pedido.saldo_pendiente)}
Método de pago: Transferencia bancaria

Puedes revisar tu pedido aquí:
{enlace}

Handle Kraft
'''
    contenido=f'''
<p>{escape(descripcion)}</p>
<div style="background:#f8f6f3;padding:18px;margin:20px 0">
<p style="margin-top:0"><strong>Pedido:</strong> {escape(pedido.numero)}</p>
<p><strong>Pago confirmado:</strong> {formatear_clp(pago.monto)}</p>
<p><strong>Total del pedido:</strong> {formatear_clp(pedido.total_clp)}</p>
<p><strong>Saldo pendiente:</strong> {formatear_clp(pedido.saldo_pendiente)}</p>
<p style="margin-bottom:0"><strong>Método de pago:</strong> Transferencia bancaria</p>
</div>
'''
    html=plantilla_correo(titulo,escape(nombre),contenido,'Ver mi pedido',enlace,'Gracias por comprar en Handle Kraft.')
    enviar_correo(cliente.email,asunto,texto,html)
    return True

def enviar_correo_propuesta_lista(pedido):
    cliente=pedido.cliente
    if not cliente or not cliente.email:
        return False
    nombre=(getattr(cliente,'nombre','') or cliente.email).strip()
    enlace=url_for('cliente.detalle_pedido',pedido_id=pedido.id,_external=True)
    descripcion='Handle Kraft preparó una propuesta de diseño para tu pedido personalizado. Revísala desde tu cuenta y apruébala si estás conforme.'
    texto=f'''Hola {nombre}:

{descripcion}

Pedido: {pedido.numero}
Estado: Esperando aprobación del diseño

Puedes revisar la propuesta aquí:
{enlace}

Handle Kraft
'''
    contenido=f'''
<p>{escape(descripcion)}</p>
<div style="background:#f8f6f3;padding:18px;margin:20px 0">
<p style="margin-top:0"><strong>Pedido:</strong> {escape(pedido.numero)}</p>
<p style="margin-bottom:0"><strong>Estado:</strong> Esperando aprobación del diseño</p>
</div>
<p>Si la propuesta está correcta, puedes aprobarla directamente desde el detalle de tu pedido.</p>
'''
    html=plantilla_correo('Tu propuesta de diseño está lista',escape(nombre),contenido,'Revisar propuesta',enlace,'Revisa cuidadosamente el diseño antes de aprobarlo.')
    enviar_correo(cliente.email,f'Tu propuesta de diseño está lista para {pedido.numero} | Handle Kraft',texto,html)
    return True

def enviar_correo_estado_pedido(pedido,nuevo_estado):
    cliente=pedido.cliente
    if not cliente or not cliente.email:
        return False
    configuracion={
        EstadoPedido.EN_PRODUCCION:{
            'titulo':'Tu pedido está en producción',
            'asunto':f'Tu pedido {pedido.numero} está en producción | Handle Kraft',
            'descripcion':'Tu pedido ya entró en producción y nuestro equipo comenzó a prepararlo.',
            'estado':'En producción',
            'nota':'Te avisaremos cuando tu pedido avance a la siguiente etapa.'
        },
        EstadoPedido.LISTO_PARA_RETIRO:{
            'titulo':'Tu pedido está listo para retiro',
            'asunto':f'Tu pedido {pedido.numero} está listo para retiro | Handle Kraft',
            'descripcion':'Tu pedido ya está preparado y disponible para retiro en local.',
            'estado':'Listo para retiro',
            'nota':'Revisa el detalle de tu pedido y coordina el horario antes de venir a retirarlo.'
        },
        EstadoPedido.EN_CAMINO:{
            'titulo':'Tu pedido va en camino',
            'asunto':f'Tu pedido {pedido.numero} va en camino | Handle Kraft',
            'descripcion':'Tu pedido ya salió a despacho y se encuentra en camino.',
            'estado':'En camino',
            'nota':'Puedes revisar el transportista y código de seguimiento desde el detalle de tu pedido.'
        },
        EstadoPedido.ENTREGADO:{
            'titulo':'Tu pedido fue entregado',
            'asunto':f'Pedido {pedido.numero} entregado | Handle Kraft',
            'descripcion':'Tu pedido fue marcado como entregado correctamente. Gracias por confiar en Handle Kraft.',
            'estado':'Entregado',
            'nota':'Gracias por comprar en Handle Kraft.'
        }
    }.get(nuevo_estado)
    if not configuracion:
        return False
    nombre=(getattr(cliente,'nombre','') or cliente.email).strip()
    enlace=url_for('cliente.detalle_pedido',pedido_id=pedido.id,_external=True)
    detalle_envio_texto=''
    detalle_envio_html=''
    if nuevo_estado==EstadoPedido.EN_CAMINO and pedido.tipo_entrega=='despacho':
        transportista=nombre_transportista(pedido.transportista_envio)
        codigo=pedido.codigo_seguimiento or 'No informado'
        detalle_envio_texto=f'''
Transportista: {transportista}
Modalidad: Envío por pagar
Código de seguimiento: {codigo}'''
        detalle_envio_html=f'''
<p>
<strong>Transportista:</strong> {escape(transportista)}<br>
<strong>Modalidad:</strong> Envío por pagar<br>
<strong>Código de seguimiento:</strong> {escape(codigo)}
</p>
'''
    texto=f'''Hola {nombre}:

{configuracion["descripcion"]}

Pedido: {pedido.numero}
Estado: {configuracion["estado"]}{detalle_envio_texto}

Puedes revisar tu pedido aquí:
{enlace}

Handle Kraft
'''
    contenido=f'''
<p>{escape(configuracion["descripcion"])}</p>
<div style="background:#f8f6f3;padding:18px;margin:20px 0">
<p style="margin-top:0"><strong>Pedido:</strong> {escape(pedido.numero)}</p>
<p><strong>Estado:</strong> {escape(configuracion["estado"])}</p>
{detalle_envio_html}
</div>
'''
    html=plantilla_correo(configuracion['titulo'],escape(nombre),contenido,'Ver mi pedido',enlace,configuracion['nota'])
    enviar_correo(cliente.email,configuracion['asunto'],texto,html)
    return True

def actualizar_resumen_producto(producto):
    variantes_activas=[variante for variante in producto.variantes if variante.activa]
    producto.stock=sum(variante.stock for variante in variantes_activas)
    precios=[]
    for variante in variantes_activas:
        for tramo in variante.tramos_precios:
            if tramo.activo and not tramo.personalizado:
                precios.append(tramo.precio_unitario)
    producto.precio=min(precios) if precios else Decimal('0')
    try:
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()

def obtener_carpeta_propuestas():
    carpeta=os.path.join(current_app.root_path,'static',CARPETA_PROPUESTAS_RELATIVA)
    os.makedirs(carpeta,exist_ok=True)
    return carpeta

def obtener_carpeta_productos():
    carpeta=os.path.join(current_app.root_path,'static',CARPETA_PRODUCTOS_RELATIVA)
    os.makedirs(carpeta,exist_ok=True)
    return carpeta

def detectar_tipo_imagen_producto(archivo):
    posicion=archivo.stream.tell()
    cabecera=archivo.stream.read(16)
    archivo.stream.seek(posicion)
    if cabecera.startswith(b'\x89PNG\r\n\x1a\n'):
        return 'png'
    if cabecera.startswith(b'\xff\xd8\xff'):
        return 'jpg'
    if len(cabecera)>=12 and cabecera[:4]==b'RIFF' and cabecera[8:12]==b'WEBP':
        return 'webp'
    return None

def validar_imagen_producto(archivo):
    if not archivo or not archivo.filename:
        return False,'Debes seleccionar una imagen.'
    nombre_seguro=secure_filename(archivo.filename)
    if not nombre_seguro or '.' not in nombre_seguro:
        return False,'La imagen no tiene una extensión válida.'
    extension=nombre_seguro.rsplit('.',1)[1].lower()
    if extension not in EXTENSIONES_IMAGEN_PRODUCTO_PERMITIDAS:
        return False,'La imagen debe ser PNG, JPG, JPEG o WEBP.'
    archivo.stream.seek(0,os.SEEK_END)
    tamano=archivo.stream.tell()
    archivo.stream.seek(0)
    if tamano<=0:
        return False,'La imagen seleccionada está vacía.'
    if tamano>TAMANO_MAXIMO_IMAGEN_PRODUCTO:
        return False,'La imagen no puede superar los 5 MB.'
    tipo_real=detectar_tipo_imagen_producto(archivo)
    if tipo_real is None:
        return False,'El archivo seleccionado no corresponde a una imagen permitida.'
    extension_esperada='jpg' if extension in {'jpg','jpeg'} else extension
    if tipo_real!=extension_esperada:
        return False,'La extensión de la imagen no coincide con su contenido.'
    return True,extension_esperada

def guardar_imagen_producto(archivo,codigo):
    valido,resultado=validar_imagen_producto(archivo)
    if not valido:
        return False,resultado
    extension=resultado
    codigo_seguro=secure_filename(codigo.lower()) or 'producto'
    nombre_archivo=f'{codigo_seguro}_{uuid.uuid4().hex}.{extension}'
    carpeta=obtener_carpeta_productos()
    ruta_absoluta=os.path.join(carpeta,nombre_archivo)
    ruta_relativa=os.path.join(CARPETA_PRODUCTOS_RELATIVA,nombre_archivo).replace('\\','/')
    try:
        archivo.save(ruta_absoluta)
    except OSError:
        return False,'No fue posible guardar la imagen del producto.'
    return True,ruta_relativa

def es_imagen_producto_gestionada(ruta_relativa):
    if not ruta_relativa:
        return False
    ruta_normalizada=str(ruta_relativa).replace('\\','/').lstrip('/')
    return ruta_normalizada.startswith('uploads/productos/')

def detectar_tipo_propuesta(archivo):
    posicion=archivo.stream.tell()
    cabecera=archivo.stream.read(16)
    archivo.stream.seek(posicion)
    if cabecera.startswith(b'\x89PNG\r\n\x1a\n'):
        return 'png'
    if cabecera.startswith(b'\xff\xd8\xff'):
        return 'jpg'
    if len(cabecera)>=12 and cabecera[:4]==b'RIFF' and cabecera[8:12]==b'WEBP':
        return 'webp'
    if cabecera.startswith(b'%PDF-'):
        return 'pdf'
    return None

def validar_propuesta(archivo):
    if not archivo or not archivo.filename:
        return False,'Debes seleccionar una propuesta de diseño.'
    nombre_seguro=secure_filename(archivo.filename)
    if not nombre_seguro or '.' not in nombre_seguro:
        return False,'El archivo de la propuesta no tiene una extensión válida.'
    extension=nombre_seguro.rsplit('.',1)[1].lower()
    if extension not in EXTENSIONES_PROPUESTA_PERMITIDAS:
        return False,'La propuesta debe ser PNG, JPG, JPEG, WEBP o PDF.'
    archivo.stream.seek(0,os.SEEK_END)
    tamano=archivo.stream.tell()
    archivo.stream.seek(0)
    if tamano<=0:
        return False,'El archivo de la propuesta está vacío.'
    if tamano>TAMANO_MAXIMO_PROPUESTA:
        return False,'La propuesta no puede superar los 10 MB.'
    tipo_real=detectar_tipo_propuesta(archivo)
    if tipo_real is None:
        return False,'El archivo seleccionado no corresponde a un formato permitido.'
    extension_esperada='jpg' if extension in {'jpg','jpeg'} else extension
    if tipo_real!=extension_esperada:
        return False,'La extensión del archivo no coincide con su contenido.'
    return True,extension

def eliminar_archivo_estatico(ruta_relativa):
    if not ruta_relativa:
        return
    carpeta_static=os.path.abspath(os.path.join(current_app.root_path,'static'))
    ruta_absoluta=os.path.abspath(os.path.join(carpeta_static,ruta_relativa))
    if not ruta_absoluta.startswith(carpeta_static+os.sep):
        return
    if os.path.isfile(ruta_absoluta):
        try:
            os.remove(ruta_absoluta)
        except OSError:
            pass

@admin_bp.route('/panel')
@admin_required
def panel_admin():
    productos=Producto.query.order_by(Producto.creado_en.desc()).all()
    categorias=Categoria.query.order_by(Categoria.nombre.asc()).all()
    pedidos_recientes=Pedido.query.filter(Pedido.estado.notin_([EstadoPedido.ENTREGADO,EstadoPedido.CANCELADO])).order_by(Pedido.visto_admin.asc(),Pedido.creado_en.desc()).all()
    total_productos=Producto.query.count()
    productos_activos=Producto.query.filter_by(activo=True).count()
    pedidos_pendientes=Pedido.query.filter(Pedido.estado.notin_([EstadoPedido.ENTREGADO,EstadoPedido.CANCELADO])).count()
    pedidos_nuevos=Pedido.query.filter(Pedido.visto_admin.is_(False),Pedido.estado.notin_([EstadoPedido.ENTREGADO,EstadoPedido.CANCELADO])).count()
    return render_template('panel_admin.html',productos=productos,categorias=categorias,pedidos_recientes=pedidos_recientes,total_productos=total_productos,productos_activos=productos_activos,pedidos_pendientes=pedidos_pendientes,pedidos_nuevos=pedidos_nuevos)

@admin_bp.route('/notificaciones/pedidos',methods=['GET'])
@admin_required
def notificaciones_pedidos():
    cantidad=Pedido.query.filter(Pedido.visto_admin.is_(False),Pedido.estado.notin_([EstadoPedido.ENTREGADO,EstadoPedido.CANCELADO])).count()
    pedidos=Pedido.query.filter(Pedido.visto_admin.is_(False),Pedido.estado.notin_([EstadoPedido.ENTREGADO,EstadoPedido.CANCELADO])).order_by(Pedido.creado_en.desc()).limit(10).all()
    resultado=[]
    for pedido in pedidos:
        cliente_nombre=pedido.cliente.nombre if pedido.cliente else 'Cliente no disponible'
        resultado.append({
            'id':pedido.id,
            'numero':pedido.numero or f'HK-{pedido.id:06d}',
            'cliente':cliente_nombre,
            'total':int(pedido.total_clp or 0),
            'creado_en':pedido.creado_en.isoformat() if pedido.creado_en else None
        })
    return jsonify({'ok':True,'cantidad':cantidad,'pedidos_nuevos':pedidos_nuevos})

@admin_bp.route('/pedido/<int:pedido_id>/marcar-visto',methods=['POST'])
@admin_required
def marcar_pedido_visto(pedido_id):
    pedido=Pedido.query.get_or_404(pedido_id)
    if not pedido.visto_admin:
        pedido.visto_admin=True
        pedido.visto_admin_en=datetime.utcnow()
        try:
            db.session.commit()
        except SQLAlchemyError:
            db.session.rollback()
            return jsonify({'ok':False,'mensaje':'No fue posible marcar el pedido como visto.'}),500
    pedidos_nuevos=Pedido.query.filter(Pedido.visto_admin.is_(False),Pedido.estado.notin_([EstadoPedido.ENTREGADO,EstadoPedido.CANCELADO])).count()
    return jsonify({'ok':True,'pedido_id':pedido.id,'pedidos_nuevos':pedidos_nuevos})

@admin_bp.route('/pedidos-anteriores',methods=['GET'])
@admin_required
def pedidos_anteriores():
    pedidos=Pedido.query.filter(Pedido.estado.in_([EstadoPedido.ENTREGADO,EstadoPedido.CANCELADO])).order_by(Pedido.creado_en.desc()).all()
    return render_template('pedidos_anteriores.html',pedidos=pedidos)

@admin_bp.route('/pedido/<int:pedido_id>/despacho',methods=['POST'])
@admin_required
def actualizar_despacho_pedido(pedido_id):
    pedido=Pedido.query.get_or_404(pedido_id)
    if pedido.tipo_entrega!='despacho':
        flash('Este pedido corresponde a retiro en local y no requiere datos de despacho.','warning')
        return redirect(url_for('admin.panel_admin')+'#pedidos')
    transportista=limpiar_texto(request.form.get('transportista_envio')).lower()
    codigo_seguimiento=limpiar_texto(request.form.get('codigo_seguimiento'))
    accion=limpiar_texto(request.form.get('accion')).lower() or 'guardar'
    if transportista not in {'starken','chilexpress'}:
        flash('Selecciona Starken o Chilexpress como transportista.','danger')
        return redirect(url_for('admin.panel_admin')+'#pedidos')
    if len(codigo_seguimiento)>120:
        flash('El código de seguimiento no puede superar los 120 caracteres.','danger')
        return redirect(url_for('admin.panel_admin')+'#pedidos')
    if accion not in {'guardar','en_camino'}:
        flash('La acción de despacho seleccionada no es válida.','danger')
        return redirect(url_for('admin.panel_admin')+'#pedidos')
    if accion=='en_camino' and not codigo_seguimiento:
        flash('Ingresa el código de seguimiento antes de marcar el pedido como En camino.','warning')
        return redirect(url_for('admin.panel_admin')+'#pedidos')
    estado_anterior=pedido.estado
    pedido.transportista_envio=transportista
    pedido.modalidad_envio='por_pagar'
    pedido.codigo_seguimiento=codigo_seguimiento or None
    if accion=='en_camino' and pedido.estado!=EstadoPedido.EN_CAMINO:
        pedido.estado=EstadoPedido.EN_CAMINO
        db.session.add(HistorialEstadoPedido(
            pedido=pedido,
            usuario_id=current_user.id,
            estado_anterior=estado_anterior,
            estado_nuevo=EstadoPedido.EN_CAMINO,
            comentario=f'Pedido despachado por {nombre_transportista(transportista)} en modalidad por pagar. Código de seguimiento: {codigo_seguimiento}.'
        ))
    try:
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        flash('No fue posible guardar los datos de despacho.','danger')
        return redirect(url_for('admin.panel_admin')+'#pedidos')
    if accion=='en_camino' and estado_anterior!=EstadoPedido.EN_CAMINO:
        try:
            enviar_correo_estado_pedido(pedido,EstadoPedido.EN_CAMINO)
        except Exception:
            current_app.logger.exception('El pedido %s fue marcado En camino, pero no se pudo enviar el correo al cliente.',pedido.numero)
        flash('Despacho guardado y pedido marcado como En camino.','success')
    else:
        flash('Datos de despacho guardados correctamente.','success')
    return redirect(url_for('admin.panel_admin')+'#pedidos')

@admin_bp.route('/pedido/<int:pedido_id>/estado',methods=['POST'])
@admin_required
def cambiar_estado_pedido(pedido_id):
    pedido=Pedido.query.get_or_404(pedido_id)
    nuevo_estado=limpiar_texto(request.form.get('estado')).lower()
    estados_permitidos={
        EstadoPedido.RECIBIDO,
        EstadoPedido.EN_PRODUCCION,
        EstadoPedido.LISTO_PARA_RETIRO,
        EstadoPedido.EN_CAMINO,
        EstadoPedido.ENTREGADO
    }
    if nuevo_estado not in estados_permitidos:
        flash('El estado seleccionado no es válido.','danger')
        return redirect(url_for('admin.panel_admin')+'#pedidos')
    if nuevo_estado==EstadoPedido.LISTO_PARA_RETIRO and pedido.tipo_entrega!='retiro':
        flash('Solo los pedidos con retiro en local pueden marcarse como Listo para retiro.','warning')
        return redirect(url_for('admin.panel_admin')+'#pedidos')
    if nuevo_estado==EstadoPedido.EN_CAMINO:
        if pedido.tipo_entrega!='despacho':
            flash('Solo los pedidos con despacho pueden marcarse como En camino.','warning')
            return redirect(url_for('admin.panel_admin')+'#pedidos')
        if pedido.transportista_envio not in {'starken','chilexpress'} or not pedido.codigo_seguimiento:
            flash('Antes de marcar el pedido como En camino debes guardar el transportista y el código de seguimiento.','warning')
            return redirect(url_for('admin.panel_admin')+'#pedidos')
    estado_anterior=pedido.estado
    if estado_anterior==nuevo_estado:
        flash('El pedido ya se encuentra en ese estado.','info')
        return redirect(url_for('admin.panel_admin')+'#pedidos')
    pedido.estado=nuevo_estado
    historial=HistorialEstadoPedido(
        pedido=pedido,
        usuario_id=current_user.id,
        estado_anterior=estado_anterior,
        estado_nuevo=nuevo_estado,
        comentario='Estado actualizado desde el panel de administración de Handle Kraft.'
    )
    try:
        db.session.add(historial)
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        flash('No fue posible actualizar el estado del pedido.','danger')
        return redirect(url_for('admin.panel_admin')+'#pedidos')
    try:
        enviar_correo_estado_pedido(pedido,nuevo_estado)
    except Exception:
        current_app.logger.exception('El pedido %s cambió al estado %s, pero no se pudo enviar el correo al cliente.',pedido.numero,nuevo_estado)
    nombres_estado={
        EstadoPedido.RECIBIDO:'Recibido',
        EstadoPedido.EN_PRODUCCION:'En producción',
        EstadoPedido.LISTO_PARA_RETIRO:'Listo para retiro',
        EstadoPedido.EN_CAMINO:'En camino',
        EstadoPedido.ENTREGADO:'Entregado'
    }
    flash(f'Estado del pedido actualizado a {nombres_estado[nuevo_estado]}.','success')
    return redirect(url_for('admin.panel_admin')+'#pedidos')

@admin_bp.route('/pago/<int:pago_id>/confirmar',methods=['POST'])
@admin_required
def confirmar_pago_transferencia(pago_id):
    pago=Pago.query.get_or_404(pago_id)
    pedido=pago.pedido
    if not pedido:
        flash('No fue posible identificar el pedido asociado al pago.','danger')
        return redirect(url_for('admin.panel_admin')+'#pedidos')
    if pago.metodo!='transferencia':
        flash('Solo las transferencias bancarias se confirman manualmente desde este botón.','warning')
        return redirect(url_for('admin.panel_admin')+'#pedidos')
    if pago.estado==EstadoPago.PAGADO:
        flash('Este pago ya fue confirmado anteriormente.','info')
        return redirect(url_for('admin.panel_admin')+'#pedidos')
    if pago.estado not in {EstadoPago.PENDIENTE,EstadoPago.EN_REVISION}:
        flash('El estado actual de este pago no permite confirmarlo.','warning')
        return redirect(url_for('admin.panel_admin')+'#pedidos')
    estado_anterior=pedido.estado
    pago.estado=EstadoPago.PAGADO
    total_pagado=sum(Decimal(str(item.monto)) for item in pedido.pagos if item.estado==EstadoPago.PAGADO)
    total_pedido=Decimal(str(pedido.total_clp))
    saldo_restante=total_pedido-total_pagado
    if saldo_restante<0:
        saldo_restante=Decimal('0')
    pedido.saldo_pendiente=saldo_restante
    if pago.tipo==TipoPago.ABONO:
        nuevo_estado=EstadoPedido.ABONO_CONFIRMADO
    elif pago.tipo in {TipoPago.TOTAL,TipoPago.SALDO}:
        nuevo_estado=EstadoPedido.PAGADO if saldo_restante<=0 else EstadoPedido.SALDO_PENDIENTE
    else:
        db.session.rollback()
        flash('El tipo de pago registrado no es válido.','danger')
        return redirect(url_for('admin.panel_admin')+'#pedidos')
    pedido.estado=nuevo_estado
    historial=HistorialEstadoPedido(
        pedido=pedido,
        usuario_id=current_user.id,
        estado_anterior=estado_anterior,
        estado_nuevo=nuevo_estado,
        comentario='Transferencia bancaria confirmada manualmente por Handle Kraft después de verificar el pago en la cuenta bancaria.'
    )
    try:
        db.session.add(historial)
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        flash('No fue posible confirmar el pago.','danger')
        return redirect(url_for('admin.panel_admin')+'#pedidos')
    try:
        enviar_correo_pago_transferencia_confirmado(pedido,pago)
    except Exception:
        current_app.logger.exception('La transferencia del pedido %s fue confirmada, pero no se pudo enviar el correo al cliente.',pedido.numero)
    if pago.tipo==TipoPago.ABONO:
        mensaje='Abono del 10% confirmado correctamente. El pedido puede continuar con la preparación de la propuesta de diseño.'
    elif pago.tipo==TipoPago.SALDO:
        mensaje='Saldo confirmado correctamente. El pedido quedó pagado.' if nuevo_estado==EstadoPedido.PAGADO else 'Pago de saldo confirmado correctamente.'
    else:
        mensaje='Pago total confirmado correctamente.'
    flash(mensaje,'success')
    return redirect(url_for('admin.panel_admin')+'#pedidos')

@admin_bp.route('/personalizacion/<int:personalizacion_id>/propuesta',methods=['POST'])
@admin_required
def subir_propuesta_personalizacion(personalizacion_id):
    personalizacion=Personalizacion.query.get_or_404(personalizacion_id)
    pedido_item=personalizacion.pedido_item
    pedido=pedido_item.pedido if pedido_item else None
    if not pedido:
        flash('No fue posible identificar el pedido asociado a la personalización.','danger')
        return redirect(url_for('admin.panel_admin')+'#pedidos')
    abono_confirmado=any(pago.tipo==TipoPago.ABONO and pago.estado==EstadoPago.PAGADO for pago in pedido.pagos)
    if not abono_confirmado:
        flash('No puedes enviar una propuesta de diseño hasta que Handle Kraft confirme el abono inicial del 10%.','warning')
        return redirect(url_for('admin.panel_admin')+'#pedidos')
    archivo=request.files.get('propuesta')
    valido,resultado=validar_propuesta(archivo)
    if not valido:
        flash(resultado,'danger')
        return redirect(url_for('admin.panel_admin')+'#pedidos')
    extension=resultado
    nombre_archivo=f'propuesta_pedido_{pedido.id}_personalizacion_{personalizacion.id}_{uuid.uuid4().hex}.{extension}'
    carpeta=obtener_carpeta_propuestas()
    ruta_absoluta=os.path.join(carpeta,nombre_archivo)
    ruta_relativa=os.path.join(CARPETA_PROPUESTAS_RELATIVA,nombre_archivo).replace('\\','/')
    propuesta_anterior=personalizacion.propuesta_url
    estado_anterior=pedido.estado
    try:
        archivo.save(ruta_absoluta)
        personalizacion.propuesta_url=ruta_relativa
        personalizacion.aprobada=False
        personalizacion.aprobada_en=None
        if pedido.estado!=EstadoPedido.ESPERANDO_APROBACION:
            pedido.estado=EstadoPedido.ESPERANDO_APROBACION
            historial=HistorialEstadoPedido(
                pedido=pedido,
                usuario_id=current_user.id,
                estado_anterior=estado_anterior,
                estado_nuevo=EstadoPedido.ESPERANDO_APROBACION,
                comentario='Handle Kraft cargó una propuesta de diseño para aprobación del cliente.'
            )
            db.session.add(historial)
        db.session.commit()
    except (SQLAlchemyError,OSError):
        db.session.rollback()
        if os.path.isfile(ruta_absoluta):
            try:
                os.remove(ruta_absoluta)
            except OSError:
                pass
        flash('No fue posible guardar la propuesta de diseño.','danger')
        return redirect(url_for('admin.panel_admin')+'#pedidos')
    if propuesta_anterior and propuesta_anterior!=ruta_relativa:
        eliminar_archivo_estatico(propuesta_anterior)
    try:
        enviar_correo_propuesta_lista(pedido)
    except Exception:
        current_app.logger.exception('La propuesta del pedido %s fue guardada, pero no se pudo enviar el correo al cliente.',pedido.numero)
    flash('Propuesta de diseño enviada al cliente correctamente.','success')
    return redirect(url_for('admin.panel_admin')+'#pedidos')

@admin_bp.route('/producto/nuevo',methods=['GET','POST'])
@admin_required
def nuevo_producto():
    categorias=Categoria.query.filter_by(activa=True).order_by(Categoria.nombre.asc()).all()
    if request.method=='POST':
        codigo=limpiar_texto(request.form.get('codigo')).upper()
        nombre=limpiar_texto(request.form.get('nombre'))
        descripcion=limpiar_texto(request.form.get('descripcion'))
        imagen_url_manual=limpiar_texto(request.form.get('imagen_url')) or None
        archivo_imagen=request.files.get('imagen_producto')
        categoria_id=convertir_entero(request.form.get('categoria_id'),None)
        personalizable=convertir_booleano('personalizable')
        destacado=convertir_booleano('destacado')
        activo=request.form.get('activo')=='on' or request.form.get('activo') is None
        if not codigo:
            flash('Debes ingresar un código para el producto.','danger')
            return render_template('nuevo_producto.html',categorias=categorias)
        if not nombre:
            flash('Debes ingresar el nombre del producto.','danger')
            return render_template('nuevo_producto.html',categorias=categorias)
        producto_existente=Producto.query.filter_by(codigo=codigo).first()
        if producto_existente:
            flash('Ya existe un producto con ese código.','danger')
            return render_template('nuevo_producto.html',categorias=categorias)
        categoria=None
        if categoria_id:
            categoria=db.session.get(Categoria,categoria_id)
            if not categoria:
                flash('El tipo de producto seleccionado no existe.','danger')
                return render_template('nuevo_producto.html',categorias=categorias)
        imagen_url=imagen_url_manual
        imagen_nueva_guardada=None
        if archivo_imagen and archivo_imagen.filename:
            guardada,resultado=guardar_imagen_producto(archivo_imagen,codigo)
            if not guardada:
                flash(resultado,'danger')
                return render_template('nuevo_producto.html',categorias=categorias)
            imagen_url=resultado
            imagen_nueva_guardada=resultado
        producto=Producto(
            codigo=codigo,
            nombre=nombre,
            descripcion=descripcion or None,
            imagen_url=imagen_url,
            categoria=categoria,
            personalizable=personalizable,
            destacado=destacado,
            activo=activo,
            marca='Handle Kraft',
            precio=Decimal('0'),
            stock=0
        )
        try:
            db.session.add(producto)
            db.session.commit()
        except SQLAlchemyError:
            db.session.rollback()
            if imagen_nueva_guardada:
                eliminar_archivo_estatico(imagen_nueva_guardada)
            flash('No fue posible crear el producto.','danger')
            return render_template('nuevo_producto.html',categorias=categorias)
        flash('Producto creado correctamente. Ahora puedes agregar sus presentaciones.','success')
        return redirect(url_for('admin.editar_producto',producto_id=producto.id))
    return render_template('nuevo_producto.html',categorias=categorias)

@admin_bp.route('/producto/<int:producto_id>/editar',methods=['GET','POST'])
@admin_required
def editar_producto(producto_id):
    producto=Producto.query.get_or_404(producto_id)
    categorias=Categoria.query.filter_by(activa=True).order_by(Categoria.nombre.asc()).all()
    if request.method=='POST':
        codigo=limpiar_texto(request.form.get('codigo')).upper()
        nombre=limpiar_texto(request.form.get('nombre'))
        descripcion=limpiar_texto(request.form.get('descripcion'))
        if 'imagen_url' in request.form:
            imagen_url_manual=limpiar_texto(request.form.get('imagen_url')) or None
        else:
            imagen_url_manual=producto.imagen_url
        archivo_imagen=request.files.get('imagen_producto')
        eliminar_imagen=convertir_booleano('eliminar_imagen')
        categoria_id=convertir_entero(request.form.get('categoria_id'),None)
        if not codigo or not nombre:
            flash('El código y el nombre son obligatorios.','danger')
            return render_template('editar_producto.html',producto=producto,categorias=categorias)
        codigo_duplicado=Producto.query.filter(
            Producto.codigo==codigo,
            Producto.id!=producto.id
        ).first()
        if codigo_duplicado:
            flash('Ya existe otro producto con ese código.','danger')
            return render_template('editar_producto.html',producto=producto,categorias=categorias)
        categoria=None
        if categoria_id:
            categoria=db.session.get(Categoria,categoria_id)
            if not categoria:
                flash('El tipo de producto seleccionado no existe.','danger')
                return render_template('editar_producto.html',producto=producto,categorias=categorias)
        imagen_anterior=producto.imagen_url
        imagen_url=imagen_url_manual
        imagen_nueva_guardada=None
        if archivo_imagen and archivo_imagen.filename:
            guardada,resultado=guardar_imagen_producto(archivo_imagen,codigo)
            if not guardada:
                flash(resultado,'danger')
                return render_template('editar_producto.html',producto=producto,categorias=categorias)
            imagen_url=resultado
            imagen_nueva_guardada=resultado
        elif eliminar_imagen:
            imagen_url=None
        producto.codigo=codigo
        producto.nombre=nombre
        producto.descripcion=descripcion or None
        producto.imagen_url=imagen_url
        producto.categoria=categoria
        producto.personalizable=convertir_booleano('personalizable')
        producto.destacado=convertir_booleano('destacado')
        producto.activo=convertir_booleano('activo')
        try:
            db.session.commit()
        except SQLAlchemyError:
            db.session.rollback()
            if imagen_nueva_guardada:
                eliminar_archivo_estatico(imagen_nueva_guardada)
            flash('No fue posible actualizar el producto.','danger')
            return render_template('editar_producto.html',producto=producto,categorias=categorias)
        if imagen_anterior and imagen_anterior!=imagen_url and es_imagen_producto_gestionada(imagen_anterior):
            eliminar_archivo_estatico(imagen_anterior)
        if imagen_nueva_guardada:
            mensaje='Producto actualizado e imagen reemplazada correctamente.'
        elif eliminar_imagen and imagen_anterior:
            mensaje='Producto actualizado e imagen eliminada correctamente.'
        else:
            mensaje='Producto actualizado correctamente.'
        flash(mensaje,'success')
        return redirect(url_for('admin.editar_producto',producto_id=producto.id))
    return render_template('editar_producto.html',producto=producto,categorias=categorias)

@admin_bp.route('/producto/<int:producto_id>/eliminar',methods=['POST'])
@admin_required
def eliminar_producto(producto_id):
    producto=Producto.query.get_or_404(producto_id)
    producto.activo=False
    try:
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        flash('No fue posible desactivar el producto.','danger')
        return redirect(url_for('admin.panel_admin'))
    flash('Producto desactivado correctamente.','success')
    return redirect(url_for('admin.panel_admin'))

@admin_bp.route('/producto/<int:producto_id>/activar',methods=['POST'])
@admin_required
def activar_producto(producto_id):
    producto=Producto.query.get_or_404(producto_id)
    producto.activo=True
    try:
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        flash('No fue posible activar el producto.','danger')
        return redirect(url_for('admin.panel_admin'))
    flash('Producto activado correctamente.','success')
    return redirect(url_for('admin.panel_admin'))

def leer_tramos_iniciales(prefijo,personalizado,cantidad_minima,cantidad_maxima):
    tramos=[]
    for numero in range(1,4):
        desde_texto=limpiar_texto(request.form.get(f'{prefijo}_desde_{numero}'))
        hasta_texto=limpiar_texto(request.form.get(f'{prefijo}_hasta_{numero}'))
        precio_texto=limpiar_texto(request.form.get(f'{prefijo}_precio_{numero}'))
        if not desde_texto and not hasta_texto and not precio_texto:
            continue
        modalidad='personalizado' if personalizado else 'normal'
        if not desde_texto or not hasta_texto or not precio_texto:
            raise ValueError(f'Debes completar todos los campos del rango {numero} {modalidad}.')
        cantidad_desde=convertir_entero(desde_texto,0)
        cantidad_hasta=convertir_entero(hasta_texto,0)
        precio_unitario=convertir_decimal(precio_texto)
        if cantidad_desde<cantidad_minima:
            raise ValueError(f'El rango {numero} {modalidad} debe comenzar desde al menos {cantidad_minima} unidades.')
        if cantidad_hasta<cantidad_desde:
            raise ValueError(f'En el rango {numero} {modalidad}, la cantidad final no puede ser menor que la cantidad inicial.')
        if cantidad_hasta>cantidad_maxima:
            raise ValueError(f'El rango {numero} {modalidad} supera la cantidad máxima de {cantidad_maxima} unidades.')
        if precio_unitario<=0:
            raise ValueError(f'El precio del rango {numero} {modalidad} debe ser mayor que cero.')
        tramos.append({
            'cantidad_desde':cantidad_desde,
            'cantidad_hasta':cantidad_hasta,
            'precio_unitario':precio_unitario,
            'personalizado':personalizado
        })
    tramos.sort(key=lambda tramo:tramo['cantidad_desde'])
    for indice in range(1,len(tramos)):
        tramo_anterior=tramos[indice-1]
        tramo_actual=tramos[indice]
        if tramo_actual['cantidad_desde']<=tramo_anterior['cantidad_hasta']:
            modalidad='personalizado' if personalizado else 'normal'
            raise ValueError(f'Los rangos de precios {modalidad} no pueden superponerse.')
    return tramos

@admin_bp.route('/producto/<int:producto_id>/variante/nueva',methods=['POST'])
@admin_required
def nueva_variante(producto_id):
    producto=Producto.query.get_or_404(producto_id)
    sku=limpiar_texto(request.form.get('sku')).upper()
    color=limpiar_texto(request.form.get('color')) or 'Estándar'
    archivo_imagen=request.files.get('imagen_variante')
    ancho_cm=convertir_decimal(request.form.get('ancho_cm'))
    alto_cm=convertir_decimal(request.form.get('alto_cm'))
    fuelle_cm=convertir_decimal(request.form.get('fuelle_cm'))
    tipo_asa=limpiar_texto(request.form.get('tipo_asa')) or None
    gramaje=convertir_entero(request.form.get('gramaje'),None)
    stock=convertir_entero(request.form.get('stock'),0)
    minimo_sin_logo=convertir_entero(request.form.get('cantidad_minima_sin_logo'),10)
    minimo_con_logo=convertir_entero(request.form.get('cantidad_minima_con_logo'),100)
    cantidad_maxima=convertir_entero(request.form.get('cantidad_maxima'),1000)
    if not sku:
        flash('El SKU es obligatorio.','danger')
        return redirect(url_for('admin.editar_producto',producto_id=producto.id))
    if ancho_cm<=0 or alto_cm<=0:
        flash('Debes ingresar medidas válidas.','danger')
        return redirect(url_for('admin.editar_producto',producto_id=producto.id))
    if fuelle_cm<0:
        flash('La tercera medida o fuelle no puede ser negativa.','danger')
        return redirect(url_for('admin.editar_producto',producto_id=producto.id))
    if gramaje is not None and gramaje<=0:
        flash('El gramaje debe ser mayor que cero.','danger')
        return redirect(url_for('admin.editar_producto',producto_id=producto.id))
    if stock<0:
        flash('El stock no puede ser negativo.','danger')
        return redirect(url_for('admin.editar_producto',producto_id=producto.id))
    if minimo_sin_logo<=0:
        flash('La cantidad mínima debe ser mayor que cero.','danger')
        return redirect(url_for('admin.editar_producto',producto_id=producto.id))
    if producto.personalizable and minimo_con_logo<=0:
        flash('La cantidad mínima personalizada debe ser mayor que cero.','danger')
        return redirect(url_for('admin.editar_producto',producto_id=producto.id))
    if cantidad_maxima<=0:
        flash('La cantidad máxima debe ser mayor que cero.','danger')
        return redirect(url_for('admin.editar_producto',producto_id=producto.id))
    if minimo_sin_logo>cantidad_maxima:
        flash('La cantidad mínima no puede superar la cantidad máxima.','danger')
        return redirect(url_for('admin.editar_producto',producto_id=producto.id))
    if producto.personalizable and minimo_con_logo>cantidad_maxima:
        flash('El mínimo personalizado no puede superar la cantidad máxima.','danger')
        return redirect(url_for('admin.editar_producto',producto_id=producto.id))
    if VarianteProducto.query.filter_by(sku=sku).first():
        flash('Ya existe una presentación con ese SKU.','danger')
        return redirect(url_for('admin.editar_producto',producto_id=producto.id))
    try:
        tramos_sin_logo=leer_tramos_iniciales(
            prefijo='normal',
            personalizado=False,
            cantidad_minima=minimo_sin_logo,
            cantidad_maxima=cantidad_maxima
        )
        tramos_con_logo=leer_tramos_iniciales(
            prefijo='personal',
            personalizado=True,
            cantidad_minima=minimo_con_logo,
            cantidad_maxima=cantidad_maxima
        ) if producto.personalizable else []
    except ValueError as error:
        flash(str(error),'danger')
        return redirect(url_for('admin.editar_producto',producto_id=producto.id))
    if not tramos_sin_logo:
        flash('Debes configurar al menos un precio para esta presentación.','danger')
        return redirect(url_for('admin.editar_producto',producto_id=producto.id))
    if producto.personalizable and not tramos_con_logo:
        flash('Este producto permite personalización. Debes configurar al menos un precio personalizado.','danger')
        return redirect(url_for('admin.editar_producto',producto_id=producto.id))
    imagen_nueva_guardada=None
    if archivo_imagen and archivo_imagen.filename:
        guardada,resultado=guardar_imagen_producto(archivo_imagen,f'{producto.codigo}_{sku}')
        if not guardada:
            flash(resultado,'danger')
            return redirect(url_for('admin.editar_producto',producto_id=producto.id))
        imagen_nueva_guardada=resultado
    variante=VarianteProducto(
        producto=producto,
        sku=sku,
        color=color,
        imagen_url=imagen_nueva_guardada,
        ancho_cm=ancho_cm,
        alto_cm=alto_cm,
        fuelle_cm=fuelle_cm if fuelle_cm>0 else None,
        tipo_asa=tipo_asa,
        gramaje=gramaje,
        stock=stock,
        cantidad_minima_sin_logo=minimo_sin_logo,
        cantidad_minima_con_logo=minimo_con_logo if producto.personalizable else minimo_sin_logo,
        cantidad_maxima=cantidad_maxima,
        activa=True
    )
    try:
        db.session.add(variante)
        db.session.flush()
        for datos in tramos_sin_logo:
            db.session.add(TramoPrecio(
                variante=variante,
                cantidad_desde=datos['cantidad_desde'],
                cantidad_hasta=datos['cantidad_hasta'],
                precio_unitario=datos['precio_unitario'],
                personalizado=False,
                activo=True
            ))
        for datos in tramos_con_logo:
            db.session.add(TramoPrecio(
                variante=variante,
                cantidad_desde=datos['cantidad_desde'],
                cantidad_hasta=datos['cantidad_hasta'],
                precio_unitario=datos['precio_unitario'],
                personalizado=True,
                activo=True
            ))
        db.session.flush()
        variantes_activas=[item for item in producto.variantes if item.activa]
        producto.stock=sum(item.stock for item in variantes_activas)
        precios_normales=[
            tramo.precio_unitario
            for item in variantes_activas
            for tramo in item.tramos_precios
            if tramo.activo and not tramo.personalizado
        ]
        producto.precio=min(precios_normales) if precios_normales else Decimal('0')
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        if imagen_nueva_guardada:
            eliminar_archivo_estatico(imagen_nueva_guardada)
        flash('No fue posible guardar la presentación y sus precios.','danger')
        return redirect(url_for('admin.editar_producto',producto_id=producto.id))
    cantidad_precios=len(tramos_sin_logo)+len(tramos_con_logo)
    flash(f'Presentación creada correctamente con {cantidad_precios} tramo(s) de precio.','success')
    return redirect(url_for('admin.editar_producto',producto_id=producto.id))

@admin_bp.route('/variante/<int:variante_id>/editar',methods=['POST'])
@admin_required
def editar_variante(variante_id):
    variante=VarianteProducto.query.get_or_404(variante_id)
    producto=variante.producto
    sku=limpiar_texto(request.form.get('sku')).upper()
    color=limpiar_texto(request.form.get('color')) or 'Estándar'
    archivo_imagen=request.files.get('imagen_variante')
    eliminar_imagen=convertir_booleano('eliminar_imagen_variante')
    ancho_cm=convertir_decimal(request.form.get('ancho_cm'))
    alto_cm=convertir_decimal(request.form.get('alto_cm'))
    fuelle_cm=convertir_decimal(request.form.get('fuelle_cm'))
    tipo_asa=limpiar_texto(request.form.get('tipo_asa')) or None
    gramaje=convertir_entero(request.form.get('gramaje'),None)
    stock=convertir_entero(request.form.get('stock'),0)
    minimo_sin_logo=convertir_entero(request.form.get('cantidad_minima_sin_logo'),10)
    minimo_con_logo=convertir_entero(request.form.get('cantidad_minima_con_logo'),100)
    cantidad_maxima=convertir_entero(request.form.get('cantidad_maxima'),1000)
    if not sku:
        flash('El SKU es obligatorio.','danger')
        return redirect(url_for('admin.editar_producto',producto_id=producto.id))
    if ancho_cm<=0 or alto_cm<=0:
        flash('Debes ingresar medidas válidas.','danger')
        return redirect(url_for('admin.editar_producto',producto_id=producto.id))
    if fuelle_cm<0:
        flash('La tercera medida o fuelle no puede ser negativa.','danger')
        return redirect(url_for('admin.editar_producto',producto_id=producto.id))
    if gramaje is not None and gramaje<=0:
        flash('El gramaje debe ser mayor que cero.','danger')
        return redirect(url_for('admin.editar_producto',producto_id=producto.id))
    if stock<0:
        flash('El stock no puede ser negativo.','danger')
        return redirect(url_for('admin.editar_producto',producto_id=producto.id))
    if minimo_sin_logo<=0:
        flash('La cantidad mínima estándar debe ser mayor que cero.','danger')
        return redirect(url_for('admin.editar_producto',producto_id=producto.id))
    if producto.personalizable and minimo_con_logo<=0:
        flash('La cantidad mínima personalizada debe ser mayor que cero.','danger')
        return redirect(url_for('admin.editar_producto',producto_id=producto.id))
    if cantidad_maxima<=0:
        flash('La cantidad máxima debe ser mayor que cero.','danger')
        return redirect(url_for('admin.editar_producto',producto_id=producto.id))
    if minimo_sin_logo>cantidad_maxima:
        flash('La cantidad mínima estándar no puede superar la cantidad máxima.','danger')
        return redirect(url_for('admin.editar_producto',producto_id=producto.id))
    if producto.personalizable and minimo_con_logo>cantidad_maxima:
        flash('La cantidad mínima personalizada no puede superar la cantidad máxima.','danger')
        return redirect(url_for('admin.editar_producto',producto_id=producto.id))
    sku_duplicado=VarianteProducto.query.filter(
        VarianteProducto.sku==sku,
        VarianteProducto.id!=variante.id
    ).first()
    if sku_duplicado:
        flash('Ya existe otra presentación con ese SKU.','danger')
        return redirect(url_for('admin.editar_producto',producto_id=producto.id))
    tramos_activos=[tramo for tramo in variante.tramos_precios if tramo.activo]
    tramos_normales=[tramo for tramo in tramos_activos if not tramo.personalizado]
    tramos_personalizados=[tramo for tramo in tramos_activos if tramo.personalizado]
    if tramos_normales and not any(
        tramo.cantidad_desde<=minimo_sin_logo<=tramo.cantidad_hasta
        for tramo in tramos_normales
    ):
        flash('El mínimo estándar debe estar cubierto por uno de los rangos de precio estándar existentes.','danger')
        return redirect(url_for('admin.editar_producto',producto_id=producto.id))
    if producto.personalizable and tramos_personalizados and not any(
        tramo.cantidad_desde<=minimo_con_logo<=tramo.cantidad_hasta
        for tramo in tramos_personalizados
    ):
        flash('El mínimo personalizado debe estar cubierto por uno de los rangos de precio personalizado existentes.','danger')
        return redirect(url_for('admin.editar_producto',producto_id=producto.id))
    if tramos_activos and any(tramo.cantidad_hasta>cantidad_maxima for tramo in tramos_activos):
        flash('La cantidad máxima no puede quedar por debajo de un rango de precio existente. Ajusta primero los rangos de precio.','danger')
        return redirect(url_for('admin.editar_producto',producto_id=producto.id))
    imagen_anterior=variante.imagen_url
    imagen_url=imagen_anterior
    imagen_nueva_guardada=None
    if archivo_imagen and archivo_imagen.filename:
        guardada,resultado=guardar_imagen_producto(archivo_imagen,f'{producto.codigo}_{sku}')
        if not guardada:
            flash(resultado,'danger')
            return redirect(url_for('admin.editar_producto',producto_id=producto.id))
        imagen_url=resultado
        imagen_nueva_guardada=resultado
    elif eliminar_imagen:
        imagen_url=None
    variante.sku=sku
    variante.color=color
    variante.imagen_url=imagen_url
    variante.ancho_cm=ancho_cm
    variante.alto_cm=alto_cm
    variante.fuelle_cm=fuelle_cm if fuelle_cm>0 else None
    variante.tipo_asa=tipo_asa
    variante.gramaje=gramaje
    variante.stock=stock
    variante.cantidad_minima_sin_logo=minimo_sin_logo
    variante.cantidad_minima_con_logo=minimo_con_logo if producto.personalizable else minimo_sin_logo
    variante.cantidad_maxima=cantidad_maxima
    try:
        db.session.flush()
        variantes_activas=[item for item in producto.variantes if item.activa]
        producto.stock=sum(item.stock for item in variantes_activas)
        precios_normales=[
            tramo.precio_unitario
            for item in variantes_activas
            for tramo in item.tramos_precios
            if tramo.activo and not tramo.personalizado
        ]
        producto.precio=min(precios_normales) if precios_normales else Decimal('0')
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        if imagen_nueva_guardada:
            eliminar_archivo_estatico(imagen_nueva_guardada)
        flash('No fue posible actualizar la presentación.','danger')
        return redirect(url_for('admin.editar_producto',producto_id=producto.id))
    if imagen_anterior and imagen_anterior!=imagen_url and es_imagen_producto_gestionada(imagen_anterior):
        eliminar_archivo_estatico(imagen_anterior)
    if imagen_nueva_guardada:
        mensaje='Presentación actualizada e imagen reemplazada correctamente.'
    elif eliminar_imagen and imagen_anterior:
        mensaje='Presentación actualizada e imagen eliminada correctamente.'
    else:
        mensaje='Presentación actualizada correctamente.'
    flash(mensaje,'success')
    return redirect(url_for('admin.editar_producto',producto_id=producto.id))

@admin_bp.route('/variante/<int:variante_id>/eliminar',methods=['POST'])
@admin_required
def eliminar_variante(variante_id):
    variante=VarianteProducto.query.get_or_404(variante_id)
    producto=variante.producto
    variante.activa=False
    try:
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        flash('No fue posible desactivar la presentación.','danger')
        return redirect(url_for('admin.editar_producto',producto_id=producto.id))
    actualizar_resumen_producto(producto)
    flash('Presentación desactivada correctamente.','success')
    return redirect(url_for('admin.editar_producto',producto_id=producto.id))

@admin_bp.route('/variante/<int:variante_id>/precio/nuevo',methods=['POST'])
@admin_required
def nuevo_tramo_precio(variante_id):
    variante=VarianteProducto.query.get_or_404(variante_id)
    cantidad_desde=convertir_entero(request.form.get('cantidad_desde'),0)
    cantidad_hasta=convertir_entero(request.form.get('cantidad_hasta'),0)
    precio_unitario=convertir_decimal(request.form.get('precio_unitario'))
    personalizado=convertir_booleano('personalizado')
    if cantidad_desde<=0:
        flash('La cantidad inicial debe ser mayor que cero.','danger')
        return redirect(url_for('admin.editar_producto',producto_id=variante.producto_id))
    if cantidad_hasta<cantidad_desde:
        flash('La cantidad final no puede ser menor que la cantidad inicial.','danger')
        return redirect(url_for('admin.editar_producto',producto_id=variante.producto_id))
    if cantidad_hasta>variante.cantidad_maxima:
        flash('El tramo supera la cantidad máxima permitida para la presentación.','danger')
        return redirect(url_for('admin.editar_producto',producto_id=variante.producto_id))
    if precio_unitario<=0:
        flash('El precio unitario debe ser mayor que cero.','danger')
        return redirect(url_for('admin.editar_producto',producto_id=variante.producto_id))
    tramo_superpuesto=TramoPrecio.query.filter(
        TramoPrecio.variante_id==variante.id,
        TramoPrecio.personalizado==personalizado,
        TramoPrecio.activo.is_(True),
        TramoPrecio.cantidad_desde<=cantidad_hasta,
        TramoPrecio.cantidad_hasta>=cantidad_desde
    ).first()
    if tramo_superpuesto:
        flash('Ese rango se cruza con otro tramo de precio.','danger')
        return redirect(url_for('admin.editar_producto',producto_id=variante.producto_id))
    tramo=TramoPrecio(
        variante=variante,
        cantidad_desde=cantidad_desde,
        cantidad_hasta=cantidad_hasta,
        precio_unitario=precio_unitario,
        personalizado=personalizado,
        activo=True
    )
    try:
        db.session.add(tramo)
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        flash('No fue posible agregar el precio.','danger')
        return redirect(url_for('admin.editar_producto',producto_id=variante.producto_id))
    actualizar_resumen_producto(variante.producto)
    flash('Tramo de precio agregado correctamente.','success')
    return redirect(url_for('admin.editar_producto',producto_id=variante.producto_id))

@admin_bp.route('/precio/<int:tramo_id>/eliminar',methods=['POST'])
@admin_required
def eliminar_tramo_precio(tramo_id):
    tramo=TramoPrecio.query.get_or_404(tramo_id)
    producto=tramo.variante.producto
    tramo.activo=False
    try:
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        flash('No fue posible eliminar el tramo de precio.','danger')
        return redirect(url_for('admin.editar_producto',producto_id=producto.id))
    actualizar_resumen_producto(producto)
    flash('Tramo de precio eliminado correctamente.','success')
    return redirect(url_for('admin.editar_producto',producto_id=producto.id))

@admin_bp.route('/categorias',methods=['GET'])
@admin_required
def listar_categorias():
    categorias=Categoria.query.order_by(Categoria.nombre.asc()).all()
    return render_template('categorias_admin.html',categorias=categorias)

@admin_bp.route('/categoria/nueva',methods=['GET','POST'])
@admin_required
def nueva_categoria():
    if request.method=='POST':
        nombre=limpiar_texto(request.form.get('nombre'))
        descripcion=limpiar_texto(request.form.get('descripcion'))
        activa=convertir_booleano('activa')
        if not nombre:
            flash('Debes ingresar un nombre para el tipo de producto.','danger')
            return render_template('nueva_categoria.html')
        categoria_existente=Categoria.query.filter(
            db.func.lower(Categoria.nombre)==nombre.lower()
        ).first()
        if categoria_existente:
            flash('Ya existe un tipo de producto con ese nombre.','danger')
            return render_template('nueva_categoria.html')
        categoria=Categoria(
            nombre=nombre,
            descripcion=descripcion or None,
            activa=activa
        )
        try:
            db.session.add(categoria)
            db.session.commit()
        except SQLAlchemyError:
            db.session.rollback()
            flash('No fue posible crear el tipo de producto.','danger')
            return render_template('nueva_categoria.html')
        flash('Tipo de producto creado correctamente.','success')
        return redirect(url_for('admin.listar_categorias'))
    return render_template('nueva_categoria.html')

@admin_bp.route('/categoria/<int:categoria_id>/editar',methods=['GET','POST'])
@admin_required
def editar_categoria(categoria_id):
    categoria=Categoria.query.get_or_404(categoria_id)
    if request.method=='POST':
        nombre=limpiar_texto(request.form.get('nombre'))
        descripcion=limpiar_texto(request.form.get('descripcion'))
        activa=convertir_booleano('activa')
        if not nombre:
            flash('Debes ingresar un nombre para el tipo de producto.','danger')
            return render_template('editar_categoria.html',categoria=categoria)
        categoria_duplicada=Categoria.query.filter(
            db.func.lower(Categoria.nombre)==nombre.lower(),
            Categoria.id!=categoria.id
        ).first()
        if categoria_duplicada:
            flash('Ya existe otro tipo de producto con ese nombre.','danger')
            return render_template('editar_categoria.html',categoria=categoria)
        categoria.nombre=nombre
        categoria.descripcion=descripcion or None
        categoria.activa=activa
        try:
            db.session.commit()
        except SQLAlchemyError:
            db.session.rollback()
            flash('No fue posible actualizar el tipo de producto.','danger')
            return render_template('editar_categoria.html',categoria=categoria)
        flash('Tipo de producto actualizado correctamente.','success')
        return redirect(url_for('admin.listar_categorias'))
    return render_template('editar_categoria.html',categoria=categoria)

@admin_bp.route('/categoria/<int:categoria_id>/desactivar',methods=['POST'])
@admin_required
def desactivar_categoria(categoria_id):
    categoria=Categoria.query.get_or_404(categoria_id)
    categoria.activa=False
    try:
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        flash('No fue posible desactivar el tipo de producto.','danger')
        return redirect(url_for('admin.listar_categorias'))
    flash('Tipo de producto desactivado correctamente.','success')
    return redirect(url_for('admin.listar_categorias'))

@admin_bp.route('/categoria/<int:categoria_id>/activar',methods=['POST'])
@admin_required
def activar_categoria(categoria_id):
    categoria=Categoria.query.get_or_404(categoria_id)
    categoria.activa=True
    try:
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        flash('No fue posible activar el tipo de producto.','danger')
        return redirect(url_for('admin.listar_categorias'))
    flash('Tipo de producto activado correctamente.','success')
    return redirect(url_for('admin.listar_categorias'))

@admin_bp.route('/categoria/<int:categoria_id>/eliminar',methods=['POST'])
@admin_required
def eliminar_categoria(categoria_id):
    categoria=Categoria.query.get_or_404(categoria_id)
    if Producto.query.filter_by(categoria_id=categoria.id).first():
        flash('No puedes eliminar este tipo de producto porque tiene productos asociados. Primero cambia esos productos de tipo o elimínalos.','warning')
        return redirect(url_for('admin.listar_categorias'))
    try:
        db.session.delete(categoria)
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        flash('No fue posible eliminar el tipo de producto.','danger')
        return redirect(url_for('admin.listar_categorias'))
    flash('Tipo de producto eliminado definitivamente.','success')
    return redirect(url_for('admin.listar_categorias'))