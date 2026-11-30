-- Esquema generado desde los modelos SQLAlchemy (app/models). No editar a mano.

CREATE TABLE clientes (
	id SERIAL NOT NULL, 
	razon_social VARCHAR(150) NOT NULL, 
	nit VARCHAR(20) NOT NULL, 
	telefono VARCHAR(30), 
	direccion VARCHAR(200), 
	contacto_nombre VARCHAR(120), 
	contacto_email VARCHAR(150), 
	activo BOOLEAN NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	CONSTRAINT pk_clientes PRIMARY KEY (id)
);

CREATE INDEX ix_clientes_razon_social ON clientes (razon_social);

CREATE UNIQUE INDEX ix_clientes_nit ON clientes (nit);

CREATE TABLE parametros (
	clave VARCHAR(60) NOT NULL, 
	valor VARCHAR(200) NOT NULL, 
	descripcion VARCHAR(250), 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	CONSTRAINT pk_parametros PRIMARY KEY (clave)
);

CREATE TABLE productos (
	id SERIAL NOT NULL, 
	nombre VARCHAR(60) NOT NULL, 
	activo BOOLEAN NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	CONSTRAINT pk_productos PRIMARY KEY (id), 
	CONSTRAINT uq_productos_nombre UNIQUE (nombre)
);

CREATE TABLE rutas (
	id SERIAL NOT NULL, 
	origen VARCHAR(100) NOT NULL, 
	destino VARCHAR(100) NOT NULL, 
	distancia_km INTEGER, 
	activo BOOLEAN NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	CONSTRAINT pk_rutas PRIMARY KEY (id), 
	CONSTRAINT uq_rutas_origen_destino UNIQUE (origen, destino)
);

CREATE TABLE usuarios (
	id SERIAL NOT NULL, 
	nombre_completo VARCHAR(150) NOT NULL, 
	username VARCHAR(50) NOT NULL, 
	email VARCHAR(150), 
	telefono VARCHAR(30), 
	password_hash VARCHAR(100) NOT NULL, 
	rol VARCHAR(30) NOT NULL, 
	activo BOOLEAN NOT NULL, 
	ultimo_acceso TIMESTAMP WITH TIME ZONE, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	CONSTRAINT pk_usuarios PRIMARY KEY (id), 
	CONSTRAINT uq_usuarios_email UNIQUE (email), 
	CONSTRAINT ck_usuarios_rol CHECK (rol IN ('GERENTE', 'ADMINISTRADOR', 'CONTADOR', 'CHOFER'))
);

CREATE UNIQUE INDEX ix_usuarios_username ON usuarios (username);

CREATE TABLE vehiculos (
	id SERIAL NOT NULL, 
	placa VARCHAR(15) NOT NULL, 
	tipo VARCHAR(30) NOT NULL, 
	marca VARCHAR(60), 
	modelo VARCHAR(60), 
	anio INTEGER, 
	color VARCHAR(40), 
	capacidad_toneladas NUMERIC(8, 2), 
	odometro_actual INTEGER NOT NULL, 
	estado VARCHAR(30) NOT NULL, 
	soat_vencimiento DATE, 
	inspeccion_tecnica_vencimiento DATE, 
	observaciones VARCHAR(500), 
	activo BOOLEAN NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	CONSTRAINT pk_vehiculos PRIMARY KEY (id), 
	CONSTRAINT ck_vehiculos_tipovehiculo CHECK (tipo IN ('TRACTOCAMION', 'SEMIRREMOLQUE', 'VOLQUETA')), 
	CONSTRAINT ck_vehiculos_estadovehiculo CHECK (estado IN ('DISPONIBLE', 'EN_VIAJE', 'EN_TALLER', 'MANTENIMIENTO_PENDIENTE', 'FUERA_DE_SERVICIO'))
);

CREATE UNIQUE INDEX ix_vehiculos_placa ON vehiculos (placa);

CREATE TABLE auditoria (
	id SERIAL NOT NULL, 
	fecha_hora TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	usuario_id INTEGER, 
	username VARCHAR(50), 
	rol VARCHAR(30), 
	ip VARCHAR(64), 
	modulo VARCHAR(40) NOT NULL, 
	accion VARCHAR(30) NOT NULL, 
	entidad VARCHAR(40), 
	entidad_id VARCHAR(40), 
	descripcion VARCHAR(300), 
	datos_antes JSONB, 
	datos_despues JSONB, 
	CONSTRAINT pk_auditoria PRIMARY KEY (id), 
	CONSTRAINT fk_auditoria_usuario_id_usuarios FOREIGN KEY(usuario_id) REFERENCES usuarios (id) ON DELETE SET NULL, 
	CONSTRAINT ck_auditoria_accionauditoria CHECK (accion IN ('LOGIN', 'LOGIN_FALLIDO', 'CREAR', 'MODIFICAR', 'ELIMINAR', 'ANULAR', 'CERRAR', 'REABRIR', 'APROBAR'))
);

CREATE INDEX ix_auditoria_usuario_id ON auditoria (usuario_id);

CREATE INDEX ix_auditoria_modulo ON auditoria (modulo);

CREATE INDEX ix_auditoria_fecha_hora ON auditoria (fecha_hora);

CREATE INDEX ix_auditoria_accion ON auditoria (accion);

CREATE TABLE componentes_vehiculo (
	id SERIAL NOT NULL, 
	vehiculo_id INTEGER NOT NULL, 
	tipo VARCHAR(30) NOT NULL, 
	nombre VARCHAR(80) NOT NULL, 
	intervalo_km INTEGER NOT NULL, 
	odometro_ultimo_cambio INTEGER NOT NULL, 
	fecha_ultimo_cambio DATE, 
	activo BOOLEAN NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	CONSTRAINT pk_componentes_vehiculo PRIMARY KEY (id), 
	CONSTRAINT uq_componentes_vehiculo_vehiculo_id_nombre UNIQUE (vehiculo_id, nombre), 
	CONSTRAINT fk_componentes_vehiculo_vehiculo_id_vehiculos FOREIGN KEY(vehiculo_id) REFERENCES vehiculos (id) ON DELETE CASCADE, 
	CONSTRAINT ck_componentes_vehiculo_tipocomponente CHECK (tipo IN ('ACEITE_MOTOR', 'FILTRO_ACEITE', 'FILTRO_AIRE', 'FILTRO_COMBUSTIBLE', 'NEUMATICOS', 'FRENOS', 'SISTEMA_HIDRAULICO', 'OTRO'))
);

CREATE INDEX ix_componentes_vehiculo_vehiculo_id ON componentes_vehiculo (vehiculo_id);

CREATE TABLE conductores (
	id SERIAL NOT NULL, 
	usuario_id INTEGER, 
	nombres VARCHAR(80) NOT NULL, 
	apellidos VARCHAR(80) NOT NULL, 
	ci VARCHAR(20) NOT NULL, 
	telefono VARCHAR(30), 
	direccion VARCHAR(200), 
	licencia_numero VARCHAR(30) NOT NULL, 
	licencia_categoria VARCHAR(5) NOT NULL, 
	licencia_vencimiento DATE NOT NULL, 
	estado VARCHAR(30) NOT NULL, 
	sueldo_base NUMERIC(14, 2) NOT NULL, 
	comision_porcentaje NUMERIC(5, 2) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	CONSTRAINT pk_conductores PRIMARY KEY (id), 
	CONSTRAINT uq_conductores_usuario_id UNIQUE (usuario_id), 
	CONSTRAINT fk_conductores_usuario_id_usuarios FOREIGN KEY(usuario_id) REFERENCES usuarios (id) ON DELETE SET NULL, 
	CONSTRAINT ck_conductores_estadoconductor CHECK (estado IN ('ACTIVO', 'DESCANSO', 'INACTIVO'))
);

CREATE UNIQUE INDEX ix_conductores_ci ON conductores (ci);

CREATE TABLE ordenes_trabajo (
	id SERIAL NOT NULL, 
	codigo VARCHAR(20), 
	vehiculo_id INTEGER NOT NULL, 
	tipo VARCHAR(30) NOT NULL, 
	estado VARCHAR(30) NOT NULL, 
	taller_proveedor VARCHAR(120) NOT NULL, 
	descripcion TEXT NOT NULL, 
	fecha_ingreso DATE NOT NULL, 
	fecha_salida DATE, 
	odometro INTEGER, 
	costo_repuestos NUMERIC(14, 2) NOT NULL, 
	costo_mano_obra NUMERIC(14, 2) NOT NULL, 
	numero_factura_taller VARCHAR(40), 
	registrado_por_id INTEGER, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	CONSTRAINT pk_ordenes_trabajo PRIMARY KEY (id), 
	CONSTRAINT uq_ordenes_trabajo_codigo UNIQUE (codigo), 
	CONSTRAINT fk_ordenes_trabajo_vehiculo_id_vehiculos FOREIGN KEY(vehiculo_id) REFERENCES vehiculos (id), 
	CONSTRAINT ck_ordenes_trabajo_tipomantenimiento CHECK (tipo IN ('PREVENTIVO', 'CORRECTIVO')), 
	CONSTRAINT ck_ordenes_trabajo_estadoordentrabajo CHECK (estado IN ('ABIERTA', 'CERRADA')), 
	CONSTRAINT fk_ordenes_trabajo_registrado_por_id_usuarios FOREIGN KEY(registrado_por_id) REFERENCES usuarios (id)
);

CREATE INDEX ix_ordenes_trabajo_fecha_ingreso ON ordenes_trabajo (fecha_ingreso);

CREATE INDEX ix_ordenes_trabajo_vehiculo_id ON ordenes_trabajo (vehiculo_id);

CREATE INDEX ix_ordenes_trabajo_taller_proveedor ON ordenes_trabajo (taller_proveedor);

CREATE TABLE periodos_contables (
	id SERIAL NOT NULL, 
	anio INTEGER NOT NULL, 
	mes INTEGER NOT NULL, 
	estado VARCHAR(30) NOT NULL, 
	cerrado_por_id INTEGER, 
	cerrado_en TIMESTAMP WITH TIME ZONE, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	CONSTRAINT pk_periodos_contables PRIMARY KEY (id), 
	CONSTRAINT uq_periodos_contables_anio_mes UNIQUE (anio, mes), 
	CONSTRAINT ck_periodos_contables_mes_valido CHECK (mes BETWEEN 1 AND 12), 
	CONSTRAINT ck_periodos_contables_estadoperiodo CHECK (estado IN ('ABIERTO', 'CERRADO')), 
	CONSTRAINT fk_periodos_contables_cerrado_por_id_usuarios FOREIGN KEY(cerrado_por_id) REFERENCES usuarios (id)
);

CREATE TABLE planillas_sueldos (
	id SERIAL NOT NULL, 
	anio INTEGER NOT NULL, 
	mes INTEGER NOT NULL, 
	estado VARCHAR(30) NOT NULL, 
	generado_por_id INTEGER, 
	aprobado_por_id INTEGER, 
	aprobado_en TIMESTAMP WITH TIME ZONE, 
	pagado_por_id INTEGER, 
	pagado_en TIMESTAMP WITH TIME ZONE, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	CONSTRAINT pk_planillas_sueldos PRIMARY KEY (id), 
	CONSTRAINT uq_planillas_sueldos_anio_mes UNIQUE (anio, mes), 
	CONSTRAINT ck_planillas_sueldos_estadoplanilla CHECK (estado IN ('BORRADOR', 'PENDIENTE_PAGO', 'PAGADA')), 
	CONSTRAINT fk_planillas_sueldos_generado_por_id_usuarios FOREIGN KEY(generado_por_id) REFERENCES usuarios (id), 
	CONSTRAINT fk_planillas_sueldos_aprobado_por_id_usuarios FOREIGN KEY(aprobado_por_id) REFERENCES usuarios (id), 
	CONSTRAINT fk_planillas_sueldos_pagado_por_id_usuarios FOREIGN KEY(pagado_por_id) REFERENCES usuarios (id)
);

CREATE TABLE tarifas (
	id SERIAL NOT NULL, 
	cliente_id INTEGER NOT NULL, 
	producto_id INTEGER NOT NULL, 
	ruta_id INTEGER, 
	precio_tonelada NUMERIC(14, 2) NOT NULL, 
	moneda VARCHAR(30) NOT NULL, 
	vigente_desde DATE NOT NULL, 
	vigente_hasta DATE, 
	activo BOOLEAN NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	CONSTRAINT pk_tarifas PRIMARY KEY (id), 
	CONSTRAINT fk_tarifas_cliente_id_clientes FOREIGN KEY(cliente_id) REFERENCES clientes (id), 
	CONSTRAINT fk_tarifas_producto_id_productos FOREIGN KEY(producto_id) REFERENCES productos (id), 
	CONSTRAINT fk_tarifas_ruta_id_rutas FOREIGN KEY(ruta_id) REFERENCES rutas (id), 
	CONSTRAINT ck_tarifas_moneda CHECK (moneda IN ('BOB', 'USD'))
);

CREATE INDEX ix_tarifas_cliente_id ON tarifas (cliente_id);

CREATE TABLE tipos_cambio (
	id SERIAL NOT NULL, 
	moneda VARCHAR(30) NOT NULL, 
	valor NUMERIC(12, 4) NOT NULL, 
	fecha_vigencia DATE NOT NULL, 
	registrado_por_id INTEGER, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	CONSTRAINT pk_tipos_cambio PRIMARY KEY (id), 
	CONSTRAINT ck_tipos_cambio_moneda CHECK (moneda IN ('BOB', 'USD')), 
	CONSTRAINT fk_tipos_cambio_registrado_por_id_usuarios FOREIGN KEY(registrado_por_id) REFERENCES usuarios (id)
);

CREATE TABLE orden_trabajo_componentes (
	id SERIAL NOT NULL, 
	orden_id INTEGER NOT NULL, 
	componente_id INTEGER NOT NULL, 
	accion VARCHAR(30) NOT NULL, 
	km_uso_al_cambio INTEGER, 
	CONSTRAINT pk_orden_trabajo_componentes PRIMARY KEY (id), 
	CONSTRAINT fk_orden_trabajo_componentes_orden_id_ordenes_trabajo FOREIGN KEY(orden_id) REFERENCES ordenes_trabajo (id) ON DELETE CASCADE, 
	CONSTRAINT fk_orden_trabajo_componentes_componente_id_componentes_vehiculo FOREIGN KEY(componente_id) REFERENCES componentes_vehiculo (id), 
	CONSTRAINT ck_orden_trabajo_componentes_accioncomponente CHECK (accion IN ('SUSTITUCION', 'ROTACION'))
);

CREATE INDEX ix_orden_trabajo_componentes_orden_id ON orden_trabajo_componentes (orden_id);

CREATE TABLE planilla_detalles (
	id SERIAL NOT NULL, 
	planilla_id INTEGER NOT NULL, 
	conductor_id INTEGER NOT NULL, 
	cantidad_viajes INTEGER NOT NULL, 
	total_flete_neto NUMERIC(14, 2) NOT NULL, 
	sueldo_base NUMERIC(14, 2) NOT NULL, 
	comisiones NUMERIC(14, 2) NOT NULL, 
	bonificaciones NUMERIC(14, 2) NOT NULL, 
	descuentos NUMERIC(14, 2) NOT NULL, 
	ajuste_viaticos NUMERIC(14, 2) NOT NULL, 
	liquido_pagable NUMERIC(14, 2) NOT NULL, 
	observaciones VARCHAR(300), 
	CONSTRAINT pk_planilla_detalles PRIMARY KEY (id), 
	CONSTRAINT uq_planilla_detalles_planilla_id_conductor_id UNIQUE (planilla_id, conductor_id), 
	CONSTRAINT fk_planilla_detalles_planilla_id_planillas_sueldos FOREIGN KEY(planilla_id) REFERENCES planillas_sueldos (id) ON DELETE CASCADE, 
	CONSTRAINT fk_planilla_detalles_conductor_id_conductores FOREIGN KEY(conductor_id) REFERENCES conductores (id)
);

CREATE INDEX ix_planilla_detalles_planilla_id ON planilla_detalles (planilla_id);

CREATE TABLE viajes (
	id SERIAL NOT NULL, 
	codigo VARCHAR(20), 
	cliente_id INTEGER NOT NULL, 
	producto_id INTEGER NOT NULL, 
	ruta_id INTEGER NOT NULL, 
	tractocamion_id INTEGER NOT NULL, 
	semirremolque_id INTEGER, 
	conductor_id INTEGER NOT NULL, 
	estado VARCHAR(30) NOT NULL, 
	fecha_salida_programada DATE NOT NULL, 
	fecha_llegada_estimada DATE, 
	fecha_salida_real TIMESTAMP WITH TIME ZONE, 
	fecha_entrega TIMESTAMP WITH TIME ZONE, 
	fecha_cierre TIMESTAMP WITH TIME ZONE, 
	toneladas_programadas NUMERIC(12, 2), 
	odometro_inicial INTEGER, 
	odometro_final INTEGER, 
	observaciones TEXT, 
	creado_por_id INTEGER, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	CONSTRAINT pk_viajes PRIMARY KEY (id), 
	CONSTRAINT fk_viajes_cliente_id_clientes FOREIGN KEY(cliente_id) REFERENCES clientes (id), 
	CONSTRAINT fk_viajes_producto_id_productos FOREIGN KEY(producto_id) REFERENCES productos (id), 
	CONSTRAINT fk_viajes_ruta_id_rutas FOREIGN KEY(ruta_id) REFERENCES rutas (id), 
	CONSTRAINT fk_viajes_tractocamion_id_vehiculos FOREIGN KEY(tractocamion_id) REFERENCES vehiculos (id), 
	CONSTRAINT fk_viajes_semirremolque_id_vehiculos FOREIGN KEY(semirremolque_id) REFERENCES vehiculos (id), 
	CONSTRAINT fk_viajes_conductor_id_conductores FOREIGN KEY(conductor_id) REFERENCES conductores (id), 
	CONSTRAINT ck_viajes_estadoviaje CHECK (estado IN ('PROGRAMADO', 'EN_TRANSITO', 'CARGA_ENTREGADA', 'COMPLETADO', 'LIQUIDADO', 'ANULADO')), 
	CONSTRAINT fk_viajes_creado_por_id_usuarios FOREIGN KEY(creado_por_id) REFERENCES usuarios (id)
);

CREATE INDEX ix_viajes_tractocamion_id ON viajes (tractocamion_id);

CREATE INDEX ix_viajes_conductor_id ON viajes (conductor_id);

CREATE INDEX ix_viajes_cliente_id ON viajes (cliente_id);

CREATE INDEX ix_viajes_estado ON viajes (estado);

CREATE INDEX ix_viajes_fecha_salida_programada ON viajes (fecha_salida_programada);

CREATE UNIQUE INDEX ix_viajes_codigo ON viajes (codigo);

CREATE TABLE boletas_descarga (
	id SERIAL NOT NULL, 
	viaje_id INTEGER NOT NULL, 
	numero_boleta VARCHAR(40) NOT NULL, 
	fecha_emision DATE NOT NULL, 
	peso_bruto_kg NUMERIC(12, 2) NOT NULL, 
	tara_kg NUMERIC(12, 2) NOT NULL, 
	peso_neto_kg NUMERIC(12, 2) NOT NULL, 
	peso_neto_origen_kg NUMERIC(12, 2), 
	lugar_balanza VARCHAR(120), 
	observaciones TEXT, 
	registrado_por_id INTEGER, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	CONSTRAINT pk_boletas_descarga PRIMARY KEY (id), 
	CONSTRAINT uq_boletas_descarga_viaje_id UNIQUE (viaje_id), 
	CONSTRAINT fk_boletas_descarga_viaje_id_viajes FOREIGN KEY(viaje_id) REFERENCES viajes (id), 
	CONSTRAINT fk_boletas_descarga_registrado_por_id_usuarios FOREIGN KEY(registrado_por_id) REFERENCES usuarios (id)
);

CREATE TABLE facturas (
	id SERIAL NOT NULL, 
	numero_factura VARCHAR(30) NOT NULL, 
	cliente_id INTEGER NOT NULL, 
	viaje_id INTEGER NOT NULL, 
	nit VARCHAR(20) NOT NULL, 
	razon_social VARCHAR(150) NOT NULL, 
	fecha_emision DATE NOT NULL, 
	concepto VARCHAR(250) NOT NULL, 
	monto NUMERIC(14, 2) NOT NULL, 
	saldo_pendiente NUMERIC(14, 2) NOT NULL, 
	estado VARCHAR(30) NOT NULL, 
	fecha_cancelacion DATE, 
	registrado_por_id INTEGER, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	CONSTRAINT pk_facturas PRIMARY KEY (id), 
	CONSTRAINT uq_facturas_numero_factura UNIQUE (numero_factura), 
	CONSTRAINT fk_facturas_cliente_id_clientes FOREIGN KEY(cliente_id) REFERENCES clientes (id), 
	CONSTRAINT fk_facturas_viaje_id_viajes FOREIGN KEY(viaje_id) REFERENCES viajes (id), 
	CONSTRAINT ck_facturas_estadofactura CHECK (estado IN ('PENDIENTE', 'PARCIAL', 'CANCELADA', 'ANULADA')), 
	CONSTRAINT fk_facturas_registrado_por_id_usuarios FOREIGN KEY(registrado_por_id) REFERENCES usuarios (id)
);

CREATE INDEX ix_facturas_viaje_id ON facturas (viaje_id);

CREATE INDEX ix_facturas_fecha_emision ON facturas (fecha_emision);

CREATE UNIQUE INDEX uq_facturas_viaje_vigente ON facturas (viaje_id) WHERE estado <> 'ANULADA';

CREATE INDEX ix_facturas_cliente_id ON facturas (cliente_id);

CREATE TABLE fondos_viaje (
	id SERIAL NOT NULL, 
	viaje_id INTEGER NOT NULL, 
	concepto VARCHAR(30) NOT NULL, 
	monto NUMERIC(14, 2) NOT NULL, 
	forma_entrega VARCHAR(30) NOT NULL, 
	fecha DATE NOT NULL, 
	registrado_por_id INTEGER, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	CONSTRAINT pk_fondos_viaje PRIMARY KEY (id), 
	CONSTRAINT fk_fondos_viaje_viaje_id_viajes FOREIGN KEY(viaje_id) REFERENCES viajes (id) ON DELETE CASCADE, 
	CONSTRAINT ck_fondos_viaje_conceptofondo CHECK (concepto IN ('VIATICOS', 'PEAJES', 'COMBUSTIBLE')), 
	CONSTRAINT ck_fondos_viaje_formaentrega CHECK (forma_entrega IN ('EFECTIVO', 'TRANSFERENCIA', 'VALE')), 
	CONSTRAINT fk_fondos_viaje_registrado_por_id_usuarios FOREIGN KEY(registrado_por_id) REFERENCES usuarios (id)
);

CREATE INDEX ix_fondos_viaje_viaje_id ON fondos_viaje (viaje_id);

CREATE TABLE gastos (
	id SERIAL NOT NULL, 
	viaje_id INTEGER, 
	vehiculo_id INTEGER, 
	categoria VARCHAR(30) NOT NULL, 
	monto NUMERIC(14, 2) NOT NULL, 
	fecha DATE NOT NULL, 
	numero_comprobante VARCHAR(40), 
	descripcion VARCHAR(300), 
	litros NUMERIC(10, 2), 
	pagado_con_fondos BOOLEAN NOT NULL, 
	registrado_por_id INTEGER, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	CONSTRAINT pk_gastos PRIMARY KEY (id), 
	CONSTRAINT fk_gastos_viaje_id_viajes FOREIGN KEY(viaje_id) REFERENCES viajes (id), 
	CONSTRAINT fk_gastos_vehiculo_id_vehiculos FOREIGN KEY(vehiculo_id) REFERENCES vehiculos (id), 
	CONSTRAINT ck_gastos_categoriagasto CHECK (categoria IN ('COMBUSTIBLE', 'PEAJES', 'VIATICOS_ADICIONALES', 'ALIMENTACION', 'EMERGENCIA_RUTA', 'OTRO')), 
	CONSTRAINT fk_gastos_registrado_por_id_usuarios FOREIGN KEY(registrado_por_id) REFERENCES usuarios (id)
);

CREATE INDEX ix_gastos_categoria ON gastos (categoria);

CREATE INDEX ix_gastos_vehiculo_id ON gastos (vehiculo_id);

CREATE INDEX ix_gastos_fecha ON gastos (fecha);

CREATE INDEX ix_gastos_viaje_id ON gastos (viaje_id);

CREATE TABLE incidencias_viaje (
	id SERIAL NOT NULL, 
	viaje_id INTEGER NOT NULL, 
	fecha_hora TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	tipo VARCHAR(60) NOT NULL, 
	descripcion TEXT NOT NULL, 
	registrado_por_id INTEGER, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	CONSTRAINT pk_incidencias_viaje PRIMARY KEY (id), 
	CONSTRAINT fk_incidencias_viaje_viaje_id_viajes FOREIGN KEY(viaje_id) REFERENCES viajes (id) ON DELETE CASCADE, 
	CONSTRAINT fk_incidencias_viaje_registrado_por_id_usuarios FOREIGN KEY(registrado_por_id) REFERENCES usuarios (id)
);

CREATE INDEX ix_incidencias_viaje_viaje_id ON incidencias_viaje (viaje_id);

CREATE TABLE lecturas_odometro (
	id SERIAL NOT NULL, 
	vehiculo_id INTEGER NOT NULL, 
	viaje_id INTEGER, 
	tipo VARCHAR(30) NOT NULL, 
	lectura INTEGER NOT NULL, 
	fecha_hora TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	registrado_por_id INTEGER, 
	CONSTRAINT pk_lecturas_odometro PRIMARY KEY (id), 
	CONSTRAINT fk_lecturas_odometro_vehiculo_id_vehiculos FOREIGN KEY(vehiculo_id) REFERENCES vehiculos (id), 
	CONSTRAINT fk_lecturas_odometro_viaje_id_viajes FOREIGN KEY(viaje_id) REFERENCES viajes (id), 
	CONSTRAINT ck_lecturas_odometro_tipolectura CHECK (tipo IN ('INICIO', 'FIN', 'CONTROL', 'TALLER')), 
	CONSTRAINT fk_lecturas_odometro_registrado_por_id_usuarios FOREIGN KEY(registrado_por_id) REFERENCES usuarios (id)
);

CREATE INDEX ix_lecturas_odometro_vehiculo_id ON lecturas_odometro (vehiculo_id);

CREATE INDEX ix_lecturas_odometro_viaje_id ON lecturas_odometro (viaje_id);

CREATE TABLE liquidaciones (
	id SERIAL NOT NULL, 
	viaje_id INTEGER NOT NULL, 
	estado VARCHAR(30) NOT NULL, 
	fecha_liquidacion DATE NOT NULL, 
	toneladas_netas NUMERIC(12, 3) NOT NULL, 
	tarifa_id INTEGER, 
	precio_tonelada NUMERIC(14, 2) NOT NULL, 
	moneda_tarifa VARCHAR(30) NOT NULL, 
	tipo_cambio NUMERIC(12, 4), 
	subtotal_flete NUMERIC(14, 2) NOT NULL, 
	descuento_merma NUMERIC(14, 2) NOT NULL, 
	retenciones NUMERIC(14, 2) NOT NULL, 
	detalle_retenciones VARCHAR(250), 
	total_flete_neto NUMERIC(14, 2) NOT NULL, 
	total_fondos_entregados NUMERIC(14, 2) NOT NULL, 
	total_gastos_rendidos NUMERIC(14, 2) NOT NULL, 
	saldo_conductor NUMERIC(14, 2) NOT NULL, 
	regularizacion_saldo VARCHAR(30) NOT NULL, 
	total_gastos_viaje NUMERIC(14, 2) NOT NULL, 
	comision_conductor NUMERIC(14, 2) NOT NULL, 
	utilidad_viaje NUMERIC(14, 2) NOT NULL, 
	margen_porcentaje NUMERIC(7, 2) NOT NULL, 
	observaciones TEXT, 
	generado_por_id INTEGER, 
	cerrado_por_id INTEGER, 
	cerrado_en TIMESTAMP WITH TIME ZONE, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	CONSTRAINT pk_liquidaciones PRIMARY KEY (id), 
	CONSTRAINT uq_liquidaciones_viaje_id UNIQUE (viaje_id), 
	CONSTRAINT fk_liquidaciones_viaje_id_viajes FOREIGN KEY(viaje_id) REFERENCES viajes (id), 
	CONSTRAINT ck_liquidaciones_estadoliquidacion CHECK (estado IN ('BORRADOR', 'CERRADA')), 
	CONSTRAINT fk_liquidaciones_tarifa_id_tarifas FOREIGN KEY(tarifa_id) REFERENCES tarifas (id), 
	CONSTRAINT ck_liquidaciones_moneda CHECK (moneda_tarifa IN ('BOB', 'USD')), 
	CONSTRAINT ck_liquidaciones_regularizacionsaldo CHECK (regularizacion_saldo IN ('NINGUNA', 'EFECTIVO', 'PLANILLA')), 
	CONSTRAINT fk_liquidaciones_generado_por_id_usuarios FOREIGN KEY(generado_por_id) REFERENCES usuarios (id), 
	CONSTRAINT fk_liquidaciones_cerrado_por_id_usuarios FOREIGN KEY(cerrado_por_id) REFERENCES usuarios (id)
);

CREATE INDEX ix_liquidaciones_fecha_liquidacion ON liquidaciones (fecha_liquidacion);

CREATE TABLE pagos_cliente (
	id SERIAL NOT NULL, 
	factura_id INTEGER NOT NULL, 
	fecha DATE NOT NULL, 
	monto NUMERIC(14, 2) NOT NULL, 
	forma_pago VARCHAR(30) NOT NULL, 
	referencia VARCHAR(80), 
	registrado_por_id INTEGER, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	CONSTRAINT pk_pagos_cliente PRIMARY KEY (id), 
	CONSTRAINT fk_pagos_cliente_factura_id_facturas FOREIGN KEY(factura_id) REFERENCES facturas (id), 
	CONSTRAINT ck_pagos_cliente_formapago CHECK (forma_pago IN ('EFECTIVO', 'TRANSFERENCIA', 'CHEQUE', 'DEPOSITO')), 
	CONSTRAINT fk_pagos_cliente_registrado_por_id_usuarios FOREIGN KEY(registrado_por_id) REFERENCES usuarios (id)
);

CREATE INDEX ix_pagos_cliente_factura_id ON pagos_cliente (factura_id);


-- Supabase: bloquea el acceso por la API pública (anon/authenticated).
-- El backend se conecta como 'postgres' (dueño de las tablas), que no está sujeto a RLS.

ALTER TABLE clientes ENABLE ROW LEVEL SECURITY;

ALTER TABLE parametros ENABLE ROW LEVEL SECURITY;

ALTER TABLE productos ENABLE ROW LEVEL SECURITY;

ALTER TABLE rutas ENABLE ROW LEVEL SECURITY;

ALTER TABLE usuarios ENABLE ROW LEVEL SECURITY;

ALTER TABLE vehiculos ENABLE ROW LEVEL SECURITY;

ALTER TABLE auditoria ENABLE ROW LEVEL SECURITY;

ALTER TABLE componentes_vehiculo ENABLE ROW LEVEL SECURITY;

ALTER TABLE conductores ENABLE ROW LEVEL SECURITY;

ALTER TABLE ordenes_trabajo ENABLE ROW LEVEL SECURITY;

ALTER TABLE periodos_contables ENABLE ROW LEVEL SECURITY;

ALTER TABLE planillas_sueldos ENABLE ROW LEVEL SECURITY;

ALTER TABLE tarifas ENABLE ROW LEVEL SECURITY;

ALTER TABLE tipos_cambio ENABLE ROW LEVEL SECURITY;

ALTER TABLE orden_trabajo_componentes ENABLE ROW LEVEL SECURITY;

ALTER TABLE planilla_detalles ENABLE ROW LEVEL SECURITY;

ALTER TABLE viajes ENABLE ROW LEVEL SECURITY;

ALTER TABLE boletas_descarga ENABLE ROW LEVEL SECURITY;

ALTER TABLE facturas ENABLE ROW LEVEL SECURITY;

ALTER TABLE fondos_viaje ENABLE ROW LEVEL SECURITY;

ALTER TABLE gastos ENABLE ROW LEVEL SECURITY;

ALTER TABLE incidencias_viaje ENABLE ROW LEVEL SECURITY;

ALTER TABLE lecturas_odometro ENABLE ROW LEVEL SECURITY;

ALTER TABLE liquidaciones ENABLE ROW LEVEL SECURITY;

ALTER TABLE pagos_cliente ENABLE ROW LEVEL SECURITY;
