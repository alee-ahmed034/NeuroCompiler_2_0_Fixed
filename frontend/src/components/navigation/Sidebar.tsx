import React from 'react';
import {
  Cpu,
  PlusCircle,
  Code2,
  GitBranch,
  AlertOctagon,
  BookOpen,
  GraduationCap,
  Settings,
  PanelLeftClose,
  PanelLeft,
  Activity
} from 'lucide-react';
import { useStudio } from '../../context/StudioContext';
import { Tooltip } from '../common/Tooltip';
import type { PageId } from '../../types/studio';

export const Sidebar: React.FC = () => {
  const {
    activePage,
    setActivePage,
    isSidebarCollapsed,
    toggleSidebar,
    setIsNewProjectOpen,
    setIsSettingsOpen,
    setIsHealthModalOpen,
  } = useStudio();

  const navItems: { id: PageId; label: string; icon: React.ReactNode; badge?: string }[] = [
    {
      id: 'dashboard',
      label: 'Dashboard',
      icon: <Activity className="w-4 h-4 shrink-0 text-indigo-400" />,
      badge: 'Live',
    },
    {
      id: 'studio',
      label: 'Compiler Studio',
      icon: <Code2 className="w-4 h-4 shrink-0" />,
    },
    {
      id: 'visualizer',
      label: 'Visualizer',
      icon: <GitBranch className="w-4 h-4 shrink-0" />,
    },
    {
      id: 'errors',
      label: 'Error Analysis',
      icon: <AlertOctagon className="w-4 h-4 shrink-0" />,
    },
    {
      id: 'docs',
      label: 'NeuroLang Docs',
      icon: <BookOpen className="w-4 h-4 shrink-0" />,
      badge: '37 Topics',
    },
    {
      id: 'learning',
      label: 'Learning Center',
      icon: <GraduationCap className="w-4 h-4 shrink-0" />,
      badge: 'Guide',
    },
  ];

  return (
    <aside
      className={`h-screen bg-slate-950 border-r border-slate-800/80 flex flex-col justify-between transition-all duration-200 select-none z-30 shrink-0 ${
        isSidebarCollapsed ? 'w-16' : 'w-60'
      }`}
    >
      {/* Top Brand & Actions */}
      <div className="flex flex-col">
        {/* Brand Header */}
        <div className="h-14 flex items-center px-3.5 border-b border-slate-800/70 justify-between">
          <div
            onClick={() => setActivePage('studio')}
            className="flex items-center gap-2.5 overflow-hidden cursor-pointer group"
          >
            <div className="w-8 h-8 rounded-lg bg-gradient-to-tr from-indigo-600 via-purple-600 to-pink-500 flex items-center justify-center shadow-md shadow-indigo-500/20 shrink-0 group-hover:scale-105 transition-transform">
              <Cpu className="w-4 h-4 text-white" />
            </div>
            {!isSidebarCollapsed && (
              <div className="flex flex-col min-w-0">
                <span className="text-sm font-bold text-white tracking-tight truncate flex items-center gap-1.5">
                  NeuroCompiler
                </span>
                <span className="text-[10px] text-slate-400 font-medium tracking-wide">
                  Learning Studio
                </span>
              </div>
            )}
          </div>

          <Tooltip
            content={isSidebarCollapsed ? 'Expand Sidebar' : 'Collapse Sidebar'}
            position="right"
          >
            <button
              onClick={toggleSidebar}
              className="p-1.5 text-slate-400 hover:text-slate-200 hover:bg-slate-900 rounded-lg transition-colors cursor-pointer"
              aria-label={isSidebarCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
            >
              {isSidebarCollapsed ? (
                <PanelLeft className="w-4 h-4" />
              ) : (
                <PanelLeftClose className="w-4 h-4" />
              )}
            </button>
          </Tooltip>
        </div>

        {/* New Project Button */}
        <div className="p-3 border-b border-slate-800/50">
          <Tooltip content="Create New Project / Load Template" position="right" disabled={!isSidebarCollapsed}>
            <button
              onClick={() => setIsNewProjectOpen(true)}
              className={`w-full flex items-center justify-center gap-2 px-3 py-2 rounded-lg text-xs font-medium bg-gradient-to-r from-indigo-600 to-purple-600 hover:from-indigo-500 hover:to-purple-500 text-white shadow-md shadow-indigo-600/20 transition-all cursor-pointer ${
                isSidebarCollapsed ? 'px-0' : ''
              }`}
            >
              <PlusCircle className="w-4 h-4 shrink-0" />
              {!isSidebarCollapsed && <span>New Project</span>}
            </button>
          </Tooltip>
        </div>

        {/* Primary Navigation List */}
        <nav className="p-2 space-y-1">
          <div className="px-2 py-1 text-[10px] font-semibold tracking-wider uppercase text-slate-500">
            {!isSidebarCollapsed && 'Navigation'}
          </div>
          {navItems.map((item) => {
            const isActive = activePage === item.id;
            return (
              <Tooltip
                key={item.id}
                content={item.label}
                position="right"
                disabled={!isSidebarCollapsed}
              >
                <button
                  onClick={() => setActivePage(item.id)}
                  className={`w-full flex items-center gap-2.5 px-3 py-2 rounded-lg text-xs font-medium transition-all cursor-pointer ${
                    isActive
                      ? 'bg-indigo-600/15 text-indigo-400 border border-indigo-500/30 font-semibold shadow-sm shadow-indigo-500/10'
                      : 'text-slate-400 hover:text-slate-200 hover:bg-slate-900/80 border border-transparent'
                  }`}
                >
                  <span className={isActive ? 'text-indigo-400' : 'text-slate-400'}>
                    {item.icon}
                  </span>
                  {!isSidebarCollapsed && (
                    <div className="flex-1 flex items-center justify-between min-w-0">
                      <span className="truncate">{item.label}</span>
                      {item.badge && (
                        <span className="text-[10px] bg-slate-800 text-slate-400 px-1.5 py-0.2 rounded font-normal">
                          {item.badge}
                        </span>
                      )}
                    </div>
                  )}
                </button>
              </Tooltip>
            );
          })}
        </nav>
      </div>

      {/* Bottom Utility Actions */}
      <div className="p-2 border-t border-slate-800/70 space-y-1">
        {/* Backend Architecture & Health Link */}
        <Tooltip
          content="Backend Architecture & Health Status"
          position="right"
          disabled={!isSidebarCollapsed}
        >
          <button
            onClick={() => setIsHealthModalOpen(true)}
            className="w-full flex items-center gap-2.5 px-3 py-2 rounded-lg text-xs font-medium text-slate-400 hover:text-emerald-400 hover:bg-slate-900/80 transition-colors cursor-pointer"
          >
            <Activity className="w-4 h-4 shrink-0 text-emerald-400" />
            {!isSidebarCollapsed && <span>System Diagnostics</span>}
          </button>
        </Tooltip>

        {/* Settings Button */}
        <Tooltip content="Studio & Editor Settings" position="right" disabled={!isSidebarCollapsed}>
          <button
            onClick={() => setIsSettingsOpen(true)}
            className="w-full flex items-center gap-2.5 px-3 py-2 rounded-lg text-xs font-medium text-slate-400 hover:text-slate-200 hover:bg-slate-900/80 transition-colors cursor-pointer"
          >
            <Settings className="w-4 h-4 shrink-0" />
            {!isSidebarCollapsed && <span>Studio Settings</span>}
          </button>
        </Tooltip>
      </div>
    </aside>
  );
};
