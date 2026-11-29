// Guía rápida: 3 pasos cortos numerados arriba de cada herramienta.
export default function ComoUsar({ pasos }) {
  return (
    <ol className="como-usar" aria-label="Cómo se usa">
      {pasos.map((p, i) => (
        <li key={i}>
          <span className="num" aria-hidden="true">{i + 1}</span>
          {p}
        </li>
      ))}
    </ol>
  );
}
