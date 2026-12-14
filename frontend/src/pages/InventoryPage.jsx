import React, { useEffect, useState } from "react";
import {
  Plus,
  Search,
  ArrowUpDown,
  Pencil,
  Trash2,
  PackageCheck,
  History,
} from "lucide-react";
import Layout from "../components/Layout";
import Modal from "../components/Modal";
import StatusBadge from "../components/StatusBadge";
import { inventoryApi, machinesApi } from "../services/api";
import { useAuth } from "../components/AuthContext";
import { useToast } from "../components/ToastContext";

const INITIAL_PART_FORM = {
  part_number: "",
  name: "",
  category: "Bearings",
  unit_of_measure: "pcs",
  current_stock: 0,
  minimum_stock: 10,
  reorder_point: 15,
  maximum_stock: 100,
  unit_cost: 0,
  lead_time_days: 7,
  supplier_name: "",
  warehouse_location: "",
  compatible_machine_type: "",
  description: "",
};

export default function InventoryPage() {
  const { user } = useAuth();
  const canManageInventory = user?.role === "inventory_manager";
  const { showToast } = useToast();
  const [tab, setTab] = useState("parts");
  const [parts, setParts] = useState([]);
  const [categories, setCategories] = useState([]);
  const [transactions, setTransactions] = useState([]);
  const [machines, setMachines] = useState([]);
  const [loading, setLoading] = useState(true);

  const [search, setSearch] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("all");
  const [statusFilter, setStatusFilter] = useState("all");

  const [partModalOpen, setPartModalOpen] = useState(false);
  const [editingPart, setEditingPart] = useState(null);
  const [partForm, setPartForm] = useState(INITIAL_PART_FORM);

  const [stockModalPart, setStockModalPart] = useState(null);
  const [stockForm, setStockForm] = useState({
    transaction_type: "IN",
    quantity: 10,
    machine_id: "",
    reference_number: "",
    notes: "",
  });

  const loadData = async () => {
    setLoading(true);
    try {
      const [partsRes, txRes, mchRes] = await Promise.all([
        inventoryApi.listParts({
          search,
          category: categoryFilter,
          status: statusFilter,
        }),
        inventoryApi.listTransactions({ limit: 80 }),
        machinesApi.list({}),
      ]);
      setParts(partsRes.data.parts);
      setCategories(partsRes.data.categories || []);
      setTransactions(txRes.data.transactions || []);
      setMachines(mchRes.data.machines || []);
    } catch (err) {
      showToast(err.response?.data?.error || "Failed to load inventory.", "error");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [categoryFilter, statusFilter]);

  const handleSearchSubmit = (e) => {
    e.preventDefault();
    loadData();
  };

  const openCreateModal = () => {
    setEditingPart(null);
    setPartForm(INITIAL_PART_FORM);
    setPartModalOpen(true);
  };

  const openEditModal = (part) => {
    setEditingPart(part);
    setPartForm({
      part_number: part.part_number,
      name: part.name,
      category: part.category,
      unit_of_measure: part.unit_of_measure,
      current_stock: part.current_stock,
      minimum_stock: part.minimum_stock,
      reorder_point: part.reorder_point,
      maximum_stock: part.maximum_stock,
      unit_cost: part.unit_cost,
      lead_time_days: part.lead_time_days,
      supplier_name: part.supplier_name || "",
      warehouse_location: part.warehouse_location || "",
      compatible_machine_type: part.compatible_machine_type || "",
      description: part.description || "",
    });
    setPartModalOpen(true);
  };

  const handleSavePart = async (e) => {
    e.preventDefault();
    try {
      if (editingPart) {
        await inventoryApi.updatePart(editingPart.id, partForm);
        showToast("Spare part updated successfully.", "success");
      } else {
        await inventoryApi.createPart(partForm);
        showToast("Spare part added to inventory.", "success");
      }
      setPartModalOpen(false);
      loadData();
    } catch (err) {
      showToast(err.response?.data?.error || "Failed to save spare part.", "error");
    }
  };

  const handleDeletePart = async (part) => {
    if (!window.confirm(`Delete spare part ${part.part_number} (${part.name})?`)) {
      return;
    }
    try {
      await inventoryApi.deletePart(part.id);
      showToast(`Deleted ${part.part_number}.`, "success");
      loadData();
    } catch (err) {
      showToast(err.response?.data?.error || "Delete failed.", "error");
    }
  };

  const handleStockAdjust = async (e) => {
    e.preventDefault();
    try {
      await inventoryApi.adjustStock(stockModalPart.id, {
        ...stockForm,
        quantity: Number(stockForm.quantity),
        machine_id: stockForm.machine_id ? Number(stockForm.machine_id) : null,
      });
      showToast("Stock level updated and transaction logged.", "success");
      setStockModalPart(null);
      loadData();
    } catch (err) {
      showToast(err.response?.data?.error || "Stock adjustment failed.", "error");
    }
  };

  return (
    <Layout
      title="Spare Parts Inventory Management"
      subtitle="Search parts, monitor reorder thresholds, and log stock receipts or machine issues"
    >
      {/* Top Tabs & Action */}
      <div className="flex flex-wrap items-center justify-between gap-4 mb-6">
        <div className="flex bg-white border border-slate-200 rounded-xl p-1">
          <button
            onClick={() => setTab("parts")}
            className={`px-4 py-2 text-sm font-semibold rounded-lg flex items-center gap-2 ${
              tab === "parts"
                ? "bg-navy-800 text-white"
                : "text-slate-600 hover:text-navy-900"
            }`}
          >
            <PackageCheck className="w-4 h-4" /> Spare Parts ({parts.length})
          </button>
          <button
            onClick={() => setTab("transactions")}
            className={`px-4 py-2 text-sm font-semibold rounded-lg flex items-center gap-2 ${
              tab === "transactions"
                ? "bg-navy-800 text-white"
                : "text-slate-600 hover:text-navy-900"
            }`}
          >
            <History className="w-4 h-4" /> Transaction Log ({transactions.length})
          </button>
        </div>

        {canManageInventory && (
          <button onClick={openCreateModal} className="btn-primary">
            <Plus className="w-4 h-4" /> Add Spare Part
          </button>
        )}
      </div>

      {tab === "parts" ? (
        <>
          {/* Filter Bar */}
          <form
            onSubmit={handleSearchSubmit}
            className="card p-4 mb-6 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3"
          >
            <div className="relative">
              <Search className="w-4 h-4 text-slate-400 absolute left-3 top-3" />
              <input
                type="text"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search part #, name, supplier..."
                className="input-field pl-9"
              />
            </div>
            <select
              value={categoryFilter}
              onChange={(e) => setCategoryFilter(e.target.value)}
              className="input-field"
            >
              <option value="all">All Categories</option>
              {categories.map((cat) => (
                <option key={cat} value={cat}>
                  {cat}
                </option>
              ))}
            </select>
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="input-field"
            >
              <option value="all">All Stock Statuses</option>
              <option value="low">Low &amp; Critical Only</option>
              <option value="Critical Low">Critical Low</option>
              <option value="Out of Stock">Out of Stock</option>
              <option value="Low Stock">Low Stock</option>
              <option value="Adequate">Adequate</option>
              <option value="Overstocked">Overstocked</option>
            </select>
            <button type="submit" className="btn-accent">
              Apply Search
            </button>
          </form>

          {/* Inventory Table */}
          <div className="card overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full text-left border-collapse">
                <thead className="bg-slate-50 border-b border-slate-200 text-xs font-bold uppercase tracking-wider text-slate-600">
                  <tr>
                    <th className="px-4 py-3.5">Part #</th>
                    <th className="px-4 py-3.5">Name &amp; Supplier</th>
                    <th className="px-4 py-3.5">Category</th>
                    <th className="px-4 py-3.5">Stock / Thresholds</th>
                    <th className="px-4 py-3.5">Unit Cost</th>
                    <th className="px-4 py-3.5">Status</th>
                    <th className="px-4 py-3.5 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 text-sm">
                  {parts.map((part) => (
                    <tr key={part.id} className="hover:bg-slate-50">
                      <td className="px-4 py-3.5 font-mono text-xs font-bold text-navy-900">
                        {part.part_number}
                      </td>
                      <td className="px-4 py-3.5">
                        <p className="font-semibold text-slate-900">{part.name}</p>
                        <p className="text-xs text-slate-500">
                          {part.supplier_name || "No supplier"} • {part.warehouse_location || "Main Store"}
                        </p>
                      </td>
                      <td className="px-4 py-3.5 text-slate-600">{part.category}</td>
                      <td className="px-4 py-3.5">
                        <p className="font-bold text-navy-900">
                          {part.current_stock} {part.unit_of_measure}
                        </p>
                        <p className="text-xs text-slate-500">
                          Min {part.minimum_stock} • Reorder {part.reorder_point} • Max {part.maximum_stock}
                        </p>
                      </td>
                      <td className="px-4 py-3.5 font-medium text-slate-700">
                        ${part.unit_cost.toFixed(2)}
                      </td>
                      <td className="px-4 py-3.5">
                        <StatusBadge value={part.stock_status} />
                      </td>
                      <td className="px-4 py-3.5 text-right space-x-1 whitespace-nowrap">
                        {canManageInventory ? (
                          <>
                            <button
                              onClick={() => {
                                setStockModalPart(part);
                                setStockForm({
                                  transaction_type: "IN",
                                  quantity: 10,
                                  machine_id: "",
                                  reference_number: "",
                                  notes: "",
                                });
                              }}
                              className="btn-secondary text-xs px-2.5 py-1.5"
                              title="Adjust Stock"
                            >
                              <ArrowUpDown className="w-3.5 h-3.5" /> Stock
                            </button>
                            <button
                              onClick={() => openEditModal(part)}
                              className="p-1.5 text-slate-500 hover:text-blue-600 rounded-lg hover:bg-blue-50"
                              title="Edit Part"
                            >
                              <Pencil className="w-4 h-4" />
                            </button>
                            <button
                              onClick={() => handleDeletePart(part)}
                              className="p-1.5 text-slate-500 hover:text-rose-600 rounded-lg hover:bg-rose-50"
                              title="Delete Part"
                            >
                              <Trash2 className="w-4 h-4" />
                            </button>
                          </>
                        ) : (
                          <span className="text-xs text-slate-400">Read Only</span>
                        )}
                      </td>
                    </tr>
                  ))}
                  {!loading && parts.length === 0 && (
                    <tr>
                      <td colSpan={7} className="px-4 py-10 text-center text-slate-500">
                        No spare parts matched your filters.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </>
      ) : (
        <div className="card overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead className="bg-slate-50 border-b border-slate-200 text-xs font-bold uppercase tracking-wider text-slate-600">
                <tr>
                  <th className="px-4 py-3.5">Date</th>
                  <th className="px-4 py-3.5">Part</th>
                  <th className="px-4 py-3.5">Type</th>
                  <th className="px-4 py-3.5">Qty</th>
                  <th className="px-4 py-3.5">Stock Change</th>
                  <th className="px-4 py-3.5">Machine / Ref</th>
                  <th className="px-4 py-3.5">Notes</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 text-sm">
                {transactions.map((tx) => (
                  <tr key={tx.id} className="hover:bg-slate-50">
                    <td className="px-4 py-3 text-xs text-slate-500 whitespace-nowrap">
                      {tx.transaction_date
                        ? new Date(tx.transaction_date).toLocaleString()
                        : ""}
                    </td>
                    <td className="px-4 py-3">
                      <p className="font-semibold text-navy-900">{tx.part_name}</p>
                      <p className="text-xs text-slate-500">{tx.part_number}</p>
                    </td>
                    <td className="px-4 py-3">
                      <StatusBadge
                        value={
                          tx.transaction_type === "IN"
                            ? "Adequate"
                            : tx.transaction_type === "OUT"
                            ? "High"
                            : "Medium"
                        }
                      />
                      <span className="ml-1.5 text-xs font-bold">{tx.transaction_type}</span>
                    </td>
                    <td className="px-4 py-3 font-bold">{tx.quantity}</td>
                    <td className="px-4 py-3 text-xs text-slate-600">
                      {tx.previous_stock} → <strong>{tx.new_stock}</strong>
                    </td>
                    <td className="px-4 py-3 text-xs text-slate-600">
                      {tx.machine_code || tx.reference_number || "—"}
                    </td>
                    <td className="px-4 py-3 text-xs text-slate-500">{tx.notes || "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Add / Edit Part Modal */}
      <Modal
        isOpen={partModalOpen}
        onClose={() => setPartModalOpen(false)}
        title={editingPart ? `Edit ${editingPart.part_number}` : "Add New Spare Part"}
        maxWidth="max-w-2xl"
      >
        <form onSubmit={handleSavePart} className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="label-text">Part Number *</label>
              <input
                type="text"
                required
                value={partForm.part_number}
                onChange={(e) => setPartForm({ ...partForm, part_number: e.target.value })}
                className="input-field"
                placeholder="SP-9001"
              />
            </div>
            <div>
              <label className="label-text">Part Name *</label>
              <input
                type="text"
                required
                value={partForm.name}
                onChange={(e) => setPartForm({ ...partForm, name: e.target.value })}
                className="input-field"
              />
            </div>
            <div>
              <label className="label-text">Category *</label>
              <input
                type="text"
                required
                value={partForm.category}
                onChange={(e) => setPartForm({ ...partForm, category: e.target.value })}
                className="input-field"
              />
            </div>
            <div>
              <label className="label-text">Unit of Measure</label>
              <input
                type="text"
                value={partForm.unit_of_measure}
                onChange={(e) => setPartForm({ ...partForm, unit_of_measure: e.target.value })}
                className="input-field"
              />
            </div>
            {!editingPart && (
              <div>
                <label className="label-text">Initial Stock</label>
                <input
                  type="number"
                  min={0}
                  value={partForm.current_stock}
                  onChange={(e) => setPartForm({ ...partForm, current_stock: Number(e.target.value) })}
                  className="input-field"
                />
              </div>
            )}
            <div>
              <label className="label-text">Minimum Stock</label>
              <input
                type="number"
                min={0}
                value={partForm.minimum_stock}
                onChange={(e) => setPartForm({ ...partForm, minimum_stock: Number(e.target.value) })}
                className="input-field"
              />
            </div>
            <div>
              <label className="label-text">Reorder Point</label>
              <input
                type="number"
                min={0}
                value={partForm.reorder_point}
                onChange={(e) => setPartForm({ ...partForm, reorder_point: Number(e.target.value) })}
                className="input-field"
              />
            </div>
            <div>
              <label className="label-text">Maximum Stock</label>
              <input
                type="number"
                min={0}
                value={partForm.maximum_stock}
                onChange={(e) => setPartForm({ ...partForm, maximum_stock: Number(e.target.value) })}
                className="input-field"
              />
            </div>
            <div>
              <label className="label-text">Unit Cost ($)</label>
              <input
                type="number"
                step="0.01"
                min={0}
                value={partForm.unit_cost}
                onChange={(e) => setPartForm({ ...partForm, unit_cost: Number(e.target.value) })}
                className="input-field"
              />
            </div>
            <div>
              <label className="label-text">Lead Time (Days)</label>
              <input
                type="number"
                min={1}
                value={partForm.lead_time_days}
                onChange={(e) => setPartForm({ ...partForm, lead_time_days: Number(e.target.value) })}
                className="input-field"
              />
            </div>
            <div>
              <label className="label-text">Supplier Name</label>
              <input
                type="text"
                value={partForm.supplier_name}
                onChange={(e) => setPartForm({ ...partForm, supplier_name: e.target.value })}
                className="input-field"
              />
            </div>
            <div>
              <label className="label-text">Warehouse Location</label>
              <input
                type="text"
                value={partForm.warehouse_location}
                onChange={(e) => setPartForm({ ...partForm, warehouse_location: e.target.value })}
                className="input-field"
              />
            </div>
          </div>
          <div>
            <label className="label-text">Compatible Machine Type</label>
            <input
              type="text"
              value={partForm.compatible_machine_type}
              onChange={(e) =>
                setPartForm({ ...partForm, compatible_machine_type: e.target.value })
              }
              className="input-field"
            />
          </div>
          <div className="flex justify-end gap-3 pt-2">
            <button
              type="button"
              onClick={() => setPartModalOpen(false)}
              className="btn-secondary"
            >
              Cancel
            </button>
            <button type="submit" className="btn-primary">
              {editingPart ? "Save Changes" : "Add Spare Part"}
            </button>
          </div>
        </form>
      </Modal>

      {/* Adjust Stock Modal */}
      <Modal
        isOpen={Boolean(stockModalPart)}
        onClose={() => setStockModalPart(null)}
        title={`Adjust Stock: ${stockModalPart?.part_number || ""}`}
      >
        <form onSubmit={handleStockAdjust} className="space-y-4">
          <div className="p-3 rounded-lg bg-slate-50 border border-slate-200 text-sm">
            <p className="font-semibold text-navy-900">{stockModalPart?.name}</p>
            <p className="text-slate-600">
              Current Stock:{" "}
              <strong>
                {stockModalPart?.current_stock} {stockModalPart?.unit_of_measure}
              </strong>
            </p>
          </div>
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="label-text">Transaction Type</label>
              <select
                value={stockForm.transaction_type}
                onChange={(e) =>
                  setStockForm({ ...stockForm, transaction_type: e.target.value })
                }
                className="input-field"
              >
                <option value="IN">Stock IN (Receipt)</option>
                <option value="OUT">Stock OUT (Issue)</option>
                <option value="ADJUSTMENT">ADJUSTMENT (Set Exact Count)</option>
              </select>
            </div>
            <div>
              <label className="label-text">
                {stockForm.transaction_type === "ADJUSTMENT" ? "New Exact Stock" : "Quantity"}
              </label>
              <input
                type="number"
                min={1}
                required
                value={stockForm.quantity}
                onChange={(e) => setStockForm({ ...stockForm, quantity: e.target.value })}
                className="input-field"
              />
            </div>
          </div>
          {stockForm.transaction_type === "OUT" && (
            <div>
              <label className="label-text">Issued to Machine (Optional)</label>
              <select
                value={stockForm.machine_id}
                onChange={(e) => setStockForm({ ...stockForm, machine_id: e.target.value })}
                className="input-field"
              >
                <option value="">-- General / No specific machine --</option>
                {machines.map((m) => (
                  <option key={m.id} value={m.id}>
                    {m.machine_code} - {m.name}
                  </option>
                ))}
              </select>
            </div>
          )}
          <div>
            <label className="label-text">Reference / PO / Work Order #</label>
            <input
              type="text"
              value={stockForm.reference_number}
              onChange={(e) =>
                setStockForm({ ...stockForm, reference_number: e.target.value })
              }
              className="input-field"
              placeholder="PO-2026-041"
            />
          </div>
          <div>
            <label className="label-text">Notes</label>
            <input
              type="text"
              value={stockForm.notes}
              onChange={(e) => setStockForm({ ...stockForm, notes: e.target.value })}
              className="input-field"
            />
          </div>
          <div className="flex justify-end gap-3 pt-2">
            <button
              type="button"
              onClick={() => setStockModalPart(null)}
              className="btn-secondary"
            >
              Cancel
            </button>
            <button type="submit" className="btn-primary">
              Confirm Transaction
            </button>
          </div>
        </form>
      </Modal>
    </Layout>
  );
}
