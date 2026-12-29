"use client";

import { useRef, useState } from "react";
import { mensaje, pedir, useSegundos } from "@/lib/cliente";
import { conSigno, mesYAnio, miles } from "@/lib/formato";
import type { Carga, Estado } from "@/lib/tipos";

const FUENTE = "https://www.ecuadorencifras.gob.ec/entradas-y-salidas-internacionales/";
const PASOS: [keyof Carga["embudo"], string][] = [
  ["filas", "Movimientos en el archivo"],
  ["entradas_gye", "Entradas por el cantón Guayaquil"],
  ["extranjeros", "De extranjeros"],
  ["via_aerea", "Por vía aérea"],
  ["no_residentes", "No residentes en Ecuador"],
];

function Informe({ carga }: { carga: Carga }) {
  const cambio = carga.total_anterior === null ? null : carga.embudo.no_residentes - carga.total_anterior;
  const enCero = Object.entries(carga.meses_en_cero).filter(([, n]) => n > 0);
  return (
    <div className="informe">
      <p>
        <strong>Año {carga.anio} cargado: {miles(carga.embudo.no_residentes)} entradas.</strong>{" "}
        {cambio === 0 && "Es el mismo total que ya estaba."}
        {!!cambio && `Cambió en ${conSigno(cambio)} respecto a la versión anterior.`}
      </p>
      {enCero.length > 0 && <p className="aviso">Meses en cero: {enCero.map(([s, n]) => `${s} (${n})`).join(", ")}.</p>}
      <details>
        <summary>Ver cómo se filtró el archivo</summary>
        <dl>
          {PASOS.map(([clave, texto]) => (
            <div key={clave}>
              <dt>{texto}</dt>
              <dd>{miles(carga.embudo[clave])}</dd>
            </div>
          ))}
          <div>
            <dt>Sin residencia o nacionalidad</dt>
            <dd>{miles(carga.sin_residencia + carga.sin_nacionalidad)}</dd>
          </div>
        </dl>
      </details>
    </div>
  );
}

type Props = { estado: Estado; bloqueado: boolean; ocupar: (si: boolean) => void; alCambiar: (e: Estado) => void };

export default function Datos({ estado, bloqueado, ocupar, alCambiar }: Props) {
  const [archivo, fijarArchivo] = useState<File | null>(null);
  const [cargando, fijarCargando] = useState(false);
  const [error, fijarError] = useState("");
  const entrada = useRef<HTMLInputElement>(null);
  const segundos = useSegundos(cargando);

  async function cargar(evento: React.FormEvent) {
    evento.preventDefault();
    if (!archivo) return;
    fijarError("");
    fijarCargando(true);
    ocupar(true);
    try {
      const ruta = `/api/archivos?${new URLSearchParams({ nombre: archivo.name })}`;
      alCambiar(await pedir<Estado>(ruta, { method: "POST", body: archivo }));
      fijarArchivo(null);
      entrada.current!.value = "";
    } catch (e) {
      fijarError(mensaje(e));
    } finally {
      fijarCargando(false);
      ocupar(false);
    }
  }

  return (
    <section className="tarjeta" aria-labelledby="titulo-datos">
      <h2 id="titulo-datos">1. Cargar datos</h2>
      <p>
        Hay datos de {mesYAnio(estado.primer_mes)} a {mesYAnio(estado.ultimo_mes)}.
      </p>
      <form onSubmit={cargar}>
        <label>
          Archivo anual del INEC (ZIP o CSV)
          <input ref={entrada} type="file" accept=".zip,.csv" disabled={bloqueado}
            onChange={(e) => { fijarArchivo(e.target.files?.[0] ?? null); fijarError(""); }} />
        </label>
        <button disabled={!archivo || bloqueado}>{cargando ? `Leyendo el archivo, ${segundos} s` : "Cargar archivo"}</button>
      </form>
      {cargando && <p className="tenue" role="status">El archivo completo del INEC tarda cerca de un minuto.</p>}
      {error && <p className="error" role="alert">{error} No se guardó nada.</p>}
      {estado.carga && !cargando && !error && <Informe carga={estado.carga} />}
      <a className="tenue" href={FUENTE} target="_blank" rel="noreferrer">Descargar el archivo del INEC</a>
    </section>
  );
}
