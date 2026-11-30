# Backend — FastAPI + Supabase

## Estructura
```
app/
  main.py            Crea la app, CORS, manejo de errores y registra los routers (/api/...)
  core/              config (.env), conexión a BD, JWT, permisos por rol, errores, dependencias
  models/            Tablas (SQLAlchemy). Fuente única del esquema
  schemas/           Formato JSON de entrada/salida (Pydantic) — lo que ve el frontend
  repositories/      Utilidades de consulta (paginación, get_or_404)
  services/          Lógica y reglas de negocio (un archivo por módulo)
  routers/           Endpoints HTTP (delgados: validan permiso y llaman al servicio)
scripts/init_db.py   Crea tablas + RLS + datos base (--demo para datos de prueba, --sql para schema.sql)
tests/               Flujo completo despacho → boleta → liquidación → factura → planilla → reportes
```

## Roles y permisos
Definidos en `app/core/permissions.py`. El frontend recibe la lista en `GET /api/auth/me`.

| Rol | Acceso principal |
|---|---|
| GERENTE | Todo: rentabilidad, dashboard ejecutivo, reabrir liquidaciones/periodos, aprobar pago de planilla, auditoría |
| ADMINISTRADOR | Usuarios, flota, conductores, clientes, despacho de viajes, odómetro, mantenimiento, gastos |
| CONTADOR | Boletas, gastos, tarifas, liquidaciones, facturas y cobros, planilla, cierre de mes, reportes contables |
| CHOFER | Solo su portal `/api/mi/*`, sus lecturas de odómetro, entrega e incidencias |

## Reglas de negocio implementadas
| Regla | Dónde |
|---|---|
| RN-01 unidad no disponible | `viaje_service._validar_unidad` (con `SELECT … FOR UPDATE`) |
| RN-02 licencia vencida / chofer ocupado | `viaje_service._validar_conductor`, `conductor_service.crear` |
| RN-03 placa única | `flota_service._validar_placa_unica` + índice único |
| RN-04 ciclo de km → mantenimiento | `flota_service.requiere_mantenimiento`, `odometro_service`, `mantenimiento_service.cerrar` |
| RN-05 mes cerrado / >30 días | `periodo_service.validar_fecha` (UC-08), usado en boletas, gastos, liquidaciones, facturas, pagos, OT |

## Ciclo de un viaje
`PROGRAMADO` (despacho, camión *En viaje*) → `EN_TRANSITO` (lectura de inicio) → `CARGA_ENTREGADA` → `COMPLETADO` (boleta: peso neto, odómetro final, camión liberado) → `LIQUIDADO` (hoja de liquidación cerrada) → factura → pagos.

## Fórmulas
- **Peso neto** = bruto − tara; toneladas = neto / 1000.
- **Subtotal flete** = toneladas × tarifa (específica de la ruta si existe; si no, la general del cliente/producto) × tipo de cambio si la tarifa está en USD.
- **Flete neto a cobrar** = subtotal − merma (dato del cliente) − retenciones.
- **Saldo del chofer** = fondos entregados − gastos rendidos con esos fondos (>0 devuelve, <0 se le reembolsa); se regulariza en EFECTIVO o en PLANILLA.
- **Comisión** = flete neto × % del conductor. **Utilidad del viaje** = flete neto − gastos del viaje − comisión.
- **Planilla** = sueldo base + comisiones + bonos − descuentos ± saldos de viáticos regularizados en planilla.
- **Consolidado (UC-22)** = ingresos − gastos de ruta − mantenimiento − costo de personal.

## Notas para Supabase
- El backend se conecta como `postgres`; `init_db` activa **RLS** en todas las tablas para que la API pública de Supabase (clave `anon`) no pueda leerlas.
- `scripts/schema.sql` es el mismo esquema en SQL por si prefieres pegarlo en el *SQL Editor*.
- `create_all` no modifica tablas existentes: si cambias un modelo más adelante, conviene incorporar Alembic para migraciones.
