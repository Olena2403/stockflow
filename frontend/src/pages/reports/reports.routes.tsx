import type { NavItem, RouteDef } from "../../registry";
import { DashboardPage } from "./DashboardPage";
import { ReportsPage } from "./ReportsPage";

export const routes: RouteDef[] = [
  { path: "/", element: <DashboardPage /> },
  { path: "/reports", element: <ReportsPage /> },
];

export const nav: NavItem[] = [
  { to: "/", label: "Огляд", roles: ["ADMIN", "MANAGER", "STOREKEEPER"], order: 0, icon: "◧" },
  { to: "/reports", label: "Звіти", roles: ["ADMIN", "MANAGER", "STOREKEEPER"], order: 60, icon: "▤" },
];
