import { useState } from "react";
import { BarElement, CategoryScale, Chart as ChartJS, LinearScale, Tooltip } from "chart.js";
import { Bar } from "react-chartjs-2";
import { post } from "../api.js";
import { useLlamada } from "../useLlamada.js";
import BotonEnviar from "../components/BotonEnviar.jsx";
import ErrorMsg from "../components/ErrorMsg.jsx";
import Explicacion from "../components/Explicacion.jsx";
import GraficaLinea, { colorEjes } from "../components/GraficaLinea.jsx";
import ListaInput from "../components/ListaInput.jsx";
import Segmentado from "../components/Segmentado.jsx";
import ComoUsar from "../components/ComoUsar.jsx";

ChartJS.register(BarElement, CategoryScale, LinearScale, Tooltip);

const fmt = (x, d = 4) => (x === null || x === undefined ? "—" : Number(Number(x).toFixed(d)).toLocaleString("es-MX"));
const cientifica = (x) => (x === 0 ? "0" : x < 0.001 ? x.toExponential(2) : fmt(x, 4));
const MAX_ENTERO = Number.MAX_SAFE_INTEGER;

export default function Modulo5() {
  const [vista, setVista] = useState("miller");
  return (
    <>
      <div className="cabecera-modulo">
        <span className="etiqueta">Módulo 5</span>
        <h2>Algoritmos probabilísticos: Monte Carlo vs Las Vegas</h2>
        <p>
          Un algoritmo <strong>Monte Carlo</strong> (Miller-Rabin) tarda siempre lo mismo pero puede
          equivocarse con probabilidad pequeña y controlable. Un algoritmo <strong>Las Vegas</strong>
          (Quicksort aleatorizado) siempre acierta, pero su tiempo varía de una corrida a otra.
        </p>
      </div>
      <div style={{ marginBottom: "1rem" }}>
        <Segmentado
          etiqueta="Herramienta"
          valor={vista}
          onChange={setVista}
          opciones={[
            { valor: "miller", texto: "Miller-Rabin (Monte Carlo)" },
            { valor: "quicksort", texto: "Quicksort aleatorizado (Las Vegas)" },
            { valor: "benchmark", texto: "Benchmark en vivo" },
          ]}
        />
      </div>
      <div hidden={vista !== "miller"}><MillerRabin /></div>
      <div hidden={vista !== "quicksort"}><Quicksort /></div>
      <div hidden={vista !== "benchmark"}><Benchmark /></div>
    </>
  );
}

// ---------------------------------------------------------------------------

const NUMEROS_EJEMPLO = [
  { n: 561, texto: "561 (Carmichael)" },
  { n: 1891, texto: "1891 (muchas bases mentirosas)" },
  { n: 104729, texto: "104 729 (primo)" },
  { n: 9007199254740881, texto: "2⁵³ − 111 (primo grande)" },
];

function MillerRabin() {
  const [n, setN] = useState("561");
  const [k, setK] = useState(5);
  const [semilla, setSemilla] = useState("");
  const { cargando, error, datos, ejecutar } = useLlamada();
  const [errorLocal, setErrorLocal] = useState(null);

  const enviar = (e) => {
    e.preventDefault();
    const numero = Number(n);
    if (!/^\d+$/.test(n.trim()) || !Number.isSafeInteger(numero)) {
      setErrorLocal(`n debe ser un entero entre 0 y ${MAX_ENTERO.toLocaleString("es-MX")} (2⁵³ − 1).`);
      return;
    }
    setErrorLocal(null);
    ejecutar(() => post("/probabilistas/miller-rabin", { n: numero, k: Number(k), semilla: semilla === "" ? null : Number(semilla) }));
  };

  return (
    <>
      <form className="panel" onSubmit={enviar}>
        <h3>Prueba de primalidad</h3>
        <ComoUsar pasos={["Escribe n y las rondas k", "Presiona «Probar»", "Un testigo prueba que es compuesto"]} />
        <div className="rejilla">
          <label className="campo">
            Número n
            <input type="text" inputMode="numeric" className="mono" value={n} onChange={(e) => setN(e.target.value)} />
          </label>
          <label className="campo">
            Rondas k
            <span className="ayuda">Cada ronda usa una base aleatoria; error ≤ 4⁻ᵏ.</span>
            <input type="number" min="1" max="64" value={k} onChange={(e) => setK(e.target.value)} />
          </label>
          <label className="campo">
            Semilla (opcional)
            <span className="ayuda">Vacía: bases distintas en cada ejecución.</span>
            <input type="number" value={semilla} onChange={(e) => setSemilla(e.target.value)} />
          </label>
        </div>
        <div className="fila" style={{ marginTop: "0.75rem", gap: "0.4rem" }}>
          <span className="suave">Ejemplos:</span>
          {NUMEROS_EJEMPLO.map((x) => (
            <button key={x.n} type="button" className="btn chico" onClick={() => setN(String(x.n))}>{x.texto}</button>
          ))}
        </div>
        <div style={{ marginTop: "1rem" }}>
          <BotonEnviar cargando={cargando}>Probar</BotonEnviar>
        </div>
        <ErrorMsg error={errorLocal ?? error} />
      </form>

      {datos && (
        <div className="panel">
          <h3>
            {datos.n.toLocaleString("es-MX")}:{" "}
            <span className={`insignia ${datos.probable_primo ? "ok" : "mal"}`}>{datos.probable_primo ? "probable primo" : "compuesto"}</span>{" "}
            {datos.correcto ? (
              <span className="insignia ok">coincide con la verificación exacta</span>
            ) : (
              <span className="insignia mal">¡error Monte Carlo! en realidad es {datos.es_primo_real ? "primo" : "compuesto"}</span>
            )}
          </h3>
          <div className="metricas">
            <div className="metrica"><small>Tipo</small><strong>{datos.tipo}</strong></div>
            <div className="metrica"><small>Complejidad</small><strong>{datos.complejidad}</strong></div>
            <div className="metrica"><small>Cota de error 4⁻ᵏ</small><strong>{cientifica(datos.cota_error)}</strong></div>
            {datos.fraccion_mentirosos !== null && (
              <div className="metrica"><small>Bases mentirosas (exacto)</small><strong>{fmt(datos.fraccion_mentirosos * 100, 2)} %</strong></div>
            )}
            <div className="metrica"><small>Tiempo</small><strong>{fmt(datos.tiempo_ms)} ms</strong></div>
            <div className="metrica"><small>Memoria</small><strong>{fmt(datos.memoria_kb, 2)} KB</strong></div>
          </div>
          {datos.d !== null && (
            <p className="mono">
              n − 1 = {(datos.n - 1).toLocaleString("es-MX")} = {datos.d.toLocaleString("es-MX")} · 2^{datos.s}
            </p>
          )}
          {datos.rondas.length > 0 && (
            <div className="tabla-scroll">
              <table>
                <thead>
                  <tr><th>Ronda</th><th className="num">Base a</th><th>Secuencia a^d, a^(2d), … (mod n)</th><th>Resultado</th></tr>
                </thead>
                <tbody>
                  {datos.rondas.map((r) => (
                    <tr key={r.ronda}>
                      <td>{r.ronda}</td>
                      <td className="num mono">{r.base.toLocaleString("es-MX")}</td>
                      <td>
                        <div className="secuencia">
                          {r.secuencia.slice(0, 12).map((x, i) => (
                            <span key={i} className={x === 1 || x === datos.n - 1 ? "clave" : ""}>{x === datos.n - 1 ? "n−1" : x}</span>
                          ))}
                          {r.secuencia.length > 12 && <span>…</span>}
                        </div>
                      </td>
                      <td>{r.pasa ? <span className="insignia ok">pasa</span> : <span className="insignia mal">testigo</span>}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          <p className="suave">{datos.motivo}</p>
          <Explicacion texto={datos.explicacion} ia={datos.explicacion_ia} />
        </div>
      )}
    </>
  );
}

// ---------------------------------------------------------------------------

function Quicksort() {
  const [origen, setOrigen] = useState("generar");
  const [n, setN] = useState(3000);
  const [distribucion, setDistribucion] = useState("ordenada");
  const [datosPropios, setDatosPropios] = useState([5, 3, 8, 1, 9, 2, 7, 4, 6]);
  const [repeticiones, setRepeticiones] = useState(10);
  const { cargando, error, datos, ejecutar } = useLlamada();

  const enviar = (e) => {
    e.preventDefault();
    const cuerpo =
      origen === "generar"
        ? { n: Number(n), distribucion, repeticiones: Number(repeticiones) }
        : { datos: datosPropios, repeticiones: Number(repeticiones) };
    ejecutar(() => post("/probabilistas/quicksort", cuerpo));
  };

  const ejes = colorEjes();
  const lv = datos?.aleatorizado;
  const det = datos?.determinista;

  return (
    <>
      <form className="panel" onSubmit={enviar}>
        <h3>Datos a ordenar</h3>
        <ComoUsar pasos={["Genera o escribe la lista", "Ordena", "Compara las corridas con el determinista"]} />
        <div style={{ marginBottom: "0.9rem" }}>
          <Segmentado
            etiqueta="Origen de los datos"
            valor={origen}
            onChange={setOrigen}
            opciones={[
              { valor: "generar", texto: "Generar lista" },
              { valor: "propia", texto: "Escribir mi lista" },
            ]}
          />
        </div>
        <div className="rejilla">
          {origen === "generar" ? (
            <>
              <label className="campo">Tamaño n<input type="number" min="1" max="50000" value={n} onChange={(e) => setN(e.target.value)} /></label>
              <label className="campo">
                Distribución
                <span className="ayuda">«Ya ordenada» es el peor caso del pivote fijo.</span>
                <select value={distribucion} onChange={(e) => setDistribucion(e.target.value)}>
                  <option value="ordenada">Ya ordenada</option>
                  <option value="inversa">Orden inverso</option>
                  <option value="aleatoria">Aleatoria</option>
                  <option value="casi_ordenada">Casi ordenada</option>
                </select>
              </label>
            </>
          ) : (
            <label className="campo">
              Números (Enter o coma para agregar)
              <ListaInput valores={datosPropios} onChange={setDatosPropios} numerica permitirVacia={false} etiqueta="Números a ordenar" />
            </label>
          )}
          <label className="campo">
            Corridas del quicksort aleatorizado
            <input type="number" min="2" max="30" value={repeticiones} onChange={(e) => setRepeticiones(e.target.value)} />
          </label>
        </div>
        <div style={{ marginTop: "1rem" }}>
          <BotonEnviar cargando={cargando}>Ordenar</BotonEnviar>
        </div>
        <ErrorMsg error={error} />
      </form>

      {datos && (
        <div className="panel">
          <h3>
            n = {datos.n.toLocaleString("es-MX")} ({datos.distribucion}) ·{" "}
            {lv.todas_correctas ? <span className="insignia ok">las {lv.corridas.length} corridas ordenaron bien</span> : <span className="insignia mal">alguna corrida falló</span>}
          </h3>
          <div className="dos-columnas">
            <div>
              <h4>{lv.algoritmo} · {lv.tipo}</h4>
              <div className="metricas">
                <div className="metrica"><small>Tiempo mín · prom · máx</small><strong>{fmt(lv.tiempo_min_ms, 2)} · {fmt(lv.tiempo_prom_ms, 2)} · {fmt(lv.tiempo_max_ms, 2)} ms</strong></div>
                <div className="metrica"><small>Comparaciones (prom.)</small><strong>{fmt(lv.comparaciones_prom, 0)}</strong></div>
                <div className="metrica"><small>Esperadas ≈ 1.39 n log₂ n</small><strong>{fmt(datos.comparaciones_esperadas, 0)}</strong></div>
              </div>
            </div>
            <div>
              <h4>{det ? `${det.algoritmo} · ${det.tipo}` : "Quicksort determinista"}</h4>
              {det ? (
                <div className="metricas">
                  <div className="metrica"><small>Tiempo</small><strong>{fmt(det.tiempo_ms, 2)} ms</strong></div>
                  <div className="metrica"><small>Comparaciones</small><strong>{det.comparaciones.toLocaleString("es-MX")}</strong></div>
                  <div className="metrica"><small>Profundidad</small><strong>{det.profundidad.toLocaleString("es-MX")}</strong></div>
                </div>
              ) : (
                <p className="suave">Se omite con n &gt; 5000: con datos ordenados su O(n²) tardaría demasiado.</p>
              )}
            </div>
          </div>

          <h4>Comparaciones en cada corrida (misma entrada, distinto azar)</h4>
          <div className="grafica" style={{ height: 260 }}>
            <Bar
              data={{
                labels: [...lv.corridas.map((c) => `LV ${c.corrida}`), ...(det ? ["Determinista"] : [])],
                datasets: [
                  {
                    label: "Comparaciones",
                    data: [...lv.corridas.map((c) => c.comparaciones), ...(det ? [det.comparaciones] : [])],
                    backgroundColor: [...lv.corridas.map(() => "#16a34a"), ...(det ? ["#e11d48"] : [])],
                    borderRadius: 5,
                  },
                ],
              }}
              options={{
                maintainAspectRatio: false,
                plugins: { legend: { display: false } },
                scales: {
                  x: { ticks: { color: ejes.texto }, grid: { display: false } },
                  y: { type: det && det.comparaciones > 20 * lv.comparaciones_max ? "logarithmic" : "linear", ticks: { color: ejes.texto }, grid: { color: ejes.rejilla }, title: { display: true, text: "Comparaciones", color: ejes.texto } },
                },
              }}
            />
          </div>

          <div className="tabla-scroll" style={{ marginTop: "1rem" }}>
            <table>
              <thead>
                <tr><th>Corrida</th><th className="num">Tiempo (ms)</th><th className="num">Memoria (KB)</th><th className="num">Comparaciones</th><th className="num">Profundidad</th><th>Correcta</th></tr>
              </thead>
              <tbody>
                {lv.corridas.map((c) => (
                  <tr key={c.corrida}>
                    <td>{c.corrida}</td>
                    <td className="num">{fmt(c.tiempo_ms)}</td>
                    <td className="num">{fmt(c.memoria_kb, 2)}</td>
                    <td className="num">{c.comparaciones.toLocaleString("es-MX")}</td>
                    <td className="num">{c.profundidad}</td>
                    <td>{c.correcto ? <span className="insignia ok">✓</span> : <span className="insignia mal">✗</span>}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <h4 style={{ marginTop: "1rem" }}>Primeras particiones (corrida 1)</h4>
          <ul className="suave mono" style={{ fontSize: "0.82rem" }}>
            {lv.particiones_primera_corrida.map((p, i) => (
              <li key={i}>
                nivel {p.nivel} · rango [{p.rango[0]}, {p.rango[1]}] · pivote {p.pivote} → {p.izquierda} a la izquierda, {p.derecha} a la derecha
              </li>
            ))}
          </ul>
          <Explicacion texto={datos.explicacion} ia={datos.explicacion_ia} />
        </div>
      )}
    </>
  );
}

// ---------------------------------------------------------------------------

function Benchmark() {
  const [compuesto, setCompuesto] = useState(1891);
  const [kMax, setKMax] = useState(8);
  const [ensayos, setEnsayos] = useState(20000);
  const [tamanos, setTamanos] = useState([1000, 5000, 10000, 20000]);
  const [kTiempo, setKTiempo] = useState(10);
  const [logError, setLogError] = useState(true);
  const { cargando, error, datos, ejecutar } = useLlamada();

  const enviar = (e) => {
    e.preventDefault();
    ejecutar(() =>
      post("/probabilistas/benchmark", {
        compuesto: Number(compuesto),
        k_max: Number(kMax),
        ensayos: Number(ensayos),
        tamanos,
        k_tiempo: Number(kTiempo),
      })
    );
  };

  return (
    <>
      <form className="panel" onSubmit={enviar}>
        <h3>Benchmark en vivo</h3>
        <ComoUsar pasos={["Elige el compuesto y k máximo", "Ejecuta", "Mira cómo cae el error con k"]} />
        <p className="suave">
          <strong>Error contra k:</strong> se prueba un mismo número compuesto con Miller-Rabin muchas veces para
          cada número de rondas k y se cuenta cuántas veces dijo «probable primo». <strong>Tiempo contra N:</strong>{" "}
          Miller-Rabin sobre N números y quicksort aleatorizado de N elementos.
        </p>
        <div className="rejilla">
          <label className="campo">
            Compuesto a probar
            <span className="ayuda">Impar y ≤ 20 000. 1891 y 703 tienen ~23 % de bases mentirosas.</span>
            <select value={compuesto} onChange={(e) => setCompuesto(e.target.value)}>
              {[1891, 703, 8911, 2701, 1729, 561, 91].map((c) => <option key={c} value={c}>{c}</option>)}
            </select>
          </label>
          <label className="campo">k máximo<input type="number" min="1" max="20" value={kMax} onChange={(e) => setKMax(e.target.value)} /></label>
          <label className="campo">Ensayos por k<input type="number" min="100" max="100000" step="100" value={ensayos} onChange={(e) => setEnsayos(e.target.value)} /></label>
          <label className="campo">
            Tamaños N
            <span className="ayuda">De 2 a 8 tamaños, cada uno ≤ 50 000.</span>
            <ListaInput valores={tamanos} onChange={(v) => setTamanos(v.map((x) => Math.round(x)).filter((x) => x > 0))} numerica permitirVacia={false} etiqueta="Tamaños N" />
          </label>
          <label className="campo">Rondas k para medir tiempo<input type="number" min="1" max="40" value={kTiempo} onChange={(e) => setKTiempo(e.target.value)} /></label>
        </div>
        <div style={{ marginTop: "1rem" }}>
          <BotonEnviar cargando={cargando}>Ejecutar benchmark</BotonEnviar>
        </div>
        <ErrorMsg error={error} />
      </form>

      {datos && (
        <div className="panel">
          <div className="fila" style={{ justifyContent: "space-between", marginBottom: "0.5rem" }}>
            <h3 style={{ margin: 0 }}>Error de Miller-Rabin contra k · n = {datos.compuesto}</h3>
            <label className="fila" style={{ gap: "0.4rem", alignItems: "center" }}>
              <input type="checkbox" checked={logError} onChange={(e) => setLogError(e.target.checked)} />
              Escala logarítmica
            </label>
          </div>
          <p className="suave">
            Fracción exacta de bases mentirosas: {fmt(datos.fraccion_mentirosos * 100, 2)} % · {datos.ensayos.toLocaleString("es-MX")} ensayos por k.
            {logError && " En escala logarítmica no se dibujan los k con 0 fallos."}
          </p>
          <GraficaLinea
            log={logError}
            tituloX="k (rondas)"
            tituloY="Probabilidad de error"
            formatoY={cientifica}
            series={[
              { etiqueta: "Error empírico (medido)", color: "#e11d48", puntos: datos.error_vs_k.map((p) => ({ x: p.k, y: p.error_empirico })) },
              { etiqueta: "Error teórico (mentirosos)ᵏ", color: "#2563eb", puntos: datos.error_vs_k.map((p) => ({ x: p.k, y: p.error_teorico })) },
              { etiqueta: "Cota 4⁻ᵏ", color: "#9ca3af", punteada: true, puntos: datos.error_vs_k.map((p) => ({ x: p.k, y: p.cota })) },
            ]}
          />
          <div className="tabla-scroll" style={{ marginTop: "0.75rem" }}>
            <table>
              <thead><tr><th className="num">k</th><th className="num">Fallos</th><th className="num">Error empírico</th><th className="num">Error teórico</th><th className="num">Cota 4⁻ᵏ</th></tr></thead>
              <tbody>
                {datos.error_vs_k.map((p) => (
                  <tr key={p.k}>
                    <td className="num">{p.k}</td>
                    <td className="num">{p.fallos.toLocaleString("es-MX")}</td>
                    <td className="num">{cientifica(p.error_empirico)}</td>
                    <td className="num">{cientifica(p.error_teorico)}</td>
                    <td className="num">{cientifica(p.cota)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <h3 style={{ marginTop: "1.25rem" }}>Tiempo contra N</h3>
          <GraficaLinea
            tituloX="N"
            tituloY="Tiempo (ms)"
            series={[
              { etiqueta: `Miller-Rabin (k = ${kTiempo}) sobre N números · Monte Carlo`, color: "#7c3aed", puntos: datos.tiempo_vs_n.map((p) => ({ x: p.n, y: p.miller_rabin_ms })) },
              { etiqueta: "Quicksort aleatorizado (promedio) · Las Vegas", color: "#16a34a", puntos: datos.tiempo_vs_n.map((p) => ({ x: p.n, y: p.quicksort_prom_ms })) },
              { etiqueta: "Quicksort: corrida más lenta", color: "#86efac", punteada: true, puntos: datos.tiempo_vs_n.map((p) => ({ x: p.n, y: p.quicksort_max_ms })) },
              { etiqueta: "Quicksort: corrida más rápida", color: "#15803d", punteada: true, puntos: datos.tiempo_vs_n.map((p) => ({ x: p.n, y: p.quicksort_min_ms })) },
            ]}
          />
          <Explicacion texto={datos.explicacion} ia={datos.explicacion_ia} />
        </div>
      )}
    </>
  );
}
