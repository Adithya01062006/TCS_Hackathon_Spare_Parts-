import React, { useEffect, useState } from "react";
import { Sparkles, RefreshCw, Check, X, Eye } from "lucide-react";
import Layout from "../components/Layout";
import StatusBadge from "../components/StatusBadge";
import { aiApi } from "../services/api";
import { useToast } from "../components/ToastContext";

const TYPE_LABELS = {
  REORDER_PART: "Reorder Spare Part",
  MONITOR_STOCK: "Monitor Low Stock",
  SCHEDULE_MAINTENANCE: "Schedule Maintenance",
  IMMEDIATE_ATTENTION: "Immediate Attention",
  AVOID_OVERSTOCK: "Avoid Overstock Purchase",
};

export default function RecommendationsPage() {
  const { showToast } = useToast();
  const [recommendations, setRecommendations] = useState([]);
  const [statusFilter, setStatusFilter] = useState("Active");
  const [typeFilter, setTypeFilter] = useState("all");
  const [generating, setGenerating] = useState(false);

  const loadRecommendations = async () => {
    try {
      const res = await aiApi.listRecommendations({
        status: statusFilter,
        type: typeFilter,
      });
      setRecommendations(res.data.recommendations || []);
    } catch (err) {
      showToast(
        err.response?.data?.error || "Failed to load AI recommendations.",
        "error"
      );
    }
  };

  useEffect(() => {
    loadRecommendations();
  }, [statusFilter, typeFilter]);

  const handleGenerate = async () => {
    setGenerating(true);
    try {
      await aiApi.generateRecommendations();
      showToast("AI recommendations regenerated from live database & ML outputs.", "success");
      loadRecommendations();
    } catch (err) {
      showToast("Failed to regenerate recommendations.", "error");
    } finally {
      setGenerating(false);
    }
  };

  const handleStatusChange = async (id, nextStatus) => {
    try {
      await aiApi.updateRecommendationStatus(id, nextStatus);
      showToast(`Recommendation marked ${nextStatus}.`, "success");
      loadRecommendations();
    } catch (err) {
      showToast("Failed to update status.", "error");
    }
  };

  return (
    <Layout
      title="AI Recommendations & Decision Advisor"
      subtitle="Actionable inventory replenishment, overstock prevention, and maintenance scheduling guidance"
    >
      <div className="card p-4 mb-6 flex flex-wrap items-center justify-between gap-4">
        <div className="flex flex-wrap items-center gap-3">
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="input-field w-auto"
          >
            <option value="Active">Active</option>
            <option value="Acknowledged">Acknowledged</option>
            <option value="Resolved">Resolved</option>
            <option value="Dismissed">Dismissed</option>
            <option value="all">All Statuses</option>
          </select>

          <select
            value={typeFilter}
            onChange={(e) => setTypeFilter(e.target.value)}
            className="input-field w-auto"
          >
            <option value="all">All Recommendation Types</option>
            {Object.entries(TYPE_LABELS).map(([key, label]) => (
              <option key={key} value={key}>
                {label}
              </option>
            ))}
          </select>
        </div>

        <button
          onClick={handleGenerate}
          disabled={generating}
          className="btn-primary"
        >
          <Sparkles className="w-4 h-4" />
          {generating ? "Analyzing..." : "Run AI Analysis & Refresh"}
        </button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        {recommendations.map((rec) => (
          <div key={rec.id} className="card p-5 flex flex-col justify-between">
            <div>
              <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
                <span className="text-[11px] font-bold uppercase tracking-wider text-blue-700 bg-blue-50 px-2.5 py-0.5 rounded-md">
                  {TYPE_LABELS[rec.recommendation_type] || rec.recommendation_type}
                </span>
                <div className="flex items-center gap-2">
                  <StatusBadge value={rec.severity} />
                  <StatusBadge value={rec.status} />
                </div>
              </div>

              <h3 className="text-base font-bold text-navy-900 mb-1.5">
                {rec.title}
              </h3>
              <p className="text-sm text-slate-700 mb-2">{rec.description}</p>
              <p className="text-xs text-slate-500 bg-slate-50 p-3 rounded-lg border border-slate-200 mb-3">
                <strong>Rationale:</strong> {rec.rationale}
              </p>

              {rec.suggested_action && (
                <p className="text-xs font-semibold text-navy-800 mb-2">
                  Suggested Action: {rec.suggested_action}
                </p>
              )}
            </div>

            <div className="pt-3 border-t border-slate-100 flex flex-wrap items-center justify-between gap-2">
              <span className="text-xs text-slate-500">
                Est. Cost Impact:{" "}
                <strong className="text-navy-900">
                  {rec.estimated_cost_impact < 0
                    ? `Saves $${Math.abs(rec.estimated_cost_impact).toLocaleString()}`
                    : `$${rec.estimated_cost_impact.toLocaleString()}`}
                </strong>
              </span>

              <div className="flex items-center gap-1.5">
                {rec.status === "Active" && (
                  <button
                    onClick={() => handleStatusChange(rec.id, "Acknowledged")}
                    className="btn-secondary text-xs px-2.5 py-1"
                  >
                    <Eye className="w-3.5 h-3.5" /> Acknowledge
                  </button>
                )}
                {rec.status !== "Resolved" && (
                  <button
                    onClick={() => handleStatusChange(rec.id, "Resolved")}
                    className="btn-accent text-xs px-2.5 py-1"
                  >
                    <Check className="w-3.5 h-3.5" /> Resolve
                  </button>
                )}
                {rec.status !== "Dismissed" && (
                  <button
                    onClick={() => handleStatusChange(rec.id, "Dismissed")}
                    className="p-1.5 text-slate-400 hover:text-rose-600 rounded-lg hover:bg-rose-50"
                    title="Dismiss"
                  >
                    <X className="w-4 h-4" />
                  </button>
                )}
              </div>
            </div>
          </div>
        ))}

        {recommendations.length === 0 && (
          <div className="card p-10 col-span-full text-center text-slate-500">
            No recommendations found for the selected filter. Click{" "}
            <strong>Run AI Analysis &amp; Refresh</strong> to evaluate current state.
          </div>
        )}
      </div>
    </Layout>
  );
}
