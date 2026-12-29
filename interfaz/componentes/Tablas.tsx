import { conSigno, decimal, miles, nombreMes, porcentaje } from "@/lib/formato";
import type { Modelo, Serie } from "@/lib/tipos";

export function TablaPronostico({ serie, corte }: { serie: Serie; corte: number }) {
  return (
    <div className="desborde">
      <table>
        <thead>
          <tr>
            <th scope="col">Mes de {corte + 1}</th>
            <th scope="col"><abbr title="Meses contados desde diciembre, el último dato publicado">h</abbr></th>
            <th scope="col">Pronóstico</th>
            <th scope="col">Intervalo 80 %</th>
            <th scope="col">Intervalo 95 %</th>
            <th scope="col">Mismo mes de {corte}</th>
            <th scope="col">Diferencia</th>
          </tr>
        </thead>
        <tbody>
          {serie.pronostico.map((f) => (
            <tr key={f.mes}>
              <th scope="row">
                {nombreMes(f.mes)}
                {f.mes === serie.mes_mayor && <span className="marca">más alto</span>}
                {f.mes === serie.mes_menor && <span className="marca">más bajo</span>}
              </th>
              <td>{f.h}</td>
              <td><strong>{miles(f.valor)}</strong></td>
              <td>{miles(f.li80)} a {miles(f.ls80)}</td>
              <td>{miles(f.li95)} a {miles(f.ls95)}</td>
              <td>{miles(f.anterior)}</td>
              <td>{conSigno(f.diferencia)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function Fila({ m }: { m: Modelo }) {
  return (
    <tr className={m.elegido ? "elegido" : undefined}>
      <th scope="row">{m.modelo}{m.elegido && <span className="marca">elegido</span>}</th>
      <td>{miles(m.mae_seleccion)}</td>
      <td>{decimal(m.relativo_seleccion)}</td>
      <td>{decimal(m.relativo_prueba)}</td>
      <td>{porcentaje(m.cobertura80)}</td>
      <td>{porcentaje(m.cobertura95)}</td>
    </tr>
  );
}

export function TablaModelos({ serie }: { serie: Serie }) {
  const compiten = serie.comparacion.filter((m) => m.compite);
  const referencias = serie.comparacion.filter((m) => !m.compite);
  return (
    <div className="desborde">
      <table>
        <thead>
          <tr>
            <th scope="col">Modelo</th>
            <th scope="col">Error medio en la selección</th>
            <th scope="col">Frente a la ingenua, selección</th>
            <th scope="col">Frente a la ingenua, 2025</th>
            <th scope="col">Aciertos del intervalo 80 %</th>
            <th scope="col">Aciertos del intervalo 95 %</th>
          </tr>
        </thead>
        <tbody>{compiten.map((m) => <Fila key={m.modelo} m={m} />)}</tbody>
        <tbody>
          <tr><th scope="rowgroup" colSpan={6} className="grupo">Solo para comparar, no se pueden elegir</th></tr>
          {referencias.map((m) => <Fila key={m.modelo} m={m} />)}
        </tbody>
      </table>
    </div>
  );
}
