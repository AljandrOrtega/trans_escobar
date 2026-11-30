import { http } from "../client";
import type {
  Cliente, ClienteAltaComercial, ClienteCreate, ClienteListado, ClienteUpdate, ResumenClientes, Moneda, Page, Producto, ProductoIn, QueryDe, Ruta, RutaIn, Tarifa,
  TarifaAjuste, TarifaCreate, TipoCambio, TipoCambioIn,
} from "../types";

export type FiltrosClientes = QueryDe<"/api/clientes">;
export type FiltrosTarifas = QueryDe<"/api/tarifas">;

export const clientesApi = {
  listar: (f: FiltrosClientes = {}) => http.get<Page<ClienteListado>>("/clientes", f),
  resumen: () => http.get<ResumenClientes>("/clientes/resumen"),
  /** UC-05 "Crear Cliente y Tarifa": cliente + ruta + tarifa en una transacción */
  altaComercial: (data: ClienteAltaComercial) => http.post<ClienteListado>("/clientes/alta-comercial", data),
  obtener: (id: number) => http.get<Cliente>(`/clientes/${id}`),
  crear: (data: ClienteCreate) => http.post<Cliente>("/clientes", data),
  actualizar: (id: number, data: ClienteUpdate) => http.patch<Cliente>(`/clientes/${id}`, data),
};

export const catalogosApi = {
  productos: (activo: boolean | null = true) => http.get<Producto[]>("/productos", { activo }),
  crearProducto: (data: ProductoIn) => http.post<Producto>("/productos", data),
  editarProducto: (id: number, data: ProductoIn) => http.put<Producto>(`/productos/${id}`, data),
  rutas: (activo: boolean | null = true, q?: string) => http.get<Ruta[]>("/rutas", { activo, q }),
  crearRuta: (data: RutaIn) => http.post<Ruta>("/rutas", data),
  editarRuta: (id: number, data: RutaIn) => http.put<Ruta>(`/rutas/${id}`, data),
};

export const tarifasApi = {
  listar: (f: FiltrosTarifas = {}) => http.get<Page<Tarifa>>("/tarifas", f),
  resolver: (cliente_id: number, producto_id: number, ruta_id: number, fecha?: string) =>
    http.get<Tarifa>("/tarifas/resolver", { cliente_id, producto_id, ruta_id, fecha }),
  crear: (data: TarifaCreate) => http.post<Tarifa>("/tarifas", data),
  ajustar: (id: number, data: TarifaAjuste) => http.post<Tarifa>(`/tarifas/${id}/ajustar`, data),
  desactivar: (id: number) => http.del<Tarifa>(`/tarifas/${id}`),
};

export const divisasApi = {
  historial: (moneda: Moneda = "USD") => http.get<TipoCambio[]>("/tipos-cambio", { moneda }),
  vigente: (moneda: Moneda = "USD") => http.get<TipoCambio | null>("/tipos-cambio/vigente", { moneda }),
  registrar: (data: TipoCambioIn) => http.post<TipoCambio>("/tipos-cambio", data),
};
