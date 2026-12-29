export type Punto = { mes: string; valor: number };

export type Fila = {
  mes: string;
  h: number;
  valor: number;
  anterior: number;
  diferencia: number;
  li80: number;
  ls80: number;
  li95: number;
  ls95: number;
};

export type Modelo = {
  modelo: string;
  compite: boolean;
  elegido: boolean;
  mae_seleccion: number;
  relativo_seleccion: number;
  relativo_prueba: number;
  cobertura80: number;
  cobertura95: number;
};

export type Serie = {
  id: string;
  nombre: string;
  modelo: string;
  hiperparametros: Record<string, unknown> | null;
  aviso: string;
  mes_mayor: string;
  mes_menor: string;
  historia: Punto[];
  pronostico: Fila[];
  comparacion: Modelo[];
};

export type Ruptura = { desde: string; hasta: string; texto: string };

export type Resultado = {
  version: string;
  generado: string;
  corte: number;
  fuente: string;
  advertencias: string[];
  rupturas: Ruptura[];
  serie: Serie;
};

export type Carga = {
  archivo: string;
  situacion: string;
  publicado: string;
  cargado: string;
  anio: number;
  embudo: Record<"filas" | "entradas_gye" | "extranjeros" | "via_aerea" | "no_residentes", number>;
  sin_residencia: number;
  sin_nacionalidad: number;
  meses_en_cero: Record<string, number>;
  totales: Record<string, number>;
  total_anterior: number | null;
};

export type Estado = {
  primer_mes: string;
  ultimo_mes: string;
  carga: Carga | null;
  pronostico: { version: string; generado: string; corte: number; vigente: boolean } | null;
};
