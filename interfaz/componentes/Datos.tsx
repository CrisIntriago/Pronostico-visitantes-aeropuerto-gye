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
      <h3>Año {carga.anio} cargado</h3>
      <p className="tenue">
        {carga.archivo}, {carga.situacion}
        {carga.publicado && `, publicado el ${carga.publicado}`}
      </p>
      <dl>
        {PASOS.map(([clave, texto]) => (
          <div key={clave}>
            <dt>{texto}</dt>
            <dd>{miles(carga.embudo[clave])}</dd>
          </div>
        ))}
        <div>
          <dt>Sin país de residencia</dt>
          <dd>{miles(carga.sin_residencia)}</dd>
        </div>
        <div>
          <dt>Sin nacionalidad</dt>
          <dd>{miles(carga.sin_nacionalidad)}</dd>
        </div>
      </dl>
      <p>
        {enCero.length
          ? `Meses en cero: ${enCero.map(([s, n]) => `${s} (${n})`).join(", ")}.`
          : "Ninguna serie tiene meses en cero."}{" "}
        {cambio === null && "Es un año nuevo en la serie."}
        {cambio === 0 && "El total es igual al que ya estaba cargado."}
        {!!cambio && `El total cambió en ${conSigno(cambio)} respecto a la versión anterior.`}
      </p>
    </div>
  );
}

type Props = { estado: Estado; bloqueado: boolean; ocupar: (si: boolean) => void; alCambiar: (e: Estado) => void };

export default function Datos({ estado, bloqueado, ocupar, alCambiar }: Props) {
  const [archivo, fijarArchivo] = useState<File | null>(null);
  const [situacion, fijarSituacion] = useState("provisional");
  const [publicado, fijarPublicado] = useState("");
  const [cargando, fijarCargando] = useState(false);
  const [error, fijarError] = useState("");
  const [confirmar, fijarConfirmar] = useState(false);
  const entrada = useRef<HTMLInputElement>(null);
  const segundos = useSegundos(cargando);

  async function enviar(ruta: string, opciones: RequestInit) {
    fijarError("");
    fijarConfirmar(false);
    ocupar(true);
    try {
      alCambiar(await pedir<Estado>(ruta, opciones));
      fijarArchivo(null);
      if (entrada.current) entrada.current.value = "";
    } catch (e) {
      fijarError(mensaje(e));
    } finally {
      ocupar(false);
    }
  }

  async function cargar(evento: React.FormEvent) {
    evento.preventDefault();
    if (!archivo) return;
    fijarCargando(true);
    const datos = new URLSearchParams({ nombre: archivo.name, situacion, publicado });
    await enviar(`/api/archivos?${datos}`, { method: "POST", body: archivo });
    fijarCargando(false);
  }

  return (
    <section className="tarjeta" aria-labelledby="titulo-datos">
      <h2 id="titulo-datos">Datos del INEC</h2>
      <p>
        De {mesYAnio(estado.primer_mes)} a {mesYAnio(estado.ultimo_mes)}.
      </p>
      <form onSubmit={cargar}>
        <label>
          Archivo anual (ZIP o CSV)
          <input ref={entrada} type="file" accept=".zip,.csv" disabled={bloqueado}
            onChange={(e) => { fijarArchivo(e.target.files?.[0] ?? null); fijarError(""); }} />
        </label>
        <div className="par">
          <label>
            Estado
            <select value={situacion} disabled={bloqueado} onChange={(e) => fijarSituacion(e.target.value)}>
              <option value="provisional">Provisional</option>
              <option value="definitivo">Definitivo</option>
            </select>
          </label>
          <label>
            Publicado el
            <input type="date" value={publicado} disabled={bloqueado} onChange={(e) => fijarPublicado(e.target.value)} />
          </label>
        </div>
        <button disabled={!archivo || bloqueado}>{cargando ? `Leyendo el archivo, ${segundos} s` : "Cargar archivo"}</button>
      </form>
      {cargando && <p className="tenue" role="status">El archivo completo del INEC tarda cerca de un minuto.</p>}
      {error && <p className="error" role="alert">{error} No se guardó nada.</p>}
      {estado.carga && !cargando && <Informe carga={estado.carga} />}
      <p className="enlaces">
        <a href={FUENTE} target="_blank" rel="noreferrer">Descargar del INEC</a>
        {!confirmar && (
          <button type="button" className="texto" disabled={bloqueado} onClick={() => fijarConfirmar(true)}>
            Volver a los datos iniciales
          </button>
        )}
      </p>
      {confirmar && (
        <p className="confirmar">
          Se borran los datos y el pronóstico que generaste aquí.
          <button type="button" className="secundario" onClick={() => enviar("/api/estado", { method: "DELETE" })}>Borrar y volver</button>
          <button type="button" className="texto" onClick={() => fijarConfirmar(false)}>Cancelar</button>
        </p>
      )}
    </section>
  );
}
