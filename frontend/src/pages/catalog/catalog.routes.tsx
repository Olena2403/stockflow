import type { NavItem, RouteDef } from "../../registry";
import { ProductsPage } from "./ProductsPage";
import { WarehousesPage } from "./WarehousesPage";

export const routes: RouteDef[] = [
  { path: "/products", element: <ProductsPage /> },
  { path: "/warehouses", element: <WarehousesPage />, roles: ["ADMIN"] },
];

export const nav: NavItem[] = [
  { to: "/products", label: "Товари", roles: ["ADMIN", "MANAGER", "STOREKEEPER"], order: 10, icon: "▦" },
  { to: "/warehouses", label: "Склади", roles: ["ADMIN"], order: 70, icon: "⌂" },
];
