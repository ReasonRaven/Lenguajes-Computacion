import { useEffect, useState } from "react";
import { fijarSimularSinIA, obtenerSimularSinIA } from "./api.js";
import Inicio from "./modulos/Inicio.jsx";
import Modulo1 from "./modulos/Modulo1.jsx";
import Modulo2 from "./modulos/Modulo2.jsx";
import Modulo3 from "./modulos/Modulo3.jsx";
import Modulo4 from "./modulos/Modulo4.jsx";
import Modulo5 from "./modulos/Modulo5.jsx";
import { INTEGRANTES } from "./datos.js";

const SECCIONES = [
  { id: "inicio", titulo: "Inicio", componente: Inicio },
  { id: "modulo1", titulo: "1 · Autómatas", componente: Modulo1 },
  { id: "modulo2", titulo: "2 · Grafos", componente: Modulo2 },
  { id: "modulo3", titulo: "3 · Complejidad", componente: Modulo3 },
  { id: "modulo4", titulo: "4 · Corte de varillas", componente: Modulo4 },
  { id: "modulo5", titulo: "5 · Probabilísticos", componente: Modulo5 },
];

function seccionDelHash() {
  const id = window.location.hash.replace("#", "");
  return SECCIONES.some((s) => s.id === id) ? id : "inicio";
}

export default function App() {
  const [actual, setActual] = useState(seccionDelHash);
  const [sinIA, setSinIA] = useState(obtenerSimularSinIA);

  useEffect(() => {
    const alCambiar = () => setActual(seccionDelHash());
    window.addEventListener("hashchange", alCambiar);
    return () => window.removeEventListener("hashchange", alCambiar);
  }, []);

  const ir = (id) => {
    window.location.hash = id;
    window.scrollTo({ top: 0 });
  };

  const alternarIA = (valor) => {
    fijarSimularSinIA(valor);
    setSinIA(valor);
  };

  return (
    <div className="app">
      <header className="encabezado">
        <div className="marca">
          <span className="logo" aria-hidden="true">λ</span>
          <div>
            <h1>Lenguajes de Computación</h1>
            <p>Autómatas, rutas, complejidad y algoritmos probabilísticos</p>
          </div>
        </div>
        <nav className="nav" aria-label="Módulos">
          {SECCIONES.map((s) => (
            <button
              key={s.id}
              className={`nav-btn ${actual === s.id ? "activo" : ""} ${s.id}`}
              aria-current={actual === s.id ? "page" : undefined}
              onClick={() => ir(s.id)}
            >
              {s.titulo}
            </button>
          ))}
        </nav>
        <label
          className={`interruptor ${sinIA ? "activo" : ""}`}
          title="Cada petición le pide al backend actuar como si el LLM estuviera desconectado: las explicaciones salen de las plantillas deterministas."
        >
          <input type="checkbox" checked={sinIA} onChange={(e) => alternarIA(e.target.checked)} />
          Simular caída de la IA
        </label>
      </header>
      {sinIA && (
        <div className="aviso-ia" role="status">
          IA desconectada (simulación): las explicaciones usan las plantillas de respaldo.
        </div>
      )}

      <main className="contenido">
        {/* Los módulos se montan una vez y se ocultan, para conservar lo capturado al cambiar de pestaña. */}
        {SECCIONES.map(({ id, componente: Componente }) => (
          <section key={id} hidden={actual !== id}>
            <Componente ir={ir} />
          </section>
        ))}
      </main>

      <footer className="pie">
        Reto Integrador · Lenguajes de la Computación ·{" "}
        {INTEGRANTES.map((i) => i.nombre).join(" · ")}
      </footer>
    </div>
  );
}
