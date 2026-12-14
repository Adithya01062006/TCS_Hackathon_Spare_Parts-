import React, { useEffect, useState } from "react";
import { Check, X, Truck, PackagePlus } from "lucide-react";
import Layout from "../components/Layout";
import StatusBadge from "../components/StatusBadge";
import { purchaseRequestsApi } from "../services/api";
import { useAuth } from "../components/AuthContext";
import { useToast } from "../components/ToastContext";

export default function PurchaseRequestsPage() {
  const { user } = useAuth();
  const { showToast } = useToast();
  const [requests, setRequests] = useState([]);
  const [statusFilter, setStatusFilter] = useState("all");

  const isAdmin = user?.role === "admin";
  const isInventoryManager = user?.role === "inventory_manager";

  const loadRequests = async () => {
    try {
      const res = await purchaseRequestsApi.list({ status: statusFilter });
      setRequests(res.data.purchase_requests || []);
    } catch (err) {
      showToast(
        err.response?.data?.error || "Failed to load purchase requests.",
        "error"
      );
    }
  };

  useEffect(() => {
    loadRequests();
  }, [statusFilter]);

  const handleApprove = async (pr) => {
    try {
      await purchaseRequestsApi.approve(pr.id, {
        admin_notes: "Approved by Admin",
      });
      showToast(`${pr.request_number} approved.`, "success");
      loadRequests();
    } catch (err) {
      showToast(err.response?.data?.error || "Approval failed.", "error");
    }
  };

  const handleReject = async (pr) => {
    try {
      await purchaseRequestsApi.reject(pr.id, {
        notes: `Rejected by ${user?.full_name}`,
      });
      showToast(`${pr.request_number} rejected.`, "warning");
      loadRequests();
    } catch (err) {
      showToast(err.response?.data?.error || "Rejection failed.", "error");
    }
  };

  const handleProcess = async (pr, action) => {
    try {
      const res = await purchaseRequestsApi.process(pr.id, {
        action,
        inventory_notes:
          action === "Ordered"
            ? "Purchase order placed with supplier."
            : "Parts received and added to warehouse inventory.",
      });
      showToast(res.data.message, "success");
      loadRequests();
    } catch (err) {
      showToast(err.response?.data?.error || "Processing failed.", "error");
    }
  };

  return (
    <Layout
      title="Spare Parts Purchase Requests"
      subtitle={
        isAdmin
          ? "Review and approve spare parts purchase requests submitted by Engineers"
          : "Receive, order, and update spare parts stock after purchase"
      }
    >
      <div className="card p-4 mb-6 flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <label className="text-xs font-bold uppercase text-slate-600">
            Status Filter
          </label>
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="input-field w-auto"
          >
            <option value="all">All Requests</option>
            <option value="Pending">Pending</option>
            <option value="Approved">Approved</option>
            <option value="Ordered">Ordered</option>
            <option value="Fulfilled">Fulfilled</option>
            <option value="Rejected">Rejected</option>
          </select>
        </div>
        <span className="text-xs text-slate-500">
          Showing {requests.length} purchase request(s)
        </span>
      </div>

      <div className="card overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse text-sm">
            <thead className="bg-slate-50 border-b border-slate-200 text-xs font-bold uppercase text-slate-600">
              <tr>
                <th className="px-4 py-3.5">Request #</th>
                <th className="px-4 py-3.5">Spare Part &amp; Machine</th>
                <th className="px-4 py-3.5">Qty / Est. Cost</th>
                <th className="px-4 py-3.5">Reason</th>
                <th className="px-4 py-3.5">Urgency</th>
                <th className="px-4 py-3.5">Status</th>
                <th className="px-4 py-3.5 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {requests.map((pr) => (
                <tr key={pr.id} className="hover:bg-slate-50">
                  <td className="px-4 py-3.5">
                    <p className="font-mono text-xs font-bold text-navy-900">
                      {pr.request_number}
                    </p>
                    <p className="text-[11px] text-slate-500">
                      By {pr.requested_by_name}
                    </p>
                  </td>
                  <td className="px-4 py-3.5">
                    <p className="font-semibold text-navy-900">{pr.part_name}</p>
                    <p className="text-xs text-slate-500">
                      {pr.part_number} • In Stock: {pr.current_stock}
                      {pr.machine_code ? ` • Machine: ${pr.machine_code}` : ""}
                    </p>
                  </td>
                  <td className="px-4 py-3.5">
                    <p className="font-bold text-navy-900">
                      {pr.requested_quantity} {pr.unit_of_measure}
                    </p>
                    <p className="text-xs text-slate-500">
                      ${pr.estimated_cost.toLocaleString()}
                    </p>
                  </td>
                  <td className="px-4 py-3.5 text-xs text-slate-600 max-w-xs">
                    {pr.reason}
                  </td>
                  <td className="px-4 py-3.5">
                    <StatusBadge value={pr.urgency} />
                  </td>
                  <td className="px-4 py-3.5">
                    <StatusBadge value={pr.status} />
                  </td>
                  <td className="px-4 py-3.5 text-right space-x-1.5 whitespace-nowrap">
                    {isAdmin && pr.status === "Pending" && (
                      <>
                        <button
                          onClick={() => handleApprove(pr)}
                          className="btn-accent text-xs px-2.5 py-1.5"
                        >
                          <Check className="w-3.5 h-3.5" /> Approve
                        </button>
                        <button
                          onClick={() => handleReject(pr)}
                          className="btn-secondary text-xs px-2.5 py-1.5 text-rose-600"
                        >
                          <X className="w-3.5 h-3.5" /> Reject
                        </button>
                      </>
                    )}

                    {(isInventoryManager || isAdmin) &&
                      (pr.status === "Approved" || pr.status === "Pending") && (
                        <button
                          onClick={() => handleProcess(pr, "Ordered")}
                          className="btn-secondary text-xs px-2.5 py-1.5"
                        >
                          <Truck className="w-3.5 h-3.5" /> Mark Ordered
                        </button>
                      )}

                    {(isInventoryManager || isAdmin) &&
                      (pr.status === "Ordered" || pr.status === "Approved") && (
                        <button
                          onClick={() => handleProcess(pr, "Fulfilled")}
                          className="btn-primary text-xs px-2.5 py-1.5"
                        >
                          <PackagePlus className="w-3.5 h-3.5" /> Receive &amp; Add Stock
                        </button>
                      )}
                  </td>
                </tr>
              ))}
              {requests.length === 0 && (
                <tr>
                  <td colSpan={7} className="px-4 py-8 text-center text-slate-500">
                    No purchase requests found.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </Layout>
  );
}
