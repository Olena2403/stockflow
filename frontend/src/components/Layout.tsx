import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
import { ROLE_LABEL } from "../api/types";
import { nav } from "../registry";

export function Layout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  if (!user) return null;
  const items = nav.filter((n) => n.roles.includes(user.role));
  return (
    <div className="shell">
      <header className="topbar">
        <div className="topbar-inner">
          <div className="brand">
            <img src="/favicon.svg" alt="" width={26} height={26} />
            <span>STOCK<b>FLOW</b></span>
          </div>
          <nav className="topnav">
            {items.map((n) => (
              <NavLink key={n.to} to={n.to} end className={({ isActive }) => (isActive ? "nav-item active" : "nav-item")}>
                {n.label}
              </NavLink>
            ))}
          </nav>
          <div className="topbar-right">
            <div className="user-chip">
              <div className="user-name">{user.full_name}</div>
              <div className="user-role">{ROLE_LABEL[user.role]}</div>
            </div>
            <button
              className="btn btn-ghost btn-sm"
              onClick={() => {
                logout();
                navigate("/login");
              }}
            >
              Вийти
            </button>
          </div>
        </div>
      </header>
      <main className="content">
        <Outlet />
      </main>
    </div>
  );
}
