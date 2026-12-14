import React, { useEffect, useState } from "react";
import { UserCog, Lock, Server, Save } from "lucide-react";
import Layout from "../components/Layout";
import StatusBadge from "../components/StatusBadge";
import { useAuth } from "../components/AuthContext";
import { authApi, systemApi } from "../services/api";
import { useToast } from "../components/ToastContext";

export default function ProfileSettingsPage() {
  const { user, updateUserState } = useAuth();
  const { showToast } = useToast();

  const [profileForm, setProfileForm] = useState({
    full_name: user?.full_name || "",
    email: user?.email || "",
    department: user?.department || "",
    phone: user?.phone || "",
    low_stock_alert_enabled: user?.low_stock_alert_enabled ?? true,
    maintenance_alert_days: user?.maintenance_alert_days ?? 7,
  });

  const [pwdForm, setPwdForm] = useState({
    current_password: "",
    new_password: "",
    confirm_password: "",
  });

  const [health, setHealth] = useState(null);

  useEffect(() => {
    systemApi
      .health()
      .then((res) => setHealth(res.data))
      .catch(() => setHealth({ status: "degraded", database: "disconnected" }));
  }, []);

  const handleSaveProfile = async (e) => {
    e.preventDefault();
    try {
      const res = await authApi.updateMe({
        ...profileForm,
        maintenance_alert_days: Number(profileForm.maintenance_alert_days),
      });
      updateUserState(res.data.user);
      showToast("Profile and alert preferences saved.", "success");
    } catch (err) {
      showToast(err.response?.data?.error || "Failed to update profile.", "error");
    }
  };

  const handleChangePassword = async (e) => {
    e.preventDefault();
    if (pwdForm.new_password !== pwdForm.confirm_password) {
      showToast("New passwords do not match.", "warning");
      return;
    }
    try {
      await authApi.changePassword({
        current_password: pwdForm.current_password,
        new_password: pwdForm.new_password,
      });
      showToast("Password changed successfully.", "success");
      setPwdForm({ current_password: "", new_password: "", confirm_password: "" });
    } catch (err) {
      showToast(err.response?.data?.error || "Password update failed.", "error");
    }
  };

  return (
    <Layout
      title="User Profile & System Settings"
      subtitle="Manage account details, alert thresholds, password security, and API connectivity"
    >
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Profile Form */}
        <form onSubmit={handleSaveProfile} className="card p-6 lg:col-span-2 space-y-4">
          <div className="flex items-center gap-2.5 pb-3 border-b border-slate-200">
            <UserCog className="w-5 h-5 text-blue-600" />
            <h2 className="text-base font-bold text-navy-900">
              Account Profile &amp; Alert Preferences
            </h2>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="label-text">Username</label>
              <input
                type="text"
                disabled
                value={user?.username || ""}
                className="input-field bg-slate-100"
              />
            </div>
            <div>
              <label className="label-text">Assigned Role</label>
              <input
                type="text"
                disabled
                value={(user?.role || "").replace("_", " ")}
                className="input-field bg-slate-100 capitalize"
              />
            </div>
            <div>
              <label className="label-text">Full Name</label>
              <input
                type="text"
                required
                value={profileForm.full_name}
                onChange={(e) =>
                  setProfileForm({ ...profileForm, full_name: e.target.value })
                }
                className="input-field"
              />
            </div>
            <div>
              <label className="label-text">Email Address</label>
              <input
                type="email"
                required
                value={profileForm.email}
                onChange={(e) =>
                  setProfileForm({ ...profileForm, email: e.target.value })
                }
                className="input-field"
              />
            </div>
            <div>
              <label className="label-text">Department</label>
              <input
                type="text"
                value={profileForm.department}
                onChange={(e) =>
                  setProfileForm({ ...profileForm, department: e.target.value })
                }
                className="input-field"
              />
            </div>
            <div>
              <label className="label-text">Phone Number</label>
              <input
                type="text"
                value={profileForm.phone}
                onChange={(e) =>
                  setProfileForm({ ...profileForm, phone: e.target.value })
                }
                className="input-field"
              />
            </div>
            <div>
              <label className="label-text">Maintenance Alert Lead Days</label>
              <input
                type="number"
                min={1}
                max={90}
                value={profileForm.maintenance_alert_days}
                onChange={(e) =>
                  setProfileForm({
                    ...profileForm,
                    maintenance_alert_days: e.target.value,
                  })
                }
                className="input-field"
              />
            </div>
            <div className="flex items-center pt-5">
              <label className="flex items-center gap-2.5 text-sm font-medium text-slate-700 cursor-pointer">
                <input
                  type="checkbox"
                  checked={profileForm.low_stock_alert_enabled}
                  onChange={(e) =>
                    setProfileForm({
                      ...profileForm,
                      low_stock_alert_enabled: e.target.checked,
                    })
                  }
                  className="w-4 h-4"
                />
                Enable Low-Stock Notifications
              </label>
            </div>
          </div>

          <div className="pt-2 flex justify-end">
            <button type="submit" className="btn-primary">
              <Save className="w-4 h-4" /> Save Preferences
            </button>
          </div>
        </form>

        {/* Right column: Password & Health */}
        <div className="space-y-6">
          <form onSubmit={handleChangePassword} className="card p-6 space-y-3.5">
            <div className="flex items-center gap-2.5 pb-2 border-b border-slate-200">
              <Lock className="w-5 h-5 text-blue-600" />
              <h2 className="text-base font-bold text-navy-900">Change Password</h2>
            </div>
            <div>
              <label className="label-text">Current Password</label>
              <input
                type="password"
                required
                value={pwdForm.current_password}
                onChange={(e) =>
                  setPwdForm({ ...pwdForm, current_password: e.target.value })
                }
                className="input-field"
              />
            </div>
            <div>
              <label className="label-text">New Password</label>
              <input
                type="password"
                required
                minLength={6}
                value={pwdForm.new_password}
                onChange={(e) =>
                  setPwdForm({ ...pwdForm, new_password: e.target.value })
                }
                className="input-field"
              />
            </div>
            <div>
              <label className="label-text">Confirm New Password</label>
              <input
                type="password"
                required
                minLength={6}
                value={pwdForm.confirm_password}
                onChange={(e) =>
                  setPwdForm({ ...pwdForm, confirm_password: e.target.value })
                }
                className="input-field"
              />
            </div>
            <button type="submit" className="btn-secondary w-full">
              Update Password
            </button>
          </form>

          <div className="card p-6 space-y-3">
            <div className="flex items-center gap-2.5 pb-2 border-b border-slate-200">
              <Server className="w-5 h-5 text-blue-600" />
              <h2 className="text-base font-bold text-navy-900">
                Backend &amp; MySQL Status
              </h2>
            </div>
            <div className="flex items-center justify-between text-sm">
              <span className="text-slate-600">Flask API</span>
              <StatusBadge
                value={health?.status === "healthy" ? "Optimal" : "Critical"}
              />
            </div>
            <div className="flex items-center justify-between text-sm">
              <span className="text-slate-600">MySQL Database</span>
              <StatusBadge
                value={health?.database === "connected" ? "Adequate" : "Down"}
              />
            </div>
            <p className="text-xs text-slate-500 pt-1">
              Environment: <strong>{health?.environment || "unknown"}</strong>
            </p>
          </div>
        </div>
      </div>
    </Layout>
  );
}
