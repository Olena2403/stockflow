import { FormEvent, useState } from "react";
import { Navigate, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
import { ErrorBox } from "../components/ui";

export function LoginPage() {
  const { user, login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<unknown>(null);
  const [busy, setBusy] = useState(false);

  if (user) return <Navigate to="/" replace />;

  async function submit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await login(email, password);
      navigate((location.state as { from?: string })?.from || "/", { replace: true });
    } catch (err) {
      setError(err);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="login-page">
      <div className="login-art">
        <div className="brand big">
          <img src="/favicon.svg" alt="" width={44} height={44} />
          <span>StockFlow</span>
        </div>
        <h2>Залишки, надходження, переміщення й резерви — в одному місці</h2>
        <p>Облік товарів на кількох складах для комірників, менеджерів і адміністратора.</p>
      </div>
      <form className="login-card" onSubmit={submit}>
        <h1>Вхід</h1>
        <p className="muted">Увійдіть за робочою поштою</p>
        <label className="field">
          <span>Електронна пошта</span>
          <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="name@test.ua" required autoFocus />
        </label>
        <label className="field">
          <span>Пароль</span>
          <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} required />
        </label>
        <ErrorBox error={error} />
        <button className="btn btn-primary wide" disabled={busy}>
          {busy ? "Вхід…" : "Увійти"}
        </button>
        <p className="muted small hint">Демо: admin@test.ua, manager@test.ua, keeper@test.ua · пароль password123</p>
      </form>
    </div>
  );
}
