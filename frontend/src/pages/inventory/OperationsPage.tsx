import { Fragment, useState } from "react";
import { api } from "../../api/client";
import { useWarehouses } from "../../api/lookups";
import { OP_LABEL, qty, UNIT_LABEL, type Operation } from "../../api/types";
import { Badge, Card, Empty, ErrorBox, Loading, PageHeader, fmtDate, useData } from "../../components/ui";

const TONE = { RECEIPT: "green", WRITE_OFF: "red", TRANSFER: "blue" } as const;

export function OperationsPage() {
  const whs = useWarehouses();
  const [warehouse, setWarehouse] = useState("");
  const [type, setType] = useState("");
  const [open, setOpen] = useState<number | null>(null);
  const qs = `?${warehouse ? `warehouse_id=${warehouse}&` : ""}${type ? `type=${type}` : ""}`;
  const { data, error } = useData(() => api<Operation[]>(`/operations${qs}`), [qs]);

  return (
    <>
      <PageHeader title="Журнал операцій" subtitle="Проведені документи; натисніть рядок, щоб побачити товари" />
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
            <span>Тип</span>
            <select value={type} onChange={(e) => setType(e.target.value)}>
              <option value="">Усі</option>
              {Object.entries(OP_LABEL).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
            </select>
          </label>
        </div>
        <ErrorBox error={error} />
        {!data ? <Loading /> : data.length === 0 ? <Empty>Операцій ще немає</Empty> : (
          <div className="table-wrap">
            <table className="table">
              <thead><tr><th>№</th><th>Дата</th><th>Тип</th><th>Склад</th><th>Документ</th><th>Виконав</th><th className="num">Рядків</th></tr></thead>
              <tbody>
                {data.map((o) => (
                  <Fragment key={o.id}>
                    <tr className="clickable" onClick={() => setOpen(open === o.id ? null : o.id)}>
                      <td>{o.id}</td>
                      <td>{fmtDate(o.created_at)}</td>
                      <td><Badge tone={TONE[o.type]}>{OP_LABEL[o.type]}</Badge></td>
                      <td>{o.warehouse_name}{o.target_warehouse_name && ` → ${o.target_warehouse_name}`}</td>
                      <td>{o.document_no ?? "—"}{o.reason && <div className="muted small">{o.reason}</div>}</td>
                      <td>{o.user_name}</td>
                      <td className="num">{o.lines.length}</td>
                    </tr>
                    {open === o.id && (
                      <tr>
                        <td colSpan={7} style={{ background: "#f8f9fc" }}>
                          {o.lines.map((l) => (
                            <div key={l.product_id}>
                              <b>{l.sku}</b> {l.name} — {qty(l.quantity)} {UNIT_LABEL[l.unit]}
                            </div>
                          ))}
                        </td>
                      </tr>
                    )}
                  </Fragment>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </>
  );
}
