/**
 * Реєстр сторінок. Кожен модуль інтерфейсу додає свої маршрути й пункти меню
 * у файлі pages/<модуль>/<модуль>.routes.tsx – спільний код при цьому не змінюється.
 */
import type { ReactElement } from "react";
import type { Role } from "./api/types";

export interface RouteDef {
  path: string;
  element: ReactElement;
  roles?: Role[];
}
export interface NavItem {
  to: string;
  label: string;
  roles: Role[];
  order: number;
  icon: string;
}

type RouteModule = { routes?: RouteDef[]; nav?: NavItem[] };
const routeModules = import.meta.glob<RouteModule>("./pages/**/*.routes.tsx", { eager: true });

export const routes: RouteDef[] = Object.values(routeModules).flatMap((m) => m.routes || []);
export const nav: NavItem[] = Object.values(routeModules)
  .flatMap((m) => m.nav || [])
  .sort((a, b) => a.order - b.order);
