import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Factory, ShieldCheck, ArrowRight, UserPlus, LogIn } from "lucide-react";
import { useAuth } from "../components/AuthContext";
import { useToast } from "../components/ToastContext";

export default function LoginPage() {
  const { login, register } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();

  const [mode, setMode] = useState("login");
  const [submitting, setSubmitting] = useState(false);
  const [formError, setFormError] = useState("");

  const [identifier, setIdentifier] = useState("");
  const [password, setPassword] = useState("");

  const [regForm, setRegForm] = useState({
    username: "",
    email: "",
    full_name: "",
    department: "Reliability Engineering",
    role: "engineer",
    password: "",
  });

  const handleLogin = async (e) => {
    e.preventDefault();
    setFormError("");
    setSubmitting(true);
    try {
      await login(identifier, password);
      showToast("Signed in successfully.", "success");
      navigate("/dashboard");
    } catch (err) {
      const msg =
        err.response?.data?.error ||
        "Login failed. Check credentials and server status.";
      setFormError(msg);
      showToast(msg, "error");
    } finally {
      setSubmitting(false);
    }
  };

  const handleRegister = async (e) => {
    e.preventDefault();
    setFormError("");
    setSubmitting(true);
    try {
      await register(regForm);
      showToast("Account created and signed in!", "success");
      navigate("/dashboard");
    } catch (err) {
      const msg =
        err.response?.data?.error ||
        "Registration failed. Please verify your inputs.";
      setFormError(msg);
      showToast(msg, "error");
    } finally {
      setSubmitting(false);
    }
  };

  const fillDemo = (userId, pwd) => {
    setMode("login");
    setIdentifier(userId);
    setPassword(pwd);
  };

  return (
    <div className="min-h-screen bg-navy-950 flex flex-col lg:flex-row">
      {/* Left Industrial Hero */}
      <div className="lg:w-1/2 bg-gradient-to-br from-navy-900 via-navy-800 to-navy-950 text-white p-8 sm:p-12 lg:p-16 flex flex-col justify-between">
        <div>
          <div className="inline-flex items-center gap-3 px-3.5 py-2 rounded-xl bg-white/10 border border-white/15 mb-8">
            <Factory className="w-5 h-5 text-blue-400" />
            <span className="text-sm font-semibold tracking-wide">
              SPARE PARTS AI PLANNER
            </span>
          </div>
          <h1 className="text-3xl sm:text-4xl font-extrabold tracking-tight leading-tight mb-4">
            Predictive Spare Parts &amp; Maintenance Prioritization
          </h1>
          <p className="text-slate-300 text-base leading-relaxed max-w-lg">
            Unify spare parts inventory control, Scikit-learn 7/30/90-day demand
            forecasting, and explainable machine maintenance prioritization in one
            industrial operations platform.
          </p>
        </div>

        <div className="mt-10 grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div className="p-4 rounded-xl bg-white/5 border border-white/10">
            <p className="text-xs font-semibold uppercase tracking-wider text-blue-300 mb-1">
              Demand Forecasting
            </p>
            <p className="text-sm text-slate-200">
              Time-series ML models with MAE/RMSE validation &amp; reorder sizing.
            </p>
          </div>
          <div className="p-4 rounded-xl bg-white/5 border border-white/10">
            <p className="text-xs font-semibold uppercase tracking-wider text-blue-300 mb-1">
              Maintenance Priority
            </p>
            <p className="text-sm text-slate-200">
              Transparent machine risk scoring from hours, condition &amp; breakdowns.
            </p>
          </div>
        </div>
      </div>

      {/* Right Auth Card */}
      <div className="lg:w-1/2 bg-slate-100 flex items-center justify-center p-6 sm:p-12">
        <div className="w-full max-w-md bg-white rounded-2xl border border-slate-200 shadow-xl p-8">
          <div className="flex rounded-xl bg-slate-100 p-1 mb-6">
            <button
              type="button"
              onClick={() => {
                setMode("login");
                setFormError("");
              }}
              className={`flex-1 py-2 text-sm font-semibold rounded-lg flex items-center justify-center gap-2 transition-colors ${
                mode === "login"
                  ? "bg-white text-navy-900 shadow-sm"
                  : "text-slate-500 hover:text-slate-800"
              }`}
            >
              <LogIn className="w-4 h-4" /> Sign In
            </button>
            <button
              type="button"
              onClick={() => {
                setMode("register");
                setFormError("");
              }}
              className={`flex-1 py-2 text-sm font-semibold rounded-lg flex items-center justify-center gap-2 transition-colors ${
                mode === "register"
                  ? "bg-white text-navy-900 shadow-sm"
                  : "text-slate-500 hover:text-slate-800"
              }`}
            >
              <UserPlus className="w-4 h-4" /> Register
            </button>
          </div>

          {formError && (
            <div className="mb-4 px-3.5 py-2.5 rounded-lg bg-rose-50 border border-rose-200 text-xs font-semibold text-rose-700">
              {formError}
            </div>
          )}

          {mode === "login" ? (
            <form onSubmit={handleLogin} className="space-y-4">
              <div>
                <label className="label-text">Username or Email</label>
                <input
                  type="text"
                  required
                  value={identifier}
                  onChange={(e) => setIdentifier(e.target.value)}
                  placeholder="engineer@plantai.demo"
                  className="input-field"
                />
              </div>
              <div>
                <label className="label-text">Password</label>
                <input
                  type="password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••"
                  className="input-field"
                />
              </div>
              <button
                type="submit"
                disabled={submitting}
                className="btn-primary w-full py-2.5"
              >
                <span>{submitting ? "Signing in..." : "Access Plant Dashboard"}</span>
                <ArrowRight className="w-4 h-4" />
              </button>

              <div className="pt-4 border-t border-slate-200">
                <p className="text-xs font-semibold text-slate-500 mb-2 flex items-center gap-1.5">
                  <ShieldCheck className="w-4 h-4 text-blue-600" />
                  Demonstration Accounts (Seeded Data)
                </p>
                <div className="grid grid-cols-3 gap-2">
                  <button
                    type="button"
                    onClick={() => fillDemo("admin@plantai.demo", "Admin@123")}
                    className="btn-secondary text-xs py-1.5 px-2"
                  >
                    Admin
                  </button>
                  <button
                    type="button"
                    onClick={() => fillDemo("engineer@plantai.demo", "Engineer@123")}
                    className="btn-secondary text-xs py-1.5 px-2"
                  >
                    Engineer
                  </button>
                  <button
                    type="button"
                    onClick={() => fillDemo("inventory@plantai.demo", "Inventory@123")}
                    className="btn-secondary text-xs py-1.5 px-2"
                  >
                    Inventory
                  </button>
                </div>
              </div>
            </form>
          ) : (
            <form onSubmit={handleRegister} className="space-y-3.5">
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="label-text">Username</label>
                  <input
                    type="text"
                    required
                    minLength={3}
                    value={regForm.username}
                    onChange={(e) =>
                      setRegForm({ ...regForm, username: e.target.value })
                    }
                    className="input-field"
                    placeholder="jdoe"
                  />
                </div>
                <div>
                  <label className="label-text">Role</label>
                  <select
                    value={regForm.role}
                    onChange={(e) =>
                      setRegForm({ ...regForm, role: e.target.value })
                    }
                    className="input-field"
                  >
                    <option value="admin">Admin</option>
                    <option value="engineer">Engineer</option>
                    <option value="inventory_manager">Inventory Manager</option>
                  </select>
                </div>
              </div>
              <div>
                <label className="label-text">Full Name</label>
                <input
                  type="text"
                  required
                  value={regForm.full_name}
                  onChange={(e) =>
                    setRegForm({ ...regForm, full_name: e.target.value })
                  }
                  className="input-field"
                  placeholder="Jane Doe"
                />
              </div>
              <div>
                <label className="label-text">Email Address</label>
                <input
                  type="email"
                  required
                  value={regForm.email}
                  onChange={(e) =>
                    setRegForm({ ...regForm, email: e.target.value })
                  }
                  className="input-field"
                  placeholder="jane@company.com"
                />
              </div>
              <div>
                <label className="label-text">Department</label>
                <input
                  type="text"
                  value={regForm.department}
                  onChange={(e) =>
                    setRegForm({ ...regForm, department: e.target.value })
                  }
                  className="input-field"
                />
              </div>
              <div>
                <label className="label-text">Password (min 6 chars)</label>
                <input
                  type="password"
                  required
                  minLength={6}
                  value={regForm.password}
                  onChange={(e) =>
                    setRegForm({ ...regForm, password: e.target.value })
                  }
                  className="input-field"
                  placeholder="••••••••"
                />
              </div>
              <button
                type="submit"
                disabled={submitting}
                className="btn-primary w-full py-2.5"
              >
                {submitting ? "Creating account..." : "Create Account"}
              </button>
            </form>
          )}
        </div>
      </div>
    </div>
  );
}
