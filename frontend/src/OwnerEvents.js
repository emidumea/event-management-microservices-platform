import { useEffect, useState } from 'react';
import { eventApi, clientApi } from './api';
import { useNavigate } from 'react-router-dom';
import { jwtDecode } from 'jwt-decode';
import { getLink, cleanHateoasUrl } from './utils';
import './App.css';

function OwnerEvents() {
    const [myEvents, setMyEvents] = useState([]);
    const [selectedEventTickets, setSelectedEventTickets] = useState([]);
    const [selectedEventPackets, setSelectedEventPackets] = useState(null);
    const [clientDetails, setClientDetails] = useState(null);
    const [loading, setLoading] = useState(true);

    const [editingEvent, setEditingEvent] = useState(null);
    const [editFormData, setEditFormData] = useState({ nume: '', descriere: '', locatie: '', numar_locuri: 0 });
    
    const navigate = useNavigate();

    useEffect(() => {
        fetchMyEvents();
    }, []);

    const fetchMyEvents = async () => {
        try {
            const token = localStorage.getItem('token');
            if (!token) {
                navigate('/login');
                return;
            }

            const decoded = jwtDecode(token);
            const currentOwnerId = decoded.user_id;

            const response = await eventApi.get(`/events`);

            const owned = response.data.filter(event => event.id_owner === currentOwnerId);
            setMyEvents(owned);
        }
        catch (err) {
            console.error("Error fetching events:", err);
        }
        finally {
            setLoading(false);
        }
    };

    const handleViewSales = async (event) => {
        try {
            const ticketsHref = getLink(event._links, 'tickets')

            if (!ticketsHref) {
                alert("Error: HATEOAS link for tickets not found.");
                return;
            }

            const relativeUrl = cleanHateoasUrl(ticketsHref, '/api/event-manager');
            console.log(`HATEOAS Event Sales: Navigating to tickets via ${relativeUrl}`);
            const res = await eventApi.get(relativeUrl);

            setSelectedEventTickets({
                eventId: event.id,
                eventName: event.nume,
                tickets: res.data
            });
            setClientDetails(null);
        }
        catch (err) {
            alert("Error fetching tickets: " + (err.response?.data?.detail || err.message));
        }
    };

    const handleViewClientInfo = async (ticket) => {
        try {
            const buyerHref = getLink(ticket._links, 'buyer');
            let clientData;

            if (buyerHref)
            {
                console.log("HATEOAS: Using 'buyer' link: ", buyerHref);
                const relativeUrl = cleanHateoasUrl(buyerHref, '/api/client-manager');
                const res = await clientApi.get(relativeUrl);
                clientData = res.data;
            }
            else
            {
                console.log("HATEOAS: 'buyer' link missing. Using fall back ID logic");
                if (!ticket.id_client)
                {
                    alert("This ticket is not associated with any client");
                    return;
                }

                const res = await clientApi.get(`/profile/by-user/${ticket.id_client}`);
                clientData = res.data;
            }

            setClientDetails(clientData);
        }
        catch (err) {
            if (err.response && err.response.status === 404) {
                alert("Client profile is empty.");
            }
            else
            {
                alert("Error fetching client profile: " + (err.response?.data?.detail || err.message));
            }
        }
    };
        
    const handleViewPackets = async (event) =>
    {
        try {
            const packetsHref = getLink(event._links, 'event_packets');

            if (!packetsHref)
            {
                alert("Cannot check packets for this event (HATEOAS missing)")
                console.log("HATEOAS: Missing packets link for this event");
                return;
            }

            const relativeUrl = cleanHateoasUrl(packetsHref, '/api/event-manager');
            console.log(`HATEOAS: Checking packets via ${relativeUrl}`);

            const res = await eventApi.get(relativeUrl);
            setSelectedEventPackets({
                eventName: event.nume,
                packets: res.data
            })
            setSelectedEventTickets([]);
            setClientDetails(null);
        }
        catch (err)
        {
            console.log(err);
            alert("Error fetching packets: " + (err.response?.data?.detail || err.message));
        }
    }

    const handleDeleteEvent = async (event) => {
        if (!window.confirm(`Are you sure you want to delete event "${event.nume}"?`)) {
            return;
        }

        try {
            const deleteHref = getLink(event._links, 'delete');
            if (!deleteHref) {
                alert("You cannot delete this event (Link missing or permission denied).");
                return;
            }

            const relativeUrl = cleanHateoasUrl(deleteHref, '/api/event-manager');

            await eventApi.delete(relativeUrl);

            alert("Event deleted successfully!");

            if (selectedEventTickets.eventId === event.id) 
                setSelectedEventTickets([]);

            if (selectedEventPackets && selectedEventPackets.eventName === event.nume) 
                setSelectedEventPackets(null);

            fetchMyEvents();
        } catch (err) {
            console.error("Delete event error", err);
            alert("Failed to delete event: " + (err.response?.data?.detail || err.message));
        }
    }

    const handleEditClick = (event) => {
        setEditingEvent(event);
        setEditFormData({
            nume: event.nume,
            descriere: event.descriere || '',
            locatie: event.locatie || '',
            numar_locuri: event.numar_locuri
        });
        window.scrollTo({ top: 0, behavior: 'smooth' });
    }

    const handleCancelEdit = () => {
        setEditingEvent(null);
        setEditFormData({ nume: '', descriere: '', locatie: '', numar_locuri: 0 });
    }

    const handleSaveEdit = async (e) => {
        e.preventDefault();
        try {
            const editHref = getLink(editingEvent._links, 'edit');
            if (!editHref) {
                alert("You cannot edit this event (HATEOAS link missing).");
                return;
            }

            const relativeUrl = cleanHateoasUrl(editHref, '/api/event-manager');

            await eventApi.put(relativeUrl, editFormData);

            alert("Event updated successfully!");
            setEditingEvent(null);
            fetchMyEvents();
        } catch (err) {
            console.error("Update error:", err);
            alert("Failed to update event: " + (err.response?.data?.detail || err.message));
        }
    }

    if (loading) return <div style={{textAlign: 'center', marginTop:'20px'}}>Loading...</div>;

    return (
        <div className="dashboard-container">
            <div className="dashboard-header">
                <h1 className='header-title'>My events</h1>
                <button className="btn-secondary" onClick={() => navigate('/dashboard')}>Back to Dashboard</button>
            </div>


            {editingEvent && (
                <div className="owner-panel" style={{marginBottom: '30px', border: '2px solid #ffc107'}}>
                    <h3 className="panel-title">Edit Event: {editingEvent.nume}</h3>
                    <form onSubmit={handleSaveEdit}>
                        <div className="form-group">
                            <label className="form-label">Event Name:</label>
                            <input type="text" className="form-input" value={editFormData.nume} onChange={(e) => setEditFormData({...editFormData, nume: e.target.value})} required />
                        </div>
                        <div className="form-group">
                            <label className="form-label">Location:</label>
                            <input type="text" className="form-input" value={editFormData.locatie} onChange={(e) => setEditFormData({...editFormData, locatie: e.target.value})} required />
                        </div>
                        <div className="form-group">
                            <label className="form-label">Description:</label>
                            <input type="text" className="form-input" value={editFormData.descriere} onChange={(e) => setEditFormData({...editFormData, descriere: e.target.value})} required />
                        </div>
                        <div className="form-group">
                            <label className="form-label">Seats available:</label>
                            <input type="number" className="form-input" min="1" value={editFormData.numar_locuri} onChange={(e) => setEditFormData({...editFormData, numar_locuri: e.target.value})} required />
                        </div>
                        <div style={{display:'flex', gap:'10px'}}>
                            <button type="submit" className="btn-success">Save Changes</button>
                            <button type="button" className="btn-secondary" onClick={handleCancelEdit}>Cancel</button>
                        </div>
                    </form>
                </div>
            )}

            {myEvents.length === 0 ? (
                <div className="event-details">You don't have any event created yet.</div>
            ) : (
                <div className="events-grid">
                    {myEvents.map((event) => {
                        const hasTicketsLink = getLink(event._links, 'tickets');
                        const hasPacketsLink = getLink(event._links, 'event_packets');

                        const hasEditLink = getLink(event._links, 'edit');
                        const hasDeleteLink = getLink(event._links, 'delete');
                        
                        return (
                            <div key={event.id} className="event-card">
                            <h4 className="panel-title">{event.nume}</h4>
                            <div className="event-info">
                                <div><strong>Location:</strong> {event.locatie}</div>
                                <div><strong>Total seats:</strong> {event.numar_locuri}</div>
                            </div>
                            <div style={{display: 'flex', gap: '10px'}}>
                            {hasTicketsLink ? (
                                <button className="btn-primary" onClick={() => handleViewSales(event)}>View ticket sales</button>
                                ) : (
                                    <span style={{fontSize: '0.8em', color: 'gray'}}>Sales view unavailable</span>
                                )}

                            {hasPacketsLink && (
                                <button className="btn-primary" onClick={() => handleViewPackets(event)}>Check packets</button>
                            )}

                            </div>


                            <div style={{display: 'flex', gap: '10px'}}>
                                {hasEditLink && (
                                    <button className="btn-secondary" onClick={() => handleEditClick(event)}>Edit event</button>
                                )}

                                {hasDeleteLink && (
                                    <button className="btn-danger" onClick={() => handleDeleteEvent(event)}>Delete event</button>
                                    )}
                            </div>
                            
                        </div>
                        );
                    })}
                </div>
            )}

            {selectedEventPackets && (
                <div className="tickets-section">
                    <h3 className="panel-title">Packets including "{selectedEventPackets.eventName}"</h3>
                    {selectedEventPackets.packets.length === 0 ? (
                        <div className="event-details">This event is not part of any packet.</div>
                    ) : (
                        <div className="event-grid">
                            {selectedEventPackets.packets.map(pkt => (
                                <div key={pkt.id} className="event-card">
                                    <h4>{pkt.nume}</h4>
                                    <p>{pkt.descriere}</p>
                                    <div><strong>Available tickets:</strong> {pkt.numar_locuri}</div>
                                </div>
                            ))}
                        </div>
                    )}
                    <button className="btn-secondary" onClick={() => setSelectedEventPackets(null)}>Close packets view</button>
                </div>
            )}
            
            {selectedEventTickets.tickets && (
                <div className="tickets-section">
                    <h3 className="panel-title">Tickets sold for "{selectedEventTickets.eventName}"</h3>
                    {selectedEventTickets.tickets.length === 0 ? (
                        <div className="event-details">No tickets sold yet for this event.</div>
                    ) : (
                        <table className="tickets-table">
                            <thead>
                                <tr className="table-header">
                                    <th>Ticket Code</th>
                                    <th>Purchase Date:</th>
                                    <th>Client ID</th>
                                    <th>Actions</th>
                                </tr>
                            </thead>
                            <tbody>
                                {selectedEventTickets.tickets.map((ticket) => (
                                    <tr key={ticket.cod} className="table-row">
                                        <td>{ticket.cod}</td>
                                        <td>{new Date(ticket.data_achizitie).toLocaleString()}</td>
                                        <td>{ticket.id_client || 'N/A'}</td>
                                        <td>
                                            <button className="btn-secondary" onClick={() => handleViewClientInfo(ticket)}>View Client Info</button>
                                        </td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    )}
                    {clientDetails && (
                        <div className="client-details">
                            <h4 className="panel-title">Client Details</h4>
                            <div><strong>Name:</strong> {clientDetails.nume} {clientDetails.prenume}</div>
                            <div><strong>Email:</strong> {clientDetails.email}</div>
                            <button className="btn-secondary" onClick={() => setClientDetails(null)}>Close Client Details</button>
                        </div>
                    )}
                    <div className="client-details">
                        <button className="btn-secondary" onClick={() => setSelectedEventTickets([])}>Clear ticket list</button>
                    </div>
                </div>
            )}
        </div>
    );
}

export default OwnerEvents;