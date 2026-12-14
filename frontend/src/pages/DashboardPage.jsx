import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  Cpu,
  Package,
  AlertTriangle,
  Wrench,
  TrendingUp,
  ShoppingCart,
  Users,
  Bell,
} from "lucide-react";
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  PieChart,
  Pie,
  Cell,
  Legend,
} from "recharts";
import Layout from "../components/Layout";
import StatusBadge from "../components/StatusBadge";
import { useAuth } from "../components/AuthContext";
import { dashboardApi } from "../services/api";
import { useToast } from "../components/ToastContext";

const PRIORITY_COLORS = {
  Critical: "#e11d48",
  High: "#d97706",
  Medium: "#2563eb",
  Low: "#10b981",
};

export default function DashboardPage() {
  const { user } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    dashboardApi
      .getSummary()
      .then((res) => setData(res.data))
      .catch((err) =>
        showToast(err.response?.data?.error || "Failed to load dashboard.", "error")
      )
      .finally(() => setLoading(false));
  }, []);

  const role = user?.role;
  const kpis = data?.kpis || {};
  const charts = data?.charts || {};

  const cardsByRole = {
    admin: [
      {
        label: "Pending Approvals",
        value: kpis.pending_purchase_requests ?? 0,
        sub: "Purchase requests awaiting approval",
        icon: ShoppingCart,
        color: "bg-amber-500 text-white",
        to: "/purchase-requests",
      },
      {
        label: "Low-Stock Parts",
        value: kpis.low_stock_items_count ?? 0,
        sub: `Out of ${kpis.total_spare_parts ?? 0} spare parts`,
        icon: Package,
        color: "bg-blue-600 text-white",
        to: "/inventory",
      },
      {
        label: "Critical Machines",
        value: kpis.critical_machines ?? 0,
        sub: `${kpis.total_machines ?? 0} total machines`,
        icon: Cpu,
        color: "bg-rose-600 text-white",
        to: "/machines",
      },
      {
        label: "Pending Maintenance",
        value: kpis.pending_maintenance_count ?? 0,
        sub: `${kpis.total_users ?? 0} active system users`,
        icon: Users,
        color: "bg-navy-800 text-white",
        to: "/users",
      },
    ],
    engineer: [
      {
        label: "Total Machines",
        value: kpis.total_machines ?? 0,
        sub: `${kpis.critical_machines ?? 0} critical priority`,
        icon: Cpu,
        color: "bg-navy-800 text-white",
        to: "/machines",
      },
      {
        label: "Pending Maintenance",
        value: kpis.pending_maintenance_count ?? 0,
        sub: "Scheduled, active, or overdue",
        icon: Wrench,
        color: "bg-rose-600 text-white",
        to: "/maintenance",
      },
      {
        label: "30-Day Demand Forecast",
        value: Math.round(kpis.predicted_demand_30d || 0),
        sub: `7d: ${Math.round(kpis.predicted_demand_7d || 0)} • 90d: ${Math.round(
          kpis.predicted_demand_90d || 0
        )}`,
        icon: TrendingUp,
        color: "bg-blue-600 text-white",
        to: "/demand-prediction",
      },
      {
        label: "My Purchase Requests",
        value: kpis.total_purchase_requests ?? 0,
        sub: `${kpis.pending_purchase_requests ?? 0} pending • ${
          kpis.approved_purchase_requests ?? 0
        } approved`,
        icon: ShoppingCart,
        color: "bg-emerald-600 text-white",
        to: "/demand-prediction",
      },
    ],
    inventory_manager: [
      {
        label: "Total Spare Parts",
        value: kpis.total_spare_parts ?? 0,
        sub: `${kpis.available_inventory_units ?? 0} units on hand`,
        icon: Package,
        color: "bg-navy-800 text-white",
        to: "/inventory",
      },
      {
        label: "Low-Stock Alerts",
        value: kpis.low_stock_items_count ?? 0,
        sub: "At or below reorder threshold",
        icon: AlertTriangle,
        color: "bg-rose-600 text-white",
        to: "/inventory",
      },
      {
        label: "Requests to Process",
        value:
          (kpis.pending_purchase_requests || 0) +
          (kpis.approved_purchase_requests || 0),
        sub: `${kpis.approved_purchase_requests ?? 0} approved • ${
          kpis.pending_purchase_requests ?? 0
        } pending`,
        icon: ShoppingCart,
        color: "bg-blue-600 text-white",
        to: "/purchase-requests",
      },
      {
        label: "Orders In Transit",
        value: kpis.ordered_purchase_requests ?? 0,
        sub: "Awaiting stock arrival",
        icon: Package,
        color: "bg-indigo-600 text-white",
        to: "/purchase-requests",
      },
    ],
  };

  const kpiCards = cardsByRole[role] || cardsByRole.engineer;

  return (
    <Layout
      title="Dashboard"
      subtitle={
        role === "admin"
          ? "Overall operations, user roles, purchase approvals, and notifications"
          : role === "engineer"
          ? "Machine health, maintenance priorities, AI demand predictions, and part requests"
          : "Spare parts inventory levels, low-stock items, and purchase request fulfillment"
      }
    >
      {loading && !data ? (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {Array.from({ length: 4 }).map((_, idx) => (
            <div key={idx} className="card p-5 h-28 animate-pulse bg-slate-200/60" />
          ))}
        </div>
      ) : (
        <>
          {/* KPI Cards */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
            {kpiCards.map((card) => {
              const Icon = card.icon;
              return (
                <button
                  key={card.label}
                  onClick={() => navigate(card.to)}
                  className="card p-5 text-left hover:border-blue-400 hover:shadow-md transition-all"
                >
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                        {card.label}
                      </p>
                      <p className="text-2xl font-extrabold text-navy-900 mt-1">
                        {card.value}
                      </p>
                      <p className="text-xs text-slate-500 mt-1">{card.sub}</p>
                    </div>
                    <div className={`p-2.5 rounded-xl ${card.color}`}>
                      <Icon className="w-5 h-5" />
                    </div>
                  </div>
                </button>
              );
            })}
          </div>

          {/* Role-focused Chart + Notifications */}
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-6">
            {/* Chart */}
            <div className="card p-5 lg:col-span-2">
              {role === "inventory_manager" ? (
                <>
                  <h2 className="text-sm font-bold text-navy-900 mb-1">
                    Stock Units by Spare Part Category
                  </h2>
                  <p className="text-xs text-slate-500 mb-4">
                    Current inventory distribution across warehouse categories
                  </p>
                  <div className="h-64">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={charts.inventory_distribution || []}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                        <XAxis dataKey="category" tick={{ fontSize: 11 }} />
                        <YAxis tick={{ fontSize: 11 }} />
                        <Tooltip />
                        <Bar
                          dataKey="stock_units"
                          name="Available Units"
                          fill="#1e3a5f"
                          radius={[4, 4, 0, 0]}
                        />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </>
              ) : (
                <>
                  <h2 className="text-sm font-bold text-navy-900 mb-1">
                    Machine Maintenance Priority Overview
                  </h2>
                  <p className="text-xs text-slate-500 mb-4">
                    Fleet count by calculated maintenance urgency
                  </p>
                  <div className="h-64">
                    <ResponsiveContainer width="100%" height="100%">
                      <PieChart>
                        <Pie
                          data={charts.maintenance_priority || []}
                          dataKey="count"
                          nameKey="priority"
                          cx="50%"
                          cy="50%"
                          innerRadius={52}
                          outerRadius={84}
                          paddingAngle={3}
                        >
                          {(charts.maintenance_priority || []).map((entry) => (
                            <Cell
                              key={entry.priority}
                              fill={PRIORITY_COLORS[entry.priority] || "#94a3b8"}
                            />
                          ))}
                        </Pie>
                        <Tooltip />
                        <Legend />
                      </PieChart>
                    </ResponsiveContainer>
                  </div>
                </>
              )}
            </div>

            {/* Notifications */}
            <div className="card p-5">
              <div className="flex items-center gap-2 mb-4">
                <Bell className="w-4 h-4 text-blue-600" />
                <h2 className="text-sm font-bold text-navy-900">
                  Important Notifications
                </h2>
              </div>
              <div className="space-y-3">
                {(data?.notifications || []).map((n) => (
                  <div
                    key={n.id}
                    className="p-3 rounded-lg bg-slate-50 border border-slate-200"
                  >
                    <div className="flex items-center justify-between gap-2 mb-1">
                      <p className="text-xs font-bold text-navy-900 truncate">
                        {n.title}
                      </p>
                      <StatusBadge value={n.severity} />
                    </div>
                    <p className="text-xs text-slate-600 line-clamp-2">
                      {n.description}
                    </p>
                  </div>
                ))}
                {(data?.notifications || []).length === 0 && (
                  <p className="text-xs text-slate-500">No urgent notifications.</p>
                )}
              </div>
            </div>
          </div>

          {/* Bottom Table: Purchase Requests or Low Stock */}
          <div className="card overflow-hidden">
            <div className="px-5 py-4 border-b border-slate-200 flex items-center justify-between">
              <h2 className="text-sm font-bold text-navy-900">
                {role === "engineer"
                  ? "Recent Purchase Requests Sent"
                  : "Recent Spare Parts Purchase Requests"}
              </h2>
              <button
                onClick={() =>
                  navigate(
                    role === "engineer" ? "/demand-prediction" : "/purchase-requests"
                  )
                }
                className="text-xs font-semibold text-blue-600 hover:underline"
              >
                {role === "engineer" ? "Request Parts in Demand AI" : "Manage Requests"}
              </button>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-left border-collapse text-sm">
                <thead className="bg-slate-50 border-b border-slate-200 text-xs font-bold uppercase text-slate-600">
                  <tr>
                    <th className="px-4 py-3">Request #</th>
                    <th className="px-4 py-3">Spare Part</th>
                    <th className="px-4 py-3">Qty</th>
                    <th className="px-4 py-3">Urgency</th>
                    <th className="px-4 py-3">Status</th>
                    <th className="px-4 py-3">Requested By</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {(data?.purchase_requests || []).map((pr) => (
                    <tr key={pr.id} className="hover:bg-slate-50">
                      <td className="px-4 py-3 font-mono text-xs font-bold text-navy-900">
                        {pr.request_number}
                      </td>
                      <td className="px-4 py-3">
                        <p className="font-semibold text-slate-800">{pr.part_name}</p>
                        <p className="text-xs text-slate-500">{pr.part_number}</p>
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
                        {pr.requested_by_name}
                      </td>
                    </tr>
                  ))}
                  {(data?.purchase_requests || []).length === 0 && (
                    <tr>
                      <td colSpan={6} className="px-4 py-6 text-center text-slate-500">
                        No purchase requests yet.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}
    </Layout>
  );
}
