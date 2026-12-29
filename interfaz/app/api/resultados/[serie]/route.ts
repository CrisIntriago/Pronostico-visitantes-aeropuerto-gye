import { leerResultado, responderError, SERIES } from "@/lib/servicio";

export async function GET(_: Request, { params }: { params: Promise<{ serie: string }> }) {
  const { serie } = await params;
  if (!SERIES.includes(serie)) return Response.json({ error: "La serie debe ser S0 a S5." }, { status: 404 });
  try {
    const resultado = await leerResultado(serie);
    if (!resultado) return Response.json({ error: "Todavía no hay un pronóstico publicado." }, { status: 404 });
    return Response.json(resultado);
  } catch (e) {
    return responderError(e, 422);
  }
}
