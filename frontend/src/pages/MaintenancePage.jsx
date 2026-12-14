import React, { useEffect, useState } from "react";
import { ShieldAlert, Wrench, Plus, RefreshCw, Info, CheckCircle2 } from "lucide-react";
import Layout from "../components/Layout";
import Modal from "../components/Modal";
import StatusBadge from "../components/StatusBadge";
import { inventoryApi, machinesApi, maintenanceApi } from "../services/api";
import { useToast } from "../components/ToastContext";

export default function MaintenancePage() {
  const { showToast } = useToast();
  const [tab, setTab] = useState("priorities");
  const [priorities, setPriorities] = useState([]);
  const [records, setRecords] = useState([]);
  const [machines, setMachines] = useState([]);
  const [parts, setParts] = useState([]);

  const [modalOpen, setModalOpen] = useState(false);
  const [recordForm, setRecordForm] = useState({
    machine_id: "",
    maintenance_type: "Preventive",
    status: "Scheduled",
    scheduled_date: new Date().toISOString().slice(0, 10),
    spare_part_id: "",
    part_quantity_used: 0,
    downtime_hours: 0,
    cost: 0,
    is_breakdown: false,
    description: "",
    technician_notes: "",
  });

  const loadAll = async () => {
    try {
      const [prioRes, recRes, mchRes, partsRes] = await Promise.all([
        maintenanceApi.getPriorities(),
        maintenanceApi.listRecords({}),
        machinesApi.list({}),
        inventoryApi.listParts({}),
      ]);
      setPriorities(prioRes.data.priorities || []);
      setRecords(recRes.data.records || []);
      const mList = mchRes.data.machines || [];
      setMachines(mList);
      setParts(partsRes.data.parts || []);
      if (!recordForm.machine_id && mList.length > 0) {
        setRecordForm((prev) => ({ ...prev, machine_id: String(mList[0].id) }));
      }
    } catch (err) {
      showToast(
        err.response?.data?.error || "Failed to load maintenance data.",
        "error"
      );
    }
  };

  useEffect(() => {
    loadAll();
  }, []);

  const handleRecalculate = async () => {
    try {
      await maintenanceApi.recalculatePriorities();
      showToast("Maintenance priority scores recalculated.", "success");
      loadAll();
    } catch (err) {
      showToast("Recalculation failed.", "error");
    }
  };

  const handleCreateRecord = async (e) => {
    e.preventDefault();
    try {
      await maintenanceApi.createRecord({
        ...recordForm,
        machine_id: Number(recordForm.machine_id),
        spare_part_id: recordForm.spare_part_id
          ? Number(recordForm.spare_part_id)
          : null,
        part_quantity_used: Number(recordForm.part_quantity_used || 0),
        downtime_hours: Number(recordForm.downtime_hours || 0),
        cost: Number(recordForm.cost || 0),
      });
      showToast("Maintenance record saved and priority updated.", "success");
      setModalOpen(false);
      loadAll();
    } catch (err) {
      showToast(err.response?.data?.error || "Failed to save record.", "error");
    }
  };

  const handleUpdateStatus = async (rec, nextStatus) => {
    try {
      await maintenanceApi.updateRecord(rec.id, { status: nextStatus });
      showToast(`Work order marked ${nextStatus}.`, "success");
      loadAll();
    } catch (err) {
      showToast("Failed to update maintenance status.", "error");
    }
  };

  return (
    <Layout
      title="Maintenance Prioritization & Work Orders"
      subtitle="Transparent risk scoring across operating hours, condition, overdue schedules, and breakdowns"
    >
      <div className="flex flex-wrap items-center justify-between gap-4 mb-6">
        <div className="flex bg-white border border-slate-200 rounded-xl p-1">
          <button
            onClick={() => setTab("priorities")}
            className={`px-4 py-2 text-sm font-semibold rounded-lg flex items-center gap-2 ${
              tab === "priorities"
                ? "bg-navy-800 text-white"
                : "text-slate-600 hover:text-navy-900"
            }`}
          >
            <ShieldAlert className="w-4 h-4" /> Priority Ranking ({priorities.length})
          </button>
          <button
            onClick={() => setTab("records")}
            className={`px-4 py-2 text-sm font-semibold rounded-lg flex items-center gap-2 ${
              tab === "records"
                ? "bg-navy-800 text-white"
                : "text-slate-600 hover:text-navy-900"
            }`}
          >
            <Wrench className="w-4 h-4" /> Maintenance History ({records.length})
          </button>
        </div>

        <div className="flex items-center gap-2">
          <button onClick={handleRecalculate} className="btn-secondary">
            <RefreshCw className="w-4 h-4" /> Recalculate Priorities
          </button>
          <button onClick={() => setModalOpen(true)} className="btn-primary">
            <Plus className="w-4 h-4" /> Schedule / Log Maintenance
          </button>
        </div>
      </div>

      {tab === "priorities" ? (
        <>
          <div className="mb-5 px-4 py-3 rounded-xl bg-slate-50 border border-slate-200 flex items-start gap-2.5 text-xs text-slate-600">
            <Info className="w-4 h-4 text-blue-600 shrink-0 mt-0.5" />
            <span>
              <strong>Methodology &amp; Data Sufficiency Note:</strong> Priorities are
              scored (0–100) from service-interval utilization, reported condition,
              operational state, overdue schedules, and 180-day breakdown records. Exact
              mechanical failure prediction requires continuous sensor telemetry and
              larger labeled failure histories.
            </span>
          </div>

          <div className="space-y-4">
            {priorities.map((item) => (
              <div key={item.machine_id} className="card p-5">
                <div className="flex flex-wrap items-start justify-between gap-4">
                  <div className="space-y-1 flex-1 min-w-[260px]">
                    <div className="flex flex-wrap items-center gap-2.5">
                      <span className="font-mono text-xs font-bold px-2 py-0.5 rounded bg-navy-50 text-navy-900">
                        {item.machine_code}
                      </span>
                      <h3 className="text-base font-bold text-navy-900">
                        {item.name}
                      </h3>
                      <StatusBadge value={item.calculated_priority} />
                      <StatusBadge value={item.condition_status} />
                    </div>
                    <p className="text-sm text-slate-700 pt-1">
                      <strong>Why this priority:</strong> {item.priority_explanation}
                    </p>
                    <div className="flex flex-wrap gap-4 pt-2 text-xs text-slate-500">
                      <span>
                        Interval Used:{" "}
                        <strong>
                          {item.factors?.service_interval_utilization_pct}%
                        </strong>
                      </span>
                      <span>
                        180d Breakdowns:{" "}
                        <strong>{item.factors?.recent_breakdowns_180d}</strong>
                      </span>
                      <span>
                        Overdue Tasks:{" "}
                        <strong>{item.factors?.overdue_maintenance_count}</strong>
                      </span>
                      <span>
                        Department: <strong>{item.department}</strong>
                      </span>
                    </div>
                  </div>

                  <div className="w-full sm:w-44 shrink-0">
                    <div className="flex justify-between text-xs font-bold mb-1">
                      <span className="text-slate-500">Risk Score</span>
                      <span className="text-navy-900">{item.priority_score}/100</span>
                    </div>
                    <div className="w-full h-2.5 bg-slate-200 rounded-full overflow-hidden">
                      <div
                        className={`h-full rounded-full ${
                          item.priority_score >= 75
                            ? "bg-rose-600"
                            : item.priority_score >= 50
                            ? "bg-amber-500"
                            : item.priority_score >= 25
                            ? "bg-blue-600"
                            : "bg-emerald-500"
                        }`}
                        style={{ width: `${Math.min(100, item.priority_score)}%` }}
                      />
                    </div>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </>
      ) : (
        <div className="card overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead className="bg-slate-50 border-b border-slate-200 text-xs font-bold uppercase tracking-wider text-slate-600">
                <tr>
                  <th className="px-4 py-3.5">Scheduled Date</th>
                  <th className="px-4 py-3.5">Machine</th>
                  <th className="px-4 py-3.5">Type &amp; Description</th>
                  <th className="px-4 py-3.5">Part Used</th>
                  <th className="px-4 py-3.5">Downtime / Cost</th>
                  <th className="px-4 py-3.5">Status</th>
                  <th className="px-4 py-3.5 text-right">Quick Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 text-sm">
                {records.map((rec) => (
                  <tr key={rec.id} className="hover:bg-slate-50">
                    <td className="px-4 py-3 text-xs font-medium text-slate-600 whitespace-nowrap">
                      {rec.scheduled_date}
                    </td>
                    <td className="px-4 py-3">
                      <p className="font-semibold text-navy-900">{rec.machine_name}</p>
                      <p className="text-xs text-slate-500">{rec.machine_code}</p>
                    </td>
                    <td className="px-4 py-3">
                      <p className="text-xs font-bold text-navy-800">
                        {rec.maintenance_type}
                        {rec.is_breakdown ? " • Breakdown" : ""}
                      </p>
                      <p className="text-xs text-slate-600 max-w-xs">{rec.description}</p>
                    </td>
                    <td className="px-4 py-3 text-xs text-slate-600">
                      {rec.part_number
                        ? `${rec.part_number} (x${rec.part_quantity_used})`
                        : "—"}
                    </td>
                    <td className="px-4 py-3 text-xs text-slate-600">
                      {rec.downtime_hours}h • ${rec.cost.toFixed(2)}
                    </td>
                    <td className="px-4 py-3">
                      <StatusBadge value={rec.status} />
                    </td>
                    <td className="px-4 py-3 text-right whitespace-nowrap">
                      {rec.status !== "Completed" && (
                        <button
                          onClick={() => handleUpdateStatus(rec, "Completed")}
                          className="btn-secondary text-xs px-2.5 py-1"
                        >
                          <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600" /> Complete
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Add Maintenance Record Modal */}
      <Modal
        isOpen={modalOpen}
        onClose={() => setModalOpen(false)}
        title="Schedule or Log Maintenance Record"
        maxWidth="max-w-2xl"
      >
        <form onSubmit={handleCreateRecord} className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="label-text">Machine *</label>
              <select
                required
                value={recordForm.machine_id}
                onChange={(e) =>
                  setRecordForm({ ...recordForm, machine_id: e.target.value })
                }
                className="input-field"
              >
                {machines.map((m) => (
                  <option key={m.id} value={m.id}>
                    {m.machine_code} — {m.name}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="label-text">Maintenance Type</label>
              <select
                value={recordForm.maintenance_type}
                onChange={(e) =>
                  setRecordForm({ ...recordForm, maintenance_type: e.target.value })
                }
                className="input-field"
              >
                {["Preventive", "Corrective", "Emergency", "Inspection"].map((t) => (
                  <option key={t} value={t}>
                    {t}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="label-text">Status</label>
              <select
                value={recordForm.status}
                onChange={(e) =>
                  setRecordForm({ ...recordForm, status: e.target.value })
                }
                className="input-field"
              >
                {["Scheduled", "In Progress", "Completed", "Overdue"].map((s) => (
                  <option key={s} value={s}>
                    {s}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="label-text">Scheduled Date</label>
              <input
                type="date"
                required
                value={recordForm.scheduled_date}
                onChange={(e) =>
                  setRecordForm({ ...recordForm, scheduled_date: e.target.value })
                }
                className="input-field"
              />
            </div>
            <div>
              <label className="label-text">Spare Part Used (Optional)</label>
              <select
                value={recordForm.spare_part_id}
                onChange={(e) =>
                  setRecordForm({ ...recordForm, spare_part_id: e.target.value })
                }
                className="input-field"
              >
                <option value="">-- None --</option>
                {parts.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.part_number} — {p.name} ({p.current_stock} avail)
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="label-text">Part Qty Used</label>
              <input
                type="number"
                min={0}
                value={recordForm.part_quantity_used}
                onChange={(e) =>
                  setRecordForm({ ...recordForm, part_quantity_used: e.target.value })
                }
                className="input-field"
              />
            </div>
            <div>
              <label className="label-text">Downtime (Hours)</label>
              <input
                type="number"
                min={0}
                step="0.5"
                value={recordForm.downtime_hours}
                onChange={(e) =>
                  setRecordForm({ ...recordForm, downtime_hours: e.target.value })
                }
                className="input-field"
              />
            </div>
            <div>
              <label className="label-text">Estimated / Actual Cost ($)</label>
              <input
                type="number"
                min={0}
                step="0.01"
                value={recordForm.cost}
                onChange={(e) =>
                  setRecordForm({ ...recordForm, cost: e.target.value })
                }
                className="input-field"
              />
            </div>
          </div>
          <label className="flex items-center gap-2 text-sm text-slate-700">
            <input
              type="checkbox"
              checked={recordForm.is_breakdown}
              onChange={(e) =>
                setRecordForm({ ...recordForm, is_breakdown: e.target.checked })
              }
            />
            Record as unplanned breakdown event
          </label>
          <div>
            <label className="label-text">Description *</label>
            <textarea
              rows={2}
              required
              value={recordForm.description}
              onChange={(e) =>
                setRecordForm({ ...recordForm, description: e.target.value })
              }
              className="input-field"
              placeholder="Describe maintenance scope or fault symptoms..."
            />
          </div>
          <div className="flex justify-end gap-3 pt-2">
            <button
              type="button"
              onClick={() => setModalOpen(false)}
              className="btn-secondary"
            >
              Cancel
            </button>
            <button type="submit" className="btn-primary">
              Save Record
            </button>
          </div>
        </form>
      </Modal>
    </Layout>
  );
}
