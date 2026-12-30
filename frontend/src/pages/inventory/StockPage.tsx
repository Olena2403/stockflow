import { useState } from "react";
import { api } from "../../api/client";
import { useWarehouses } from "../../api/lookups";
import { qty, UNIT_LABEL, type Balance } from "../../api/types";
import { Badge, Card, Empty, ErrorBox, Loading, PageHeader, useData } from "../../components/ui";

export function StockPage() {
  const whs = useWarehouses();
  const [warehouse, setWarehouse] = useState("");
  const [q, setQ] = useState("");
  const qs = `?${warehouse ? `warehouse_id=${warehouse}&` : ""}${q ? `q=${encodeURIComponent(q)}` : ""}`;
  const { data, error } = useData(() => api<Balance[]>(`/stock${qs}`), [qs]);

  return (
    <>
      <PageHeader title="Залишки" subtitle="Кількість, резерв і доступний залишок по складах" />
      <Card>
        <div className="filters">
          <label className="field">
            <span>Склад</span>
            <select value={warehouse} onChange={(e) => setWarehouse(e.target.value)}>
              <option value="">Усі доступні</option>
              {whs.data?.map((w) => <option key={w.id} value={w.id}>{w.name}</option>)}
            </select>
          </label>
          <label className="field">
            <span>Товар</span>
            <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Назва або артикул" />
          </label>
        </div>
        <ErrorBox error={error} />
        {!data ? <Loading /> : data.length === 0 ? <Empty>Залишків немає</Empty> : (
          <div className="table-wrap">
            <table className="table">
              <thead>
                <tr>
                  <th>Склад</th><th>Артикул</th><th>Товар</th>
                  <th className="num">Кількість</th><th className="num">Резерв</th><th className="num">Доступно</th><th />
                </tr>
              </thead>
              <tbody>
                {data.map((b) => (
                  <tr key={`${b.warehouse_id}-${b.product_id}`} className={b.low ? "row-low" : undefined}>
                    <td>{b.warehouse_name}</td>
                    <td><b>{b.sku}</b></td>
                    <td>{b.name}</td>
                    <td className="num">{qty(b.quantity)} {UNIT_LABEL[b.unit]}</td>
                    <td className="num">{Number(b.reserved) ? qty(b.reserved) : "—"}</td>
                    <td className="num"><b>{qty(b.available)}</b></td>
                    <td>{b.low && <Badge tone="red">Нижче мінімуму ({qty(b.min_stock)})</Badge>}</td>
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
