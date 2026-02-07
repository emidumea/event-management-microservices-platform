import logo from './logo.svg';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import Login from './Login';
import Register from './Register';
import Dashboard from './Dashboard';
import UserProfile from './UserProfile';
import UserTickets from './UserTickets';
import OwnerEvents from './OwnerEvents';
import OwnerPackets from "./OwnerPackets";
import GuestDashboard from './GuestDashboard';
import './App.css';

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<Login />} />
        <Route path="/register" element={<Register />} />
        <Route path="/dashboard" element={<Dashboard />} />
        <Route path="/" element={<Navigate to="/login" />} />
        <Route path="/my-profile" element={<UserProfile />} />
        <Route path="/my-tickets" element={<UserTickets />} />
        <Route path="/owner/my-events" element={<OwnerEvents />} />
        <Route path="/owner/create-packet" element={<OwnerPackets />} />
        <Route path="/guest" element={<GuestDashboard />} />
      </Routes>
    </BrowserRouter>
     
  );
}

export default App;
