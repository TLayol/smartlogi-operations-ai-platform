import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider } from "./context/AuthContext";
import { PublicLayout } from "./pages/public/PublicLayout";
import { PublicFaqPage, PublicHomePage, PublicRequestPage, PublicServicesPage, PublicTrackingPage } from "./pages/public/PublicPages";
import { PublicDocumentsPage } from "./pages/public/PublicDocumentsPage";
import { LoginPage } from "./pages/portal/LoginPage";
import { PortalLayout } from "./pages/portal/PortalLayout";
import { DashboardPage } from "./pages/portal/DashboardPage";
import { SalesPage } from "./pages/portal/SalesPage";
import { RentalPage, TransportPage } from "./pages/portal/TransportRentalPage";
import { PaymentsPage, WarehousePage } from "./pages/portal/WarehousePaymentsPage";
import { AdminPage } from "./pages/portal/AdminPage";
import { DocumentsPage } from "./pages/portal/DocumentsPage";

export const App: React.FC = () => {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          {/* Public Website (GST) */}
          <Route element={<PublicLayout />}>
            <Route path="/" element={<PublicHomePage />} />
            <Route path="/services" element={<PublicServicesPage />} />
            <Route path="/request" element={<PublicRequestPage />} />
            <Route path="/tracking" element={<PublicTrackingPage />} />
            <Route path="/policies" element={<PublicDocumentsPage />} />
            <Route path="/policies/:docCode" element={<PublicDocumentsPage />} />
            <Route path="/faq" element={<PublicFaqPage />} />
          </Route>

          {/* Internal Portal Auth */}
          <Route path="/portal/login" element={<LoginPage />} />

          {/* Internal Operations Portal */}
          <Route path="/portal" element={<PortalLayout />}>
            <Route index element={<Navigate to="/portal/dashboard" replace />} />
            <Route path="dashboard" element={<DashboardPage />} />
            <Route path="sales" element={<SalesPage />} />
            <Route path="transport" element={<TransportPage />} />
            <Route path="rental" element={<RentalPage />} />
            <Route path="warehouse" element={<WarehousePage />} />
            <Route path="payments" element={<PaymentsPage />} />
            <Route path="documents" element={<DocumentsPage />} />
            <Route path="admin" element={<AdminPage />} />
          </Route>

          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
};

export default App;
