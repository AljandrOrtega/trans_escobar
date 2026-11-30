# Guía de pruebas y auditoría — Sistema de Fletes INF219

Esta guía recorre el sistema rol por rol, en el mismo orden en que se mueve un viaje en la vida real:
**despacho → ruta → boleta → liquidación → factura → planilla → reportes → bitácora**.
En cada paso dice **qué hacer**, **qué debe pasar** y **cómo comprobar el cálculo a mano**.

Marque cada casilla `[ ]` a medida que la verifique.

---

## 0. Preparación (una sola vez)

1. **Base de datos vacía de pruebas.** En Supabase cree un proyecto aparte (o use el actual si no tiene datos reales).
   Nunca cargue el escenario de demostración sobre datos de producción.
2. **Backend** (carpeta `backend`):
   ```
   uv sync
   uv run python -m scripts.init_db          # tablas, migraciones, RLS, usuario gerente
   uv run python -m scripts.datos_demo       # escenario completo de demostración
   uv run uvicorn app.main:app --reload
   ```
   `datos_demo` se niega a correr si la base ya tiene vehículos o viajes (protección).
3. **Frontend** (carpeta `frontend`):
   ```
   npm install
   npm run dev                               # abre http://localhost:5173
   ```
4. **Pruebas automáticas del backend** (usan una base aparte definida en `TEST_DATABASE_URL`):
   ```
   uv run python -m pytest -q                # deben pasar las 17 pruebas
   ```
5. **Documentación interactiva de la API:** http://localhost:8000/docs (sirve para las verificaciones que no tienen pantalla).

### Usuarios del escenario

| Usuario | Clave | Rol | Pantalla de inicio |
|---|---|---|---|
| `gerente` | la de `ADMIN_PASSWORD` en `.env` | Gerente / Propietario | Dashboard de Rentabilidad |
| `admin` | `Demo1234!` | Administrador | Gestión de Usuarios y Roles |
| `contador` | `Demo1234!` | Contador | Clientes y Tarifas por Grano |
| `chofer1` | `Demo1234!` | Chofer (Evans Carrillo) | Mis Viáticos y Rutas |
| `rsuarez` | `Demo1234!` | Chofer (Ramiro Suárez) | Mis Viáticos y Rutas |
| `mlopez` | `Demo1234!` | Chofer **inactivo** | — (no debe poder entrar) |

> Consejo: use una ventana normal y otra de incógnito para tener dos roles abiertos a la vez.

---

## 1. Acceso y roles (UC-01, UC-02, RU-SIS-02)

- [x] **Clave incorrecta:** `admin` / `xxx` → mensaje rojo "Error: …". No entra.
- [x] **Cuenta inactiva:** `mlopez` / `Demo1234!` → aviso ámbar "Cuenta inactiva: comuníquese con el administrador".
- [x] **Recordar mis datos:** marque la casilla, entre y cierre la pestaña; al volver sigue con la sesión iniciada.
      Sin marcarla, al cerrar la pestaña debe pedir clave otra vez.
- [x] **Menú por rol** (debe coincidir exactamente):
  - Administrador: Usuarios, Flota, Conductores, Viajes, Gastos, Boletas, Alertas, Órdenes de Taller, Clientes, Planilla de Viajes.
  - Contador: Clientes, Boletas, Gastos y Costos, Planilla de Sueldos, Costos de Mantenimiento, Planilla de Viajes,
    Liquidación de Fletes, Facturación y Cobros.
  - Gerente: Usuarios, Planilla de Viajes, Dashboard, Bitácora (cierra sesión desde la barra lateral, no hay botón duplicado arriba).
  - Chofer: Mis Viáticos y Rutas, Control de Odómetro.
- [x] **Rutas protegidas:** con `chofer1`, escriba a mano `http://localhost:5173/dashboard` → lo devuelve a su inicio.
      Con `contador`, escriba `/usuarios` → tampoco entra.
- [x] **Gestión de usuarios (gerente o admin):** cree un usuario Contador nuevo; desactívelo; intente entrar con él → "Cuenta inactiva".
- [x] **Solo el gerente crea gerentes:** como `admin`, la lista de roles al crear usuario no ofrece "Gerente".

---

## 2. Catálogos (Administrador)

### Flota (UC-03, RN-01)
- [ ] Registre un tractocamión con placa `1234-ABC`. Intente registrar `1234abc` → **rechazado por duplicado**
      (las placas se comparan sin guion ni mayúsculas).
- [ ] Las tarjetas superiores suman el total de unidades (Disponibles + En viaje + En taller + Fuera de servicio).

### Conductores (UC-04, RN-02)
- [ ] Registre un conductor con licencia **vencida ayer** → el formulario avisa y el sistema **rechaza** con RN-02.
- [ ] Registre uno con licencia que vence **en 10 días** → aparece con estado **"Por Vencer"** y suma en la tarjeta
      "Alertas próximas a vencer" (umbral: 15 días, parámetro `DIAS_ALERTA_LICENCIA`).
- [ ] Filtro "Estado" → "En viaje" muestra solo choferes con viaje activo.
- [ ] Complete **Sueldo base** y **Comisión %**: se usan en la planilla (sección 7).

### Clientes y tarifas (UC-05, UC-25)
- [ ] "+ Nuevo Cliente / Tarifa": NIT con letras → error de validación. NIT repetido → "El NIT ingresado ya está registrado".
- [ ] Cree un cliente con grano, costo por tonelada, origen y destino nuevos → aparece en la tabla con su tarifa y ruta.
      La ruta se crea sola si no existía (no hace falta un catálogo aparte).
- [ ] Filtro "Grano" muestra solo clientes con tarifa vigente de ese grano.

---

## 3. Despacho de viajes (UC-06, RN-01, RN-02, RN-04) — Administrador

- [ ] Tablero: las tarjetas (Programados / En tránsito / En destino) coinciden con la cantidad de tarjetas en cada columna.
- [ ] "+ Nuevo Despacho": al elegir el cliente se proponen su grano y su ruta.
- [ ] **RN-01:** en "Tractocamión disponible" **no** aparecen unidades En viaje, En taller ni con mantenimiento vencido.
- [ ] **RN-02:** en "Conductor habilitado" **no** aparecen choferes con licencia vencida ni con otro viaje activo.
- [ ] **RN-04:** la unidad `4582-TKR` del escenario tiene el aceite vencido → no debe aparecer en la lista de tractocamiones.
- [ ] **Total autorizado:** escriba Viáticos 850, Peajes 450, Diésel 2.800 → el recuadro oscuro muestra **4.100 Bs**.
- [ ] Guarde: aparece en "Programado" con código **`OD-AAMMDD-NNN`** (AAMMDD = fecha de salida).
- [ ] "Reasignar unidad o chofer" (solo en Programado): cambie el chofer → la tarjeta muestra el nuevo nombre.

---

## 4. Portal del chofer (UC-17, UC-18, UC-09) — `chofer1`

- [ ] **Mis Viáticos y Rutas:** muestra el viaje activo, la ruta y los fondos.
      **Cálculo:** Total asignado = Viáticos + Peajes + Diésel (los mismos montos del despacho).
- [ ] Recuadro "Estado actual": "Viaje programado" antes de salir, "En ruta" después del inicio.
- [ ] **Control de Odómetro → 01 Inicio de Ruta:** escriba un número **menor** a la "Lectura anterior" →
      aviso rojo de UC-09 y botón deshabilitado. Escriba uno **mayor o igual** → "Confirmar y Enviar Datos".
- [ ] El viaje pasa a **En tránsito** (verifíquelo en el tablero del administrador).
- [ ] **02 Fin de Tramo:** registre la lectura de llegada → el viaje pasa a **En destino**.
- [ ] Un chofer sin viaje (`rsuarez` si no tiene uno) ve el mensaje "No tiene un viaje activo asignado".

---

## 5. Boleta de descarga (UC-07, UC-08, UC-09, UC-12) — Contador (o Administrador)

- [ ] Elija un viaje "En tránsito" o "En destino". Se llenan Unidad, Conductor y Lectura anterior.
- [ ] **Cálculo en tiempo real** (ejemplo del diseño): Peso bruto **43**, Tara **22,84** →
  - Peso neto = 43 − 22,84 = **20,16 Tn**
  - Con tarifa 48,00 Bs/Tn → Subtotal = 20,16 × 48 = **967,68 Bs**
  - Merma 0 → "Subtotal a pasar a liquidación" = **967,68 Bs**
- [ ] Tara mayor o igual al peso bruto → error "La tara debe ser menor que el peso bruto".
- [ ] **UC-08 / RN-05:** ponga una fecha de hace más de 30 días → banner rojo y guardado bloqueado
      (el gerente sí puede registrar documentos antiguos).
- [ ] **UC-09:** si el chofer no registró el fin de tramo, el odómetro final es obligatorio y no puede ser menor a la lectura anterior.
- [ ] Guarde → banner verde "Boleta registrada y enviada" y el viaje pasa a **Completado**.
- [ ] En **Liquidación de Fletes** aparece la hoja en **Borrador** con ese subtotal.

---

## 6. Gastos y tipo de cambio (UC-13, UC-14) — Contador

- [ ] Tarjeta oscura: "1 USD = 6,96 Bs". "Configurar Divisa" → cambie a 6,97 → la tarjeta se actualiza
      (el historial anterior se conserva; los gastos ya registrados **no** cambian).
- [ ] Registre un gasto de **65 USD** (Peaje) → **Cálculo:** 65 × 6,97 = **453,05 Bs**. En el historial:
      "Monto original 65,00 USD" y "T.C. aplicado: 6,97 Bs/USD".
- [ ] Registre uno en Bs → "Moneda base nacional (Bs)".
- [ ] **Tarjetas:** Total = suma de todos los gastos en Bs; Combustible = solo "Diésel"; Peaje y viáticos = Peaje + Viáticos + Alimentación.
      El % de combustible = Combustible ÷ Total.
- [ ] **Estado del gasto:** Registrado (sin hoja) → Verificado (hoja en borrador) → Conciliado (hoja cerrada).
- [ ] Un viaje con liquidación **cerrada** ya no acepta gastos (RN-05).

---

## 7. Liquidación (UC-26), planilla (UC-15, UC-16) y facturación (UC-27) — Contador

### Liquidación de fletes
Compruebe una hoja a mano (abra su PDF con el ícono de descarga):

| Concepto | Fórmula |
|---|---|
| Subtotal flete | toneladas netas × tarifa (× T.C. si la tarifa es en USD) |
| Flete neto | subtotal − merma − retenciones |
| Saldo del chofer | fondos entregados − gastos pagados con fondos (positivo: devuelve; negativo: se le reembolsa) |
| Comisión | flete neto × comisión % del conductor |
| Utilidad del viaje | flete neto − todos los gastos del viaje − comisión |
| Margen | utilidad ÷ flete neto × 100 (rojo si es menor al 15 %, parámetro `MARGEN_MINIMO_PORCENTAJE`) |

- [ ] "Aprobar y cerrar" → pasa a **Cerrada**, el viaje queda **Liquidado** y ya no se puede editar.

### Planilla de sueldos
- [ ] Elija el periodo del mes → "Generar Planilla del Periodo".
- [ ] **Cálculo por chofer:** Líquido = Sueldo base + Comisiones + Bonificaciones − Descuentos ± ajuste de viáticos.
      Las comisiones son la suma de las comisiones de **sus liquidaciones cerradas del mes**.
- [ ] Barra oscura: Choferes = filas; Viajes liquidados = suma de la columna; Total líquido = suma de "Total neto".
- [ ] "Exportar a PDF" con la planilla en borrador → aviso **"Documento no aprobado (Excepción E1)"** y descarga bloqueada.
- [ ] Apruebe el pago de cada chofer ("Aprobar pago"). Al aprobar el último, la planilla queda lista y
      "Pagos aprobados" muestra **N / N** → ahora sí se descarga el PDF y el Excel, y funciona "Imprimir Directamente".

### Facturación y cobros
- [ ] La tabla superior lista solo viajes **Liquidados sin factura**.
- [ ] "Facturar": el monto se toma del flete neto de la liquidación (no se puede inventar otro); el NIT es el del cliente.
- [ ] Número de factura repetido → rechazado.
- [ ] "Registrar pago" por la mitad → estado **Pago parcial** y saldo = monto − pago. Pague el resto → **Cobrada**, saldo 0.
- [ ] Tarjeta "Saldo por cobrar" = suma de saldos pendientes de las facturas no cobradas.
- [ ] "Anular" (solo facturas sin pagos) pide motivo; el viaje vuelve a "pendientes de facturar".

---

## 8. Mantenimiento (UC-19, UC-20, UC-21, UC-24, RN-04)

- [ ] **Alertas (admin):** rojo "Mantenimiento Requerido" cuando el uso del componente llega al 100 % de su intervalo;
      ámbar "Próximo" desde el 90 % (parámetro `PORCENTAJE_ALERTA_MANTENIMIENTO`).
      **Cálculo:** Límite (umbral) = km del último cambio + intervalo; "Km excedidos" = km actual − umbral.
- [ ] Tarjetas: Críticas = filas rojas; Próximas = filas ámbar; Seguras = tractocamiones activos sin alerta.
- [ ] "Ver Detalle" → lista de componentes vencidos → "Crear Orden de Mantenimiento (UC-20)".
- [ ] **Nueva intervención:** Repuestos 1.850 + Mano de obra 720 → Costo total **2.570,00 Bs**.
      Con el interruptor UC-24 activado, al guardar los componentes vuelven a 0 km: la unidad **desaparece de las alertas**
      y vuelve a estar **Disponible** para despacho (compruébelo en "Nuevo Despacho").
- [ ] **Costos (contador, UC-21):** elija la placa y el rango → Costo total = Repuestos + Mano de obra;
      % repuestos = repuestos ÷ total; el anillo muestra el % preventivo. Una unidad sin órdenes muestra el aviso "Excepción E1".

---

## 9. Reportes del gerente (UC-10, UC-11, UC-22)

- [ ] **Planilla general de viajes:** combine filtros (placa o chofer + estado + cliente + rango) → "Aplicar Filtros".
      "Total transportado" = suma de toneladas netas de los viajes filtrados. Sin resultados → aviso "Excepción E1".
- [ ] "Exportar Reporte" descarga un Excel con las mismas filas filtradas.
- [ ] **Dashboard:**
  - Ingresos = suma del flete neto de las liquidaciones **cerradas** en el rango.
  - Gastos de ruta = suma de gastos del rango.
  - Sueldos y mantenimiento = planillas aprobadas (o comisiones si el mes no tiene planilla) + órdenes de taller cerradas.
  - **Utilidad neta = Ingresos − Gastos − Sueldos − Mantenimiento**; Margen = Utilidad ÷ Ingresos.
  - El anillo reparte los costos en Ruta y diésel / Sueldos / Mantenimiento (sus % suman 100).
  - Filtre por un cliente → solo sus viajes (el mantenimiento no se atribuye a clientes).
    Filtre por una placa → incluye el mantenimiento de esa unidad.
- [ ] "Exportar Reporte PDF" descarga el resumen con los mismos filtros.
- [ ] Pestaña "Rentabilidad por Cliente" ordena de mayor a menor utilidad (RU-GER-06).

---

## 10. Auditoría (UC-23) — Gerente

Después de hacer las pruebas anteriores:
- [ ] "Registro de Operaciones" muestra cada creación, modificación, cierre, aprobación y anulación con usuario, rol, IP,
      módulo y los valores **antes / después**.
- [ ] Filtre por usuario `Edward Rojas` + módulo `Liquidación` → solo sus cierres de liquidación.
- [ ] "Seguridad e Intentos de Acceso" muestra los inicios de sesión y los intentos fallidos de la sección 1 (marcados **Fallido**).
- [ ] No existe ningún botón para editar o borrar registros de la bitácora.

---

## 11. Cierre de periodo (RN-05) — sin pantalla propia

El cierre contable del mes se hace desde la documentación de la API (no tenía diseño):
1. Abra http://localhost:8000/docs → `POST /api/auth/login` con el contador → copie el `access_token` en **Authorize**.
2. `POST /api/periodos/{anio}/{mes}/cerrar` con un mes pasado que tenga movimientos.
- [ ] Intente registrar un gasto o una boleta con fecha de ese mes → **rechazado con RN-05**.
- [ ] Intente regenerar la planilla de ese mes → rechazado.
- [ ] Solo el gerente puede reabrirlo (`/reabrir`, con motivo); queda en la bitácora.

---

## 12. Revisión visual rápida

- [ ] Todas las cifras usan formato boliviano: punto de miles y coma decimal (7.972,20 Bs).
- [ ] Las fechas son las reales del sistema (no hay textos fijos de años anteriores).
- [ ] En pantalla de celular (o ventana angosta) el menú se abre con el botón ☰ y nada se sale de la pantalla.
