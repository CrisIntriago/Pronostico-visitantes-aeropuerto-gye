import { leerEstado, responderError } from "@/lib/servicio";

export const dynamic = "force-dynamic";

export async function GET() {
  try {
    return Response.json(await leerEstado());
  } catch (e) {
    return responderError(e, 422);
  }
}
