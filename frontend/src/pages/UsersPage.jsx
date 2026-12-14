import React, { useEffect, useState } from "react";
import { UserPlus } from "lucide-react";
import Layout from "../components/Layout";
import Modal from "../components/Modal";
import StatusBadge from "../components/StatusBadge";
import { usersApi } from "../services/api";
import { useAuth } from "../components/AuthContext";
import { useToast } from "../components/ToastContext";

export default function UsersPage() {
  const { user: currentUser } = useAuth();
  const { showToast } = useToast();
  const [users, setUsers] = useState([]);
  const [modalOpen, setModalOpen] = useState(false);
  const [form, setForm] = useState({
    username: "",
    full_name: "",
    email: "",
    role: "engineer",
    department: "Operations",
    password: "",
  });

  const loadUsers = async () => {
    try {
      const res = await usersApi.list();
      setUsers(res.data.users || []);
    } catch (err) {
      showToast(err.response?.data?.error || "Failed to load users.", "error");
    }
  };

  useEffect(() => {
    loadUsers();
  }, []);

  const handleRoleChange = async (u, nextRole) => {
    try {
      await usersApi.update(u.id, { role: nextRole });
      showToast(`Updated ${u.full_name}'s role to ${nextRole}.`, "success");
      loadUsers();
    } catch (err) {
      showToast(err.response?.data?.error || "Role update failed.", "error");
    }
  };

  const handleToggleActive = async (u) => {
    try {
      await usersApi.update(u.id, { is_active: !u.is_active });
      showToast(
        `${u.full_name} marked ${!u.is_active ? "Active" : "Inactive"}.`,
        "success"
      );
      loadUsers();
    } catch (err) {
      showToast(err.response?.data?.error || "Status update failed.", "error");
    }
  };

  const handleCreateUser = async (e) => {
    e.preventDefault();
    try {
      await usersApi.create(form);
      showToast("User created successfully.", "success");
      setModalOpen(false);
      setForm({
        username: "",
        full_name: "",
        email: "",
        role: "engineer",
        department: "Operations",
        password: "",
      });
      loadUsers();
    } catch (err) {
      showToast(err.response?.data?.error || "Failed to create user.", "error");
    }
  };

  return (
    <Layout
      title="User & Role Management"
      subtitle="Manage Admin, Engineer, and Inventory Manager accounts"
    >
      <div className="flex justify-end mb-5">
        <button onClick={() => setModalOpen(true)} className="btn-primary">
          <UserPlus className="w-4 h-4" /> Add User
        </button>
      </div>

      <div className="card overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse text-sm">
            <thead className="bg-slate-50 border-b border-slate-200 text-xs font-bold uppercase text-slate-600">
              <tr>
                <th className="px-4 py-3.5">User</th>
                <th className="px-4 py-3.5">Email</th>
                <th className="px-4 py-3.5">Department</th>
                <th className="px-4 py-3.5">Role</th>
                <th className="px-4 py-3.5">Status</th>
                <th className="px-4 py-3.5 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {users.map((u) => (
                <tr key={u.id} className="hover:bg-slate-50">
                  <td className="px-4 py-3.5">
                    <p className="font-semibold text-navy-900">{u.full_name}</p>
                    <p className="text-xs text-slate-500">@{u.username}</p>
                  </td>
                  <td className="px-4 py-3.5 text-slate-600">{u.email}</td>
                  <td className="px-4 py-3.5 text-slate-600">{u.department}</td>
                  <td className="px-4 py-3.5">
                    <select
                      value={u.role}
                      disabled={u.id === currentUser?.id}
                      onChange={(e) => handleRoleChange(u, e.target.value)}
                      className="input-field py-1.5 w-auto disabled:bg-slate-100"
                    >
                      <option value="admin">Admin</option>
                      <option value="engineer">Engineer</option>
                      <option value="inventory_manager">Inventory Manager</option>
                    </select>
                  </td>
                  <td className="px-4 py-3.5">
                    <StatusBadge value={u.is_active ? "Active" : "Idle"} />
                  </td>
                  <td className="px-4 py-3.5 text-right">
                    <button
                      disabled={u.id === currentUser?.id}
                      onClick={() => handleToggleActive(u)}
                      className="btn-secondary text-xs px-3 py-1.5"
                    >
                      {u.is_active ? "Deactivate" : "Activate"}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <Modal
        isOpen={modalOpen}
        onClose={() => setModalOpen(false)}
        title="Add New User"
      >
        <form onSubmit={handleCreateUser} className="space-y-4">
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="label-text">Username *</label>
              <input
                type="text"
                required
                minLength={3}
                value={form.username}
                onChange={(e) => setForm({ ...form, username: e.target.value })}
                className="input-field"
              />
            </div>
            <div>
              <label className="label-text">Role *</label>
              <select
                value={form.role}
                onChange={(e) => setForm({ ...form, role: e.target.value })}
                className="input-field"
              >
                <option value="engineer">Engineer</option>
                <option value="inventory_manager">Inventory Manager</option>
                <option value="admin">Admin</option>
              </select>
            </div>
          </div>
          <div>
            <label className="label-text">Full Name *</label>
            <input
              type="text"
              required
              value={form.full_name}
              onChange={(e) => setForm({ ...form, full_name: e.target.value })}
              className="input-field"
            />
          </div>
          <div>
            <label className="label-text">Email *</label>
            <input
              type="email"
              required
              value={form.email}
              onChange={(e) => setForm({ ...form, email: e.target.value })}
              className="input-field"
            />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="label-text">Department</label>
              <input
                type="text"
                value={form.department}
                onChange={(e) => setForm({ ...form, department: e.target.value })}
                className="input-field"
              />
            </div>
            <div>
              <label className="label-text">Password *</label>
              <input
                type="password"
                required
                minLength={6}
                value={form.password}
                onChange={(e) => setForm({ ...form, password: e.target.value })}
                className="input-field"
              />
            </div>
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={() => setModalOpen(false)}
              className="btn-secondary"
            >
              Cancel
            </button>
            <button type="submit" className="btn-primary">
              Create User
            </button>
          </div>
        </form>
      </Modal>
    </Layout>
  );
}
