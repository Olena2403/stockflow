import { FormEvent, useState } from "react";
import { api } from "../../api/client";
import { useWarehouses } from "../../api/lookups";
import { ROLE_LABEL, type Role, type User } from "../../api/types";
import { Badge, Card, ErrorBox, Loading, PageHeader, useData } from "../../components/ui";

const EMPTY = { email: "", full_name: "", password: "", role: "STOREKEEPER" as Role, warehouse_ids: [] as number[] };

export function UsersPage() {
  const users = useData(() => api<User[]>("/users"));
  const whs = useWarehouses(true);
  const [f, setF] = useState(EMPTY);
  const [error, setError] = useState<unknown>(null);
  const whName = (id: number) => whs.data?.find((w) => w.id === id)?.name ?? id;

  async function submit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      await api("/users", { method: "POST", body: { ...f, warehouse_ids: f.role === "STOREKEEPER" ? f.warehouse_ids : [] } });
      setF(EMPTY);
      users.reload();
    } catch (err) {
      setError(err);
    }
  }

  async function toggle(u: User) {
    await api(`/users/${u.id}`, { method: "PATCH", body: { is_active: !u.is_active } });
    users.reload();
  }

  function pickWarehouse(id: number, on: boolean) {
    setF({ ...f, warehouse_ids: on ? [...f.warehouse_ids, id] : f.warehouse_ids.filter((x) => x !== id) });
  }

  return (
    <>
      <PageHeader title="Користувачі" subtitle="Ролі та закріплення комірників за складами" />
      <div className="split">
        <Card title="Співробітники">
          <ErrorBox error={users.error} />
          {!users.data ? <Loading /> : (
            <div className="table-wrap">
              <table className="table">
                <thead><tr><th>ПІБ</th><th>Пошта</th><th>Роль</th><th>Склади</th><th /></tr></thead>
                <tbody>
                  {users.data.map((u) => (
                    <tr key={u.id}>
                      <td><b>{u.full_name}</b>{!u.is_active && <> <Badge tone="red">Заблоковано</Badge></>}</td>
                      <td>{u.email}</td>
                      <td><Badge tone={u.role === "ADMIN" ? "blue" : u.role === "MANAGER" ? "amber" : "green"}>{ROLE_LABEL[u.role]}</Badge></td>
                      <td>{u.role === "STOREKEEPER" ? u.warehouse_ids.map(whName).join(", ") || "—" : "усі"}</td>
                      <td><button className="btn btn-ghost btn-sm" onClick={() => toggle(u)}>{u.is_active ? "Заблокувати" : "Розблокувати"}</button></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Card>
        <Card title="Новий користувач">
          <form onSubmit={submit}>
            <label className="field"><span>ПІБ</span><input value={f.full_name} onChange={(e) => setF({ ...f, full_name: e.target.value })} required /></label>
            <label className="field"><span>Електронна пошта</span><input type="email" value={f.email} onChange={(e) => setF({ ...f, email: e.target.value })} required /></label>
            <label className="field"><span>Пароль</span><input type="password" minLength={8} value={f.password} onChange={(e) => setF({ ...f, password: e.target.value })} required /></label>
            <label className="field">
              <span>Роль</span>
              <select value={f.role} onChange={(e) => setF({ ...f, role: e.target.value as Role })}>
                {Object.entries(ROLE_LABEL).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
              </select>
            </label>
            {f.role === "STOREKEEPER" && (
              <fieldset className="field" style={{ border: "none", padding: 0 }}>
                <span>Склади комірника</span>
                {whs.data?.filter((w) => w.is_active).map((w) => (
                  <label key={w.id} style={{ display: "flex", gap: 8, alignItems: "center", fontWeight: 400 }}>
                    <input type="checkbox" style={{ width: "auto" }} checked={f.warehouse_ids.includes(w.id)} onChange={(e) => pickWarehouse(w.id, e.target.checked)} />
                    {w.name}
                  </label>
                ))}
              </fieldset>
            )}
            <ErrorBox error={error} />
            <button className="btn btn-primary">Створити</button>
          </form>
        </Card>
      </div>
    </>
  );
}
