import { Link } from "react-router-dom";
import { api } from "../../api/client";
import { qty, UNIT_LABEL, type Balance, type Summary } from "../../api/types";
import { useAuth } from "../../auth/AuthContext";
import { Card, Empty, ErrorBox, Loading, PageHeader, useData } from "../../components/ui";

export function DashboardPage() {
  const { user } = useAuth();
  const summary = useData(() => api<Summary>("/reports/summary"));
  const low = useData(() => api<Balance[]>("/stock?low_only=true"));
  const s = summary.data;
  return (
    <>
      <PageHeader
        title="Огляд складів"
        subtitle={`Стан на ${new Date().toLocaleString("uk-UA", { day: "2-digit", month: "2-digit", year: "numeric", hour: "2-digit", minute: "2-digit" })}`}
        actions={user!.role !== "MANAGER" && <Link className="btn btn-primary" to="/operations/new">Нова операція</Link>}
      />
      <ErrorBox error={summary.error} />
      {s && (
        <div className="stats">
          <div className="stat"><span>Товарів у каталозі</span><b>{s.products}</b></div>
          <div className="stat"><span>Складів</span><b>{s.warehouses}</b></div>
          <div className={s.low_stock ? "stat warn" : "stat"}><span>Нижче мінімуму</span><b>{s.low_stock}</b></div>
          <div className="stat"><span>Операцій сьогодні</span><b>{s.operations_today}</b></div>
          <div className="stat"><span>Активних резервів</span><b>{s.active_reservations}</b></div>
        </div>
      )}
      <Card title="Товари нижче мінімального залишку">
        {!low.data ? (
          <Loading />
        ) : low.data.length === 0 ? (
          <Empty>Усі залишки в нормі</Empty>
        ) : (
          <div className="table-wrap">
            <table className="table">
              <thead>
                <tr><th>Склад</th><th>Артикул</th><th>Товар</th><th className="num">Доступно</th><th className="num">Мінімум</th></tr>
              </thead>
              <tbody>
                {low.data.map((b) => (
                  <tr key={`${b.warehouse_id}-${b.product_id}`} className="row-low">
                    <td>{b.warehouse_name}</td>
                    <td>{b.sku}</td>
                    <td>{b.name}</td>
                    <td className="num"><b>{qty(b.available)}</b> {UNIT_LABEL[b.unit]}</td>
                    <td className="num">{qty(b.min_stock)} {UNIT_LABEL[b.unit]}</td>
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
