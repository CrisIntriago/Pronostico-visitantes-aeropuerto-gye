"use client";

import { useEffect, useState } from "react";

export async function pedir<T>(ruta: string, opciones?: RequestInit): Promise<T> {
  let respuesta: Response;
  try {
    respuesta = await fetch(ruta, opciones);
  } catch {
    throw new Error("No hay conexión con el servidor de la interfaz.");
  }
  if (!respuesta.ok) {
    const cuerpo = await respuesta.json().catch(() => null);
    throw new Error(cuerpo?.error ?? `El servidor respondió con el código ${respuesta.status}.`);
  }
  return respuesta.headers.get("Content-Type")?.includes("json") ? respuesta.json() : (respuesta.blob() as Promise<T>);
}

export const mensaje = (e: unknown) => (e instanceof Error ? e.message : String(e));

export function useSegundos(activo: boolean) {
  const [segundos, fijar] = useState(0);
  useEffect(() => {
    if (!activo) return;
    const inicio = Date.now();
    fijar(0);
    const reloj = setInterval(() => fijar(Math.round((Date.now() - inicio) / 1000)), 1000);
    return () => clearInterval(reloj);
  }, [activo]);
  return segundos;
}
