import React, { useState } from "react";
import { NavLink, useNavigate } from "react-router-dom";
import {
  LayoutDashboard,
  Package,
  TrendingUp,
  Cpu,
  Wrench,
  ShoppingCart,
  Users,
  LogOut,
  Menu,
  X,
  Factory,
} from "lucide-react";
import { useAuth } from "./AuthContext";

const ROLE_NAV_ITEMS = {
  admin: [
    { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
    { to: "/users", label: "Users & Roles", icon: Users },
    { to: "/purchase-requests", label: "Purchase Requests", icon: ShoppingCart },
    { to: "/inventory", label: "Inventory", icon: Package },
    { to: "/machines", label: "Machines", icon: Cpu },
    { to: "/maintenance", label: "Maintenance", icon: Wrench },
  ],
  engineer: [
    { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
    { to: "/machines", label: "Machines", icon: Cpu },
    { to: "/maintenance", label: "Maintenance", icon: Wrench },
    { to: "/demand-prediction", label: "Demand AI", icon: TrendingUp },
  ],
  inventory_manager: [
    { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
    { to: "/inventory", label: "Inventory", icon: Package },
    { to: "/purchase-requests", label: "Purchase Requests", icon: ShoppingCart },
  ],
};

const ROLE_LABELS = {
  admin: "Admin",
  engineer: "Engineer",
  inventory_manager: "Inventory Manager",
};

export default function Layout({ children, title, subtitle }) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [sidebarOpen, setSidebarOpen] = useState(false);

  const navItems = ROLE_NAV_ITEMS[user?.role] || ROLE_NAV_ITEMS.engineer;

  const handleLogout = async () => {
    await logout();
    navigate("/login");
  };

  const navLinkClass = ({ isActive }) =>
    `flex items-center gap-3 px-3.5 py-2.5 rounded-lg text-sm font-medium transition-colors ${
      isActive
        ? "bg-blue-600 text-white shadow-sm"
        : "text-slate-300 hover:bg-navy-800 hover:text-white"
    }`;

  return (
    <div className="min-h-screen flex bg-slate-100">
      {sidebarOpen && (
        <div
          className="fixed inset-0 z-30 bg-slate-900/50 lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      <aside
        className={`fixed inset-y-0 left-0 z-40 w-64 bg-navy-900 text-white flex flex-col transform transition-transform duration-200 lg:static lg:translate-x-0 ${
          sidebarOpen ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        <div className="flex items-center justify-between px-5 py-5 border-b border-navy-800">
          <div className="flex items-center gap-2.5">
            <div className="p-2 rounded-lg bg-blue-600">
              <Factory className="w-5 h-5 text-white" />
            </div>
            <div>
              <p className="text-sm font-bold tracking-tight leading-tight">
                SpareParts AI
              </p>
              <p className="text-[11px] text-slate-400 font-medium">
                {ROLE_LABELS[user?.role] || "Workspace"}
              </p>
            </div>
          </div>
          <button
            className="lg:hidden text-slate-400 hover:text-white"
            onClick={() => setSidebarOpen(false)}
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
          {navItems.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                onClick={() => setSidebarOpen(false)}
                className={navLinkClass}
              >
                <Icon className="w-4 h-4 shrink-0" />
                <span>{item.label}</span>
              </NavLink>
            );
          })}
        </nav>

        <div className="p-4 border-t border-navy-800">
          <div className="mb-3 px-2">
            <p className="text-xs font-semibold text-white truncate">
              {user?.full_name || user?.username}
            </p>
            <p className="text-[11px] text-slate-400">
              {ROLE_LABELS[user?.role] || user?.role}
            </p>
          </div>
          <button
            onClick={handleLogout}
            className="w-full flex items-center justify-center gap-2 px-3 py-2 text-xs font-semibold text-slate-200 bg-navy-800 hover:bg-rose-600 hover:text-white rounded-lg transition-colors"
          >
            <LogOut className="w-4 h-4" />
            <span>Sign Out</span>
          </button>
        </div>
      </aside>

      <div className="flex-1 flex flex-col min-w-0">
        <header className="bg-white border-b border-slate-200 px-4 sm:px-8 py-4 flex items-center justify-between gap-4 sticky top-0 z-20">
          <div className="flex items-center gap-3 min-w-0">
            <button
              onClick={() => setSidebarOpen(true)}
              className="lg:hidden p-2 rounded-lg text-slate-600 hover:bg-slate-100"
              aria-label="Open menu"
            >
              <Menu className="w-5 h-5" />
            </button>
            <div className="min-w-0">
              <h1 className="text-lg sm:text-xl font-bold text-navy-900 truncate">
                {title}
              </h1>
              {subtitle && (
                <p className="text-xs sm:text-sm text-slate-500 truncate">
                  {subtitle}
                </p>
              )}
            </div>
          </div>

          <div className="hidden sm:flex items-center gap-2.5 pl-3 border-l border-slate-200">
            <div className="w-8 h-8 rounded-full bg-navy-800 text-white flex items-center justify-center text-xs font-bold">
              {(user?.full_name || user?.username || "U")
                .slice(0, 2)
                .toUpperCase()}
            </div>
            <div className="leading-tight">
              <p className="text-xs font-semibold text-slate-800">
                {user?.full_name}
              </p>
              <p className="text-[11px] text-slate-500">
                {ROLE_LABELS[user?.role] || user?.role}
              </p>
            </div>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-[1440px] w-full mx-auto">
          {children}
        </main>
      </div>
    </div>
  );
}
