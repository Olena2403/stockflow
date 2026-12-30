export type Role = "ADMIN" | "MANAGER" | "STOREKEEPER";

export interface User {
  id: number;
  email: string;
  full_name: string;
  role: Role;
  is_active: boolean;
  warehouse_ids: number[];
}

export interface Warehouse {
  id: number;
  code: string;
  name: string;
  address: string | null;
  is_active: boolean;
}

export interface Category {
  id: number;
  name: string;
}

export interface Product {
  id: number;
  sku: string;
  name: string;
  category_id: number | null;
  category_name: string | null;
  unit: string;
  min_stock: string;
  is_active: boolean;
}

export interface Balance {
  warehouse_id: number;
  warehouse_name: string;
  product_id: number;
  sku: string;
  name: string;
  category: string | null;
  unit: string;
  quantity: string;
  reserved: string;
  available: string;
  min_stock: string;
  low: boolean;
}

export type OperationType = "RECEIPT" | "WRITE_OFF" | "TRANSFER";

export interface Operation {
  id: number;
  type: OperationType;
  warehouse_id: number;
  warehouse_name: string;
  target_warehouse_id: number | null;
  target_warehouse_name: string | null;
  document_no: string | null;
  reason: string | null;
  user_name: string;
  created_at: string;
  lines: { product_id: number; sku: string; name: string; unit: string; quantity: string }[];
}

export interface Reservation {
  id: number;
  warehouse_id: number;
  warehouse_name: string;
  product_id: number;
  sku: string;
  product_name: string;
  unit: string;
  quantity: string;
  order_ref: string;
  status: "ACTIVE" | "RELEASED" | "ISSUED";
  created_at: string;
  closed_at: string | null;
}

export interface Summary {
  products: number;
  warehouses: number;
  low_stock: number;
  operations_today: number;
  active_reservations: number;
}

export const UNIT_LABEL: Record<string, string> = { pcs: "шт", kg: "кг", l: "л", m: "м", pack: "уп" };
export const OP_LABEL: Record<OperationType, string> = {
  RECEIPT: "Надходження",
  WRITE_OFF: "Списання",
  TRANSFER: "Переміщення",
};
export const ROLE_LABEL: Record<Role, string> = { ADMIN: "Адміністратор", MANAGER: "Менеджер", STOREKEEPER: "Комірник" };

/** Кількість без зайвих нулів: "250.500" → "250,5". */
export function qty(v: string | number): string {
  return Number(v).toLocaleString("uk-UA", { maximumFractionDigits: 3 });
}
