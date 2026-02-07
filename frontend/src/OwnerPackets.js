import { useEffect, useState } from 'react';
import { eventApi, clientApi } from './api';
import { useNavigate } from 'react-router-dom';
import { jwtDecode } from 'jwt-decode';
import { getLink, cleanHateoasUrl } from './utils';
import './App.css';

function OwnerPackets() {
    const [myEvents, setMyEvents] = useState([]);
    const [myPackets, setMyPackets] = useState([]);

    const [packetData, setPacketData] = useState({ nume: '', descriere: '', locatie: '', numar_locuri: 0 });
    const [selectedEventIds, setSelectedEventIds] = useState([]);

    const [selectedPacketSales, setSelectedPacketSales] = useState(null);

    const [clientDetails, setClientDetails] = useState(null);
    const [loading, setLoading] = useState(true);

    const [editingPacket, setEditingPacket] = useState(null);
    const [editFormData, setEditFormData] = useState({ nume: '', descriere: '', locatie: '', numar_locuri: 0 });
    const [editSelectedEventIds, setEditSelectedEventIds] = useState([]);

    const navigate = useNavigate();

    useEffect(() => {
        fetchData();
    }, []);

    const fetchData = async () => {
        try {
            const token = localStorage.getItem('token');
            if (!token) {
                navigate('/login');
                return;
            }

            const decoded = jwtDecode(token);
            const currentOwnerId = decoded.user_id;

            const responseEvents = await eventApi.get(`/events`);
            if (responseEvents.data && Array.isArray(responseEvents.data))
            {
                const ownedEvents = responseEvents.data.filter(event => event.id_owner === currentOwnerId);
                setMyEvents(ownedEvents);
            }

            const responsePackets = await eventApi.get(`/event-packets`);
            if (responsePackets.data && Array.isArray(responsePackets.data)) {
                const ownedPackets = responsePackets.data.filter(pkt => pkt.id_owner === currentOwnerId);
                setMyPackets(ownedPackets);
            }

        }
        catch (err) {
            console.error("Error fetching events:", err);
        }
        finally {
            setLoading(false);
        }
    };

    const handleCheckboxChange = (id) => {
        if (selectedEventIds.includes(id)) {
            setSelectedEventIds(selectedEventIds.filter(eventId => eventId !== id));
        }
        else
        {
            setSelectedEventIds([...selectedEventIds, id]);
        }
    }

    const handleEditCheckboxChange = (id) => {
        if (editSelectedEventIds.includes(id)) {
            setEditSelectedEventIds(editSelectedEventIds.filter(eventId => eventId !== id));
        }
        else {
            setEditSelectedEventIds([...editSelectedEventIds, id]);
        }
    }
    
    const handleCreatePacket = async (e) => {
        e.preventDefault();
        try {
            const payload = {
                ...packetData,
                numar_locuri: parseInt(packetData.numar_locuri),
                id_uri_evenimente: selectedEventIds
            };

            await eventApi.post('/event-packets', payload);
            alert("Packet created successfully!");

            setPacketData({ nume: '', descriere: '', locatie: '', numar_locuri: 0 });
            setSelectedEventIds([]);
            fetchData();
        }
        catch (err) {
            alert("Error creating packet: " + (err.response?.data?.detail || err.message));
        }
    };

    const handleViewSales = async (packet) => {
        try {
            const ticketsHref = getLink(packet._links, 'tickets');

            if (!ticketsHref) {
                alert("Error: HATEOAS link for tickets not found.");
                return;
            }
            const relativeUrl = cleanHateoasUrl(ticketsHref, '/api/event-manager');
            console.log(`HATEOAS Packet Sales: Navigating to tickets via ${relativeUrl}`);

            const res = await eventApi.get(relativeUrl);
            const tickets =  res.data;

            const profilesMap = {};

            await Promise.all(tickets.map(async (ticket) => {
                const clientId = ticket.id_client;
                if (!clientId) return; 
                if (profilesMap[clientId]) return;

                try {
                    const buyerHref = getLink(ticket._links, 'buyer');
                    if (buyerHref) 
                    {
                        console.log(`HATEOAS: Fetching buyer for ticket ${ticket.cod} via link ${buyerHref}`);

                        const clientUrl = cleanHateoasUrl(buyerHref, '/api/client-manager');
                        const profileRes = await clientApi.get(clientUrl);
                        profilesMap[clientId] = profileRes.data;
                    }
                    else
                    {
                        console.warn("HATEOAS missing buyer link, using ID fallback");
                        const profileRes = await clientApi.get(`/profile/by-user/${clientId}`);
                        profilesMap[clientId] = profileRes.data;
                    }
                    
                }
                catch (err) {
                    console.error("Error fetching client details", err);
                    profilesMap[clientId] = { nume: 'N/A', email: 'N/A' };
                }
        }));
            const attendeesList = tickets.map(t => ({
                code: t.cod,
                date: t.data_achizitie,
                clientName: `${profilesMap[t.id_client]?.nume || 'N/A'} ${profilesMap[t.id_client]?.prenume || ''}`,
                clientEmail: profilesMap[t.id_client]?.email,
                idClient: t.id_client
            }));
            setSelectedPacketSales({ name: packet.nume, list: attendeesList})
            setClientDetails(null);

        }
        catch (err) {
            alert("Error fetching tickets: " + (err.response?.data?.detail || err.message));
        }

    }

    const handleDeletePacket = async (packet) => {
        if (!window.confirm(`Are you sure you want to delete packet "${packet.nume}"?`)) 
            return;

        try {
            const deleteHref = getLink(packet._links, 'delete');
            if (!deleteHref) {
                alert("You cannot delete this packet (Link missing).");
                return;
            }
            
            const relativeUrl = cleanHateoasUrl(deleteHref, '/api/event-manager');
            await eventApi.delete(relativeUrl);
            
            alert("Packet deleted!");
            fetchData();

            if (selectedPacketSales && selectedPacketSales.name === packet.nume) 
                setSelectedPacketSales(null);

        } catch(err) {
            console.error(err);
            alert("Delete failed: " + (err.response?.data?.detail || err.message));
        }
    }

    const handleEditClick = (packet) => {
        setEditingPacket(packet);
        setEditFormData({
            nume: packet.nume,
            descriere: packet.descriere || '',
            locatie: packet.locatie || '',
            numar_locuri: packet.numar_locuri
        });

        const existingIds = packet.evenimente ? packet.evenimente.map(ev => ev.id) : [];
        setEditSelectedEventIds(existingIds);
        
        window.scrollTo({ top: 0, behavior: 'smooth' });
    }

    const handleCancelEdit = () => {
        setEditingPacket(null);
        setEditFormData({ nume: '', descriere: '', locatie: '', numar_locuri: 0 });
        setEditSelectedEventIds([]);
    }

    const handleSaveEdit = async (e) =>
    {
        e.preventDefault();
        try {
            const editHref = getLink(editingPacket._links, 'edit');
            if (!editHref) {
                alert("Edit link missing.");
                return;
            }

            const payload = {
                ...editFormData,
                numar_locuri: parseInt(editFormData.numar_locuri),
                id_uri_evenimente: editSelectedEventIds
            };

            const relativeUrl = cleanHateoasUrl(editHref, '/api/event-manager');
            await eventApi.put(relativeUrl, payload);

            alert("Packet updated!");
            setEditingPacket(null);
            fetchData();
        }
        catch(err) {
            console.error(err);
            alert("Update failed: " + (err.response?.data?.detail || err.message));
        }
    }
    if (loading) return <div style={{textAlign: 'center', marginTop:'20px'}}>Loading...</div>;

    return (
        <div className="dashboard-container">
            <div className="dashboard-header">
                <h1 className='header-title'>My packets</h1>
                <button className="btn-secondary" onClick={() => navigate('/dashboard')}>Back to Dashboard</button>
            </div>


            {editingPacket && (
                <div className="owner-panel">
                    <h3 className="panel-title">Edit Packet: {editingPacket.nume}</h3>
                    <form onSubmit={handleSaveEdit}>
                        <div className="form-group">
                            <label className="form-label">Packet Name:</label>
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
                            <label className="form-label">Tickets available:</label>
                            <input type="number" className="form-input" min="1" value={editFormData.numar_locuri} onChange={(e) => setEditFormData({...editFormData, numar_locuri: e.target.value})} required />
                        </div>

                        <h4>Modify included events:</h4>
                        <div className="events-grid">
                            {myEvents.map(event => {
                                const isSelected = editSelectedEventIds.includes(event.id);
                                return (
                                    <div key={event.id} className="event-card" onClick={() => handleEditCheckboxChange(event.id)} style={{cursor: 'pointer', border: isSelected ? '2px solid blue' : '1px solid #ddd'}}>
                                        <strong>{event.nume}</strong>
                                        <br/><small>Seats: {event.numar_locuri}</small>
                                    </div>
                                );
                            })}
                        </div>

                        <div style={{display:'flex', gap:'10px'}}>
                            <button type="submit" className="btn-success">Save Changes</button>
                            <button type="button" className="btn-secondary" onClick={handleCancelEdit}>Cancel</button>
                        </div>
                    </form>
                </div>
            )}

            {myPackets.length === 0 ? (
                <div className="event-details">You don't have any packet created yet.</div>
            ) : (
                <div className="events-grid">
                    {myPackets.map((pk) => {
                        const hasSalesLink = getLink(pk._links, 'tickets');
                        const hasEditLink = getLink(pk._links, 'edit');
                        const hasDeleteLink = getLink(pk._links, 'delete');

                        return (
                            <div key={pk.id} className="event-card">
                            <h4 className="panel-title">{pk.nume}</h4>
                                <div className="event-info">
                                    <div><strong>Location:</strong> {pk.locatie}</div>
                                    <div><strong>Total seats:</strong> {pk.numar_locuri}</div>
                                </div>
                                
                            {hasSalesLink ? (
                                <button className="btn-primary" onClick={() => handleViewSales(pk)}>View ticket sales</button>
                                ) : (
                                    <span style={{fontSize: '0.8em', color: 'gray'}}>Sales info restricted</span>
                                )}

                                <div style={{display: 'flex', gap: '10px'}}>
                                    {hasEditLink && (
                                        <button className="btn-secondary" onClick={() => handleEditClick(pk)}>Edit Packet</button>
                                    )}
                                    {hasDeleteLink && (
                                        <button className="btn-danger" onClick={() => handleDeletePacket(pk)}>Delete Packet</button>
                                    )}
                                </div>
                            </div>
                        
                        );
                    })}
                </div>
            )}

            {selectedPacketSales && (
                <div className="tickets-section">
                    <h3 className="panel-title">Tickets sold for "{selectedPacketSales.name}"</h3>
                    {selectedPacketSales.list.length === 0 ? (
                        <div className="event-details">No tickets sold yet for this packet.</div>
                    ) : (
                        <table className="tickets-table">
                            <thead>
                                <tr className="table-header">
                                    <th>Client name</th>
                                    <th>Client email</th>
                                    <th>Purchase date</th>
                                    
                                </tr>
                            </thead>
                            <tbody>
                                {selectedPacketSales.list.map((item, idx) => (
                                    <tr key={idx} className="table-row">
                                        <td>{item.clientName}</td>
                                        <td>{item.clientEmail || 'N/A'}</td>
                                        <td>{new Date(item.date).toLocaleDateString()}</td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    )}
                    <div className="client-details">
                        <button className="btn-secondary" onClick={() => setSelectedPacketSales(null)}>Clear ticket list</button>
                    </div>
                </div>
            )}

            <div className="owner-panel">
                <h3 className="panel-title">Create New Packet</h3>
                <form onSubmit={handleCreatePacket}>
                    <div className="form-group">
                        <label className="form-label">Packet Name:</label>
                        <input type="text" className="form-input" value={packetData.nume} onChange={(e) => setPacketData({...packetData, nume: e.target.value})} required />
                    </div>

                    <div className="form-group">
                        <label className="form-label">Location:</label>
                        <input type="text" className="form-input" value={packetData.locatie} onChange={(e) => setPacketData({...packetData, locatie: e.target.value})} required />
                    </div>
                    <div className="form-group">
                        <label className="form-label">Description:</label>
                        <input type="text" className="form-input" value={packetData.descriere} onChange={(e) => setPacketData({...packetData, descriere: e.target.value})} required />
                    </div>
                    <div className="form-group">
                        <label className="form-label">Tickets available:</label>
                        <input type="number" className="form-input" min="1" value={packetData.numar_locuri} onChange={(e) => setPacketData({...packetData, numar_locuri: e.target.value})} required />
                    </div>

                    <h4>Choose events:</h4>
                    {myEvents.map(event => (
                        <div key={event.id} className="event-card" onClick={() => handleCheckboxChange(event.id)} style={{cursor: 'pointer', border: selectedEventIds.includes(event.id) ? '2px solid blue' : '1px solid #ddd'}}>
                            <strong>{event.nume} (Locuri: {event.numar_locuri})</strong>
                        </div>

                    ))}
                    <button type="submit" className="btn-success">Publish packet</button>
                </form>
            </div>
        </div>
    );
}

export default OwnerPackets;