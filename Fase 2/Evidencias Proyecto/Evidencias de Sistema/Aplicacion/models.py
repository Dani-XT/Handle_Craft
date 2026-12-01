from datetime import datetime
from decimal import Decimal

from flask_login import UserMixin
from flask_sqlalchemy import SQLAlchemy


db = SQLAlchemy()


# =========================================================
# ROLES
# =========================================================

class Role:
    CLIENTE = "cliente"
    ADMIN = "admin"
    DESARROLLADOR = "desarrollador"

    # Roles antiguos mantenidos temporalmente
    # para no romper datos o referencias existentes.
    VENDEDOR = "vendedor"
    BODEGUERO = "bodeguero"
    CONTADOR = "contador"


# =========================================================
# ESTADOS DEL PEDIDO
# =========================================================

class EstadoPedido:
    RECIBIDO = "recibido"

    ABONO_PENDIENTE = "abono_pendiente"
    ABONO_CONFIRMADO = "abono_confirmado"

    EN_REVISION = "en_revision"
    ESPERANDO_APROBACION = "esperando_aprobacion"
    DISENO_APROBADO = "diseno_aprobado"

    SALDO_PENDIENTE = "saldo_pendiente"
    PAGADO = "pagado"

    EN_PRODUCCION = "en_produccion"
    LISTO_PARA_RETIRO = "listo_para_retiro"

    EN_CAMINO = "en_camino"
    ENTREGADO = "entregado"

    CANCELADO = "cancelado"


# =========================================================
# ESTADOS DEL PAGO
# =========================================================

class EstadoPago:
    PENDIENTE = "pendiente"
    EN_REVISION = "en_revision"
    PAGADO = "pagado"
    RECHAZADO = "rechazado"
    REEMBOLSADO = "reembolsado"


# =========================================================
# TIPOS DE PAGO
# =========================================================

class TipoPago:
    TOTAL = "total"
    ABONO = "abono"
    SALDO = "saldo"


# =========================================================
# USUARIO
# =========================================================

class Usuario(UserMixin, db.Model):
    __tablename__ = "usuario"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    nombre = db.Column(
        db.String(100),
        nullable=False
    )

    email = db.Column(
        db.String(120),
        unique=True,
        nullable=False,
        index=True
    )

    email_verificado = db.Column(
        db.Boolean,
        nullable=False,
        default=False
    )

    email_verificado_en = db.Column(
        db.DateTime,
        nullable=True
    )

    password_hash = db.Column(
        db.String(255),
        nullable=False
    )

    rol = db.Column(
        db.String(20),
        nullable=False,
        default=Role.CLIENTE,
        index=True
    )

    recibe_ofertas = db.Column(
        db.Boolean,
        nullable=False,
        default=True
    )

    activo = db.Column(
        db.Boolean,
        nullable=False,
        default=True
    )

    creado_en = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow
    )

    actualizado_en = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow,
        onupdate=datetime.utcnow
    )

    # =====================================================
    # DATOS HANDLE KRAFT
    # =====================================================

    nombre_marca = db.Column(
        db.String(150)
    )

    telefono = db.Column(
        db.String(30)
    )

    rut = db.Column(
        db.String(20)
    )

    # =====================================================
    # CAMPOS LEGADOS DE COMPATIBILIDAD
    #
    # Se mantienen mientras la base SQLite actual siga activa.
    # No forman parte del flujo actual de Handle Kraft.
    # =====================================================

    es_ferretero = db.Column(
        db.Boolean,
        nullable=False,
        default=False
    )

    nombre_ferreteria = db.Column(
        db.String(150)
    )

    rut_empresa = db.Column(
        db.String(20)
    )

    telefono_empresa = db.Column(
        db.String(20)
    )

    direccion_empresa = db.Column(
        db.String(255)
    )

    ferrecreditos = db.Column(
        db.Integer,
        nullable=False,
        default=0
    )

    # =====================================================
    # MÉTODOS
    # =====================================================

    def tiene_rol(self, *roles):
        return self.rol in roles

    def puede_administrar(self):
        return self.rol in {
            Role.ADMIN,
            Role.DESARROLLADOR
        }

    def __repr__(self):
        return f"<Usuario {self.email}>"


# =========================================================
# DIRECCIONES
# =========================================================

class Direccion(db.Model):
    __tablename__ = "direccion"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    usuario_id = db.Column(
        db.Integer,
        db.ForeignKey("usuario.id"),
        nullable=False,
        index=True
    )

    nombre_receptor = db.Column(
        db.String(120),
        nullable=False
    )

    telefono_receptor = db.Column(
        db.String(30),
        nullable=False
    )

    direccion = db.Column(
        db.String(255),
        nullable=False
    )

    numero = db.Column(
        db.String(20)
    )

    departamento = db.Column(
        db.String(30)
    )

    comuna = db.Column(
        db.String(100),
        nullable=False
    )

    region = db.Column(
        db.String(100),
        nullable=False
    )

    referencia = db.Column(
        db.String(255)
    )

    es_principal = db.Column(
        db.Boolean,
        nullable=False,
        default=False
    )

    creado_en = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow
    )

    usuario = db.relationship(
        "Usuario",
        backref=db.backref(
            "direcciones",
            lazy=True,
            cascade="all, delete-orphan"
        )
    )


# =========================================================
# TIPO DE PRODUCTO
#
# Internamente todavía se llama Categoria para mantener
# compatibilidad con la base SQLite actual.
# =========================================================

class Categoria(db.Model):
    __tablename__ = "categoria"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    nombre = db.Column(
        db.String(100),
        nullable=False,
        unique=True
    )

    descripcion = db.Column(
        db.String(255)
    )

    activa = db.Column(
        db.Boolean,
        nullable=False,
        default=True
    )

    creado_en = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow
    )

    def __repr__(self):
        return f"<Categoria {self.nombre}>"


# =========================================================
# PRODUCTO
# =========================================================

class Producto(db.Model):
    __tablename__ = "producto"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    codigo = db.Column(
        db.String(50),
        unique=True,
        nullable=False,
        index=True
    )

    nombre = db.Column(
        db.String(200),
        nullable=False
    )

    descripcion = db.Column(
        db.Text
    )

    imagen_url = db.Column(
        db.String(500)
    )

    categoria_id = db.Column(
        db.Integer,
        db.ForeignKey("categoria.id"),
        nullable=True
    )

    personalizable = db.Column(
        db.Boolean,
        nullable=False,
        default=True
    )

    activo = db.Column(
        db.Boolean,
        nullable=False,
        default=True
    )

    destacado = db.Column(
        db.Boolean,
        nullable=False,
        default=False
    )

    creado_en = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow
    )

    actualizado_en = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow,
        onupdate=datetime.utcnow
    )

    # =====================================================
    # CAMPOS RESUMEN
    #
    # Se mantienen porque actualmente el catálogo y panel
    # todavía los utilizan.
    # =====================================================

    marca = db.Column(
        db.String(100),
        nullable=False,
        default="Handle Kraft"
    )

    precio = db.Column(
        db.Numeric(12, 0),
        nullable=False,
        default=Decimal("0")
    )

    stock = db.Column(
        db.Integer,
        nullable=False,
        default=0
    )

    categoria = db.relationship(
        "Categoria",
        backref=db.backref(
            "productos",
            lazy=True
        )
    )

    def __repr__(self):
        return f"<Producto {self.nombre}>"


# =========================================================
# PRESENTACIONES / VARIANTES
# =========================================================

class VarianteProducto(db.Model):
    __tablename__ = "variante_producto"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    producto_id = db.Column(
        db.Integer,
        db.ForeignKey("producto.id"),
        nullable=False,
        index=True
    )

    sku = db.Column(
        db.String(80),
        unique=True,
        nullable=False,
        index=True
    )

    color = db.Column(
        db.String(50),
        nullable=False
    )

    imagen_url = db.Column(
        db.String(500),
        nullable=True
    )

    ancho_cm = db.Column(
        db.Numeric(8, 2),
        nullable=False
    )

    alto_cm = db.Column(
        db.Numeric(8, 2),
        nullable=False
    )

    fuelle_cm = db.Column(
        db.Numeric(8, 2)
    )

    tipo_asa = db.Column(
        db.String(80)
    )

    gramaje = db.Column(
        db.Integer
    )

    stock = db.Column(
        db.Integer,
        nullable=False,
        default=0
    )

    cantidad_minima_sin_logo = db.Column(
        db.Integer,
        nullable=False,
        default=10
    )

    cantidad_minima_con_logo = db.Column(
        db.Integer,
        nullable=False,
        default=50
    )

    cantidad_maxima = db.Column(
        db.Integer,
        nullable=False,
        default=1000
    )

    activa = db.Column(
        db.Boolean,
        nullable=False,
        default=True
    )

    creado_en = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow
    )

    actualizado_en = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow,
        onupdate=datetime.utcnow
    )

    producto = db.relationship(
        "Producto",
        backref=db.backref(
            "variantes",
            lazy=True,
            cascade="all, delete-orphan"
        )
    )

    def __repr__(self):
        return f"<VarianteProducto {self.sku}>"


# =========================================================
# TRAMOS DE PRECIO
# =========================================================

class TramoPrecio(db.Model):
    __tablename__ = "tramo_precio"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    variante_id = db.Column(
        db.Integer,
        db.ForeignKey("variante_producto.id"),
        nullable=False,
        index=True
    )

    cantidad_desde = db.Column(
        db.Integer,
        nullable=False
    )

    cantidad_hasta = db.Column(
        db.Integer,
        nullable=False
    )

    precio_unitario = db.Column(
        db.Numeric(12, 2),
        nullable=False
    )

    personalizado = db.Column(
        db.Boolean,
        nullable=False,
        default=False
    )

    activo = db.Column(
        db.Boolean,
        nullable=False,
        default=True
    )

    variante = db.relationship(
        "VarianteProducto",
        backref=db.backref(
            "tramos_precios",
            lazy=True,
            cascade="all, delete-orphan",
            order_by="TramoPrecio.cantidad_desde"
        )
    )

    def aplica_a(
        self,
        cantidad,
        personalizado=False
    ):
        return (
            self.activo
            and self.personalizado == personalizado
            and self.cantidad_desde
            <= cantidad
            <= self.cantidad_hasta
        )

    def __repr__(self):
        return (
            f"<TramoPrecio "
            f"{self.cantidad_desde}-"
            f"{self.cantidad_hasta}>"
        )


# =========================================================
# PEDIDO
# =========================================================

class Pedido(db.Model):
    __tablename__ = "pedido"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    # Identificador antiguo almacenado.
    # Visualmente utilizamos Pedido #000001 basado en ID.
    numero = db.Column(
        db.String(30),
        unique=True,
        index=True
    )

    cliente_id = db.Column(
        db.Integer,
        db.ForeignKey("usuario.id"),
        nullable=False,
        index=True
    )

    estado = db.Column(
        db.String(50),
        nullable=False,
        default=EstadoPedido.RECIBIDO,
        index=True
    )

    tipo_entrega = db.Column(
        db.String(20),
        nullable=False,
        default="despacho"
    )

    direccion = db.Column(
        db.String(255)
    )

    comuna = db.Column(
        db.String(100)
    )

    region = db.Column(
        db.String(100)
    )

    transportista_envio = db.Column(
        db.String(30)
    )

    modalidad_envio = db.Column(
        db.String(30),
        nullable=False,
        default="por_pagar"
    )

    codigo_seguimiento = db.Column(
        db.String(120)
    )

    costo_despacho = db.Column(
        db.Numeric(12, 0),
        nullable=False,
        default=Decimal("0")
    )

    subtotal_clp = db.Column(
        db.Numeric(12, 0),
        nullable=False,
        default=Decimal("0")
    )

    total_clp = db.Column(
        db.Numeric(12, 0),
        nullable=False,
        default=Decimal("0")
    )

    saldo_pendiente = db.Column(
        db.Numeric(12, 0),
        nullable=False,
        default=Decimal("0")
    )

    personalizado = db.Column(
        db.Boolean,
        nullable=False,
        default=False
    )

    # =====================================================
    # VISUALIZACIÓN DEL PEDIDO EN PANEL ADMIN
    # =====================================================

    visto_admin = db.Column(
        db.Boolean,
        nullable=False,
        default=False,
        index=True
    )

    visto_admin_en = db.Column(
        db.DateTime,
        nullable=True
    )

    observaciones_cliente = db.Column(
        db.Text
    )

    observaciones_internas = db.Column(
        db.Text
    )

    creado_en = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow
    )

    actualizado_en = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow,
        onupdate=datetime.utcnow
    )

    # Campo legado de compatibilidad con la base SQLite actual.
    moneda_origen = db.Column(
        db.String(10),
        nullable=False,
        default="CLP"
    )

    cliente = db.relationship(
        "Usuario",
        backref=db.backref(
            "pedidos",
            lazy=True
        )
    )

    def __repr__(self):
        return f"<Pedido {self.numero or self.id}>"


# =========================================================
# PRODUCTOS DEL PEDIDO
# =========================================================

class PedidoItem(db.Model):
    __tablename__ = "pedido_item"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    pedido_id = db.Column(
        db.Integer,
        db.ForeignKey("pedido.id"),
        nullable=False,
        index=True
    )

    producto_id = db.Column(
        db.Integer,
        db.ForeignKey("producto.id"),
        nullable=False
    )

    variante_id = db.Column(
        db.Integer,
        db.ForeignKey("variante_producto.id"),
        nullable=True
    )

    cantidad = db.Column(
        db.Integer,
        nullable=False
    )

    precio_unitario = db.Column(
        db.Numeric(12, 2),
        nullable=False
    )

    subtotal = db.Column(
        db.Numeric(12, 0),
        nullable=False,
        default=Decimal("0")
    )

    personalizado = db.Column(
        db.Boolean,
        nullable=False,
        default=False
    )

    pedido = db.relationship(
        "Pedido",
        backref=db.backref(
            "items",
            lazy=True,
            cascade="all, delete-orphan"
        )
    )

    producto = db.relationship(
        "Producto"
    )

    variante = db.relationship(
        "VarianteProducto"
    )


# PERSONALIZACIÓN


class Personalizacion(db.Model):
    __tablename__ = "personalizacion"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    pedido_item_id = db.Column(
        db.Integer,
        db.ForeignKey("pedido_item.id"),
        nullable=False,
        unique=True
    )

    logo_url = db.Column(
        db.String(500),
        nullable=False
    )

    propuesta_url = db.Column(
        db.String(500)
    )

    color_impresion = db.Column(
        db.String(50),
        nullable=False,
        default="un color"
    )

    texto_adicional = db.Column(
        db.String(255)
    )

    observaciones = db.Column(
        db.Text
    )

    aprobada = db.Column(
        db.Boolean,
        nullable=False,
        default=False
    )

    aprobada_en = db.Column(
        db.DateTime
    )

    creado_en = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow
    )

    actualizado_en = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow,
        onupdate=datetime.utcnow
    )

    pedido_item = db.relationship(
        "PedidoItem",
        backref=db.backref(
            "personalizacion",
            uselist=False,
            cascade="all, delete-orphan"
        )
    )



# PAGOS


class Pago(db.Model):
    __tablename__ = "pago"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    pedido_id = db.Column(
        db.Integer,
        db.ForeignKey("pedido.id"),
        nullable=False,
        index=True
    )

    tipo = db.Column(
        db.String(20),
        nullable=False,
        default=TipoPago.TOTAL
    )

    metodo = db.Column(
        db.String(30),
        nullable=False
    )

    estado = db.Column(
        db.String(20),
        nullable=False,
        default=EstadoPago.PENDIENTE
    )

    monto = db.Column(
        db.Numeric(12, 0),
        nullable=False
    )

    referencia_externa = db.Column(
        db.String(150)
    )

    comprobante_url = db.Column(
        db.String(500)
    )

    creado_en = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow
    )

    actualizado_en = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow,
        onupdate=datetime.utcnow
    )

    pedido = db.relationship(
        "Pedido",
        backref=db.backref(
            "pagos",
            lazy=True,
            cascade="all, delete-orphan"
        )
    )



# HISTORIAL DE ESTADOS


class HistorialEstadoPedido(db.Model):
    __tablename__ = "historial_estado_pedido"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    pedido_id = db.Column(
        db.Integer,
        db.ForeignKey("pedido.id"),
        nullable=False,
        index=True
    )

    usuario_id = db.Column(
        db.Integer,
        db.ForeignKey("usuario.id"),
        nullable=True
    )

    estado_anterior = db.Column(
        db.String(50)
    )

    estado_nuevo = db.Column(
        db.String(50),
        nullable=False
    )

    comentario = db.Column(
        db.String(500)
    )

    creado_en = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow
    )

    pedido = db.relationship(
        "Pedido",
        backref=db.backref(
            "historial_estados",
            lazy=True,
            cascade="all, delete-orphan",
            order_by="HistorialEstadoPedido.creado_en"
        )
    )

    usuario = db.relationship(
        "Usuario"
    )