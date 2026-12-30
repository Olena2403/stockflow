import { FormEvent, useState } from "react";
import { api, newIdempotencyKey } from "../../api/client";
import { useProducts, useWarehouses } from "../../api/lookups";
import { qty, UNIT_LABEL, type Reservation } from "../../api/types";
import { useAuth } from "../../auth/AuthContext";
import { Badge, Card, Empty, ErrorBox, Loading, PageHeader, fmtDate, useData } from "../../components/ui";

const STATUS = { ACTIVE: ["Активний", "amber"], ISSUED: ["Відвантажено", "green"], RELEASED: ["Знято", "neutral"] } as const;

export function ReservationsPage() {
  const { user } = useAuth();
  const canReserve = user!.role !== "STOREKEEPER";
  const canIssue = user!.role !== "MANAGER";
  const [status, setStatus] = useState("ACTIVE");
  const list = useData(() => api<Reservation[]>(`/reservations${status ? `?status=${status}` : ""}`), [status]);
  const [actionError, setActionError] = useState<unknown>(null);

  async function act(r: Reservation, action: "issue" | "release") {
    setActionError(null);
    try {
      await api(`/reservations/${r.id}/${action}`, { method: "POST" });
      list.reload();
    } catch (err) {
      setActionError(err);
    }
  }

  return (
    <>
      <PageHeader title="Резерви" subtitle="Товар, відкладений під замовлення клієнтів" />
      {canReserve && <ReserveForm onDone={list.reload} />}
      <Card>
        <div className="filters">
          <label className="field">
            <span>Статус</span>
            <select value={status} onChange={(e) => setStatus(e.target.value)}>
              <option value="">Усі</option>
              <option value="ACTIVE">Активні</option>
              <option value="ISSUED">Відвантажені</option>
              <option value="RELEASED">Зняті</option>
            </select>
          </label>
        </div>
        <ErrorBox error={list.error || actionError} />
        {!list.data ? <Loading /> : list.data.length === 0 ? <Empty>Резервів немає</Empty> : (
          <div className="table-wrap">
            <table className="table">
              <thead><tr><th>Замовлення</th><th>Склад</th><th>Товар</th><th className="num">Кількість</th><th>Створено</th><th>Статус</th><th /></tr></thead>
              <tbody>
                {list.data.map((r) => (
                  <tr key={r.id}>
                    <td><b>{r.order_ref}</b></td>
                    <td>{r.warehouse_name}</td>
                    <td>{r.sku} — {r.product_name}</td>
                    <td className="num">{qty(r.quantity)} {UNIT_LABEL[r.unit]}</td>
                    <td>{fmtDate(r.created_at)}</td>
                    <td><Badge tone={STATUS[r.status][1]}>{STATUS[r.status][0]}</Badge></td>
                    <td>
                      {r.status === "ACTIVE" && (
                        <div className="chips">
                          {canIssue && (user!.role === "ADMIN" || user!.warehouse_ids.includes(r.warehouse_id)) && (
                            <button className="btn btn-primary btn-sm" onClick={() => act(r, "issue")}>Відвантажити</button>
                          )}
                          {canReserve && <button className="btn btn-ghost btn-sm" onClick={() => act(r, "release")}>Зняти</button>}
                        </div>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </>
  );
}

function ReserveForm({ onDone }: { onDone: () => void }) {
  const whs = useWarehouses();
  const products = useProducts();
  const [f, setF] = useState({ warehouse_id: "", product_id: "", quantity: "", order_ref: "" });
  const [error, setError] = useState<unknown>(null);
  const [key, setKey] = useState(newIdempotencyKey);
  const set = (k: keyof typeof f) => (e: { target: { value: string } }) => setF({ ...f, [k]: e.target.value });

  async function submit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      await api("/reservations", {
        method: "POST",
        headers: { "Idempotency-Key": key },
        body: { ...f, warehouse_id: Number(f.warehouse_id), product_id: Number(f.product_id) },
      });
      setF({ warehouse_id: f.warehouse_id, product_id: "", quantity: "", order_ref: "" });
      setKey(newIdempotencyKey());
      onDone();
    } catch (err) {
      setError(err);
    }
  }

  return (
    <Card title="Новий резерв">
      <form onSubmit={submit}>
        <div className="form-grid">
          <label className="field"><span>Номер замовлення</span><input value={f.order_ref} onChange={set("order_ref")} required placeholder="ЗМ-2026-020" /></label>
          <label className="field">
            <span>Склад</span>
            <select value={f.warehouse_id} onChange={set("warehouse_id")} required>
              <option value="">Оберіть склад</option>
              {whs.data?.map((w) => <option key={w.id} value={w.id}>{w.name}</option>)}
            </select>
          </label>
          <label className="field">
            <span>Товар</span>
            <select value={f.product_id} onChange={set("product_id")} required>
              <option value="">Оберіть товар</option>
              {products.data?.map((p) => <option key={p.id} value={p.id}>{p.sku} — {p.name}</option>)}
            </select>
          </label>
          <label className="field"><span>Кількість</span><input type="number" min="0" step="any" value={f.quantity} onChange={set("quantity")} required /></label>
        </div>
        <ErrorBox error={error} />
        <button className="btn btn-primary">Зарезервувати</button>
      </form>
    </Card>
  );
}
