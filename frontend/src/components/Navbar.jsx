import React from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import {
  BookOpen,
  Bot,
  FilePlus2,
  LayoutDashboard,
  LogOut,
  ShieldCheck,
  UserCheck,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";

export default function Navbar() {
  const { user, logout } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();

  const isActive = (path) =>
    location.pathname === path
      ? "bg-brand-50 text-brand-700 font-semibold"
      : "text-slate-600 hover:text-slate-900 hover:bg-slate-100";

  const handleLogout = () => {
    logout();
    navigate("/");
  };

  return (
    <header className="sticky top-0 z-30 bg-white/95 backdrop-blur border-b border-slate-200">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between gap-4">
        <Link to="/" className="flex items-center gap-2.5 shrink-0">
          <div className="w-9 h-9 rounded-lg bg-brand-600 text-white flex items-center justify-center shadow-sm">
            <Bot className="w-5 h-5" />
          </div>
          <div className="leading-tight">
            <div className="font-bold text-slate-900 text-sm sm:text-base">
              Proposal Advisor AI
            </div>
            <div className="text-[11px] text-slate-500 hidden sm:block">
              Multi-Agent Academic Review System
            </div>
          </div>
        </Link>

        <nav className="flex items-center gap-1 sm:gap-2 overflow-x-auto">
          {user && user.role === "student" && (
            <>
              <Link
                to="/dashboard"
                className={`px-3 py-1.5 rounded-lg text-sm flex items-center gap-1.5 whitespace-nowrap ${isActive("/dashboard")}`}
              >
                <LayoutDashboard className="w-4 h-4" />
                Dashboard
              </Link>
              <Link
                to="/submit"
                className={`px-3 py-1.5 rounded-lg text-sm flex items-center gap-1.5 whitespace-nowrap ${isActive("/submit")}`}
              >
                <FilePlus2 className="w-4 h-4" />
                Submit Proposal
              </Link>
            </>
          )}

          {user && user.role === "mentor" && (
            <Link
              to="/mentor"
              className={`px-3 py-1.5 rounded-lg text-sm flex items-center gap-1.5 whitespace-nowrap ${isActive("/mentor")}`}
            >
              <ShieldCheck className="w-4 h-4" />
              Mentor Queue
            </Link>
          )}

          <Link
            to="/catalogue"
            className={`px-3 py-1.5 rounded-lg text-sm flex items-center gap-1.5 whitespace-nowrap ${isActive("/catalogue")}`}
          >
            <BookOpen className="w-4 h-4" />
            Catalogue &amp; Rubric
          </Link>
        </nav>

        <div className="flex items-center gap-2 shrink-0">
          {user ? (
            <div className="flex items-center gap-2.5">
              <div className="hidden md:flex items-center gap-2 px-3 py-1 rounded-full bg-slate-100 border border-slate-200 text-xs">
                <UserCheck className="w-3.5 h-3.5 text-brand-600" />
                <span className="font-medium text-slate-800">{user.name}</span>
                <span className="uppercase text-[10px] font-bold px-1.5 py-0.5 rounded bg-white text-brand-700 border border-slate-200">
                  {user.role}
                </span>
              </div>
              <button
                onClick={handleLogout}
                className="px-3 py-1.5 rounded-lg text-xs font-medium text-slate-600 hover:text-rose-600 hover:bg-rose-50 border border-slate-200 flex items-center gap-1.5"
              >
                <LogOut className="w-3.5 h-3.5" />
                Sign Out
              </button>
            </div>
          ) : (
            <div className="flex items-center gap-2">
              <Link
                to="/login"
                className="px-3.5 py-1.5 rounded-lg text-sm font-medium text-slate-700 hover:bg-slate-100"
              >
                Sign In
              </Link>
              <Link
                to="/register"
                className="px-3.5 py-1.5 rounded-lg text-sm font-medium bg-brand-600 text-white hover:bg-brand-700 shadow-sm"
              >
                Get Started
              </Link>
            </div>
          )}
        </div>
      </div>
    </header>
  );
}
