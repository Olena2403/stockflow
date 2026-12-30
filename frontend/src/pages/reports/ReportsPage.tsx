import { useState } from "react";
import { api } from "../../api/client";
import { downloadCsv, useWarehouses } from "../../api/lookups";
import { qty, UNIT_LABEL } from "../../api/types";
import { useAuth } from "../../auth/AuthContext";
import { Badge, Card, Empty, ErrorBox, Loading, PageHeader, useData } from "../../components/ui";

interface StockRow {
  warehouse: string; sku: string; name: string; category: string | null; unit: string;
  quantity: string; reserved: string; available: string; min_stock: string; low: boolean;
}
interface MoveRow { warehouse: string; sku: string; name: string; unit: string; incoming: string; outgoing: string; net: string }

function monthAgo() {
  const d = new Date();
  d.setDate(d.getDate() - 30);
  return d.toISOString().slice(0, 10);
}

export function ReportsPage() {
  const { user } = useAuth();
  const canMovements = user!.role !== "STOREKEEPER";
  const [tab, setTab] = useState<"stock" | "moves">("stock");
  return (
    <>
      <PageHeader title="Звіти" subtitle="Залишки та рух товарів з вивантаженням у CSV" />
      <div className="tabs">
        <button className={tab === "stock" ? "tab active" : "tab"} onClick={() => setTab("stock")}>Залишки</button>
        {canMovements && (
          <button className={tab === "moves" ? "tab active" : "tab"} onClick={() => setTab("moves")}>Рух за період</button>
        )}
      </div>
      {tab === "stock" ? <StockReport /> : <MovementReport />}
    </>
  );
}

function StockReport() {
  const whs = useWarehouses();
  const [warehouse, setWarehouse] = useState("");
  const [lowOnly, setLowOnly] = useState(false);
  const qs = `?low_only=${lowOnly}${warehouse ? `&warehouse_id=${warehouse}` : ""}`;
  const { data, error } = useData(() => api<StockRow[]>(`/reports/stock${qs}`), [qs]);
  return (
    <Card
      title="Звіт про залишки"
      actions={<button className="btn btn-ghost btn-sm" onClick={() => downloadCsv(`/reports/stock${qs}&format=csv`, "stock.csv")}>Експорт CSV</button>}
    >
      <div className="filters">
        <label className="field">
          <span>Склад</span>
          <select value={warehouse} onChange={(e) => setWarehouse(e.target.value)}>
            <option value="">Усі доступні</option>
            {whs.data?.map((w) => <option key={w.id} value={w.id}>{w.name}</option>)}
          </select>
        </label>
        <label className="field" style={{ flexDirection: "row", alignItems: "center", gap: 8 }}>
          <input type="checkbox" style={{ width: "auto" }} checked={lowOnly} onChange={(e) => setLowOnly(e.target.checked)} />
          <span>Лише нижче мінімуму</span>
        </label>
      </div>
      <ErrorBox error={error} />
      {!data ? <Loading /> : data.length === 0 ? <Empty>Немає даних</Empty> : (
        <div className="table-wrap">
          <table className="table">
            <thead>
              <tr>
                <th>Склад</th><th>Артикул</th><th>Товар</th><th>Категорія</th>
                <th className="num">Кількість</th><th className="num">Резерв</th><th className="num">Доступно</th><th className="num">Мінімум</th><th />
              </tr>
            </thead>
            <tbody>
              {data.map((r) => (
                <tr key={r.warehouse + r.sku} className={r.low ? "row-low" : undefined}>
                  <td>{r.warehouse}</td><td>{r.sku}</td><td>{r.name}</td><td>{r.category ?? "—"}</td>
                  <td className="num">{qty(r.quantity)} {UNIT_LABEL[r.unit]}</td>
                  <td className="num">{qty(r.reserved)}</td>
                  <td className="num"><b>{qty(r.available)}</b></td>
                  <td className="num">{qty(r.min_stock)}</td>
                  <td>{r.low && <Badge tone="red">Замало</Badge>}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </Card>
  );
}

function MovementReport() {
  const whs = useWarehouses();
  const [from, setFrom] = useState(monthAgo());
  const [to, setTo] = useState(new Date().toISOString().slice(0, 10));
  const [warehouse, setWarehouse] = useState("");
  const qs = `?date_from=${from}&date_to=${to}${warehouse ? `&warehouse_id=${warehouse}` : ""}`;
  const { data, error } = useData(() => api<MoveRow[]>(`/reports/movements${qs}`), [qs]);
  return (
    <Card
      title="Рух товарів за період"
      actions={<button className="btn btn-ghost btn-sm" onClick={() => downloadCsv(`/reports/movements${qs}&format=csv`, "movements.csv")}>Експорт CSV</button>}
    >
      <div className="filters">
        <label className="field"><span>З</span><input type="date" value={from} onChange={(e) => setFrom(e.target.value)} /></label>
        <label className="field"><span>По</span><input type="date" value={to} onChange={(e) => setTo(e.target.value)} /></label>
        <label className="field">
          <span>Склад</span>
          <select value={warehouse} onChange={(e) => setWarehouse(e.target.value)}>
            <option value="">Усі</option>
            {whs.data?.map((w) => <option key={w.id} value={w.id}>{w.name}</option>)}
          </select>
        </label>
      </div>
      <ErrorBox error={error} />
      {!data ? <Loading /> : data.length === 0 ? <Empty>За період рухів немає</Empty> : (
        <div className="table-wrap">
          <table className="table">
            <thead>
              <tr><th>Склад</th><th>Артикул</th><th>Товар</th><th className="num">Надійшло</th><th className="num">Вибуло</th><th className="num">Зміна</th></tr>
            </thead>
            <tbody>
              {data.map((r) => (
                <tr key={r.warehouse + r.sku}>
                  <td>{r.warehouse}</td><td>{r.sku}</td><td>{r.name}</td>
                  <td className="num">{qty(r.incoming)} {UNIT_LABEL[r.unit]}</td>
                  <td className="num">{qty(r.outgoing)}</td>
                  <td className="num"><b>{Number(r.net) > 0 ? "+" : ""}{qty(r.net)}</b></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </Card>
  );
}
