import React, { useEffect, useState } from "react";
import { BrainCircuit, Play, AlertCircle, TrendingUp, ShoppingCart } from "lucide-react";
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
} from "recharts";
import Layout from "../components/Layout";
import Modal from "../components/Modal";
import StatusBadge from "../components/StatusBadge";
import { aiApi, inventoryApi, machinesApi, purchaseRequestsApi } from "../services/api";
import { useToast } from "../components/ToastContext";

export default function DemandPredictionPage() {
  const { showToast } = useToast();
  const [parts, setParts] = useState([]);
  const [machines, setMachines] = useState([]);
  const [selectedPartId, setSelectedPartId] = useState("");
  const [detail, setDetail] = useState(null);
  const [horizonFilter, setHorizonFilter] = useState(30);
  const [predictions, setPredictions] = useState([]);
  const [myRequests, setMyRequests] = useState([]);
  const [runningBatch, setRunningBatch] = useState(false);

  const [prModalOpen, setPrModalOpen] = useState(false);
  const [prForm, setPrForm] = useState({
    spare_part_id: "",
    machine_id: "",
    requested_quantity: 10,
    urgency: "High",
    reason: "",
  });

  const loadAll = async () => {
    try {
      const [partsRes, predsRes, mchRes, prRes] = await Promise.all([
        inventoryApi.listParts({}),
        aiApi.listPredictions({ horizon_days: horizonFilter }),
        machinesApi.list({}),
        purchaseRequestsApi.list({}),
      ]);
      const loadedParts = partsRes.data.parts || [];
      setParts(loadedParts);
      setPredictions(predsRes.data.predictions || []);
      setMachines(mchRes.data.machines || []);
      setMyRequests(prRes.data.purchase_requests || []);
      if (!selectedPartId && loadedParts.length > 0) {
        setSelectedPartId(String(loadedParts[0].id));
      }
    } catch (err) {
      showToast(err.response?.data?.error || "Failed to load forecasts.", "error");
    }
  };

  useEffect(() => {
    loadAll();
  }, [horizonFilter]);

  useEffect(() => {
    if (!selectedPartId) return;
    aiApi
      .getPartForecastDetail(selectedPartId)
      .then((res) => setDetail(res.data.forecast))
      .catch(() => {});
  }, [selectedPartId]);

  const handleRunBatch = async () => {
    setRunningBatch(true);
    try {
      await aiApi.runBatchPrediction();
      showToast("Demand forecasts updated across all spare parts.", "success");
      await loadAll();
      if (selectedPartId) {
        const res = await aiApi.getPartForecastDetail(selectedPartId);
        setDetail(res.data.forecast);
      }
    } catch (err) {
      showToast(err.response?.data?.error || "Batch prediction failed.", "error");
    } finally {
      setRunningBatch(false);
    }
  };

  const openPurchaseRequest = (partId, suggestedQty, partName) => {
    setPrForm({
      spare_part_id: String(partId),
      machine_id: "",
      requested_quantity: Math.max(1, suggestedQty || 5),
      urgency: "High",
      reason: `Required based on ${horizonFilter}-day AI demand prediction for ${partName}.`,
    });
    setPrModalOpen(true);
  };

  const handleSubmitPurchaseRequest = async (e) => {
    e.preventDefault();
    try {
      const res = await purchaseRequestsApi.create({
        ...prForm,
        spare_part_id: Number(prForm.spare_part_id),
        machine_id: prForm.machine_id ? Number(prForm.machine_id) : null,
        requested_quantity: Number(prForm.requested_quantity),
      });
      showToast(
        `${res.data.purchase_request.request_number} sent to Admin & Inventory Manager.`,
        "success"
      );
      setPrModalOpen(false);
      loadAll();
    } catch (err) {
      showToast(
        err.response?.data?.error || "Failed to submit purchase request.",
        "error"
      );
    }
  };

  const chartData = [
    ...(detail?.recent_history || []).map((h) => ({
      date: h.date.slice(5),
      actual: h.actual_qty,
      predicted: null,
    })),
    ...(detail?.daily_forecast || []).slice(0, horizonFilter).map((f) => ({
      date: f.date.slice(5),
      actual: null,
      predicted: f.predicted_qty,
    })),
  ];

  return (
    <Layout
      title="AI Spare Parts Demand Prediction"
      subtitle="Forecast 7, 30, and 90-day spare parts demand and send purchase requests"
    >
      <div className="card p-4 mb-6 flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-start gap-3 max-w-2xl">
          <AlertCircle className="w-5 h-5 text-blue-600 shrink-0 mt-0.5" />
          <div className="text-xs sm:text-sm text-slate-600">
            <strong className="text-navy-900">Forecast Basis:</strong>{" "}
            {detail?.basis_notice ||
              "Time-series ML predictions trained on historical consumption records."}
          </div>
        </div>
        <button
          onClick={handleRunBatch}
          disabled={runningBatch}
          className="btn-primary"
        >
          <Play className="w-4 h-4" />
          {runningBatch ? "Updating Forecasts..." : "Refresh Forecasts"}
        </button>
      </div>

      {/* Forecast Chart + Selected Part Card */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-6">
        <div className="card p-5 lg:col-span-2">
          <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
            <div className="flex-1 min-w-[220px]">
              <label className="label-text">Inspect Spare Part</label>
              <select
                value={selectedPartId}
                onChange={(e) => setSelectedPartId(e.target.value)}
                className="input-field"
              >
                {parts.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.part_number} — {p.name} (Stock: {p.current_stock})
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="label-text">Horizon</label>
              <div className="flex rounded-lg border border-slate-300 overflow-hidden bg-white">
                {[7, 30, 90].map((h) => (
                  <button
                    key={h}
                    onClick={() => setHorizonFilter(h)}
                    className={`px-3.5 py-2 text-xs font-bold ${
                      horizonFilter === h
                        ? "bg-navy-800 text-white"
                        : "text-slate-600 hover:bg-slate-50"
                    }`}
                  >
                    {h} Days
                  </button>
                ))}
              </div>
            </div>
          </div>

          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="date" tick={{ fontSize: 10 }} minTickGap={18} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                <Area
                  type="monotone"
                  dataKey="actual"
                  name="Historical Daily Usage"
                  stroke="#0b1f3a"
                  fill="#94a3b8"
                  fillOpacity={0.35}
                />
                <Area
                  type="monotone"
                  dataKey="predicted"
                  name={`Predicted Daily Usage (${horizonFilter}d)`}
                  stroke="#2563eb"
                  fill="#3b82f6"
                  fillOpacity={0.25}
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card p-5 flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between mb-3">
              <h3 className="text-sm font-bold text-navy-900 flex items-center gap-2">
                <BrainCircuit className="w-4 h-4 text-blue-600" />
                Forecast Summary
              </h3>
              <StatusBadge
                value={
                  detail?.forecast_basis === "validated_production_data"
                    ? "Completed"
                    : "Medium"
                }
              />
            </div>

            {detail ? (
              <div className="space-y-3 text-sm">
                <div className="p-3 rounded-lg bg-slate-50 border border-slate-200">
                  <p className="text-xs text-slate-500">Model &amp; Accuracy</p>
                  <p className="font-bold text-navy-900">{detail.model_name}</p>
                  <p className="text-xs text-slate-500 mt-1">
                    MAE: {detail.metrics?.mae} • RMSE: {detail.metrics?.rmse} • Conf:{" "}
                    {detail.confidence_score}%
                  </p>
                </div>

                <div className="space-y-2">
                  {[7, 30, 90].map((h) => {
                    const hd = detail.horizons?.[h] || {};
                    return (
                      <div
                        key={h}
                        className="flex items-center justify-between px-3 py-2 rounded-lg border border-slate-200"
                      >
                        <span className="text-xs font-semibold text-slate-600">
                          {h}-Day Demand
                        </span>
                        <div className="text-right">
                          <span className="text-sm font-bold text-navy-900">
                            {hd.predicted_demand ?? 0} units
                          </span>
                          <span className="ml-2 text-xs text-blue-700 font-semibold">
                            (Reorder: {hd.suggested_reorder_qty ?? 0})
                          </span>
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>
            ) : (
              <p className="text-xs text-slate-500">Select a spare part to inspect.</p>
            )}
          </div>

          {detail && (
            <button
              onClick={() =>
                openPurchaseRequest(
                  detail.spare_part.id,
                  detail.horizons?.[horizonFilter]?.suggested_reorder_qty,
                  detail.spare_part.name
                )
              }
              className="btn-accent w-full mt-4"
            >
              <ShoppingCart className="w-4 h-4" /> Send Purchase Request
            </button>
          )}
        </div>
      </div>

      {/* High-Demand Table */}
      <div className="card overflow-hidden mb-6">
        <div className="px-5 py-4 border-b border-slate-200 flex items-center justify-between">
          <h3 className="text-sm font-bold text-navy-900 flex items-center gap-2">
            <TrendingUp className="w-4 h-4 text-blue-600" />
            Predicted Spare Parts Demand ({horizonFilter}-Day Horizon)
          </h3>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead className="bg-slate-50 border-b border-slate-200 text-xs font-bold uppercase tracking-wider text-slate-600">
              <tr>
                <th className="px-4 py-3">Part</th>
                <th className="px-4 py-3">Current Stock</th>
                <th className="px-4 py-3">Predicted ({horizonFilter}d)</th>
                <th className="px-4 py-3">Suggested Reorder</th>
                <th className="px-4 py-3 text-right">Purchase Request</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 text-sm">
              {predictions.map((pred) => (
                <tr
                  key={pred.id}
                  onClick={() => setSelectedPartId(String(pred.spare_part_id))}
                  className="hover:bg-blue-50/40 cursor-pointer"
                >
                  <td className="px-4 py-3">
                    <p className="font-semibold text-navy-900">{pred.part_name}</p>
                    <p className="text-xs text-slate-500">
                      {pred.part_number} • {pred.category}
                    </p>
                  </td>
                  <td className="px-4 py-3 font-medium">
                    {pred.current_stock} (ROP {pred.reorder_point})
                  </td>
                  <td className="px-4 py-3 font-bold text-blue-700">
                    {pred.predicted_demand}
                  </td>
                  <td className="px-4 py-3">
                    {pred.suggested_reorder_qty > 0 ? (
                      <span className="px-2.5 py-0.5 rounded-full text-xs font-bold bg-amber-100 text-amber-800">
                        Order {pred.suggested_reorder_qty}
                      </span>
                    ) : (
                      <span className="text-xs text-emerald-700 font-semibold">
                        Sufficient
                      </span>
                    )}
                  </td>
                  <td
                    className="px-4 py-3 text-right"
                    onClick={(e) => e.stopPropagation()}
                  >
                    <button
                      onClick={() =>
                        openPurchaseRequest(
                          pred.spare_part_id,
                          pred.suggested_reorder_qty,
                          pred.part_name
                        )
                      }
                      className="btn-secondary text-xs px-3 py-1.5"
                    >
                      <ShoppingCart className="w-3.5 h-3.5" /> Request
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Sent Purchase Requests Tracker */}
      <div className="card overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200">
          <h3 className="text-sm font-bold text-navy-900">
            Sent Purchase Requests ({myRequests.length})
          </h3>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse text-sm">
            <thead className="bg-slate-50 border-b border-slate-200 text-xs font-bold uppercase text-slate-600">
              <tr>
                <th className="px-4 py-3">Request #</th>
                <th className="px-4 py-3">Part &amp; Machine</th>
                <th className="px-4 py-3">Quantity</th>
                <th className="px-4 py-3">Urgency</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Notes</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {myRequests.map((pr) => (
                <tr key={pr.id}>
                  <td className="px-4 py-3 font-mono text-xs font-bold">
                    {pr.request_number}
                  </td>
                  <td className="px-4 py-3">
                    <p className="font-semibold text-navy-900">{pr.part_name}</p>
                    <p className="text-xs text-slate-500">
                      {pr.part_number}
                      {pr.machine_code ? ` • ${pr.machine_code}` : ""}
                    </p>
                  </td>
                  <td className="px-4 py-3 font-semibold">
                    {pr.requested_quantity} {pr.unit_of_measure}
                  </td>
                  <td className="px-4 py-3">
                    <StatusBadge value={pr.urgency} />
                  </td>
                  <td className="px-4 py-3">
                    <StatusBadge value={pr.status} />
                  </td>
                  <td className="px-4 py-3 text-xs text-slate-600">
                    {pr.inventory_notes || pr.admin_notes || pr.reason}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Send Purchase Request Modal */}
      <Modal
        isOpen={prModalOpen}
        onClose={() => setPrModalOpen(false)}
        title="Send Spare Parts Purchase Request"
      >
        <form onSubmit={handleSubmitPurchaseRequest} className="space-y-4">
          <div>
            <label className="label-text">Spare Part *</label>
            <select
              required
              value={prForm.spare_part_id}
              onChange={(e) =>
                setPrForm({ ...prForm, spare_part_id: e.target.value })
              }
              className="input-field"
            >
              {parts.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.part_number} — {p.name} (Stock: {p.current_stock})
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="label-text">Related Machine (Optional)</label>
            <select
              value={prForm.machine_id}
              onChange={(e) => setPrForm({ ...prForm, machine_id: e.target.value })}
              className="input-field"
            >
              <option value="">-- General Stock / Multiple Machines --</option>
              {machines.map((m) => (
                <option key={m.id} value={m.id}>
                  {m.machine_code} — {m.name}
                </option>
              ))}
            </select>
          </div>
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="label-text">Requested Quantity *</label>
              <input
                type="number"
                min={1}
                required
                value={prForm.requested_quantity}
                onChange={(e) =>
                  setPrForm({ ...prForm, requested_quantity: e.target.value })
                }
                className="input-field"
              />
            </div>
            <div>
              <label className="label-text">Urgency *</label>
              <select
                value={prForm.urgency}
                onChange={(e) => setPrForm({ ...prForm, urgency: e.target.value })}
                className="input-field"
              >
                {["Critical", "High", "Medium", "Low"].map((u) => (
                  <option key={u} value={u}>
                    {u}
                  </option>
                ))}
              </select>
            </div>
          </div>
          <div>
            <label className="label-text">Reason / Maintenance Requirement *</label>
            <textarea
              rows={3}
              required
              value={prForm.reason}
              onChange={(e) => setPrForm({ ...prForm, reason: e.target.value })}
              className="input-field"
            />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={() => setPrModalOpen(false)}
              className="btn-secondary"
            >
              Cancel
            </button>
            <button type="submit" className="btn-primary">
              Submit Request
            </button>
          </div>
        </form>
      </Modal>
    </Layout>
  );
}
