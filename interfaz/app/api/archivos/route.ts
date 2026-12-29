import { createWriteStream } from "node:fs";
import { mkdtemp, rm } from "node:fs/promises";
import { tmpdir } from "node:os";
import path from "node:path";
import { Readable } from "node:stream";
import { pipeline } from "node:stream/promises";
import type { ReadableStream } from "node:stream/web";
import { ejecutar, enExclusiva, preparar, responderError } from "@/lib/servicio";
import type { Estado } from "@/lib/tipos";

export async function POST(peticion: Request) {
  const nombre = new URL(peticion.url).searchParams.get("nombre") ?? "";
  if (!/\.(csv|zip)$/i.test(nombre) || !peticion.body)
    return Response.json({ error: "Elige el ZIP o el CSV de datos abiertos del INEC." }, { status: 422 });

  const cuerpo = peticion.body as ReadableStream;
  try {
    const estado = await enExclusiva(async () => {
      await preparar();
      const carpeta = await mkdtemp(path.join(tmpdir(), "inec-"));
      try {
        const archivo = path.join(carpeta, "archivo");
        await pipeline(Readable.fromWeb(cuerpo), createWriteStream(archivo));
        return await ejecutar<Estado>("cargar", archivo, nombre);
      } finally {
        await rm(carpeta, { recursive: true, force: true });
      }
    });
    return Response.json(estado, { status: 201 });
  } catch (e) {
    return responderError(e, 422);
  }
}
