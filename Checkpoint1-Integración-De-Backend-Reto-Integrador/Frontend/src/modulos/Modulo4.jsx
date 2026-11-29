import { useState } from "react";
import { post } from "../api.js";
import { useLlamada } from "../useLlamada.js";
import BotonEnviar from "../components/BotonEnviar.jsx";
import ErrorMsg from "../components/ErrorMsg.jsx";
import Explicacion from "../components/Explicacion.jsx";
import GraficaLinea from "../components/GraficaLinea.jsx";
import ListaInput from "../components/ListaInput.jsx";
import Segmentado from "../components/Segmentado.jsx";
import ComoUsar from "../components/ComoUsar.jsx";

const PRECIOS_CLRS = [1, 5, 8, 9, 10, 17, 17, 20, 24, 30];
const COLORES_TROZO = ["#fdba63", "#86c5ff", "#5dd27f", "#c792ff", "#fca5a5", "#fde68a", "#99f6e4", "#f9a8d4"];
const MAX_N_RECURSIVO = 22;

const fmt = (x, d = 4) => (x === null || x === undefined ? "—" : Number(Number(x).toFixed(d)).toLocaleString("es-MX"));

export default function Modulo4() {
  const [vista, setVista] = useState("resolver");
  return (
    <>
      <div className="cabecera-modulo">
        <span className="etiqueta">Módulo 4</span>
        <h2>Programación dinámica: corte de varillas</h2>
        <p>
          Una varilla de longitud n se puede vender en trozos; cada longitud tiene un precio. ¿Cómo
          cortarla para ganar lo máximo? La recursión ingenua prueba todo y hace 2ⁿ llamadas; la
          tabulación resuelve cada longitud una sola vez en O(n²) y además reconstruye los cortes exactos.
        </p>
      </div>
      <div style={{ marginBottom: "1rem" }}>
        <Segmentado
          etiqueta="Herramienta"
          valor={vista}
          onChange={setVista}
          opciones={[
            { valor: "resolver", texto: "Resolver una varilla" },
            { valor: "escalabilidad", texto: "Tabulación vs recursión (gráfica)" },
          ]}
        />
      </div>
      <div hidden={vista !== "resolver"}><Resolver /></div>
      <div hidden={vista !== "escalabilidad"}><Escalabilidad /></div>
    </>
  );
}

function Varilla({ cortes, precios }) {
  const total = cortes.reduce((a, b) => a + b, 0) || 1;
  return (
    <div className="varilla" role="img" aria-label={`Varilla cortada en trozos de ${cortes.join(", ")}`}>
      {cortes.map((c, i) => (
        <div
          key={i}
          style={{ flexGrow: c, flexBasis: 0, background: COLORES_TROZO[(c - 1) % COLORES_TROZO.length] }}
          title={`Trozo de longitud ${c}: precio ${precios[c - 1] ?? 0}`}
        >
          {c / total > 0.03 ? c : ""}
        </div>
      ))}
    </div>
  );
}

function Resolver() {
  const [precios, setPrecios] = useState(PRECIOS_CLRS);
  const [n, setN] = useState(10);
  const { cargando, error, datos, ejecutar } = useLlamada();

  const enviar = (e) => {
    e.preventDefault();
    ejecutar(() => post("/varillas/resolver", { precios, n: Number(n) }));
  };

  const tab = datos?.tabulado;
  const rec = datos?.recursivo;

  return (
    <>
      <form className="panel" onSubmit={enviar}>
        <h3>Datos</h3>
        <ComoUsar pasos={["Escribe precios y la longitud n", "Calcula el corte óptimo", "Compara tabulación contra recursión"]} />
        <div className="rejilla">
          <label className="campo">
            Precios por longitud (1, 2, 3, …)
            <span className="ayuda">El primer número es el precio de un trozo de longitud 1. Longitudes sin precio valen 0.</span>
            <ListaInput valores={precios} onChange={setPrecios} numerica permitirVacia={false} etiqueta="Precios" />
          </label>
          <label className="campo">
            Longitud de la varilla n
            <span className="ayuda">
              Hasta 1000. La recursión O(2ⁿ) solo se ejecuta si n ≤ {MAX_N_RECURSIVO}.
            </span>
            <input type="number" min="0" max="1000" value={n} onChange={(e) => setN(e.target.value)} />
          </label>
        </div>
        <div className="fila" style={{ marginTop: "0.75rem", gap: "0.4rem" }}>
          <button type="button" className="btn chico" onClick={() => setPrecios(PRECIOS_CLRS)}>Precios de CLRS</button>
          <button type="button" className="btn chico" onClick={() => setN(20)}>n = 20</button>
          <button type="button" className="btn chico" onClick={() => setN(500)}>n = 500</button>
        </div>
        <div style={{ marginTop: "1rem" }}>
          <BotonEnviar cargando={cargando}>Calcular corte óptimo</BotonEnviar>
        </div>
        <ErrorMsg error={error} />
      </form>

      {datos && (
        <div className="panel">
          <h3>Corte óptimo · n = {datos.n}</h3>
          <div className="resultado-grande">Ingreso máximo: {fmt(datos.ingreso_maximo, 2)}</div>
          {datos.cortes.length > 0 ? (
            <>
              <Varilla cortes={datos.cortes} precios={datos.precios} />
              <p className="suave">
                Trozos: {datos.cortes.join(" + ")} = {datos.n}
                {datos.cortes.length <= 30 && ` · precios: ${datos.cortes.map((c) => datos.precios[c - 1] ?? 0).join(" + ")} = ${fmt(datos.ingreso_maximo, 2)}`}
              </p>
            </>
          ) : (
            <p className="suave">Una varilla de longitud 0 no se corta.</p>
          )}

          <div className="dos-columnas" style={{ marginTop: "0.75rem" }}>
            <div>
              <h4>Tabulación (bottom-up) · {tab.complejidad}</h4>
              <div className="metricas">
                <div className="metrica"><small>Evaluaciones</small><strong>{tab.operaciones.toLocaleString("es-MX")}</strong></div>
                <div className="metrica"><small>Tiempo</small><strong>{fmt(tab.tiempo_ms)} ms</strong></div>
                <div className="metrica"><small>Memoria</small><strong>{fmt(tab.memoria_kb, 2)} KB</strong></div>
              </div>
            </div>
            <div>
              <h4>Recursión ingenua · {rec.complejidad}</h4>
              {rec.ejecutado ? (
                <div className="metricas">
                  <div className="metrica"><small>Llamadas</small><strong>{rec.llamadas.toLocaleString("es-MX")}</strong></div>
                  <div className="metrica"><small>Tiempo</small><strong>{fmt(rec.tiempo_ms)} ms</strong></div>
                  <div className="metrica"><small>Memoria</small><strong>{fmt(rec.memoria_kb, 2)} KB</strong></div>
                </div>
              ) : (
                <p className="suave">Omitida: {rec.motivo}</p>
              )}
            </div>
          </div>
          {datos.coinciden !== null && (
            <p>
              {datos.coinciden ? <span className="insignia ok">Ambos métodos dan el mismo ingreso</span> : <span className="insignia mal">Los métodos no coinciden</span>}
              {rec.ejecutado && tab.tiempo_ms > 0 && (
                <span className="suave"> · la tabulación fue ×{fmt(rec.tiempo_ms / tab.tiempo_ms, 1)} más rápida</span>
              )}
            </p>
          )}

          <h4 style={{ marginTop: "1rem" }}>Reconstrucción de los cortes con la tabla s</h4>
          <ol className="suave mono" style={{ fontSize: "0.85rem" }}>
            {datos.reconstruccion.slice(0, 40).map((p, i) => <li key={i}>{p}</li>)}
            {datos.reconstruccion.length > 40 && <li>… ({datos.reconstruccion.length - 40} pasos más)</li>}
          </ol>

          <h4>Tablas r (ingreso máximo) y s (primer corte){datos.n > 30 ? " · primeras 31 longitudes" : ""}</h4>
          <div className="tabla-scroll">
            <table>
              <tbody>
                <tr><th>j</th>{datos.tabla_r.slice(0, 31).map((_, j) => <td key={j} className="num">{j}</td>)}</tr>
                <tr><th>p[j]</th>{datos.tabla_r.slice(0, 31).map((_, j) => <td key={j} className="num">{j === 0 ? "—" : fmt(datos.precios[j - 1] ?? 0, 2)}</td>)}</tr>
                <tr><th>r[j]</th>{datos.tabla_r.slice(0, 31).map((v, j) => <td key={j} className="num">{fmt(v, 2)}</td>)}</tr>
                <tr><th>s[j]</th>{datos.tabla_s.slice(0, 31).map((v, j) => <td key={j} className="num">{j === 0 ? "—" : v}</td>)}</tr>
              </tbody>
            </table>
          </div>
          <Explicacion texto={datos.explicacion} ia={datos.explicacion_ia} />
        </div>
      )}
    </>
  );
}

function Escalabilidad() {
  const [nMax, setNMax] = useState(20);
  const [log, setLog] = useState(true);
  const { cargando, error, datos, ejecutar } = useLlamada();

  const enviar = (e) => {
    e.preventDefault();
    ejecutar(() => post("/varillas/escalabilidad", { precios: PRECIOS_CLRS, n_max: Number(nMax) }));
  };

  return (
    <>
      <form className="panel" onSubmit={enviar}>
        <h3>Crecimiento del tiempo con n</h3>
        <ComoUsar pasos={["Elige el n máximo", "Mide", "Compara las dos curvas"]} />
        <p className="suave">
          Se resuelve la varilla para n = 1, 2, …, n máximo con los precios de CLRS usando los dos métodos.
          Cada unidad extra duplica el trabajo de la recursión; la tabulación apenas cambia.
        </p>
        <label className="campo" style={{ maxWidth: 260 }}>
          n máximo
          <span className="ayuda">Entre 2 y {MAX_N_RECURSIVO} (con 22 la recursión hace ~4 millones de llamadas).</span>
          <input type="number" min="2" max={MAX_N_RECURSIVO} value={nMax} onChange={(e) => setNMax(e.target.value)} />
        </label>
        <div style={{ marginTop: "1rem" }}>
          <BotonEnviar cargando={cargando}>Medir</BotonEnviar>
        </div>
        <ErrorMsg error={error} />
      </form>

      {datos && (
        <div className="panel">
          <div className="fila" style={{ justifyContent: "space-between", marginBottom: "0.5rem" }}>
            <h3 style={{ margin: 0 }}>Tiempo contra n</h3>
            <label className="fila" style={{ gap: "0.4rem", alignItems: "center" }}>
              <input type="checkbox" checked={log} onChange={(e) => setLog(e.target.checked)} />
              Escala logarítmica
            </label>
          </div>
          <GraficaLinea
            log={log}
            tituloX="n (longitud de la varilla)"
            tituloY="Tiempo (ms)"
            series={[
              { etiqueta: "Recursión ingenua O(2ⁿ)", color: "#e11d48", puntos: datos.puntos.map((p) => ({ x: p.n, y: p.recursivo_ms })) },
              { etiqueta: "Tabulación O(n²)", color: "#16a34a", puntos: datos.puntos.map((p) => ({ x: p.n, y: p.tabulado_ms })) },
            ]}
          />
          <div className="tabla-scroll" style={{ marginTop: "1rem" }}>
            <table>
              <thead>
                <tr><th className="num">n</th><th className="num">Llamadas recursivas</th><th className="num">Recursión (ms)</th><th className="num">Evaluaciones tabulación</th><th className="num">Tabulación (ms)</th></tr>
              </thead>
              <tbody>
                {datos.puntos.map((p) => (
                  <tr key={p.n}>
                    <td className="num">{p.n}</td>
                    <td className="num">{p.llamadas?.toLocaleString("es-MX") ?? "—"}</td>
                    <td className="num">{fmt(p.recursivo_ms)}</td>
                    <td className="num">{p.operaciones.toLocaleString("es-MX")}</td>
                    <td className="num">{fmt(p.tabulado_ms)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <Explicacion texto={datos.explicacion} ia={datos.explicacion_ia} />
        </div>
      )}
    </>
  );
}
