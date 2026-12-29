"use client";

import { useCallback, useEffect, useState } from "react";
import Datos from "@/componentes/Datos";
import Emision from "@/componentes/Emision";
import Grafico from "@/componentes/Grafico";
import { TablaModelos, TablaPronostico } from "@/componentes/Tablas";
import { mensaje, pedir } from "@/lib/cliente";
import { conSigno, miles, nombreMes } from "@/lib/formato";
import type { Estado, Fila, Resultado } from "@/lib/tipos";

const SERIES = [["S0", "Total"], ["S1", "EEUU"], ["S2", "España"], ["S3", "Colombia"], ["S4", "Chile"], ["S5", "Resto"]];
const RANGOS: [string, number | null][] = [["3 años", 3], ["Desde 2012", null]];

const sumar = (filas: Fila[], clave: "valor" | "anterior") => filas.reduce((t, f) => t + f[clave], 0);

export default function Pagina() {
  const [estado, fijarEstado] = useState<Estado | null>(null);
  const [id, fijarId] = useState("S0");
  const [resultado, fijarResultado] = useState<Resultado | null>(null);
  const [anios, fijarAnios] = useState<number | null>(3);
  const [bloqueado, ocupar] = useState(false);
  const [error, fijarError] = useState("");
  const [errorExportar, fijarErrorExportar] = useState("");
  const [exportando, fijarExportando] = useState("");

  useEffect(() => {
    pedir<Estado>("/api/estado").then(fijarEstado, (e) => fijarError(mensaje(e)));
  }, []);

  useEffect(() => {
    if (!estado) return;
    let vigente = true;
    pedir<Resultado>(`/api/resultados/${id}`).then(
      (r) => { if (vigente) { fijarResultado(r); fijarError(""); } },
      (e) => { if (vigente) { fijarResultado(null); fijarError(mensaje(e)); } },
    );
    return () => { vigente = false; };
  }, [id, estado]);

  const elegirSerie = useCallback((s: string) => { fijarId(s); fijarErrorExportar(""); }, []);

  async function exportar(formato: string) {
    fijarErrorExportar("");
    fijarExportando(formato);
    try {
      const archivo = await pedir<Blob>(`/api/reportes/${id}?formato=${formato}`);
      const enlace = document.createElement("a");
      enlace.href = URL.createObjectURL(archivo);
      enlace.download = `pronostico_${id}_${resultado!.corte + 1}.${formato}`;
      enlace.click();
      setTimeout(() => URL.revokeObjectURL(enlace.href), 1000);
    } catch (e) {
      fijarErrorExportar(mensaje(e));
    } finally {
      fijarExportando("");
    }
  }

  const serie = resultado?.serie;
  const total = serie ? sumar(serie.pronostico, "valor") : 0;
  const cambio = serie ? total - sumar(serie.pronostico, "anterior") : 0;

  return (
    <>
      <header>
        <div>
          <h1>Pronóstico de entradas por Guayaquil</h1>
          <p>Extranjeros no residentes, aeropuerto José Joaquín de Olmedo</p>
        </div>
        <p>Analista de sistema</p>
      </header>
      <div className="cuerpo">
        <aside>
          {estado && <Datos estado={estado} bloqueado={bloqueado} ocupar={ocupar} alCambiar={fijarEstado} />}
          {estado && <Emision estado={estado} bloqueado={bloqueado} ocupar={ocupar} alCambiar={fijarEstado} />}
        </aside>
        <main>
          <h2>3. Ver y exportar resultados</h2>
          <nav aria-label="Serie">
            {SERIES.map(([s, nombre]) => (
              <button key={s} aria-pressed={s === id} onClick={() => elegirSerie(s)}>
                <small>{s}</small> {nombre}
              </button>
            ))}
          </nav>
          {error && <p className="error" role="alert">{error}</p>}
          {!error && !serie && <p className="tenue">Abriendo los datos…</p>}
          {serie && resultado && (
            <>
              <section className="tarjeta">
                <div className="encabezado">
                  <h3>{serie.nombre}, abril a diciembre de {resultado.corte + 1}</h3>
                  <div className="acciones">
                    {["pdf", "csv"].map((f) => (
                      <button key={f} className="secundario" disabled={!!exportando} onClick={() => exportar(f)}>
                        {exportando === f ? "Preparando…" : `Exportar ${f.toUpperCase()}`}
                      </button>
                    ))}
                  </div>
                </div>
                {errorExportar && <p className="error" role="alert">No se pudo exportar. {errorExportar}</p>}
                <dl className="cifras">
                  <div>
                    <dt>Entradas en los nueve meses</dt>
                    <dd>{miles(total)}</dd>
                    <dd className="tenue">{conSigno(cambio)} frente a {resultado.corte}</dd>
                  </div>
                  <div>
                    <dt>Mes más alto</dt>
                    <dd>{nombreMes(serie.mes_mayor)}</dd>
                    <dd className="tenue">{miles(serie.pronostico.find((f) => f.mes === serie.mes_mayor)!.valor)} entradas</dd>
                  </div>
                  <div>
                    <dt>Mes más bajo</dt>
                    <dd>{nombreMes(serie.mes_menor)}</dd>
                    <dd className="tenue">{miles(serie.pronostico.find((f) => f.mes === serie.mes_menor)!.valor)} entradas</dd>
                  </div>
                  <div>
                    <dt>{id === "S5" ? "Cálculo" : "Modelo elegido"}</dt>
                    <dd>{serie.modelo}</dd>
                    <dd className="tenue">{id === "S5" ? "no tiene modelo propio" : "el de menor error entre cinco"}</dd>
                  </div>
                </dl>
                {serie.aviso && <p className="aviso">{serie.aviso}</p>}
                <div className="rango" role="group" aria-label="Años que muestra el gráfico">
                  <span>Entradas por mes</span>
                  {RANGOS.map(([texto, n]) => (
                    <button key={texto} className="texto" aria-pressed={anios === n} onClick={() => fijarAnios(n)}>{texto}</button>
                  ))}
                </div>
                <Grafico serie={serie} rupturas={resultado.rupturas} anios={anios} />
                <TablaPronostico serie={serie} corte={resultado.corte} />
              </section>
              <details className="tarjeta">
                <summary>{id === "S5" ? "Cómo se calcula el resto" : "Por qué se eligió este modelo"}</summary>
                <p>
                  {id === "S5"
                    ? "El resto se calcula como el total menos las cuatro nacionalidades, así las series siempre suman."
                    : "Se elige el modelo con menor error en los 18 meses de 2023 y 2024. El año 2025 solo evalúa al elegido."}{" "}
                  Un valor menor que 1 significa menos error que repetir el mismo mes del año anterior.
                </p>
                <TablaModelos serie={serie} />
              </details>
              <footer>
                <h3>Antes de usar estas cifras</h3>
                <ul>{resultado.advertencias.map((a) => <li key={a}>{a}</li>)}</ul>
                <p>Fuente: {resultado.fuente}. Versión {resultado.version}, generada el {resultado.generado}.</p>
              </footer>
            </>
          )}
        </main>
      </div>
    </>
  );
}
