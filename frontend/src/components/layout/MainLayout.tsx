import { NavLink, useLocation } from "react-router-dom";
import { BarChart3, BookOpen, GraduationCap, History, PieChart, Activity } from "lucide-react";
import { ScannerPage } from "../../pages/ScannerPage";
import { JournalPage } from "../../pages/JournalPage";
import { PortfolioPage } from "../../pages/PortfolioPage";
import { HistoricalPage } from "../../pages/HistoricalPage";
import { GuidePage } from "../../pages/GuidePage";
import { IntelligencePage } from "../../pages/IntelligencePage";

const TABS = [
  { path: "/", label: "Scanner", icon: BarChart3 },
  { path: "/journal", label: "Journal", icon: BookOpen },
  { path: "/portfolio", label: "Portfolio", icon: PieChart },
  { path: "/historical", label: "Historical", icon: History },
  { path: "/guide", label: "Guide", icon: GraduationCap },
  { path: "/intelligence", label: "Intelligence", icon: Activity },
] as const;

export function MainLayout() {
  const location = useLocation();
  const path = location.pathname || "/";
  const activeTab = (() => {
    if (path === "/") return "scanner";
    const tab = path.slice(1).split("/")[0];
    return ["journal", "portfolio", "historical", "guide", "intelligence"].includes(tab)
      ? tab
      : "scanner";
  })();

  return (
    <div className="flex min-h-screen bg-slate-50 text-slate-900 dark:bg-slate-950 dark:text-slate-100">
      {/* Vertical sidebar */}
      <aside className="flex w-52 flex-shrink-0 flex-col border-r border-slate-200 bg-white dark:border-slate-700 dark:bg-slate-900">
        <nav className="flex flex-col gap-1 p-3">
          {TABS.map(({ path: tabPath, label, icon: Icon }) => {
            const isActive =
              tabPath === "/"
                ? path === "/"
                : path === tabPath || path.startsWith(tabPath + "/");
            return (
              <NavLink
                key={tabPath}
                to={tabPath}
                className={`flex items-center gap-2 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors ${
                  isActive
                    ? "bg-indigo-100 text-indigo-800 dark:bg-indigo-900/30 dark:text-indigo-300"
                    : "text-slate-600 hover:bg-slate-100 dark:text-slate-400 dark:hover:bg-slate-800"
                }`}
              >
                <Icon className="h-4 w-4 flex-shrink-0" />
                {label}
              </NavLink>
            );
          })}
        </nav>
      </aside>

      {/* Main content - all pages rendered, visibility toggled (keeps state) */}
      <main className="min-w-0 flex-1 overflow-auto">
        <div className={activeTab === "scanner" ? "block" : "hidden"}>
          <ScannerPage />
        </div>
        <div className={activeTab === "journal" ? "block" : "hidden"}>
          <JournalPage />
        </div>
        <div className={activeTab === "portfolio" ? "block" : "hidden"}>
          <PortfolioPage />
        </div>
        <div className={activeTab === "historical" ? "block" : "hidden"}>
          <HistoricalPage />
        </div>
        <div className={activeTab === "guide" ? "block" : "hidden"}>
          <GuidePage />
        </div>
        <div className={activeTab === "intelligence" ? "block" : "hidden"}>
          <IntelligencePage />
        </div>
      </main>
    </div>
  );
}
