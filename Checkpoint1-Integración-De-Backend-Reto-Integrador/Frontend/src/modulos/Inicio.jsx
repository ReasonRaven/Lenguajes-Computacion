import { INTEGRANTES } from "../datos.js";
import ComoUsar from "../components/ComoUsar.jsx";

const MODULOS = [
  {
    id: "modulo1",
    titulo: "1. Autómatas y lenguajes",
    temas: ["Regex → AFN-ε (Thompson) → AFD (subconjuntos)", "AFD, AFND y AFND-ε con traza de estados", "Operaciones con cadenas y lenguajes"],
    texto: "Convierte una expresión regular en autómata, dibújalo y prueba qué cadenas acepta.",
  },
  {
    id: "modulo2",
    titulo: "2. Grafos: logística y optimización",
    temas: ["A*, Dijkstra, BFS y DFS en vivo", "Costo, tiempo (ms) y memoria (KB)", "Hill-Climbing y búsqueda voraz"],
    texto: "Describe un grafo, elige origen y destino, y compara las rutas que encuentra cada algoritmo.",
  },
  {
    id: "modulo3",
    titulo: "3. Complejidad y P vs NP",
    temas: ["Auditoría estática de bucles (ast)", "TSP exacto O(n!) vs voraz O(n²)", "Benchmark de ordenamientos"],
    texto: "Analiza la complejidad de un programa y comprueba empíricamente cuánto cuesta un problema NP-difícil.",
  },
  {
    id: "modulo4",
    titulo: "4. Programación dinámica",
    temas: ["Corte de varillas", "Tabulación O(n²) vs recursión O(2ⁿ)", "Reconstrucción exacta de los cortes"],
    texto: "Encuentra la mejor forma de cortar una varilla y mira por qué guardar subproblemas cambia todo.",
  },
  {
    id: "modulo5",
    titulo: "5. Algoritmos probabilísticos",
    temas: ["Miller-Rabin (Monte Carlo, k rondas)", "Quicksort aleatorizado (Las Vegas)", "Error contra k y tiempo contra N"],
    texto: "Compara un algoritmo que puede equivocarse con uno cuyo tiempo es lo único aleatorio.",
  },
];

export default function Inicio({ ir }) {
  return (
    <>
      <div className="hero">
        <h2>Experimenta con la teoría de la computación</h2>
        <p>
          Una herramienta para estudiantes de nuevo ingreso: prueba autómatas, optimiza rutas y
          compara la complejidad de algoritmos exactos, dinámicos y probabilísticos. Cada resultado viene con una explicación del proceso
          y de la teoría que lo sustenta.
        </p>
        <button className="btn primario" onClick={() => ir("modulo1")}>
          Empezar con el módulo 1 →
        </button>
      </div>

      <ComoUsar pasos={["Elige un módulo arriba", "Usa el ejemplo cargado o escribe tus datos", "Presiona el botón y lee «¿Qué pasó y por qué?»"]} />
      <h3>Módulos del producto</h3>
      <div className="rejilla" style={{ marginBottom: "1.5rem" }}>
        {MODULOS.map((m) => (
          <article className="modulo-card" key={m.id}>
            <h4>{m.titulo}</h4>
            <p style={{ margin: 0, fontSize: "0.92rem" }}>{m.texto}</p>
            <ul>
              {m.temas.map((t) => (
                <li key={t}>{t}</li>
              ))}
            </ul>
            <button className="btn" onClick={() => ir(m.id)}>
              Abrir
            </button>
          </article>
        ))}
      </div>

      <h3>Arquitectura del producto</h3>
      <div className="rejilla" style={{ marginBottom: "1.5rem" }}>
        <div className="capa backend">
          <h4>Cómputo determinista (backend)</h4>
          <p>FastAPI con controladores REST independientes, esquemas Pydantic y métricas reales: ast, perf_counter (ms) y tracemalloc (KB).</p>
        </div>
        <div className="capa interpretacion">
          <h4>Capa de interpretación y explicabilidad</h4>
          <p>Un LLM traduce la traza JSON de cada resultado a una explicación; si no responde, se usan plantillas deterministas (puedes simularlo con el interruptor del encabezado).</p>
        </div>
        <div className="capa frontend">
          <h4>Interfaz gráfica (frontend)</h4>
          <p>Esta aplicación en React: diagramas de autómatas y grafos, tablas comparativas y gráficas de tiempo y error.</p>
        </div>
      </div>

      <div className="panel">
        <h3>Equipo</h3>
        <div className="tabla-scroll">
          <table>
            <thead>
              <tr>
                <th>Integrante</th>
                <th>No. de cuenta</th>
              </tr>
            </thead>
            <tbody>
              {INTEGRANTES.map((i) => (
                <tr key={i.cuenta}>
                  <td>{i.nombre}</td>
                  <td className="mono">{i.cuenta}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </>
  );
}
