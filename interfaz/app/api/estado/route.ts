import { ejecutar, enExclusiva, leerEstado, responderError } from "@/lib/servicio";
import type { Estado } from "@/lib/tipos";

export const dynamic = "force-dynamic";

export async function GET() {
  try {
    return Response.json(await leerEstado());
  } catch (e) {
    return responderError(e, 422);
  }
}

export async function DELETE() {
  try {
    return Response.json(await enExclusiva(() => ejecutar<Estado>("iniciar")));
  } catch (e) {
    return responderError(e, 422);
  }
}
