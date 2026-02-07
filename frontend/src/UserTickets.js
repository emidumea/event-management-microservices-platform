import { useEffect, useState, useCallback } from 'react';
import { clientApi, eventApi } from './api';
import { useNavigate, useLocation } from 'react-router-dom';
import { getLink, cleanHateoasUrl } from './utils';
import './App.css';

function UserTickets() {
    const [tickets, setTickets] = useState([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState('');
    const navigate = useNavigate();
    const location = useLocation();

    const fetchTickets = useCallback(async () => {
        setLoading(true);
        try {
            let ticketsApiUrl = '';

            if (location.state && location.state.apiLink) {
                ticketsApiUrl = cleanHateoasUrl(location.state.apiLink, '/api/client-manager');
            }
            else {
                const profileResponse = await clientApi.get('/profile/me');
                const ticketsHref = getLink(profileResponse.data._links, 'tickets');
                
                if (!ticketsHref) {
                    throw new Error("HATEOAS link for tickets not found in /profile/me response.");
                }

                ticketsApiUrl = cleanHateoasUrl(ticketsHref, '/api/client-manager');
            }

            const ticketsResponse = await clientApi.get(ticketsApiUrl);
            setTickets(ticketsResponse.data);
        }
        catch (err) {
            console.error(err);
            if (err.response && err.response.status === 404) {
                setError("Couldn't find the profile / tickets for this profile.");
            }
            else {
                setError('An error occurred while fetching the tickets.');
            }
        }
        finally {
            setLoading(false);
        }
    }, [location.state]);

    useEffect(() => {
        fetchTickets();
    }, [fetchTickets]);

    const handleRefundTicket = async (ticket) => {
        if (!window.confirm(`Are you sure you want to refund the ticket for "${ticket.nume_entitate}"?`)) {
            return;
        }

        try {
            const refundHref = getLink(ticket._links, 'refund');
            
            if (!refundHref) {
                alert("Refund option not available for this ticket.");
                return;
            }

            const relativeUrl = cleanHateoasUrl(refundHref, '/api/event-manager');

            await eventApi.delete(relativeUrl);
            
            alert("Ticket refunded successfully.");
            fetchTickets();
        }
        catch (err) {
            console.error(err);
            alert("Failed to refund ticket: " + (err.response?.data?.detail || err.message));
        }
    }

    if (loading) return <div style={{textAlign: 'center', marginTop:'20px'}}>Loading...</div>;

    return (
        <div className="dashboard-container">
            <div className="dashboard-header">
                <h1 className='header-title'>My tickets</h1>
                <button className="btn-secondary" onClick={() => navigate('/dashboard')}>Back to Dashboard</button>
            </div>

            {error && <div className="auth-error">{error}</div>}
            {!error && tickets.length === 0 && <div className="event-details">You have no tickets.</div>}

            <div className="tickets-list">
                {tickets.map((ticket) => {
                    const canRefund = getLink(ticket._links, 'refund');

                    return (
                    <div key={ticket.cod_bilet} className="ticket-card">
                        <div className="ticket-info">
                            <div><strong>Ticket code:</strong> {ticket.cod_bilet}</div>
                            <div><strong>{ticket.nume_entitate}</strong></div>
                            <div><strong>Location:</strong> {ticket.locatie}</div>
                            <div><strong>Purchase date:</strong> {new Date(ticket.data_achizitie).toLocaleString()}</div> < br/>
                        </div>
                            
                        {canRefund && (
                            <button className="btn-danger" onClick={() => handleRefundTicket(ticket)}>Refund</button>
                        )}
                    </div>
                )})}
            </div>
        </div>
    );
}

export default UserTickets;