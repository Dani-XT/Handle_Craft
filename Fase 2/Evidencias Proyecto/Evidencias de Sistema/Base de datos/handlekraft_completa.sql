--
-- PostgreSQL database dump
--

\restrict ss5N0qcNYQEADdcrtcDOXVQygoUb0tOxgCBpZ0GInKaL9y8CLVNCezDPMfsQk4c

-- Dumped from database version 17.12
-- Dumped by pg_dump version 17.12

-- Started on 2026-12-01 03:15:08

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET transaction_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- TOC entry 217 (class 1259 OID 16389)
-- Name: categoria; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.categoria (
    id integer NOT NULL,
    nombre character varying(100) NOT NULL,
    descripcion character varying(255),
    activa boolean NOT NULL,
    creado_en timestamp without time zone NOT NULL
);


ALTER TABLE public.categoria OWNER TO postgres;

--
-- TOC entry 218 (class 1259 OID 16392)
-- Name: categoria_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.categoria_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.categoria_id_seq OWNER TO postgres;

--
-- TOC entry 4926 (class 0 OID 0)
-- Dependencies: 218
-- Name: categoria_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.categoria_id_seq OWNED BY public.categoria.id;


--
-- TOC entry 219 (class 1259 OID 16393)
-- Name: direccion; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.direccion (
    id integer NOT NULL,
    usuario_id integer NOT NULL,
    nombre_receptor character varying(120) NOT NULL,
    telefono_receptor character varying(30) NOT NULL,
    direccion character varying(255) NOT NULL,
    numero character varying(20),
    departamento character varying(30),
    comuna character varying(100) NOT NULL,
    region character varying(100) NOT NULL,
    referencia character varying(255),
    es_principal boolean NOT NULL,
    creado_en timestamp without time zone NOT NULL
);


ALTER TABLE public.direccion OWNER TO postgres;

--
-- TOC entry 220 (class 1259 OID 16398)
-- Name: direccion_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.direccion_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.direccion_id_seq OWNER TO postgres;

--
-- TOC entry 4927 (class 0 OID 0)
-- Dependencies: 220
-- Name: direccion_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.direccion_id_seq OWNED BY public.direccion.id;


--
-- TOC entry 221 (class 1259 OID 16399)
-- Name: historial_estado_pedido; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.historial_estado_pedido (
    id integer NOT NULL,
    pedido_id integer NOT NULL,
    usuario_id integer,
    estado_anterior character varying(50),
    estado_nuevo character varying(50) NOT NULL,
    comentario character varying(500),
    creado_en timestamp without time zone NOT NULL
);


ALTER TABLE public.historial_estado_pedido OWNER TO postgres;

--
-- TOC entry 222 (class 1259 OID 16404)
-- Name: historial_estado_pedido_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.historial_estado_pedido_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.historial_estado_pedido_id_seq OWNER TO postgres;

--
-- TOC entry 4928 (class 0 OID 0)
-- Dependencies: 222
-- Name: historial_estado_pedido_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.historial_estado_pedido_id_seq OWNED BY public.historial_estado_pedido.id;


--
-- TOC entry 223 (class 1259 OID 16405)
-- Name: pago; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.pago (
    id integer NOT NULL,
    pedido_id integer NOT NULL,
    tipo character varying(20) NOT NULL,
    metodo character varying(30) NOT NULL,
    estado character varying(20) NOT NULL,
    monto numeric(12,0) NOT NULL,
    referencia_externa character varying(150),
    comprobante_url character varying(500),
    creado_en timestamp without time zone NOT NULL,
    actualizado_en timestamp without time zone NOT NULL
);


ALTER TABLE public.pago OWNER TO postgres;

--
-- TOC entry 224 (class 1259 OID 16410)
-- Name: pago_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.pago_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.pago_id_seq OWNER TO postgres;

--
-- TOC entry 4929 (class 0 OID 0)
-- Dependencies: 224
-- Name: pago_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.pago_id_seq OWNED BY public.pago.id;


--
-- TOC entry 225 (class 1259 OID 16411)
-- Name: pedido; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.pedido (
    id integer NOT NULL,
    numero character varying(30),
    cliente_id integer NOT NULL,
    estado character varying(50) NOT NULL,
    tipo_entrega character varying(20) NOT NULL,
    direccion character varying(255),
    comuna character varying(100),
    region character varying(100),
    transportista_envio character varying(30),
    modalidad_envio character varying(30) NOT NULL,
    codigo_seguimiento character varying(120),
    costo_despacho numeric(12,0) NOT NULL,
    subtotal_clp numeric(12,0) NOT NULL,
    total_clp numeric(12,0) NOT NULL,
    saldo_pendiente numeric(12,0) NOT NULL,
    personalizado boolean NOT NULL,
    visto_admin boolean NOT NULL,
    visto_admin_en timestamp without time zone,
    observaciones_cliente text,
    observaciones_internas text,
    creado_en timestamp without time zone NOT NULL,
    actualizado_en timestamp without time zone NOT NULL,
    moneda_origen character varying(10) NOT NULL
);


ALTER TABLE public.pedido OWNER TO postgres;

--
-- TOC entry 226 (class 1259 OID 16416)
-- Name: pedido_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.pedido_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.pedido_id_seq OWNER TO postgres;

--
-- TOC entry 4930 (class 0 OID 0)
-- Dependencies: 226
-- Name: pedido_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.pedido_id_seq OWNED BY public.pedido.id;


--
-- TOC entry 227 (class 1259 OID 16417)
-- Name: pedido_item; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.pedido_item (
    id integer NOT NULL,
    pedido_id integer NOT NULL,
    producto_id integer NOT NULL,
    variante_id integer,
    cantidad integer NOT NULL,
    precio_unitario numeric(12,2) NOT NULL,
    subtotal numeric(12,0) NOT NULL,
    personalizado boolean NOT NULL
);


ALTER TABLE public.pedido_item OWNER TO postgres;

--
-- TOC entry 228 (class 1259 OID 16420)
-- Name: pedido_item_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.pedido_item_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.pedido_item_id_seq OWNER TO postgres;

--
-- TOC entry 4931 (class 0 OID 0)
-- Dependencies: 228
-- Name: pedido_item_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.pedido_item_id_seq OWNED BY public.pedido_item.id;


--
-- TOC entry 229 (class 1259 OID 16421)
-- Name: personalizacion; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.personalizacion (
    id integer NOT NULL,
    pedido_item_id integer NOT NULL,
    logo_url character varying(500) NOT NULL,
    propuesta_url character varying(500),
    color_impresion character varying(50) NOT NULL,
    texto_adicional character varying(255),
    observaciones text,
    aprobada boolean NOT NULL,
    aprobada_en timestamp without time zone,
    creado_en timestamp without time zone NOT NULL,
    actualizado_en timestamp without time zone NOT NULL
);


ALTER TABLE public.personalizacion OWNER TO postgres;

--
-- TOC entry 230 (class 1259 OID 16426)
-- Name: personalizacion_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.personalizacion_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.personalizacion_id_seq OWNER TO postgres;

--
-- TOC entry 4932 (class 0 OID 0)
-- Dependencies: 230
-- Name: personalizacion_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.personalizacion_id_seq OWNED BY public.personalizacion.id;


--
-- TOC entry 231 (class 1259 OID 16427)
-- Name: producto; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.producto (
    id integer NOT NULL,
    codigo character varying(50) NOT NULL,
    nombre character varying(200) NOT NULL,
    descripcion text,
    imagen_url character varying(500),
    categoria_id integer,
    personalizable boolean NOT NULL,
    activo boolean NOT NULL,
    destacado boolean NOT NULL,
    creado_en timestamp without time zone NOT NULL,
    actualizado_en timestamp without time zone NOT NULL,
    marca character varying(100) NOT NULL,
    precio numeric(12,0) NOT NULL,
    stock integer NOT NULL
);


ALTER TABLE public.producto OWNER TO postgres;

--
-- TOC entry 232 (class 1259 OID 16432)
-- Name: producto_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.producto_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.producto_id_seq OWNER TO postgres;

--
-- TOC entry 4933 (class 0 OID 0)
-- Dependencies: 232
-- Name: producto_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.producto_id_seq OWNED BY public.producto.id;


--
-- TOC entry 233 (class 1259 OID 16433)
-- Name: tramo_precio; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.tramo_precio (
    id integer NOT NULL,
    variante_id integer NOT NULL,
    cantidad_desde integer NOT NULL,
    cantidad_hasta integer NOT NULL,
    precio_unitario numeric(12,2) NOT NULL,
    personalizado boolean NOT NULL,
    activo boolean NOT NULL
);


ALTER TABLE public.tramo_precio OWNER TO postgres;

--
-- TOC entry 234 (class 1259 OID 16436)
-- Name: tramo_precio_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.tramo_precio_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.tramo_precio_id_seq OWNER TO postgres;

--
-- TOC entry 4934 (class 0 OID 0)
-- Dependencies: 234
-- Name: tramo_precio_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.tramo_precio_id_seq OWNED BY public.tramo_precio.id;


--
-- TOC entry 235 (class 1259 OID 16437)
-- Name: usuario; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.usuario (
    id integer NOT NULL,
    nombre character varying(100) NOT NULL,
    email character varying(120) NOT NULL,
    email_verificado boolean NOT NULL,
    email_verificado_en timestamp without time zone,
    password_hash character varying(255) NOT NULL,
    rol character varying(20) NOT NULL,
    recibe_ofertas boolean NOT NULL,
    activo boolean NOT NULL,
    creado_en timestamp without time zone NOT NULL,
    actualizado_en timestamp without time zone NOT NULL,
    nombre_marca character varying(150),
    telefono character varying(30),
    rut character varying(20),
    es_ferretero boolean NOT NULL,
    nombre_ferreteria character varying(150),
    rut_empresa character varying(20),
    telefono_empresa character varying(20),
    direccion_empresa character varying(255),
    ferrecreditos integer NOT NULL
);


ALTER TABLE public.usuario OWNER TO postgres;

--
-- TOC entry 236 (class 1259 OID 16442)
-- Name: usuario_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.usuario_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.usuario_id_seq OWNER TO postgres;

--
-- TOC entry 4935 (class 0 OID 0)
-- Dependencies: 236
-- Name: usuario_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.usuario_id_seq OWNED BY public.usuario.id;


--
-- TOC entry 237 (class 1259 OID 16443)
-- Name: variante_producto; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.variante_producto (
    id integer NOT NULL,
    producto_id integer NOT NULL,
    sku character varying(80) NOT NULL,
    color character varying(50) NOT NULL,
    ancho_cm numeric(8,2) NOT NULL,
    alto_cm numeric(8,2) NOT NULL,
    fuelle_cm numeric(8,2),
    tipo_asa character varying(80),
    gramaje integer,
    stock integer NOT NULL,
    cantidad_minima_sin_logo integer NOT NULL,
    cantidad_minima_con_logo integer NOT NULL,
    cantidad_maxima integer NOT NULL,
    activa boolean NOT NULL,
    creado_en timestamp without time zone NOT NULL,
    actualizado_en timestamp without time zone NOT NULL,
    imagen_url character varying(500)
);


ALTER TABLE public.variante_producto OWNER TO postgres;

--
-- TOC entry 238 (class 1259 OID 16448)
-- Name: variante_producto_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.variante_producto_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.variante_producto_id_seq OWNER TO postgres;

--
-- TOC entry 4936 (class 0 OID 0)
-- Dependencies: 238
-- Name: variante_producto_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.variante_producto_id_seq OWNED BY public.variante_producto.id;


--
-- TOC entry 4691 (class 2604 OID 16449)
-- Name: categoria id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.categoria ALTER COLUMN id SET DEFAULT nextval('public.categoria_id_seq'::regclass);


--
-- TOC entry 4692 (class 2604 OID 16450)
-- Name: direccion id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.direccion ALTER COLUMN id SET DEFAULT nextval('public.direccion_id_seq'::regclass);


--
-- TOC entry 4693 (class 2604 OID 16451)
-- Name: historial_estado_pedido id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.historial_estado_pedido ALTER COLUMN id SET DEFAULT nextval('public.historial_estado_pedido_id_seq'::regclass);


--
-- TOC entry 4694 (class 2604 OID 16452)
-- Name: pago id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.pago ALTER COLUMN id SET DEFAULT nextval('public.pago_id_seq'::regclass);


--
-- TOC entry 4695 (class 2604 OID 16453)
-- Name: pedido id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.pedido ALTER COLUMN id SET DEFAULT nextval('public.pedido_id_seq'::regclass);


--
-- TOC entry 4696 (class 2604 OID 16454)
-- Name: pedido_item id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.pedido_item ALTER COLUMN id SET DEFAULT nextval('public.pedido_item_id_seq'::regclass);


--
-- TOC entry 4697 (class 2604 OID 16455)
-- Name: personalizacion id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.personalizacion ALTER COLUMN id SET DEFAULT nextval('public.personalizacion_id_seq'::regclass);


--
-- TOC entry 4698 (class 2604 OID 16456)
-- Name: producto id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.producto ALTER COLUMN id SET DEFAULT nextval('public.producto_id_seq'::regclass);


--
-- TOC entry 4699 (class 2604 OID 16457)
-- Name: tramo_precio id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.tramo_precio ALTER COLUMN id SET DEFAULT nextval('public.tramo_precio_id_seq'::regclass);


--
-- TOC entry 4700 (class 2604 OID 16458)
-- Name: usuario id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.usuario ALTER COLUMN id SET DEFAULT nextval('public.usuario_id_seq'::regclass);


--
-- TOC entry 4701 (class 2604 OID 16459)
-- Name: variante_producto id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.variante_producto ALTER COLUMN id SET DEFAULT nextval('public.variante_producto_id_seq'::regclass);


--
-- TOC entry 4899 (class 0 OID 16389)
-- Dependencies: 217
-- Data for Name: categoria; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.categoria (id, nombre, descripcion, activa, creado_en) FROM stdin;
11	Bolsas courier	Bolsas para envíos de ecommerce y despachos, disponibles en distintas medidas y colores, con opción de personalización.	t	2026-11-20 02:12:09.465324
12	Bolsas plásticas	Bolsas plásticas para comercio y empaque, disponibles en distintas medidas, colores y formatos de asa.	t	2026-11-20 02:12:39.794184
13	Bolsas de papel	Bolsas de papel para comercio y packaging, disponibles en distintos tamaños, colores, gramajes y tipos de asa.	t	2026-11-20 02:13:05.774661
14	Bolsas para vino	Bolsas diseñadas para botellas de vino y productos similares, disponibles en distintos materiales, tamaños y terminaciones.	t	2026-11-20 02:13:34.741011
15	Bolsas zipper	Bolsas con cierre tipo zipper para empaque y presentación de productos, disponibles en distintos tamaños, colores y terminaciones.	t	2026-11-20 02:13:58.864888
\.


--
-- TOC entry 4901 (class 0 OID 16393)
-- Dependencies: 219
-- Data for Name: direccion; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.direccion (id, usuario_id, nombre_receptor, telefono_receptor, direccion, numero, departamento, comuna, region, referencia, es_principal, creado_en) FROM stdin;
\.


--
-- TOC entry 4903 (class 0 OID 16399)
-- Dependencies: 221
-- Data for Name: historial_estado_pedido; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.historial_estado_pedido (id, pedido_id, usuario_id, estado_anterior, estado_nuevo, comentario, creado_en) FROM stdin;
1	8	6	recibido	pagado	Pago confirmado automáticamente mediante Webpay Plus.	2026-11-26 12:14:16.035189
\.


--
-- TOC entry 4905 (class 0 OID 16405)
-- Dependencies: 223
-- Data for Name: pago; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.pago (id, pedido_id, tipo, metodo, estado, monto, referencia_externa, comprobante_url, creado_en, actualizado_en) FROM stdin;
1	1	total	webpay	pendiente	45000	\N	\N	2026-11-21 07:02:22.044654	2026-11-21 07:02:44.358212
2	2	total	webpay	pendiente	45000	01ab89993ad69732dfa48ee810381c282c639bd1e1aebd135981b0e935b9814e	\N	2026-11-26 12:12:31.981142	2026-11-26 12:13:05.171101
7	7	total	webpay	pendiente	45000	01abe65b378b9ccf4d149968461e29ceb00e5190b4dd7c181fc991feff1a0ed2	\N	2026-11-26 12:13:05.166655	2026-11-26 12:13:19.359849
6	6	total	webpay	pendiente	45000	01ab710fb719aaf0e8e1a030eca186e92755592b6196cee5917d24fc51e6956c	\N	2026-11-26 12:13:04.955546	2026-11-26 12:13:19.361405
5	5	total	webpay	pendiente	45000	01ab87c419a16ed4e98628d91438bc5eb3f676c86862c0fd45fa3a25cb62a9a8	\N	2026-11-26 12:13:04.82636	2026-11-26 12:13:19.895511
3	3	total	webpay	pendiente	45000	01ab0111e858d33cce271d619c79d64664bb3ed7c50d9fb838e33184565f5f8c	\N	2026-11-26 12:13:04.324413	2026-11-26 12:13:20.23497
4	4	total	webpay	pendiente	45000	01ab0325f67ed0d5609256b31fe04fdbc2b609c16d667d5e4c2161080571e79d	\N	2026-11-26 12:13:04.532123	2026-11-26 12:13:21.27278
8	8	total	webpay	pagado	45000	01ab5d920945625b95aa2409984caead88654bf4a79966dcd67d3c49ea7c249e	\N	2026-11-26 12:13:05.322684	2026-11-26 12:14:16.023507
\.


--
-- TOC entry 4907 (class 0 OID 16411)
-- Dependencies: 225
-- Data for Name: pedido; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.pedido (id, numero, cliente_id, estado, tipo_entrega, direccion, comuna, region, transportista_envio, modalidad_envio, codigo_seguimiento, costo_despacho, subtotal_clp, total_clp, saldo_pendiente, personalizado, visto_admin, visto_admin_en, observaciones_cliente, observaciones_internas, creado_en, actualizado_en, moneda_origen) FROM stdin;
1	HK-000001	1	recibido	retiro	\N	\N	\N	\N	retiro	\N	0	45000	45000	45000	f	t	2026-11-22 12:31:57.122603	\N	\N	2026-11-21 07:02:21.982417	2026-11-22 12:31:57.136538	CLP
2	HK-000002	6	recibido	retiro	\N	\N	\N	\N	retiro	\N	0	45000	45000	45000	f	f	\N	\N	\N	2026-11-26 12:12:31.947579	2026-11-26 12:12:31.966858	CLP
3	HK-000003	6	recibido	retiro	\N	\N	\N	\N	retiro	\N	0	45000	45000	45000	f	f	\N	\N	\N	2026-11-26 12:13:04.30964	2026-11-26 12:13:04.314176	CLP
4	HK-000004	6	recibido	retiro	\N	\N	\N	\N	retiro	\N	0	45000	45000	45000	f	f	\N	\N	\N	2026-11-26 12:13:04.520963	2026-11-26 12:13:04.52416	CLP
5	HK-000005	6	recibido	retiro	\N	\N	\N	\N	retiro	\N	0	45000	45000	45000	f	f	\N	\N	\N	2026-11-26 12:13:04.816706	2026-11-26 12:13:04.81909	CLP
6	HK-000006	6	recibido	retiro	\N	\N	\N	\N	retiro	\N	0	45000	45000	45000	f	f	\N	\N	\N	2026-11-26 12:13:04.941592	2026-11-26 12:13:04.945666	CLP
7	HK-000007	6	recibido	retiro	\N	\N	\N	\N	retiro	\N	0	45000	45000	45000	f	f	\N	\N	\N	2026-11-26 12:13:05.153708	2026-11-26 12:13:05.156535	CLP
8	HK-000008	6	pagado	retiro	\N	\N	\N	\N	retiro	\N	0	45000	45000	0	f	f	\N	\N	\N	2026-11-26 12:13:05.314547	2026-11-26 12:14:16.034015	CLP
\.


--
-- TOC entry 4909 (class 0 OID 16417)
-- Dependencies: 227
-- Data for Name: pedido_item; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.pedido_item (id, pedido_id, producto_id, variante_id, cantidad, precio_unitario, subtotal, personalizado) FROM stdin;
1	1	1	1	100	450.00	45000	f
2	2	1	1	100	450.00	45000	f
3	3	1	1	100	450.00	45000	f
4	4	1	1	100	450.00	45000	f
5	5	1	1	100	450.00	45000	f
6	6	1	1	100	450.00	45000	f
7	7	1	1	100	450.00	45000	f
8	8	1	1	100	450.00	45000	f
\.


--
-- TOC entry 4911 (class 0 OID 16421)
-- Dependencies: 229
-- Data for Name: personalizacion; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.personalizacion (id, pedido_item_id, logo_url, propuesta_url, color_impresion, texto_adicional, observaciones, aprobada, aprobada_en, creado_en, actualizado_en) FROM stdin;
\.


--
-- TOC entry 4913 (class 0 OID 16427)
-- Dependencies: 231
-- Data for Name: producto; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.producto (id, codigo, nombre, descripcion, imagen_url, categoria_id, personalizable, activo, destacado, creado_en, actualizado_en, marca, precio, stock) FROM stdin;
2	HK-BOLSA-PLASTICA-ASA-MWODIRE3	Bolsa Plástica Asa Troquelada	Bolsa plástica con asa troquelada para comercio, tiendas y packaging, disponible en distintas medidas y colores.	uploads/productos/hk-bolsa-plastica-asa-mwodire3_e5b019a815c54c9492ba22ee573225e1.png	12	t	t	f	2026-11-20 02:42:23.463047	2026-11-20 02:44:55.153273	Handle Kraft	300	1000
3	HK-BOLSA-DE-PAPEL-KRA-MWPWFIWN	Bolsa de Papel Kraft con Asa Retorcida	Bolsa de papel kraft con asa retorcida, ideal para tiendas, regalos, emprendimientos y packaging de productos. Disponible en distintas medidas y con opción de personalización.	uploads/productos/hk-bolsa-de-papel-kra-mwpwfiwn_678a824d03c54c1db3c0fad313188549.png	13	t	t	f	2026-11-21 04:19:31.366176	2026-11-21 04:22:02.009023	Handle Kraft	300	1000
4	HK-BOLSA-DE-PAPEL-BLA-MWPWNNHL	Bolsa de Papel Blanca con Asa Retorcida	Bolsa de papel blanca con asa retorcida, ideal para tiendas, regalos, emprendimientos y packaging de productos. Disponible en distintas medidas y con opción de personalización.	uploads/productos/hk-bolsa-de-papel-bla-mwpwnnhl_a45a2493bac246c1b1324318f5cd1eea.png	13	t	t	f	2026-11-21 04:25:50.55112	2026-11-21 04:27:50.402765	Handle Kraft	300	1000
1	HK-BOLSAS-COURIER-MWOCV89U	Bolsas Courier	Bolsa plástica para envíos de ecommerce y despachos, con cierre adhesivo de seguridad. Disponible en distintas medidas y colores.	uploads/productos/hk-bolsas-courier-mwocv89u_94d0984d99e646b4832a6f3915b35742.png	11	t	t	f	2026-11-20 02:24:05.611588	2026-11-26 12:13:05.323663	Handle Kraft	300	200
5	HK-BOLSA-PARA-VINO-PR-MWPWVHST	Bolsa para Vino Premium	Bolsa de papel kraft diseñada para botellas de vino, ideal para regalos, viñas, tiendas y presentaciones especiales. Cuenta con una presentación elegante y puede personalizarse con el logo de tu marca.	uploads/productos/hk-bolsa-para-vino-pr-mwpwvhst_817fd59ab0e94d6fa1f5f3cb26743da7.png	14	t	t	f	2026-11-21 04:31:56.426556	2026-11-21 05:09:39.526076	Handle Kraft	30	2000
\.


--
-- TOC entry 4915 (class 0 OID 16433)
-- Dependencies: 233
-- Data for Name: tramo_precio; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.tramo_precio (id, variante_id, cantidad_desde, cantidad_hasta, precio_unitario, personalizado, activo) FROM stdin;
1	1	10	49	500.00	f	t
2	1	50	199	450.00	f	t
3	1	200	1000	300.00	f	t
4	1	50	99	700.00	t	t
5	1	100	499	600.00	t	t
6	1	500	1000	500.00	t	t
7	2	10	49	500.00	f	t
8	2	50	199	400.00	f	t
9	2	200	1000	300.00	f	t
10	2	50	199	600.00	t	t
11	2	200	499	550.00	t	t
12	2	500	1000	500.00	t	t
13	3	10	49	500.00	f	t
14	3	50	99	400.00	f	t
15	3	200	1000	300.00	f	t
16	3	50	199	600.00	t	t
17	3	200	499	550.00	t	t
18	3	500	1000	500.00	t	t
19	4	10	49	500.00	f	t
20	4	50	199	400.00	f	t
21	4	200	1000	300.00	f	t
22	4	50	199	600.00	t	t
23	4	200	499	550.00	t	t
24	4	500	1000	500.00	t	t
25	5	10	99	500.00	f	t
26	5	100	199	400.00	f	t
27	5	200	1000	300.00	f	t
28	5	50	199	600.00	t	t
29	5	200	499	550.00	t	t
30	5	500	1000	500.00	t	t
31	6	10	99	500.00	f	t
32	6	100	199	400.00	f	t
33	6	200	1000	30.00	f	t
34	6	50	199	600.00	t	t
35	6	200	499	550.00	t	t
36	6	500	1000	500.00	t	t
\.


--
-- TOC entry 4917 (class 0 OID 16437)
-- Dependencies: 235
-- Data for Name: usuario; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.usuario (id, nombre, email, email_verificado, email_verificado_en, password_hash, rol, recibe_ofertas, activo, creado_en, actualizado_en, nombre_marca, telefono, rut, es_ferretero, nombre_ferreteria, rut_empresa, telefono_empresa, direccion_empresa, ferrecreditos) FROM stdin;
1	Diego Flores	diegoflores091@gmail.com	t	2026-10-21 00:20:02	scrypt:32768:8:1$w78GbpEeXD9Iqhiz$bc1d8777fcc2ca0a3683db4dd65639766d178870990a58917c129448bae7f0883e3d11a767892a2b5b33ee6929b42a7a4624641a6ae9f96809b8a9e8f9f9ef77	desarrollador	f	t	2026-07-13 20:08:01.57982	2026-09-24 02:53:20.271415	DiegoFlores	+56978550784	\N	f	\N	\N	\N	\N	0
2	Juan	adf@adf.cl	t	2026-10-21 00:20:02	scrypt:32768:8:1$LzifWzykbDnX4Jhg$8fa7903194242f25511a374acba7ca9940b302eec45c5902dbb6abc0643550efb2f637bf095aa6eda3cfe763f6b686d5bd4402ea93a7b7d66f207e7acd02b299	cliente	t	t	2026-10-03 14:30:10.993461	2026-10-03 14:30:10.993474	arreglo	+56987654345	10100100-5	f	\N	\N	\N	\N	0
3	Prueba	prueba@gmail.com	t	2026-10-21 00:20:02	scrypt:32768:8:1$m5EtHTz2BxcvKTDz$0ed3af07828753b2769621c778a6846c5a59dc185410745f01fb5a396337b446b51e2935d75036d8b2403e292637d9466f484f4e4e60ddd34b5fa40b8f5d9791	cliente	f	t	2026-10-09 02:42:45.540835	2026-10-09 02:42:45.540842	Prueba	+56978550784	\N	f	\N	\N	\N	\N	0
4	sdfsd	asddas@sdfdf.cl	t	2026-10-21 00:20:02	scrypt:32768:8:1$nuKgif9UIR1sJ9Eq$94351cec98db59b5221c080bbd433071aa945120642e312c983fedb4c135cb53eede89a42e87c437ebe5740221ff469fdc995365eb98b973dceeab70ee4ab701	cliente	f	t	2026-10-13 16:02:56.718622	2026-10-13 16:02:56.718626	sdfsdf	+56987654345	\N	f	\N	\N	\N	\N	0
5	prueba2	prueba2@prueba.com	f	\N	scrypt:32768:8:1$O94FuIQ0RycyXw39$6188da33d6a33e9d384bcd5e1d5378a2c0f5978931b6852aed1fe63a364bb8cb630f70ebe6d54ad43277ef0ec6dbbc23a6f5e4f273ec62ff95b4a37918f80367	cliente	f	t	2026-10-24 05:12:51.496017	2026-10-24 05:12:51.496021	prueba2	+56978550784	\N	f	\N	\N	\N	\N	0
6	Diego	diegoexzequielf@gmail.com	t	2026-11-14 04:36:35.148158	scrypt:32768:8:1$dfpX4Vxe3GdJPXJJ$b0719d6435aed324f22f8c202fba0103b3e4af74c09e17fd9869fbbc84761418c976fb7c908a6b8b353f5f7f08938b12b72b3830981fa09198c8080543df48c8	cliente	f	t	2026-10-24 07:14:06.78812	2026-11-14 04:37:34.35476	Prueba	+56978550784	\N	f	\N	\N	\N	\N	0
7	prueba mail	dieg.flores@duocuc.cl	t	2026-10-27 23:06:45.79868	scrypt:32768:8:1$wVg42GRlJNADUn79$4870ee235b102ea0e9b342b654afa9ed68b3d2976227c7c91ad533a916037c5772ff18b8e1121025599f3aec1f92d6d672efe6180f58336ee8ba775b1e8a1e78	cliente	f	t	2026-10-27 23:05:16.08264	2026-10-27 23:06:45.803405	prueba mail	+56978550784	\N	f	\N	\N	\N	\N	0
8	Juan	ju.gana@profesor.duoc.cl	f	\N	scrypt:32768:8:1$PigsgX3CtFCsBeie$f9c4a09f3094de48c78cdc0e6aaad0ed73c8a9e072eae01c56709810ea3376a5c0ae78f40ae221acdfa542fe11c84f6f2036ae4339af800ec8fef03d02afb944	cliente	f	t	2026-11-14 13:10:33.089669	2026-11-14 13:10:33.089674	cl	93210978	4993599-4	f	\N	\N	\N	\N	0
9	Juan	juanganareyes2015@gmail.com	f	\N	scrypt:32768:8:1$8445Sm8h4W4aqm5n$c3369d897f5b87873d31526d9b98274e31d2e197a905dc56ba0b54b486a94ac7262fecd7a6685e2fb8cf895410ead0dc74de6a2c54e19aab40fb57a11b9d5c2a	cliente	f	t	2026-11-14 13:13:52.119751	2026-11-14 13:13:52.119757	cl	+56978550784	\N	f	\N	\N	\N	\N	0
10	jose	jo.gomezs@duocuc.cl	f	\N	scrypt:32768:8:1$40ei79AmT6vZ4Qwh$1618319b60b15d5cac2829fa1e4bd3f106ece4eab73ba30b1be0e5eb1b65efe5ada29d53a9d6929294976977963c66a7bfbc14d41383e73876d236d2c505b396	cliente	f	t	2026-11-14 13:14:38.171043	2026-11-14 13:14:38.171046	jose	+56987654345	\N	f	\N	\N	\N	\N	0
11	Javier Vivar	ja.vivar@duocuc.cl	t	2026-11-21 05:39:09.517304	scrypt:32768:8:1$PpgUX19q1Z55wYYx$c86d5ac88ff0f02b5faa9bf6c3f27bb4a05b462b1d3428e0cd1f226d9b6c3359a63a71ea306bb15b84e4667f232bb8a04e8d76dea1a3d1958ff036bfa107584c	cliente	t	t	2026-11-21 05:37:04.802328	2026-11-21 05:39:09.519628	Darwin's	+56959432148	201299233	f	\N	\N	\N	\N	0
\.


--
-- TOC entry 4919 (class 0 OID 16443)
-- Dependencies: 237
-- Data for Name: variante_producto; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.variante_producto (id, producto_id, sku, color, ancho_cm, alto_cm, fuelle_cm, tipo_asa, gramaje, stock, cantidad_minima_sin_logo, cantidad_minima_con_logo, cantidad_maxima, activa, creado_en, actualizado_en, imagen_url) FROM stdin;
2	2	HKBOLSAPLASTICAASAMWODIRE3-MWODM0GC-IK5	Negro	30.00	40.00	\N	Asa troquelada	\N	1000	10	50	1000	t	2026-11-20 02:44:55.139927	2026-11-21 04:13:19.087732	\N
3	3	HKBOLSADEPAPELKRAMWPWFIWN-MWPWIR5E-SEP	Kraft	26.00	32.00	12.00	Asa retorcida	100	1000	10	50	1000	t	2026-11-21 04:22:01.992645	2026-11-21 04:22:01.992655	\N
4	4	HKBOLSADEPAPELBLAMWPWNNHL-MWPWQ7Z9-R3Y	Blanco	26.00	32.00	12.00	Asa retorcida	100	1000	10	50	1000	t	2026-11-21 04:27:50.392759	2026-11-21 04:27:50.392765	\N
5	5	HKBOLSAPARAVINOPRMWPWVHST-MWPWXSPY-EES	Kraft	12.00	40.00	9.00	Asa retorcida	120	1000	10	50	1000	t	2026-11-21 04:33:43.870219	2026-11-21 04:33:43.870224	\N
6	5	HKBOLSAPARAVINOPRMWPWVHST-MWPY7ZZ8-SWB	Negro	12.00	40.00	9.00	Asa retorcida	120	1000	10	50	1000	t	2026-11-21 05:09:39.499536	2026-11-21 05:09:39.499545	uploads/productos/hk-bolsa-para-vino-pr-mwpwvhst_hkbolsaparavinoprmwpwvhst-mwpy7zz8-swb_5890799b92384c20b7fa5d66132d33eb.png
1	1	HKBOLSASCOURIERMWOCV89U-MWOD1WG0-CY4	Negro	17.00	30.00	\N	\N	\N	200	10	50	1000	t	2026-11-20 02:29:16.834485	2026-11-26 12:13:05.319754	\N
\.


--
-- TOC entry 4937 (class 0 OID 0)
-- Dependencies: 218
-- Name: categoria_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.categoria_id_seq', 15, true);


--
-- TOC entry 4938 (class 0 OID 0)
-- Dependencies: 220
-- Name: direccion_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.direccion_id_seq', 1, false);


--
-- TOC entry 4939 (class 0 OID 0)
-- Dependencies: 222
-- Name: historial_estado_pedido_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.historial_estado_pedido_id_seq', 1, true);


--
-- TOC entry 4940 (class 0 OID 0)
-- Dependencies: 224
-- Name: pago_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.pago_id_seq', 8, true);


--
-- TOC entry 4941 (class 0 OID 0)
-- Dependencies: 226
-- Name: pedido_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.pedido_id_seq', 8, true);


--
-- TOC entry 4942 (class 0 OID 0)
-- Dependencies: 228
-- Name: pedido_item_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.pedido_item_id_seq', 8, true);


--
-- TOC entry 4943 (class 0 OID 0)
-- Dependencies: 230
-- Name: personalizacion_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.personalizacion_id_seq', 1, false);


--
-- TOC entry 4944 (class 0 OID 0)
-- Dependencies: 232
-- Name: producto_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.producto_id_seq', 5, true);


--
-- TOC entry 4945 (class 0 OID 0)
-- Dependencies: 234
-- Name: tramo_precio_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.tramo_precio_id_seq', 36, true);


--
-- TOC entry 4946 (class 0 OID 0)
-- Dependencies: 236
-- Name: usuario_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.usuario_id_seq', 11, true);


--
-- TOC entry 4947 (class 0 OID 0)
-- Dependencies: 238
-- Name: variante_producto_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.variante_producto_id_seq', 6, true);


--
-- TOC entry 4703 (class 2606 OID 16461)
-- Name: categoria categoria_nombre_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.categoria
    ADD CONSTRAINT categoria_nombre_key UNIQUE (nombre);


--
-- TOC entry 4705 (class 2606 OID 16463)
-- Name: categoria categoria_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.categoria
    ADD CONSTRAINT categoria_pkey PRIMARY KEY (id);


--
-- TOC entry 4707 (class 2606 OID 16465)
-- Name: direccion direccion_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.direccion
    ADD CONSTRAINT direccion_pkey PRIMARY KEY (id);


--
-- TOC entry 4710 (class 2606 OID 16467)
-- Name: historial_estado_pedido historial_estado_pedido_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.historial_estado_pedido
    ADD CONSTRAINT historial_estado_pedido_pkey PRIMARY KEY (id);


--
-- TOC entry 4714 (class 2606 OID 16469)
-- Name: pago pago_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.pago
    ADD CONSTRAINT pago_pkey PRIMARY KEY (id);


--
-- TOC entry 4723 (class 2606 OID 16471)
-- Name: pedido_item pedido_item_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.pedido_item
    ADD CONSTRAINT pedido_item_pkey PRIMARY KEY (id);


--
-- TOC entry 4720 (class 2606 OID 16473)
-- Name: pedido pedido_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.pedido
    ADD CONSTRAINT pedido_pkey PRIMARY KEY (id);


--
-- TOC entry 4725 (class 2606 OID 16475)
-- Name: personalizacion personalizacion_pedido_item_id_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.personalizacion
    ADD CONSTRAINT personalizacion_pedido_item_id_key UNIQUE (pedido_item_id);


--
-- TOC entry 4727 (class 2606 OID 16477)
-- Name: personalizacion personalizacion_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.personalizacion
    ADD CONSTRAINT personalizacion_pkey PRIMARY KEY (id);


--
-- TOC entry 4730 (class 2606 OID 16479)
-- Name: producto producto_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.producto
    ADD CONSTRAINT producto_pkey PRIMARY KEY (id);


--
-- TOC entry 4733 (class 2606 OID 16481)
-- Name: tramo_precio tramo_precio_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.tramo_precio
    ADD CONSTRAINT tramo_precio_pkey PRIMARY KEY (id);


--
-- TOC entry 4737 (class 2606 OID 16483)
-- Name: usuario usuario_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.usuario
    ADD CONSTRAINT usuario_pkey PRIMARY KEY (id);


--
-- TOC entry 4741 (class 2606 OID 16485)
-- Name: variante_producto variante_producto_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.variante_producto
    ADD CONSTRAINT variante_producto_pkey PRIMARY KEY (id);


--
-- TOC entry 4708 (class 1259 OID 16486)
-- Name: ix_direccion_usuario_id; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_direccion_usuario_id ON public.direccion USING btree (usuario_id);


--
-- TOC entry 4711 (class 1259 OID 16487)
-- Name: ix_historial_estado_pedido_pedido_id; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_historial_estado_pedido_pedido_id ON public.historial_estado_pedido USING btree (pedido_id);


--
-- TOC entry 4712 (class 1259 OID 16488)
-- Name: ix_pago_pedido_id; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_pago_pedido_id ON public.pago USING btree (pedido_id);


--
-- TOC entry 4715 (class 1259 OID 16489)
-- Name: ix_pedido_cliente_id; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_pedido_cliente_id ON public.pedido USING btree (cliente_id);


--
-- TOC entry 4716 (class 1259 OID 16490)
-- Name: ix_pedido_estado; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_pedido_estado ON public.pedido USING btree (estado);


--
-- TOC entry 4721 (class 1259 OID 16491)
-- Name: ix_pedido_item_pedido_id; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_pedido_item_pedido_id ON public.pedido_item USING btree (pedido_id);


--
-- TOC entry 4717 (class 1259 OID 16492)
-- Name: ix_pedido_numero; Type: INDEX; Schema: public; Owner: postgres
--

CREATE UNIQUE INDEX ix_pedido_numero ON public.pedido USING btree (numero);


--
-- TOC entry 4718 (class 1259 OID 16493)
-- Name: ix_pedido_visto_admin; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_pedido_visto_admin ON public.pedido USING btree (visto_admin);


--
-- TOC entry 4728 (class 1259 OID 16494)
-- Name: ix_producto_codigo; Type: INDEX; Schema: public; Owner: postgres
--

CREATE UNIQUE INDEX ix_producto_codigo ON public.producto USING btree (codigo);


--
-- TOC entry 4731 (class 1259 OID 16495)
-- Name: ix_tramo_precio_variante_id; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_tramo_precio_variante_id ON public.tramo_precio USING btree (variante_id);


--
-- TOC entry 4734 (class 1259 OID 16496)
-- Name: ix_usuario_email; Type: INDEX; Schema: public; Owner: postgres
--

CREATE UNIQUE INDEX ix_usuario_email ON public.usuario USING btree (email);


--
-- TOC entry 4735 (class 1259 OID 16497)
-- Name: ix_usuario_rol; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_usuario_rol ON public.usuario USING btree (rol);


--
-- TOC entry 4738 (class 1259 OID 16498)
-- Name: ix_variante_producto_producto_id; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_variante_producto_producto_id ON public.variante_producto USING btree (producto_id);


--
-- TOC entry 4739 (class 1259 OID 16499)
-- Name: ix_variante_producto_sku; Type: INDEX; Schema: public; Owner: postgres
--

CREATE UNIQUE INDEX ix_variante_producto_sku ON public.variante_producto USING btree (sku);


--
-- TOC entry 4742 (class 2606 OID 16500)
-- Name: direccion direccion_usuario_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.direccion
    ADD CONSTRAINT direccion_usuario_id_fkey FOREIGN KEY (usuario_id) REFERENCES public.usuario(id);


--
-- TOC entry 4743 (class 2606 OID 16505)
-- Name: historial_estado_pedido historial_estado_pedido_pedido_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.historial_estado_pedido
    ADD CONSTRAINT historial_estado_pedido_pedido_id_fkey FOREIGN KEY (pedido_id) REFERENCES public.pedido(id);


--
-- TOC entry 4744 (class 2606 OID 16510)
-- Name: historial_estado_pedido historial_estado_pedido_usuario_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.historial_estado_pedido
    ADD CONSTRAINT historial_estado_pedido_usuario_id_fkey FOREIGN KEY (usuario_id) REFERENCES public.usuario(id);


--
-- TOC entry 4745 (class 2606 OID 16515)
-- Name: pago pago_pedido_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.pago
    ADD CONSTRAINT pago_pedido_id_fkey FOREIGN KEY (pedido_id) REFERENCES public.pedido(id);


--
-- TOC entry 4746 (class 2606 OID 16520)
-- Name: pedido pedido_cliente_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.pedido
    ADD CONSTRAINT pedido_cliente_id_fkey FOREIGN KEY (cliente_id) REFERENCES public.usuario(id);


--
-- TOC entry 4747 (class 2606 OID 16525)
-- Name: pedido_item pedido_item_pedido_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.pedido_item
    ADD CONSTRAINT pedido_item_pedido_id_fkey FOREIGN KEY (pedido_id) REFERENCES public.pedido(id);


--
-- TOC entry 4748 (class 2606 OID 16530)
-- Name: pedido_item pedido_item_producto_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.pedido_item
    ADD CONSTRAINT pedido_item_producto_id_fkey FOREIGN KEY (producto_id) REFERENCES public.producto(id);


--
-- TOC entry 4749 (class 2606 OID 16535)
-- Name: pedido_item pedido_item_variante_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.pedido_item
    ADD CONSTRAINT pedido_item_variante_id_fkey FOREIGN KEY (variante_id) REFERENCES public.variante_producto(id);


--
-- TOC entry 4750 (class 2606 OID 16540)
-- Name: personalizacion personalizacion_pedido_item_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.personalizacion
    ADD CONSTRAINT personalizacion_pedido_item_id_fkey FOREIGN KEY (pedido_item_id) REFERENCES public.pedido_item(id);


--
-- TOC entry 4751 (class 2606 OID 16545)
-- Name: producto producto_categoria_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.producto
    ADD CONSTRAINT producto_categoria_id_fkey FOREIGN KEY (categoria_id) REFERENCES public.categoria(id);


--
-- TOC entry 4752 (class 2606 OID 16550)
-- Name: tramo_precio tramo_precio_variante_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.tramo_precio
    ADD CONSTRAINT tramo_precio_variante_id_fkey FOREIGN KEY (variante_id) REFERENCES public.variante_producto(id);


--
-- TOC entry 4753 (class 2606 OID 16555)
-- Name: variante_producto variante_producto_producto_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.variante_producto
    ADD CONSTRAINT variante_producto_producto_id_fkey FOREIGN KEY (producto_id) REFERENCES public.producto(id);


-- Completed on 2026-12-01 03:15:08

--
-- PostgreSQL database dump complete
--

\unrestrict ss5N0qcNYQEADdcrtcDOXVQygoUb0tOxgCBpZ0GInKaL9y8CLVNCezDPMfsQk4c

