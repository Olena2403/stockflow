import type { NavItem, RouteDef } from "../../registry";
import { OperationFormPage } from "./OperationFormPage";
import { OperationsPage } from "./OperationsPage";
import { ReservationsPage } from "./ReservationsPage";
import { StockPage } from "./StockPage";

export const routes: RouteDef[] = [
  { path: "/stock", element: <StockPage /> },
  { path: "/operations", element: <OperationsPage /> },
  { path: "/operations/new", element: <OperationFormPage />, roles: ["ADMIN", "STOREKEEPER"] },
  { path: "/reservations", element: <ReservationsPage /> },
];

export const nav: NavItem[] = [
  { to: "/stock", label: "Залишки", roles: ["ADMIN", "MANAGER", "STOREKEEPER"], order: 20, icon: "▥" },
  { to: "/operations/new", label: "Нова операція", roles: ["ADMIN", "STOREKEEPER"], order: 30, icon: "+" },
  { to: "/operations", label: "Журнал операцій", roles: ["ADMIN", "MANAGER", "STOREKEEPER"], order: 40, icon: "≡" },
  { to: "/reservations", label: "Резерви", roles: ["ADMIN", "MANAGER", "STOREKEEPER"], order: 50, icon: "◷" },
];
