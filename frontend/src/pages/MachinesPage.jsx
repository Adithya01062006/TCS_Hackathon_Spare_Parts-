import React, { useEffect, useState } from "react";
import { Plus, Search, Clock, Pencil } from "lucide-react";
import Layout from "../components/Layout";
import Modal from "../components/Modal";
import StatusBadge from "../components/StatusBadge";
import { machinesApi } from "../services/api";
import { useToast } from "../components/ToastContext";

const INITIAL_MACHINE = {
  machine_code: "",
  name: "",
  machine_type: "",
  department: "",
  location: "",
  manufacturer: "",
  model_number: "",
  operating_hours: 0,
  rated_service_interval_hours: 2000,
  hours_since_last_maintenance: 0,
  condition_status: "Good",
  operational_status: "Running",
  criticality_level: "Medium",
};

export default function MachinesPage() {
  const { showToast } = useToast();
  const [machines, setMachines] = useState([]);
  const [search, setSearch] = useState("");
  const [conditionFilter, setConditionFilter] = useState("all");
  const [priorityFilter, setPriorityFilter] = useState("all");

  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState(null);
  const [form, setForm] = useState(INITIAL_MACHINE);

  const [hoursModalMachine, setHoursModalMachine] = useState(null);
  const [hoursForm, setHoursForm] = useState({
    added_hours: 24,
    condition_status: "Good",
  });

  const loadMachines = async () => {
    try {
      const res = await machinesApi.list({
        search,
        condition: conditionFilter,
        priority: priorityFilter,
      });
      setMachines(res.data.machines || []);
    } catch (err) {
      showToast(err.response?.data?.error || "Failed to load machines.", "error");
    }
  };

  useEffect(() => {
    loadMachines();
  }, [conditionFilter, priorityFilter]);

  const openCreate = () => {
    setEditing(null);
    setForm(INITIAL_MACHINE);
    setModalOpen(true);
  };

  const openEdit = (m) => {
    setEditing(m);
    setForm({
      machine_code: m.machine_code,
      name: m.name,
      machine_type: m.machine_type,
      department: m.department,
      location: m.location,
      manufacturer: m.manufacturer || "",
      model_number: m.model_number || "",
      operating_hours: m.operating_hours,
      rated_service_interval_hours: m.rated_service_interval_hours,
      hours_since_last_maintenance: m.hours_since_last_maintenance,
      condition_status: m.condition_status,
      operational_status: m.operational_status,
      criticality_level: m.criticality_level,
    });
    setModalOpen(true);
  };

  const handleSave = async (e) => {
    e.preventDefault();
    try {
      if (editing) {
        await machinesApi.update(editing.id, form);
        showToast("Machine updated and priority recalculated.", "success");
      } else {
        await machinesApi.create(form);
        showToast("Machine registered successfully.", "success");
      }
      setModalOpen(false);
      loadMachines();
    } catch (err) {
      showToast(err.response?.data?.error || "Failed to save machine.", "error");
    }
  };

  const handleLogHours = async (e) => {
    e.preventDefault();
    try {
      await machinesApi.logHours(hoursModalMachine.id, {
        added_hours: Number(hoursForm.added_hours),
        condition_status: hoursForm.condition_status,
      });
      showToast("Operating hours logged and risk priority refreshed.", "success");
      setHoursModalMachine(null);
      loadMachines();
    } catch (err) {
      showToast(err.response?.data?.error || "Failed to log hours.", "error");
    }
  };

  return (
    <Layout
      title="Machine Asset Management"
      subtitle="Track equipment operating hours, condition status, and real-time priority ratings"
    >
      <div className="flex flex-wrap items-center justify-between gap-4 mb-6">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            loadMachines();
          }}
          className="flex flex-wrap items-center gap-3 flex-1"
        >
          <div className="relative min-w-[220px] flex-1 max-w-sm">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-3" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search code, machine, department..."
              className="input-field pl-9"
            />
          </div>
          <select
            value={conditionFilter}
            onChange={(e) => setConditionFilter(e.target.value)}
            className="input-field w-auto"
          >
            <option value="all">All Conditions</option>
            {["Optimal", "Good", "Fair", "Poor", "Critical"].map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </select>
          <select
            value={priorityFilter}
            onChange={(e) => setPriorityFilter(e.target.value)}
            className="input-field w-auto"
          >
            <option value="all">All Priorities</option>
            {["Critical", "High", "Medium", "Low"].map((p) => (
              <option key={p} value={p}>
                {p}
              </option>
            ))}
          </select>
          <button type="submit" className="btn-accent">
            Search
          </button>
        </form>

        <button onClick={openCreate} className="btn-primary">
          <Plus className="w-4 h-4" /> Register Machine
        </button>
      </div>

      <div className="card overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead className="bg-slate-50 border-b border-slate-200 text-xs font-bold uppercase tracking-wider text-slate-600">
              <tr>
                <th className="px-4 py-3.5">Code</th>
                <th className="px-4 py-3.5">Machine &amp; Location</th>
                <th className="px-4 py-3.5">Operating Hours</th>
                <th className="px-4 py-3.5">Condition / Status</th>
                <th className="px-4 py-3.5">AI Priority</th>
                <th className="px-4 py-3.5 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 text-sm">
              {machines.map((m) => {
                const utilPct = Math.round(
                  (m.hours_since_last_maintenance /
                    Math.max(m.rated_service_interval_hours, 1)) *
                    100
                );
                return (
                  <tr key={m.id} className="hover:bg-slate-50">
                    <td className="px-4 py-3.5 font-mono text-xs font-bold text-navy-900">
                      {m.machine_code}
                    </td>
                    <td className="px-4 py-3.5">
                      <p className="font-semibold text-navy-900">{m.name}</p>
                      <p className="text-xs text-slate-500">
                        {m.machine_type} • {m.department} ({m.location})
                      </p>
                    </td>
                    <td className="px-4 py-3.5">
                      <p className="font-bold text-slate-800">
                        {m.operating_hours.toLocaleString()} hrs
                      </p>
                      <p className="text-xs text-slate-500">
                        Since service: {m.hours_since_last_maintenance} /{" "}
                        {m.rated_service_interval_hours} hrs ({utilPct}%)
                      </p>
                    </td>
                    <td className="px-4 py-3.5 space-y-1">
                      <div className="flex flex-wrap gap-1.5">
                        <StatusBadge value={m.condition_status} />
                        <StatusBadge value={m.operational_status} />
                      </div>
                    </td>
                    <td className="px-4 py-3.5">
                      <div className="flex items-center gap-2">
                        <StatusBadge value={m.calculated_priority} />
                        <span className="text-xs font-bold text-slate-700">
                          {m.priority_score}/100
                        </span>
                      </div>
                    </td>
                    <td className="px-4 py-3.5 text-right space-x-1 whitespace-nowrap">
                      <button
                        onClick={() => {
                          setHoursModalMachine(m);
                          setHoursForm({
                            added_hours: 24,
                            condition_status: m.condition_status,
                          });
                        }}
                        className="btn-secondary text-xs px-2.5 py-1.5"
                      >
                        <Clock className="w-3.5 h-3.5" /> Log Hours
                      </button>
                      <button
                        onClick={() => openEdit(m)}
                        className="p-1.5 text-slate-500 hover:text-blue-600 rounded-lg hover:bg-blue-50"
                      >
                        <Pencil className="w-4 h-4" />
                      </button>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>

      {/* Register / Edit Modal */}
      <Modal
        isOpen={modalOpen}
        onClose={() => setModalOpen(false)}
        title={editing ? `Update ${editing.machine_code}` : "Register New Machine"}
        maxWidth="max-w-2xl"
      >
        <form onSubmit={handleSave} className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="label-text">Machine Code *</label>
              <input
                type="text"
                required
                disabled={Boolean(editing)}
                value={form.machine_code}
                onChange={(e) => setForm({ ...form, machine_code: e.target.value })}
                className="input-field disabled:bg-slate-100"
                placeholder="MCH-115"
              />
            </div>
            <div>
              <label className="label-text">Machine Name *</label>
              <input
                type="text"
                required
                value={form.name}
                onChange={(e) => setForm({ ...form, name: e.target.value })}
                className="input-field"
              />
            </div>
            <div>
              <label className="label-text">Machine Type *</label>
              <input
                type="text"
                required
                value={form.machine_type}
                onChange={(e) => setForm({ ...form, machine_type: e.target.value })}
                className="input-field"
              />
            </div>
            <div>
              <label className="label-text">Department *</label>
              <input
                type="text"
                required
                value={form.department}
                onChange={(e) => setForm({ ...form, department: e.target.value })}
                className="input-field"
              />
            </div>
            <div>
              <label className="label-text">Location *</label>
              <input
                type="text"
                required
                value={form.location}
                onChange={(e) => setForm({ ...form, location: e.target.value })}
                className="input-field"
              />
            </div>
            <div>
              <label className="label-text">Total Operating Hours</label>
              <input
                type="number"
                min={0}
                value={form.operating_hours}
                onChange={(e) =>
                  setForm({ ...form, operating_hours: Number(e.target.value) })
                }
                className="input-field"
              />
            </div>
            <div>
              <label className="label-text">Service Interval (Hours)</label>
              <input
                type="number"
                min={100}
                value={form.rated_service_interval_hours}
                onChange={(e) =>
                  setForm({
                    ...form,
                    rated_service_interval_hours: Number(e.target.value),
                  })
                }
                className="input-field"
              />
            </div>
            <div>
              <label className="label-text">Hours Since Last Maintenance</label>
              <input
                type="number"
                min={0}
                value={form.hours_since_last_maintenance}
                onChange={(e) =>
                  setForm({
                    ...form,
                    hours_since_last_maintenance: Number(e.target.value),
                  })
                }
                className="input-field"
              />
            </div>
            <div>
              <label className="label-text">Condition Status</label>
              <select
                value={form.condition_status}
                onChange={(e) => setForm({ ...form, condition_status: e.target.value })}
                className="input-field"
              >
                {["Optimal", "Good", "Fair", "Poor", "Critical"].map((c) => (
                  <option key={c} value={c}>
                    {c}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="label-text">Operational Status</label>
              <select
                value={form.operational_status}
                onChange={(e) =>
                  setForm({ ...form, operational_status: e.target.value })
                }
                className="input-field"
              >
                {["Running", "Idle", "Under Maintenance", "Down"].map((o) => (
                  <option key={o} value={o}>
                    {o}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="label-text">Criticality Level</label>
              <select
                value={form.criticality_level}
                onChange={(e) =>
                  setForm({ ...form, criticality_level: e.target.value })
                }
                className="input-field"
              >
                {["Low", "Medium", "High", "Critical"].map((c) => (
                  <option key={c} value={c}>
                    {c}
                  </option>
                ))}
              </select>
            </div>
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
              {editing ? "Save Machine" : "Register Machine"}
            </button>
          </div>
        </form>
      </Modal>

      {/* Log Hours Modal */}
      <Modal
        isOpen={Boolean(hoursModalMachine)}
        onClose={() => setHoursModalMachine(null)}
        title={`Log Operating Hours: ${hoursModalMachine?.machine_code || ""}`}
      >
        <form onSubmit={handleLogHours} className="space-y-4">
          <div>
            <label className="label-text">Hours to Add</label>
            <input
              type="number"
              min={1}
              step="0.5"
              required
              value={hoursForm.added_hours}
              onChange={(e) =>
                setHoursForm({ ...hoursForm, added_hours: e.target.value })
              }
              className="input-field"
            />
          </div>
          <div>
            <label className="label-text">Observed Machine Condition</label>
            <select
              value={hoursForm.condition_status}
              onChange={(e) =>
                setHoursForm({ ...hoursForm, condition_status: e.target.value })
              }
              className="input-field"
            >
              {["Optimal", "Good", "Fair", "Poor", "Critical"].map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
            </select>
          </div>
          <div className="flex justify-end gap-3 pt-2">
            <button
              type="button"
              onClick={() => setHoursModalMachine(null)}
              className="btn-secondary"
            >
              Cancel
            </button>
            <button type="submit" className="btn-primary">
              Update Hours &amp; Priority
            </button>
          </div>
        </form>
      </Modal>
    </Layout>
  );
}
