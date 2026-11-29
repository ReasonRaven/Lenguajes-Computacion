import {
  CategoryScale,
  Chart as ChartJS,
  Filler,
  Legend,
  LinearScale,
  LineElement,
  LogarithmicScale,
  PointElement,
  Tooltip,
} from "chart.js";
import { Line } from "react-chartjs-2";

ChartJS.register(CategoryScale, Filler, Legend, LinearScale, LineElement, LogarithmicScale, PointElement, Tooltip);

// Colores de texto y rejilla de Chart.js según el tema del sistema.
export function colorEjes() {
  const estilos = getComputedStyle(document.documentElement);
  return { texto: estilos.getPropertyValue("--texto-suave").trim(), rejilla: estilos.getPropertyValue("--borde").trim() };
}

/**
 * Gráfica de líneas con eje x numérico.
 * series: [{ etiqueta, color, puntos: [{x, y}], punteada? }]
 * En escala logarítmica los valores ≤ 0 o null se omiten (no tienen logaritmo).
 */
export default function GraficaLinea({ series, tituloX, tituloY, log = false, alto = 340, formatoY }) {
  const ejes = colorEjes();
  return (
    <div className="grafica" style={{ height: alto }}>
      <Line
        data={{
          datasets: series.map((s) => ({
            label: s.etiqueta,
            data: s.puntos.filter((p) => p.y !== null && p.y !== undefined && (!log || p.y > 0)),
            borderColor: s.color,
            backgroundColor: s.color,
            borderDash: s.punteada ? [6, 4] : undefined,
            pointRadius: s.punteada ? 0 : 3,
            tension: 0.2,
          })),
        }}
        options={{
          maintainAspectRatio: false,
          animation: { duration: 400 },
          interaction: { mode: "nearest", intersect: false },
          plugins: {
            legend: { labels: { color: ejes.texto } },
            tooltip: formatoY ? { callbacks: { label: (c) => `${c.dataset.label}: ${formatoY(c.parsed.y)}` } } : {},
          },
          scales: {
            x: {
              type: "linear",
              title: { display: true, text: tituloX, color: ejes.texto },
              ticks: { color: ejes.texto, precision: 0 },
              grid: { color: ejes.rejilla },
            },
            y: {
              type: log ? "logarithmic" : "linear",
              title: { display: true, text: tituloY, color: ejes.texto },
              ticks: { color: ejes.texto },
              grid: { color: ejes.rejilla },
            },
          },
        }}
      />
    </div>
  );
}
