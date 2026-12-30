import { FormEvent, useState } from "react";
import { api } from "../../api/client";
import { qty, UNIT_LABEL, type Category, type Product } from "../../api/types";
import { useAuth } from "../../auth/AuthContext";
import { Badge, Card, Empty, ErrorBox, Loading, PageHeader, useData } from "../../components/ui";

export function ProductsPage() {
  const { user } = useAuth();
  const canEdit = user!.role !== "STOREKEEPER";
  const [q, setQ] = useState("");
  const [showForm, setShowForm] = useState(false);
  const { data, error, reload } = useData(
    () => api<Product[]>(`/products?include_inactive=${canEdit}${q ? `&q=${encodeURIComponent(q)}` : ""}`),
    [q],
  );

  async function toggle(p: Product) {
    await api(`/products/${p.id}`, { method: "PATCH", body: { is_active: !p.is_active } });
    reload();
  }

  return (
    <>
      <PageHeader
        title="Каталог товарів"
        subtitle="Артикули, одиниці виміру та мінімальні залишки"
        actions={canEdit && <button className="btn btn-primary" onClick={() => setShowForm((v) => !v)}>{showForm ? "Сховати форму" : "Додати товар"}</button>}
      />
      {showForm && <ProductForm onDone={() => { setShowForm(false); reload(); }} />}
      <Card>
        <div className="filters">
          <label className="field">
            <span>Пошук</span>
            <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Назва або артикул" />
          </label>
        </div>
        <ErrorBox error={error} />
        {!data ? <Loading /> : data.length === 0 ? <Empty>Товарів не знайдено</Empty> : (
          <div className="table-wrap">
            <table className="table">
              <thead>
                <tr><th>Артикул</th><th>Назва</th><th>Категорія</th><th>Од.</th><th className="num">Мін. залишок</th><th>Статус</th>{canEdit && <th />}</tr>
              </thead>
              <tbody>
                {data.map((p) => (
                  <tr key={p.id}>
                    <td><b>{p.sku}</b></td>
                    <td>{p.name}</td>
                    <td>{p.category_name ?? "—"}</td>
                    <td>{UNIT_LABEL[p.unit]}</td>
                    <td className="num">{qty(p.min_stock)}</td>
                    <td>{p.is_active ? <Badge tone="green">В обігу</Badge> : <Badge>Виведено</Badge>}</td>
                    {canEdit && (
                      <td><button className="btn btn-ghost btn-sm" onClick={() => toggle(p)}>{p.is_active ? "Вивести" : "Повернути"}</button></td>
                    )}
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

function ProductForm({ onDone }: { onDone: () => void }) {
  const cats = useData(() => api<Category[]>("/categories"));
  const [f, setF] = useState({ sku: "", name: "", category_id: "", unit: "pcs", min_stock: "0" });
  const [error, setError] = useState<unknown>(null);
  const set = (k: keyof typeof f) => (e: { target: { value: string } }) => setF({ ...f, [k]: e.target.value });

  async function submit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      await api("/products", {
        method: "POST",
        body: { ...f, category_id: f.category_id ? Number(f.category_id) : null },
      });
      onDone();
    } catch (err) {
      setError(err);
    }
  }

  return (
    <Card title="Новий товар">
      <form onSubmit={submit}>
        <div className="form-grid">
          <label className="field"><span>Артикул</span><input value={f.sku} onChange={set("sku")} required placeholder="TL-003" /></label>
          <label className="field"><span>Назва</span><input value={f.name} onChange={set("name")} required /></label>
          <label className="field">
            <span>Категорія</span>
            <select value={f.category_id} onChange={set("category_id")}>
              <option value="">Без категорії</option>
              {cats.data?.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
            </select>
          </label>
          <label className="field">
            <span>Одиниця</span>
            <select value={f.unit} onChange={set("unit")}>
              {Object.entries(UNIT_LABEL).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
            </select>
          </label>
          <label className="field"><span>Мінімальний залишок</span><input type="number" min="0" step="any" value={f.min_stock} onChange={set("min_stock")} /></label>
        </div>
        <ErrorBox error={error} />
        <button className="btn btn-primary">Зберегти</button>
      </form>
    </Card>
  );
}
