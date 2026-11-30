import React from 'react';
import { Modal } from '../../components/common/Modal';
import { useStudio } from '../../context/StudioContext';
import { HealthStatusCard } from './HealthStatusCard';
import type { UseHealthCheckResult } from '../../hooks/useHealthCheck';
import { Activity } from 'lucide-react';

interface HealthModalProps {
  health: UseHealthCheckResult;
}

export const HealthModal: React.FC<HealthModalProps> = ({ health }) => {
  const { isHealthModalOpen, setIsHealthModalOpen } = useStudio();

  return (
    <Modal
      isOpen={isHealthModalOpen}
      onClose={() => setIsHealthModalOpen(false)}
      title="System Architecture & Backend Health"
      subtitle="Real-time FastAPI connectivity, ping latency, and compiler subsystem boundaries."
      icon={<Activity className="w-5 h-5 text-emerald-400" />}
      maxWidth="max-w-4xl"
    >
      <div className="py-2">
        <HealthStatusCard health={health} />
      </div>
    </Modal>
  );
};
