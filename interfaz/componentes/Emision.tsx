"use client";

import { useState } from "react";
import { mensaje, pedir, useSegundos } from "@/lib/cliente";
import type { Estado } from "@/lib/tipos";

type Props = { estado: Estado; bloqueado: boolean; ocupar: (si: boolean) => void; alCambiar: (e: Estado) => void };

export default function Emision({ estado, bloqueado, ocupar, alCambiar }: Props) {
  const [entrenando, fijarEntrenando] = useState(false);
  const [error, fijarError] = useState("");
  const segundos = useSegundos(entrenando);
  const { pronostico } = estado;
  const objetivo = Number(estado.ultimo_mes.slice(0, 4)) + 1;

  async function pronosticar() {
    fijarError("");
    fijarEntrenando(true);
    ocupar(true);
    try {
      alCambiar(await pedir<Estado>("/api/pronosticos", { method: "POST" }));
    } catch (e) {
      fijarError(mensaje(e));
    } finally {
      fijarEntrenando(false);
      ocupar(false);
    }
  }

  return (
    <section className="tarjeta" aria-labelledby="titulo-emision">
      <h2 id="titulo-emision">Pronóstico</h2>
      {pronostico && !pronostico.vigente ? (
        <p className="aviso">Los datos cambiaron. El pronóstico que ves es de los datos anteriores.</p>
      ) : (
        pronostico && <p>Abril a diciembre de {pronostico.corte + 1}, generado el {pronostico.generado}.</p>
      )}
      <button onClick={pronosticar} disabled={bloqueado}>
        {entrenando ? `Entrenando los modelos, ${segundos} s` : `Pronosticar ${objetivo}`}
      </button>
      {entrenando && <p className="tenue" role="status">Se entrena el modelo elegido de cada serie. Tarda menos de un minuto.</p>}
      {error && <p className="error" role="alert">{error} No se publicó un pronóstico nuevo.</p>}
      {pronostico && <p className="tenue">Versión {pronostico.version}</p>}
    </section>
  );
}
