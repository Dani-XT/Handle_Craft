from flask import Blueprint, jsonify, render_template

from models import Producto


product_bp = Blueprint(
    "product",
    __name__,
    url_prefix="/productos"
)


# =========================================================
# DETALLE PÚBLICO DEL PRODUCTO
# =========================================================

@product_bp.route("/<int:producto_id>")
def detalle_producto(producto_id):
    """
    Muestra el detalle público de un producto activo.

    El cliente puede revisar:
    - Presentaciones
    - Medidas
    - Colores
    - Stock
    - Cantidades
    - Precios
    - Personalización
    """

    producto = Producto.query.get_or_404(
        producto_id
    )

    # Nunca mostrar productos desactivados.
    if not producto.activo:
        return "Producto no disponible", 404

    # Solo se muestran presentaciones activas.
    variantes = [
        variante
        for variante in producto.variantes
        if variante.activa
    ]

    return render_template(
        "detalle_producto.html",
        producto=producto,
        variantes=variantes
    )


# =========================================================
# API PÚBLICA - LISTAR PRODUCTOS
# =========================================================

@product_bp.get("/api/")
def listar_productos():
    """
    API pública de solo lectura.

    Devuelve únicamente productos activos.
    No permite crear, modificar ni eliminar productos.
    """

    productos = (
        Producto.query
        .filter_by(activo=True)
        .order_by(Producto.nombre.asc())
        .all()
    )

    data = []

    for producto in productos:

        data.append(
            {
                "id": producto.id,
                "nombre": producto.nombre,
                "descripcion": producto.descripcion,
                "imagen_url": producto.imagen_url,
                "personalizable": producto.personalizable,
                "precio_desde": float(
                    producto.precio
                ),
                "stock_total": producto.stock,
                "tipo_producto": (
                    producto.categoria.nombre
                    if producto.categoria
                    else None
                )
            }
        )

    return jsonify(data)


# =========================================================
# API PÚBLICA - OBTENER PRODUCTO
# =========================================================

@product_bp.get("/api/<int:producto_id>")
def obtener_producto(producto_id):
    """
    API pública de solo lectura para consultar
    un producto activo y sus presentaciones.
    """

    producto = Producto.query.get_or_404(
        producto_id
    )

    if not producto.activo:

        return jsonify(
            {
                "error": "Producto no disponible"
            }
        ), 404

    variantes = []

    for variante in producto.variantes:

        if not variante.activa:
            continue

        precios = []

        for tramo in variante.tramos_precios:

            if not tramo.activo:
                continue

            precios.append(
                {
                    "cantidad_desde":
                        tramo.cantidad_desde,

                    "cantidad_hasta":
                        tramo.cantidad_hasta,

                    "precio_unitario":
                        float(
                            tramo.precio_unitario
                        ),

                    "personalizado":
                        tramo.personalizado
                }
            )

        variantes.append(
            {
                "id": variante.id,

                "color":
                    variante.color,

                "ancho_cm":
                    (
                        float(variante.ancho_cm)
                        if variante.ancho_cm is not None
                        else None
                    ),

                "alto_cm":
                    (
                        float(variante.alto_cm)
                        if variante.alto_cm is not None
                        else None
                    ),

                "fuelle_cm":
                    (
                        float(variante.fuelle_cm)
                        if variante.fuelle_cm is not None
                        else None
                    ),

                "tipo_asa":
                    variante.tipo_asa,

                "gramaje":
                    variante.gramaje,

                "stock":
                    variante.stock,

                "cantidad_minima_sin_logo":
                    variante.cantidad_minima_sin_logo,

                "cantidad_minima_con_logo":
                    variante.cantidad_minima_con_logo,

                "cantidad_maxima":
                    variante.cantidad_maxima,

                "precios":
                    precios
            }
        )

    return jsonify(
        {
            "id": producto.id,
            "nombre": producto.nombre,
            "descripcion": producto.descripcion,
            "imagen_url": producto.imagen_url,

            "tipo_producto": (
                producto.categoria.nombre
                if producto.categoria
                else None
            ),

            "personalizable":
                producto.personalizable,

            "precio_desde":
                float(producto.precio),

            "stock_total":
                producto.stock,

            "variantes":
                variantes
        }
    )