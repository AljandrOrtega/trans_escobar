import { useLocation } from "react-router-dom";
import { PageHeader } from "../components/PageHeader";
import { PANTALLAS } from "../layouts/menu";

/** Marcador para pantallas sin diseño recreado. La lógica ya existe en src/hooks. */
export function PendientePage() {
  const { pathname } = useLocation();
  const item = PANTALLAS.find((m) => m.ruta === pathname);
  return (
    <>
      <PageHeader ruta="Sistema" titulo={item?.titulo ?? pathname} />
      <div className="page-body">
        <section className="card" style={{ padding: "2rem" }}>
          <h2 className="card-title">Pantalla pendiente de diseño</h2>
          <p className="card-sub" style={{ marginTop: "0.5rem" }}>
            Los datos y acciones de este módulo ya funcionan en el backend; se mostrarán aquí al recrear su diseño.
          </p>
        </section>
      </div>
    </>
  );
}
