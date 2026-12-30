import { FormEvent, useState } from "react";
import { api } from "../../api/client";
import { useWarehouses } from "../../api/lookups";
import type { Warehouse } from "../../api/types";
import { Badge, Card, ErrorBox, Loading, PageHeader } from "../../components/ui";

export function WarehousesPage() {
  const { data, error, reload } = useWarehouses(true);
  const [f, setF] = useState({ code: "", name: "", address: "" });
  const [formError, setFormError] = useState<unknown>(null);

  async function submit(e: FormEvent) {
    e.preventDefault();
    setFormError(null);
    try {
      await api("/warehouses", { method: "POST", body: { ...f, address: f.address || null } });
      setF({ code: "", name: "", address: "" });
      reload();
    } catch (err) {
      setFormError(err);
    }
  }

  async function toggle(w: Warehouse) {
    await api(`/warehouses/${w.id}`, { method: "PATCH", body: { is_active: !w.is_active } });
    reload();
  }

  return (
    <>
      <PageHeader title="Склади" subtitle="Довідник складів компанії" />
      <div className="split">
        <Card title="Усі склади">
          <ErrorBox error={error} />
          {!data ? <Loading /> : (
            <div className="table-wrap">
              <table className="table">
                <thead><tr><th>Код</th><th>Назва</th><th>Адреса</th><th>Статус</th><th /></tr></thead>
                <tbody>
                  {data.map((w) => (
                    <tr key={w.id}>
                      <td><b>{w.code}</b></td>
                      <td>{w.name}</td>
                      <td>{w.address ?? "—"}</td>
                      <td>{w.is_active ? <Badge tone="green">Працює</Badge> : <Badge>Закрито</Badge>}</td>
                      <td><button className="btn btn-ghost btn-sm" onClick={() => toggle(w)}>{w.is_active ? "Закрити" : "Відкрити"}</button></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Card>
        <Card title="Новий склад">
          <form onSubmit={submit}>
            <label className="field"><span>Код</span><input value={f.code} onChange={(e) => setF({ ...f, code: e.target.value.toUpperCase() })} required placeholder="OD-01" /></label>
            <label className="field"><span>Назва</span><input value={f.name} onChange={(e) => setF({ ...f, name: e.target.value })} required /></label>
            <label className="field"><span>Адреса</span><input value={f.address} onChange={(e) => setF({ ...f, address: e.target.value })} /></label>
            <ErrorBox error={formError} />
            <button className="btn btn-primary">Створити склад</button>
          </form>
        </Card>
      </div>
    </>
  );
}
