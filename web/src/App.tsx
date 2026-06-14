import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { CustomerWorkspaceRoute, HomeRoute } from './routes/CustomerRoutes';
import { OfficerInboxRoute, OfficerPacketRoute } from './routes/OfficerRoutes';
import './styles.css';

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<HomeRoute />} />
        <Route path="/customer" element={<CustomerWorkspaceRoute />} />
        <Route path="/customer/cases/:caseId" element={<CustomerWorkspaceRoute />} />
        <Route path="/officer" element={<OfficerInboxRoute />} />
        <Route path="/officer/cases/:caseId/gates/:gateId" element={<OfficerPacketRoute />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  );
}
