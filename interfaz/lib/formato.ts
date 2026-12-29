const entero = new Intl.NumberFormat("es-EC", { maximumFractionDigits: 0, useGrouping: "always" });
const MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"];

export const miles = (v: number) => entero.format(v);
export const conSigno = (v: number) => (v > 0 ? "+" : v < 0 ? "−" : "") + entero.format(Math.abs(v));
export const decimal = (v: number) => v.toFixed(2).replace(".", ",");
export const porcentaje = (v: number) => `${Math.round(v * 100)} %`;
export const nombreMes = (mes: string) => MESES[Number(mes.slice(5)) - 1];
export const mesYAnio = (mes: string) => `${nombreMes(mes)} de ${mes.slice(0, 4)}`;
export const indiceMes = (mes: string) => Number(mes.slice(0, 4)) * 12 + Number(mes.slice(5)) - 1;
export const mesDeIndice = (i: number) => `${Math.floor(i / 12)}-${String((i % 12) + 1).padStart(2, "0")}`;
