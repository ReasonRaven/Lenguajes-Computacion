import { useMemo } from "react";

// Diagrama de estados de un autómata finito.
// tabla: { estado: { símbolo: destino | [destinos] } } (la columna "λ" son transiciones ε)
// recorrido: estados visitados en orden, para resaltar el camino de una cadena.

const RADIO = 20;
const COLUMNA = 130;
const FILA = 90;
const MARGEN = 65;

const lista = (celda) => (celda == null ? [] : Array.isArray(celda) ? celda : [celda]).filter(Boolean);

function acomodo(estados, inicial, aristas) {
  // Niveles por BFS desde el estado inicial; los inalcanzables van al final.
  const nivel = { [inicial]: 0 };
  const cola = [inicial];
  while (cola.length) {
    const u = cola.shift();
    aristas.filter((a) => a.u === u).forEach(({ v }) => {
      if (!(v in nivel)) {
        nivel[v] = nivel[u] + 1;
        cola.push(v);
      }
    });
  }
  const maximo = Math.max(0, ...Object.values(nivel));
  estados.forEach((q) => { if (!(q in nivel)) nivel[q] = maximo + 1; });

  const columnas = {};
  estados.forEach((q) => (columnas[nivel[q]] ??= []).push(q));
  const filasMax = Math.max(1, ...Object.values(columnas).map((c) => c.length));
  const numColumnas = Math.max(...Object.keys(columnas).map(Number)) + 1;
  const ancho = MARGEN * 2 + Math.max(1, numColumnas - 1) * COLUMNA + 40;
  const alto = MARGEN * 2 + Math.max(1, filasMax - 1) * FILA + 110;

  const pos = {};
  Object.entries(columnas).forEach(([c, qs]) => {
    const desplazamiento = (alto - (qs.length - 1) * FILA) / 2;
    qs.forEach((q, i) => {
      pos[q] = [MARGEN + 40 + Number(c) * COLUMNA, desplazamiento + i * FILA];
    });
  });
  return { pos, ancho, alto };
}

export default function AutomataSVG({ tabla, inicial, finales = [], recorrido = [], titulo }) {
  const { estados, aristas } = useMemo(() => {
    const todos = new Set(Object.keys(tabla ?? {}));
    const agrupadas = new Map();
    Object.entries(tabla ?? {}).forEach(([u, fila]) =>
      Object.entries(fila ?? {}).forEach(([simbolo, celda]) =>
        lista(celda).forEach((v) => {
          todos.add(v);
          const clave = `${u}→${v}`;
          if (!agrupadas.has(clave)) agrupadas.set(clave, { u, v, simbolos: [] });
          const etiqueta = simbolo === "λ" ? "ε" : simbolo;
          if (!agrupadas.get(clave).simbolos.includes(etiqueta)) agrupadas.get(clave).simbolos.push(etiqueta);
        })
      )
    );
    return { estados: [...todos], aristas: [...agrupadas.values()] };
  }, [tabla]);

  const { pos, ancho, alto } = useMemo(
    () => (estados.length && inicial ? acomodo(estados, inicial, aristas) : { pos: {}, ancho: 300, alto: 120 }),
    [estados, inicial, aristas]
  );

  const pasos = useMemo(() => {
    const s = new Set();
    recorrido.slice(1).forEach((v, i) => s.add(`${recorrido[i]}→${v}`));
    return s;
  }, [recorrido]);
  const enRecorrido = new Set(recorrido);
  const ultimo = recorrido[recorrido.length - 1];
  const existe = new Set(aristas.map((a) => `${a.u}→${a.v}`));

  if (!estados.length || !(inicial in pos)) {
    return <p className="suave">Define al menos un estado y el estado inicial para ver el diagrama.</p>;
  }

  return (
    <div className="automata-scroll">
      <svg
        className="automata-svg"
        viewBox={`0 0 ${ancho} ${alto}`}
        style={{ minWidth: Math.min(ancho, 1400) * 0.6 }}
        role="img"
        aria-label={titulo ?? `Diagrama de un autómata con ${estados.length} estados`}
      >
        <defs>
          {["normal", "activa"].map((tipo) => (
            <marker key={tipo} id={`aut-flecha-${tipo}`} viewBox="0 0 10 10" refX="9" refY="5" markerUnits="userSpaceOnUse" markerWidth="11" markerHeight="11" orient="auto-start-reverse">
              <path d="M0,0 L10,5 L0,10 z" fill={tipo === "activa" ? "var(--ruta)" : "var(--texto-suave)"} />
            </marker>
          ))}
        </defs>

        {/* Flecha de inicio */}
        <line
          className="aut-arista"
          x1={pos[inicial][0] - RADIO - 34}
          y1={pos[inicial][1]}
          x2={pos[inicial][0] - RADIO - 2}
          y2={pos[inicial][1]}
          markerEnd="url(#aut-flecha-normal)"
        />

        {aristas.map(({ u, v, simbolos }) => {
          const activa = pasos.has(`${u}→${v}`);
          const clase = `aut-arista ${activa ? "activa" : ""} ${simbolos.every((s) => s === "ε") ? "epsilon" : ""}`;
          const marcador = `url(#aut-flecha-${activa ? "activa" : "normal"})`;
          const etiqueta = simbolos.join(",");
          const [x1, y1] = pos[u];
          const [x2, y2] = pos[v];

          if (u === v) {
            // Bucle hacia afuera del dibujo: arriba en la mitad superior, abajo en la inferior.
            const s = y1 > alto / 2 + 1 ? 1 : -1;
            const borde = y1 + s * (RADIO - 2);
            const punta = y1 + s * (RADIO + 38);
            const d = `M ${x1 - 10} ${borde} C ${x1 - 30} ${punta}, ${x1 + 30} ${punta}, ${x1 + 10} ${borde}`;
            return (
              <g key={`${u}-${v}`}>
                <path className={clase} d={d} fill="none" markerEnd={marcador} />
                <text className={`aut-etiqueta ${activa ? "activa" : ""}`} x={x1} y={y1 + s * (RADIO + 40) + (s > 0 ? 10 : 0)} textAnchor="middle">{etiqueta}</text>
              </g>
            );
          }

          // Curva si hay arista de regreso o si une estados no consecutivos en la misma recta.
          const largo = Math.hypot(x2 - x1, y2 - y1) || 1;
          const [ux, uy] = [(x2 - x1) / largo, (y2 - y1) / largo];
          // Las aristas hacia atrás o en la misma columna se curvan más para no encimarse.
          const regreso = x2 < x1 - 1 || Math.abs(x2 - x1) < 1;
          const curva = regreso || existe.has(`${v}→${u}`) || Math.abs(x2 - x1) > COLUMNA * 1.2;
          const flexion = !curva ? 0 : regreso ? Math.min(210, 40 + largo * 0.4) : Math.min(70, 25 + largo * 0.12);
          const [nx, ny] = [-uy, ux];
          const [cx, cy] = [(x1 + x2) / 2 + nx * flexion, (y1 + y2) / 2 + ny * flexion];
          const inicio = [x1 + ux * RADIO, y1 + uy * RADIO];
          // Punto final sobre el círculo, en dirección del control.
          const dx = x2 - cx, dy = y2 - cy, dl = Math.hypot(dx, dy) || 1;
          const fin = [x2 - (dx / dl) * (RADIO + 2), y2 - (dy / dl) * (RADIO + 2)];
          const d = `M ${inicio[0]} ${inicio[1]} Q ${cx} ${cy} ${fin[0]} ${fin[1]}`;
          // Etiqueta en el punto medio de la curva, un poco hacia afuera.
          const sep = flexion ? 9 : 0;
          const [lx, ly] = [(inicio[0] + 2 * cx + fin[0]) / 4 + nx * sep, (inicio[1] + 2 * cy + fin[1]) / 4 + ny * sep];
          return (
            <g key={`${u}-${v}`}>
              <path className={clase} d={d} fill="none" markerEnd={marcador} />
              <text className={`aut-etiqueta ${activa ? "activa" : ""}`} x={lx} y={flexion ? ly + 4 : ly - 6} textAnchor="middle">{etiqueta}</text>
            </g>
          );
        })}

        {estados.map((q) => {
          const [x, y] = pos[q];
          const clase = `aut-estado ${enRecorrido.has(q) ? "visitado" : ""} ${q === ultimo ? "actual" : ""}`;
          return (
            <g key={q} className={clase}>
              <circle cx={x} cy={y} r={RADIO} />
              {finales.includes(q) && <circle cx={x} cy={y} r={RADIO - 4} className="doble" />}
              <text x={x} y={y}>{q}</text>
            </g>
          );
        })}
      </svg>
    </div>
  );
}

// Recorrido de un AFD a partir de sus transiciones "δ(q0, a) = q1".
export function recorridoDesdeTransiciones(inicial, transiciones = []) {
  const camino = [inicial];
  transiciones.forEach((t) => {
    const destino = t.split("= ").pop();
    if (destino && destino !== "∅") camino.push(destino);
  });
  return camino;
}
