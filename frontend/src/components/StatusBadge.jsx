import React from "react";

const BADGE_STYLES = {
  Critical: "bg-rose-100 text-rose-800 border-rose-200",
  "Critical Low": "bg-rose-100 text-rose-800 border-rose-200",
  "Out of Stock": "bg-rose-100 text-rose-900 border-rose-300",
  Down: "bg-rose-100 text-rose-800 border-rose-200",
  Overdue: "bg-rose-100 text-rose-800 border-rose-200",
  Poor: "bg-orange-100 text-orange-800 border-orange-200",
  High: "bg-amber-100 text-amber-800 border-amber-200",
  "Low Stock": "bg-amber-100 text-amber-800 border-amber-200",
  "Under Maintenance": "bg-amber-100 text-amber-800 border-amber-200",
  "In Progress": "bg-blue-100 text-blue-800 border-blue-200",
  Medium: "bg-blue-100 text-blue-800 border-blue-200",
  Fair: "bg-yellow-100 text-yellow-800 border-yellow-200",
  Scheduled: "bg-indigo-100 text-indigo-800 border-indigo-200",
  Active: "bg-blue-100 text-blue-800 border-blue-200",
  Acknowledged: "bg-indigo-100 text-indigo-800 border-indigo-200",
  Overstocked: "bg-purple-100 text-purple-800 border-purple-200",
  Low: "bg-emerald-100 text-emerald-800 border-emerald-200",
  Adequate: "bg-emerald-100 text-emerald-800 border-emerald-200",
  Optimal: "bg-emerald-100 text-emerald-800 border-emerald-200",
  Good: "bg-teal-100 text-teal-800 border-teal-200",
  Running: "bg-emerald-100 text-emerald-800 border-emerald-200",
  Completed: "bg-emerald-100 text-emerald-800 border-emerald-200",
  Resolved: "bg-emerald-100 text-emerald-800 border-emerald-200",
  Idle: "bg-slate-100 text-slate-700 border-slate-200",
  Dismissed: "bg-slate-100 text-slate-600 border-slate-200",
  Cancelled: "bg-slate-100 text-slate-600 border-slate-200",
  Pending: "bg-amber-100 text-amber-800 border-amber-200",
  Approved: "bg-blue-100 text-blue-800 border-blue-200",
  Ordered: "bg-indigo-100 text-indigo-800 border-indigo-200",
  Fulfilled: "bg-emerald-100 text-emerald-800 border-emerald-200",
  Rejected: "bg-rose-100 text-rose-800 border-rose-200",
};

export default function StatusBadge({ value }) {
  const style =
    BADGE_STYLES[value] || "bg-slate-100 text-slate-700 border-slate-200";
  return (
    <span
      className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold border ${style}`}
    >
      {value}
    </span>
  );
}
