"use client";

import { useEffect, useRef, useState } from "react";
import { indiceMes, mesDeIndice, mesYAnio, miles } from "@/lib/formato";
import type { Ruptura, Serie } from "@/lib/tipos";

const ALTO = 340;
const MARGEN = { arriba: 26, derecha: 14, abajo: 30, izquierda: 56 };

function escalaY(maximo: number) {
  const base = 10 ** Math.floor(Math.log10(maximo / 4));
  const paso = [1, 2, 2.5, 5, 10].map((k) => k * base).find((p) => p * 5 >= maximo)!;
  return Array.from({ length: Math.ceil(maximo / paso) + 1 }, (_, i) => i * paso);
}

type Props = { serie: Serie; rupturas: Ruptura[]; anios: number | null };

export default function Grafico({ serie, rupturas, anios }: Props) {
  const caja = useRef<HTMLDivElement>(null);
  const [ancho, fijarAncho] = useState(0);
  const [activo, fijarActivo] = useState<number | null>(null);

  useEffect(() => {
    const vigia = new ResizeObserver(([e]) => fijarAncho(e.contentRect.width));
    vigia.observe(caja.current!);
    return () => vigia.disconnect();
  }, []);

  const { pronostico } = serie;
  const historia = anios ? serie.historia.slice(-12 * anios) : serie.historia;
  const inicio = indiceMes(historia[0].mes);
  const ultimo = indiceMes(historia.at(-1)!.mes);
  const fin = indiceMes(pronostico.at(-1)!.mes);
  const marcas = escalaY(Math.max(...historia.map((p) => p.valor), ...pronostico.map((f) => f.ls95)));
  const base = ALTO - MARGEN.abajo;
  const x = (i: number) => MARGEN.izquierda + ((i - inicio) / (fin - inicio)) * (ancho - MARGEN.izquierda - MARGEN.derecha);
  const y = (v: number) => base - (v / marcas.at(-1)!) * (base - MARGEN.arriba);

  const linea = (puntos: { mes: string; valor: number }[]) =>
    puntos.map((p, i) => `${i ? "L" : "M"}${x(indiceMes(p.mes)).toFixed(1)},${y(p.valor).toFixed(1)}`).join("");
  const banda = (li: "li80" | "li95", ls: "ls80" | "ls95") =>
    linea(pronostico.map((f) => ({ mes: f.mes, valor: f[ls] }))) +
    linea(pronostico.map((f) => ({ mes: f.mes, valor: f[li] })).reverse()).replace("M", "L") + "Z";

  const eneros = Array.from({ length: fin - inicio + 1 }, (_, k) => inicio + k).filter((i) => i % 12 === 0);
  const salto = Math.ceil(eneros.length / Math.max(1, (ancho - 70) / 56));
  const visibles = rupturas.filter((r) => indiceMes(r.desde) >= inicio);

  const observado = activo === null ? undefined : historia.find((p) => indiceMes(p.mes) === activo);
  const previsto = activo === null ? undefined : pronostico.find((f) => indiceMes(f.mes) === activo);
  const ruptura = activo === null ? undefined : rupturas.find((r) => activo >= indiceMes(r.desde) && activo <= indiceMes(r.hasta));

  const limitar = (i: number) => Math.min(fin, Math.max(inicio, i));
  const mover = (e: React.PointerEvent<SVGSVGElement>) => {
    const dx = e.clientX - e.currentTarget.getBoundingClientRect().left - MARGEN.izquierda;
    fijarActivo(limitar(inicio + Math.round((dx / (ancho - MARGEN.izquierda - MARGEN.derecha)) * (fin - inicio))));
  };
  const teclado = (e: React.KeyboardEvent) => {
    const paso = { ArrowLeft: -1, ArrowRight: 1 }[e.key];
    if (!paso) return;
    e.preventDefault();
    fijarActivo(limitar((activo ?? ultimo) + paso));
  };

  return (
    <figure className="grafico">
      <div ref={caja} className="lienzo">
        {ancho > 0 && (
          <svg width={ancho} height={ALTO} tabIndex={0} role="img" onPointerMove={mover} onPointerLeave={() => fijarActivo(null)}
            onKeyDown={teclado} onBlur={() => fijarActivo(null)}
            aria-label={`Entradas mensuales observadas y pronóstico de ${serie.nombre}. Los valores están en la tabla.`}>
            {visibles.map((r) => (
              <rect key={r.desde} className="ruptura" x={x(indiceMes(r.desde)) - 1} y={MARGEN.arriba}
                width={Math.max(2, x(indiceMes(r.hasta)) - x(indiceMes(r.desde)))} height={base - MARGEN.arriba} />
            ))}
            {marcas.map((v) => (
              <g key={v}>
                <line className={v ? "rejilla" : "base"} x1={MARGEN.izquierda} x2={ancho - MARGEN.derecha} y1={y(v)} y2={y(v)} />
                <text x={MARGEN.izquierda - 8} y={y(v) + 4} textAnchor="end">{miles(v)}</text>
              </g>
            ))}
            {eneros.map((i, k) => k % salto === 0 && (
              <text key={i} x={x(i)} y={ALTO - 10} textAnchor="middle">{i / 12}</text>
            ))}
            {anios && (
              <text className="sin-publicar" textAnchor="middle" y={MARGEN.arriba - 10} x={(x(ultimo) + x(ultimo + 4)) / 2}>
                ene–mar sin publicar
              </text>
            )}
            {anios && (
              <rect className="hueco" x={x(ultimo) + 4} width={x(ultimo + 4) - x(ultimo) - 8} y={MARGEN.arriba} height={base - MARGEN.arriba} />
            )}
            <path className="banda95" d={banda("li95", "ls95")} />
            <path className="banda80" d={banda("li80", "ls80")} />
            <path className="observado" d={linea(historia)} />
            <path className="previsto" d={linea(pronostico)} />
            {activo !== null && (
              <>
                <line className="cursor" x1={x(activo)} x2={x(activo)} y1={MARGEN.arriba} y2={base} />
                {(observado ?? previsto) && (
                  <circle className={observado ? "punto-obs" : "punto-prev"} cx={x(activo)} cy={y((observado ?? previsto)!.valor)} r={5} />
                )}
              </>
            )}
          </svg>
        )}
        {activo !== null && (
          <div className="detalle" style={x(activo) > ancho / 2 ? { right: ancho - x(activo) + 12 } : { left: x(activo) + 12 }}>
            <span>{mesYAnio(mesDeIndice(activo))}</span>
            {observado && <strong>{miles(observado.valor)}</strong>}
            {previsto && (
              <>
                <strong>{miles(previsto.valor)}</strong>
                <span>80 %: {miles(previsto.li80)} a {miles(previsto.ls80)}</span>
                <span>95 %: {miles(previsto.li95)} a {miles(previsto.ls95)}</span>
              </>
            )}
            {!observado && !previsto && <span>Sin dato publicado al pronosticar</span>}
            {ruptura && <span>{ruptura.texto}</span>}
          </div>
        )}
      </div>
      <figcaption>
        <span><i className="clave obs" /> Observado</span>
        <span><i className="clave prev" /> Pronóstico</span>
        <span><i className="clave b80" /> Intervalo 80 %</span>
        <span><i className="clave b95" /> Intervalo 95 %</span>
        {visibles.length > 0 && <span><i className="clave rup" /> Cambios en el registro y pandemia</span>}
      </figcaption>
    </figure>
  );
}
