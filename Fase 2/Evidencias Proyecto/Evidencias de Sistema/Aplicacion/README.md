# Handle Kraft — Aplicación Web Ecommerce

## 1. Descripción del proyecto

**Handle Kraft** es una plataforma de comercio electrónico desarrollada para una empresa dedicada a la comercialización de bolsas de papel kraft y otros formatos de bolsas para negocios y emprendimientos.

El sistema tiene como finalidad digitalizar y optimizar el proceso comercial, permitiendo a los clientes consultar productos, seleccionar variantes, realizar pedidos, solicitar personalizaciones y efectuar pagos mediante una plataforma web.

La solución busca reducir la gestión manual de solicitudes, centralizar la información comercial y mejorar la trazabilidad de los pedidos.

Este proyecto fue desarrollado como parte del Proyecto de Título de la carrera de Ingeniería en Informática de Duoc UC.

## 2. Equipo de desarrollo

**Diego Flores Gallegos**
- Líder del proyecto y Scrum Master.
- Levantamiento y análisis de requerimientos.
- Desarrollo del backend y frontend.
- Integración de Webpay Plus.
- Integración de notificaciones mediante WhatsApp y correo electrónico.
- Implementación de funcionalidades de inteligencia artificial.
- Pruebas y validación del sistema.

**José Gómez**
- Desarrollo de la verificación de cuentas mediante correo electrónico.
- Implementación de la gestión de tokens de verificación.
- Migración de la base de datos a PostgreSQL.
- Participación en pruebas, interfaces y documentación.

## 3. Tecnologías utilizadas

| Tecnología | Utilización |
|---|---|
| Python | Lenguaje principal |
| Flask | Framework de desarrollo web |
| HTML | Estructura de las interfaces |
| CSS | Diseño y presentación visual |
| JavaScript | Interactividad del frontend |
| PostgreSQL | Sistema gestor de base de datos |
| SQLAlchemy | Mapeo objeto-relacional (ORM) |
| Flask-Login | Gestión de sesiones y autenticación |
| Flask-WTF | Protección CSRF y formularios |
| Transbank Webpay Plus | Procesamiento de pagos |
| Twilio | Notificaciones mediante WhatsApp |
| SMTP | Envío de correos electrónicos |
| OpenAI API | Funcionalidades de recomendación asistida por IA |

## 4. Funcionalidades principales

El sistema incorpora las siguientes funcionalidades:

- Registro e inicio de sesión de usuarios.
- Verificación de cuentas mediante correo electrónico y tokens.
- Recuperación de contraseña.
- Catálogo de productos con imágenes, precios y variantes.
- Carrito de compras.
- Gestión de pedidos y seguimiento de estados.
- Solicitudes de bolsas personalizadas con logotipo.
- Revisión de propuestas de personalización.
- Gestión de pagos y comprobantes.
- Integración con Webpay Plus.
- Notificaciones automáticas.
- Panel administrativo para gestionar productos y pedidos.
- Funcionalidades de recomendación de productos mediante inteligencia artificial.

La integración de Webpay Plus fue validada en un entorno de desarrollo e integración. Su operación comercial requiere configurar las credenciales correspondientes al ambiente de producción.

## 5. Estructura del código fuente

```text
Aplicacion/
├── routes/
├── static/
├── templates/
├── tests/
├── .gitignore
├── README.md
├── app.py
├── config.py
├── models.py
├── requirements.txt
├── seed.py
└── test_twilio.py
```

### Descripción de los componentes

- **routes/:** módulos que organizan las rutas y funcionalidades de la aplicación.
- **static/:** recursos estáticos, incluyendo hojas de estilo, archivos JavaScript e imágenes.
- **templates/:** plantillas HTML utilizadas por Flask.
- **tests/:** archivos destinados a pruebas del sistema.
- **app.py:** archivo principal de la aplicación.
- **config.py:** configuración general y lectura de variables de entorno.
- **models.py:** modelos de datos implementados mediante SQLAlchemy.
- **requirements.txt:** dependencias necesarias para ejecutar el proyecto.
- **seed.py:** script auxiliar de inicialización de datos.
- **test_twilio.py:** archivo de pruebas de la integración con Twilio.
- **.gitignore:** exclusiones de archivos locales y sensibles del control de versiones.

## 6. Requisitos para la ejecución

Para ejecutar el proyecto en un entorno local se requiere:

- Python en una versión compatible con las dependencias del proyecto.
- PostgreSQL.
- Acceso a la base de datos de Handle Kraft.
- Instalación de las bibliotecas indicadas en `requirements.txt`.
- Configuración de las variables de entorno requeridas por la aplicación.
- Credenciales válidas para los servicios externos que se deseen probar.

## 7. Instalación y configuración

### 7.1. Preparar el entorno virtual

Desde la carpeta `Aplicacion`, abrir una terminal y ejecutar:

```bash
python -m venv .venv
```

Activar el entorno virtual en Windows:

```powershell
.\.venv\Scripts\Activate.ps1
```

### 7.2. Instalar dependencias

```bash
pip install -r requirements.txt
```

### 7.3. Configurar PostgreSQL

Crear o restaurar la base de datos necesaria para la aplicación.

Los archivos correspondientes se encuentran en:

`Fase 2 / Evidencias Proyecto / Evidencias de Sistema / Base de datos`

Allí se dispone del script SQL, el respaldo de PostgreSQL y el diagrama entidad-relación editable.

### 7.4. Configurar variables de entorno

La aplicación requiere una configuración local adecuada para la conexión con PostgreSQL y los servicios externos utilizados.

Las credenciales y claves deben almacenarse en variables de entorno o archivos locales protegidos, nunca directamente en el repositorio público.

La variable `PUBLIC_BASE_URL` permite configurar la dirección pública utilizada en funcionalidades como los enlaces de verificación de correo.

### 7.5. Iniciar la aplicación

Una vez configurado el entorno, ejecutar:

```bash
python app.py
```

La dirección y el puerto utilizados dependerán de la configuración de ejecución definida en la aplicación.

## 8. Base de datos

Handle Kraft utiliza PostgreSQL como sistema gestor de base de datos relacional.

La estructura contempla entidades relacionadas con usuarios, productos, categorías, variantes, pedidos, detalles de pedidos, pagos, direcciones, personalizaciones e historial de estados.

Los scripts SQL, el respaldo y el diagrama editable se encuentran documentados en la carpeta `Base de datos`, dentro de `Evidencias de Sistema`.

## 9. Seguridad

La aplicación contempla mecanismos de autenticación, verificación de correo electrónico, gestión de sesiones y protección CSRF.

Por seguridad, no deben publicarse:

- Archivos `.env` con credenciales reales.
- Contraseñas de PostgreSQL.
- Claves secretas de Flask.
- Tokens de autenticación.
- Credenciales privadas de Transbank.
- Claves API de OpenAI.
- Credenciales de Twilio y SMTP.
- Información personal o comercial de clientes reales.

Los servicios externos deben configurarse mediante credenciales apropiadas para cada entorno de ejecución.

## 10. Pruebas y validación

Durante el desarrollo se realizaron pruebas funcionales de los principales procesos del sistema, incluyendo autenticación, gestión de productos, pedidos, verificación de correo y procesamiento de pagos en el entorno de integración.

El código fuente incluye archivos de pruebas para apoyar la revisión técnica de determinadas funcionalidades.

Las integraciones que requieren credenciales externas deben validarse con su configuración correspondiente.

## 11. Metodología de desarrollo

El proyecto fue gestionado mediante **Scrum**, con una planificación organizada en siete sprints de aproximadamente dos semanas.

La documentación del proyecto incluye historias de usuario, Sprint Planning, Sprint Backlog, Daily Scrum, Sprint Review y Sprint Retrospective.

Los registros respectivos se encuentran en:

`Fase 2 / Evidencias Proyecto / Evidencias de Documentación`

## 12. Propósito de esta entrega

Este repositorio contiene el código fuente de la aplicación Handle Kraft como evidencia del desarrollo del Proyecto de Título.

Su finalidad es permitir la revisión de la estructura del software, las funcionalidades implementadas, las integraciones y la arquitectura de la solución desarrollada.

---

**Proyecto:** Handle Kraft

**Carrera:** Ingeniería en Informática

**Institución:** Duoc UC — Sede Plaza Norte

**Año:** 2026
