import { api } from "./client";
import type { Product, Warehouse } from "./types";
import { useData } from "../components/ui";

export function useWarehouses(all = false) {
  return useData(() => api<Warehouse[]>(`/warehouses${all ? "?all=true" : ""}`), [all]);
}

export function useProducts() {
  return useData(() => api<Product[]>("/products"));
}

/** Завантажує CSV з токеном авторизації і зберігає його як файл. */
export async function downloadCsv(path: string, filename: string) {
  const r = await api<Response>(path, { raw: true });
  const blob = await r.blob();
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = filename;
  a.click();
  URL.revokeObjectURL(a.href);
}
