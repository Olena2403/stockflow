import type { NavItem, RouteDef } from "../../registry";
import { AuditPage } from "./AuditPage";
import { UsersPage } from "./UsersPage";

export const routes: RouteDef[] = [
  { path: "/users", element: <UsersPage />, roles: ["ADMIN"] },
  { path: "/audit", element: <AuditPage />, roles: ["ADMIN"] },
];

export const nav: NavItem[] = [
  { to: "/users", label: "Користувачі", roles: ["ADMIN"], order: 80, icon: "☺" },
  { to: "/audit", label: "Журнал дій", roles: ["ADMIN"], order: 90, icon: "☰" },
];
