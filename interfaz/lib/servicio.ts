import { spawn } from "node:child_process";
import { existsSync } from "node:fs";
import { readFile } from "node:fs/promises";
import path from "node:path";
import type { Estado, Resultado, Serie } from "./tipos";

const RAIZ = path.resolve(process.cwd(), "..");
const ENTORNO = path.join(RAIZ, ".venv", "bin", "python");
const PYTHON = process.env.PYTHON ?? (existsSync(ENTORNO) ? ENTORNO : "python3");

export const ESTADO = process.env.ESTADO ?? path.join(RAIZ, "estado");
export const SERIES = ["S0", "S1", "S2", "S3", "S4", "S5"];

export class ErrorDeUso extends Error {}
export class Ocupado extends Error {}

const proceso = globalThis as typeof globalThis & { pronosticoOcupado?: boolean };

export async function enExclusiva<T>(tarea: () => Promise<T>): Promise<T> {
  if (proceso.pronosticoOcupado) throw new Ocupado("Ya hay una carga o un pronóstico en curso. Espera a que termine.");
  proceso.pronosticoOcupado = true;
  try {
    return await tarea();
  } finally {
    proceso.pronosticoOcupado = false;
  }
}

export function ejecutar<T>(accion: string, ...argumentos: string[]): Promise<T> {
  return new Promise((resolver, rechazar) => {
    const hijo = spawn(PYTHON, ["servicio.py", accion, ESTADO, ...argumentos], { cwd: RAIZ });
    let salida = "";
    let registro = "";
    hijo.stdout.setEncoding("utf8").on("data", (t) => (salida += t));
    hijo.stderr.setEncoding("utf8").on("data", (t) => (registro = (registro + t).slice(-4000)));
    hijo.on("error", rechazar);
    hijo.on("close", (codigo) => {
      if (codigo === 0) return resolver(JSON.parse(salida));
      if (codigo === 2 && salida) return rechazar(new ErrorDeUso(JSON.parse(salida).error));
      rechazar(new Error(`servicio.py ${accion} terminó con código ${codigo}\n${registro}`));
    });
  });
}

let inicio: Promise<unknown> | null = null;

export async function preparar() {
  if (existsSync(path.join(ESTADO, "serie.xlsx"))) return;
  inicio ??= ejecutar("iniciar").finally(() => (inicio = null));
  await inicio;
}

export async function leerEstado() {
  await preparar();
  return ejecutar<Estado>("resumen");
}

export async function leerResultado(serie: string): Promise<Resultado | null> {
  await preparar();
  const ruta = path.join(ESTADO, "publicacion.json");
  if (!existsSync(ruta)) return null;
  const { series, ...comun } = JSON.parse(await readFile(ruta, "utf8")) as Omit<Resultado, "serie"> & {
    series: Record<string, Serie>;
  };
  return { ...comun, serie: series[serie] };
}

export function responderError(e: unknown, codigo: number) {
  if (e instanceof ErrorDeUso) return Response.json({ error: e.message }, { status: codigo });
  if (e instanceof Ocupado) return Response.json({ error: e.message }, { status: 409 });
  console.error(e);
  return Response.json({ error: "Falló el proceso en el servidor. Revisa la consola donde corre la interfaz." }, { status: 500 });
}
