import React, { useEffect, useState } from "react";
import { Download, FileSpreadsheet, Package, TrendingUp, Wrench } from "lucide-react";
import Layout from "../components/Layout";
import StatusBadge from "../components/StatusBadge";
import { reportsApi } from "../services/api";
import { useToast } from "../components/ToastContext";

export default function ReportsPage() {
  const { showToast } = useToast();
  const [tab, setTab] = useState("inventory");
  const [invReport, setInvReport] = useState(null);
  const [demandReport, setDemandReport] = useState(null);
  const [maintReport, setMaintReport] = useState(null);
  const [exporting, setExporting] = useState(false);

  useEffect(() => {
    Promise.all([
      reportsApi.getInventory(),
      reportsApi.getDemand(),
      reportsApi.getMaintenance(),
    ])
      .then(([inv, dem, mnt]) => {
        setInvReport(inv.data);
        setDemandReport(dem.data);
        setMaintReport(mnt.data);
      })
      .catch((err) => {
        showToast(err.response?.data?.error || "Failed to load reports.", "error");
      });
  }, []);

  const handleExportCsv = async (reportType) => {
    setExporting(true);
    try {
      const res = await reportsApi.exportCsv(reportType);
      const blob = new Blob([res.data], { type: "text/csv;charset=utf-8;" });
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.setAttribute("download", `${reportType}_report.csv`);
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
      showToast(`Exported ${reportType}_report.csv`, "success");
    } catch (err) {
      showToast("CSV export failed.", "error");
    } finally {
      setExporting(false);
    }
  };

  return (
    <Layout
      title="Operational Reports & CSV Exports"
      subtitle="Generate inventory valuation, demand prediction, and maintenance compliance reports"
    >
      <div className="flex flex-wrap items-center justify-between gap-4 mb-6">
        <div className="flex bg-white border border-slate-200 rounded-xl p-1">
          <button
            onClick={() => setTab("inventory")}
            className={`px-4 py-2 text-sm font-semibold rounded-lg flex items-center gap-2 ${
              tab === "inventory"
                ? "bg-navy-800 text-white"
                : "text-slate-600 hover:text-navy-900"
            }`}
          >
            <Package className="w-4 h-4" /> Inventory Report
          </button>
          <button
            onClick={() => setTab("demand")}
            className={`px-4 py-2 text-sm font-semibold rounded-lg flex items-center gap-2 ${
              tab === "demand"
                ? "bg-navy-800 text-white"
                : "text-slate-600 hover:text-navy-900"
            }`}
          >
            <TrendingUp className="w-4 h-4" /> Demand Report
          </button>
          <button
            onClick={() => setTab("maintenance")}
            className={`px-4 py-2 text-sm font-semibold rounded-lg flex items-center gap-2 ${
              tab === "maintenance"
                ? "bg-navy-800 text-white"
                : "text-slate-600 hover:text-navy-900"
            }`}
          >
            <Wrench className="w-4 h-4" /> Maintenance Report
          </button>
        </div>

        <button
          onClick={() => handleExportCsv(tab)}
          disabled={exporting}
          className="btn-primary"
        >
          <Download className="w-4 h-4" />
          Export {tab.charAt(0).toUpperCase() + tab.slice(1)} CSV
        </button>
      </div>

      {tab === "inventory" && invReport && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 sm:grid-cols-4 gap-4">
            <div className="card p-4">
              <p className="text-xs text-slate-500 font-semibold">Total Part SKUs</p>
              <p className="text-2xl font-extrabold text-navy-900">
                {invReport.summary.total_parts}
              </p>
            </div>
            <div className="card p-4">
              <p className="text-xs text-slate-500 font-semibold">Total Stock Units</p>
              <p className="text-2xl font-extrabold text-navy-900">
                {invReport.summary.total_units}
              </p>
            </div>
            <div className="card p-4">
              <p className="text-xs text-slate-500 font-semibold">Inventory Valuation</p>
              <p className="text-2xl font-extrabold text-blue-700">
                ${invReport.summary.total_inventory_value.toLocaleString()}
              </p>
            </div>
            <div className="card p-4">
              <p className="text-xs text-slate-500 font-semibold">Low Stock / Overstock</p>
              <p className="text-2xl font-extrabold text-amber-600">
                {invReport.summary.low_stock_count} / {invReport.summary.overstocked_count}
              </p>
            </div>
          </div>

          <div className="card overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full text-left border-collapse text-sm">
                <thead className="bg-slate-50 border-b border-slate-200 text-xs font-bold uppercase text-slate-600">
                  <tr>
                    <th className="px-4 py-3">Part #</th>
                    <th className="px-4 py-3">Name</th>
                    <th className="px-4 py-3">Category</th>
                    <th className="px-4 py-3">Stock</th>
                    <th className="px-4 py-3">Value</th>
                    <th className="px-4 py-3">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {invReport.items.map((item) => (
                    <tr key={item.id}>
                      <td className="px-4 py-3 font-mono text-xs font-bold">
                        {item.part_number}
                      </td>
                      <td className="px-4 py-3 font-medium">{item.name}</td>
                      <td className="px-4 py-3 text-slate-600">{item.category}</td>
                      <td className="px-4 py-3">{item.current_stock}</td>
                      <td className="px-4 py-3 font-semibold">
                        ${item.inventory_value.toFixed(2)}
                      </td>
                      <td className="px-4 py-3">
                        <StatusBadge value={item.stock_status} />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {tab === "demand" && demandReport && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div className="card p-4">
              <p className="text-xs text-slate-500 font-semibold">Forecast Records</p>
              <p className="text-2xl font-extrabold text-navy-900">
                {demandReport.summary.total_prediction_rows}
              </p>
            </div>
            <div className="card p-4">
              <p className="text-xs text-slate-500 font-semibold">30-Day Predicted Units</p>
              <p className="text-2xl font-extrabold text-blue-700">
                {demandReport.summary.total_30d_predicted_units}
              </p>
            </div>
            <div className="card p-4">
              <p className="text-xs text-slate-500 font-semibold">
                Est. 30-Day Reorder Budget
              </p>
              <p className="text-2xl font-extrabold text-navy-900">
                ${demandReport.summary.estimated_30d_reorder_budget.toLocaleString()}
              </p>
            </div>
          </div>

          <div className="card overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full text-left border-collapse text-sm">
                <thead className="bg-slate-50 border-b border-slate-200 text-xs font-bold uppercase text-slate-600">
                  <tr>
                    <th className="px-4 py-3">Part #</th>
                    <th className="px-4 py-3">Name</th>
                    <th className="px-4 py-3">Horizon</th>
                    <th className="px-4 py-3">Predicted</th>
                    <th className="px-4 py-3">Suggested Order</th>
                    <th className="px-4 py-3">Model / Basis</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {demandReport.items.slice(0, 60).map((item) => (
                    <tr key={item.id}>
                      <td className="px-4 py-3 font-mono text-xs font-bold">
                        {item.part_number}
                      </td>
                      <td className="px-4 py-3">{item.part_name}</td>
                      <td className="px-4 py-3">{item.horizon_days}d</td>
                      <td className="px-4 py-3 font-bold text-blue-700">
                        {item.predicted_demand}
                      </td>
                      <td className="px-4 py-3">{item.suggested_reorder_qty}</td>
                      <td className="px-4 py-3 text-xs text-slate-600">
                        {item.model_name} ({item.forecast_basis})
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {tab === "maintenance" && maintReport && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 sm:grid-cols-4 gap-4">
            <div className="card p-4">
              <p className="text-xs text-slate-500 font-semibold">Total Machines</p>
              <p className="text-2xl font-extrabold text-navy-900">
                {maintReport.summary.total_machines}
              </p>
            </div>
            <div className="card p-4">
              <p className="text-xs text-slate-500 font-semibold">Critical Machines</p>
              <p className="text-2xl font-extrabold text-rose-600">
                {maintReport.summary.critical_machines}
              </p>
            </div>
            <div className="card p-4">
              <p className="text-xs text-slate-500 font-semibold">Total Downtime</p>
              <p className="text-2xl font-extrabold text-amber-600">
                {maintReport.summary.total_downtime_hours} hrs
              </p>
            </div>
            <div className="card p-4">
              <p className="text-xs text-slate-500 font-semibold">Maintenance Spend</p>
              <p className="text-2xl font-extrabold text-navy-900">
                ${maintReport.summary.total_maintenance_cost.toLocaleString()}
              </p>
            </div>
          </div>

          <div className="card overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full text-left border-collapse text-sm">
                <thead className="bg-slate-50 border-b border-slate-200 text-xs font-bold uppercase text-slate-600">
                  <tr>
                    <th className="px-4 py-3">Machine</th>
                    <th className="px-4 py-3">Department</th>
                    <th className="px-4 py-3">Operating Hrs</th>
                    <th className="px-4 py-3">Priority</th>
                    <th className="px-4 py-3">Score</th>
                    <th className="px-4 py-3">Explanation</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {maintReport.machines.map((m) => (
                    <tr key={m.id}>
                      <td className="px-4 py-3 font-semibold text-navy-900">
                        {m.machine_code} — {m.name}
                      </td>
                      <td className="px-4 py-3 text-slate-600">{m.department}</td>
                      <td className="px-4 py-3">{m.operating_hours}</td>
                      <td className="px-4 py-3">
                        <StatusBadge value={m.calculated_priority} />
                      </td>
                      <td className="px-4 py-3 font-bold">{m.priority_score}</td>
                      <td className="px-4 py-3 text-xs text-slate-600 max-w-md">
                        {m.priority_explanation}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}
    </Layout>
  );
}
