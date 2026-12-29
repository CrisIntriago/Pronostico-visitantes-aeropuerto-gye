import { mkdtemp, readFile, rm } from "node:fs/promises";
import { tmpdir } from "node:os";
import path from "node:path";
import { ejecutar, leerResultado, responderError, SERIES } from "@/lib/servicio";

const TIPOS: Record<string, string> = { csv: "text/csv; charset=utf-8", pdf: "application/pdf" };

export const dynamic = "force-dynamic";

export async function GET(peticion: Request, { params }: { params: { serie: string } }) {
  const { serie } = params;
  const formato = new URL(peticion.url).searchParams.get("formato") ?? "csv";
  if (!SERIES.includes(serie) || !Object.hasOwn(TIPOS, formato))
    return Response.json({ error: "Pide una serie S0 a S5 en formato pdf o csv." }, { status: 404 });
  const carpeta = await mkdtemp(path.join(tmpdir(), "reporte-"));
  try {
    const resultado = await leerResultado(serie);
    const archivo = path.join(carpeta, "reporte");
    await ejecutar("reportar", serie, formato, archivo);
    const nombre = `pronostico_${serie}_${(resultado?.corte ?? 0) + 1}.${formato}`;
    return new Response(new Uint8Array(await readFile(archivo)), {
      headers: { "Content-Type": TIPOS[formato], "Content-Disposition": `attachment; filename="${nombre}"` },
    });
  } catch (e) {
    return responderError(e, 404);
  } finally {
    await rm(carpeta, { recursive: true, force: true });
  }
}
