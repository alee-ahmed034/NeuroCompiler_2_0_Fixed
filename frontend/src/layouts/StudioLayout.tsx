import React from 'react';
import { Sidebar } from '../components/navigation/Sidebar';
import { TopHeader } from '../components/navigation/TopHeader';
import { SettingsModal } from '../components/modals/SettingsModal';
import { NewProjectModal } from '../components/modals/NewProjectModal';
import { StageDetailsModal } from '../components/modals/StageDetailsModal';
import { HealthModal } from '../features/health/HealthModal';
import { ToastContainer } from '../components/common/Toast';
import type { UseHealthCheckResult } from '../hooks/useHealthCheck';

interface StudioLayoutProps {
  children: React.ReactNode;
  health: UseHealthCheckResult;
}

export const StudioLayout: React.FC<StudioLayoutProps> = ({ children, health }) => {
  return (
    <div className="h-screen w-screen overflow-hidden bg-[#090d16] text-slate-100 flex font-sans select-none selection:bg-indigo-500 selection:text-white">
      {/* 1. Left Collapsible Sidebar */}
      <Sidebar />

      {/* 2. Main Content Column */}
      <div className="flex-1 flex flex-col min-w-0 overflow-hidden">
        {/* Top Header */}
        <TopHeader health={health} />

        {/* Dynamic Main Workspace / Page Router */}
        <main className="flex-1 min-h-0 overflow-hidden relative bg-[#0b0f19]">
          {children}
        </main>
      </div>

      {/* 3. Global Interactive Modals */}
      <SettingsModal />
      <NewProjectModal />
      <StageDetailsModal />
      <HealthModal health={health} />

      {/* 4. Global Toast Notifications */}
      <ToastContainer />
    </div>
  );
};
