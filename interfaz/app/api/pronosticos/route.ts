import { ejecutar, enExclusiva, preparar, responderError } from "@/lib/servicio";
import type { Estado } from "@/lib/tipos";

export async function POST() {
  try {
    const estado = await enExclusiva(async () => {
      await preparar();
      return ejecutar<Estado>("pronosticar");
    });
    return Response.json(estado, { status: 201 });
  } catch (e) {
    return responderError(e, 409);
  }
}
