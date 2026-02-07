import { useEffect, useState } from 'react';
import { eventApi, clientApi, authApi } from './api';
import { useNavigate } from 'react-router-dom';
import { jwtDecode } from 'jwt-decode';
import { getLink, cleanHateoasUrl } from './utils';
import './App.css';

function Dashboard() {
    const [user, setUser] = useState(null);
    const [events, setEvents] = useState([]);
    const [packets, setPackets] = useState([]);
    const [loading, setLoading] = useState(true);

    const [viewingPackets, setViewingPackets] = useState(null); // pt pachetele din care face un event
    const [viewingPacketEvents, setViewingPacketEvents] = useState(null); // pt evenimentele incluse intr-un pachet

    const [error, setError] = useState('');
    const [clientProfile, setClientProfile] = useState(null);

    const [showProfileForm, setShowProfileForm] = useState(false);
    const [profileData, setProfileData] = useState({ nume: '', prenume: '' });

    const [showEventForm, setShowEventForm] = useState(false);
    const [eventData, setEventData] = useState({ nume: '', descriere: '', locatie: '', numar_locuri: 0 });

    const [eventFilters, setEventFilters] = useState({ name: '', location: '' });
    const [packetFilters, setPacketFilters] = useState({ type: '', available_tickets: '' });


    const [eventPage, setEventPage] = useState(1);
    const [packetPage, setPacketPage] = useState(1);
    const [itemsPerPage, setItemsPerPage] = useState(5); 

    const navigate = useNavigate();

    useEffect(() => {
        const token = localStorage.getItem('token');
        if (!token)
        {
            navigate('/login');
            return;
        }

        try {
            const decoded = jwtDecode(token);
            setUser(decoded);

            if (decoded.role === 'client')
                fetchClientProfile();
                //fetchClientId();
            fetchEvents(1, itemsPerPage);
            fetchPackets(1, itemsPerPage);
        }
        catch (e)
        {
            console.error("Invalid token:", e);
            localStorage.removeItem('token');
            navigate('/login');
        }
        finally
        {
            setLoading(false);
        }

    }, []);

    const fetchClientProfile = async () => {
        try {
            const response = await clientApi.get('/profile/me');
            if (response.data && response.data._id)
            {
                setClientProfile(response.data);
                console.log("Client profile loaded via hateoas");
            }
        }
        catch (err)
        {
            if (err.response && err.response.status === 404)
            {
                console.log("Client profile not found for the user.");
                setClientProfile(null);
            }
            else
            {
                console.error("Error fetching client profile:", err);
            }
        }
    }

    const fetchEvents = async (page = 1, limit = itemsPerPage, filters = eventFilters) => {
        try {
            let query = `/events/?page=${page}&items_per_page=${limit}`;
            if (filters.name) query += `&name=${filters.name}`;
            if (filters.location) query += `&location=${filters.location}`;


            const response = await eventApi.get(query);

            if (response.data.length === 0 && page > 1) {
                setEventPage(page - 1);
                fetchEvents(page - 1, limit, filters);
                return; 
            }

            setEvents(response.data);
            setEventPage(page);
        }
        catch (err)
        {
            console.error("Error loading the events:", err);
        }
    };

    const fetchPackets = async (page = 1, limit = itemsPerPage, filters = packetFilters) => {
        try {
            let query = `/event-packets/?page=${page}&items_per_page=${limit}`;
            if (filters.type) query += `&type=${filters.type}`;
            if (filters.available_tickets) query += `&available_tickets=${filters.available_tickets}`;
            
            const response = await eventApi.get(query);

            if (response.data.length === 0 && page > 1) {
                setPacketPage(page - 1);
                fetchPackets(page - 1, limit, filters);
                return;
            }

            setPackets(response.data);
            setPacketPage(page);
        }
        catch (err) {
            console.error("Error loading packets:", err);
        }
    };


    const handleSearchEvents = (e) => {
        e.preventDefault();
        setEventPage(1);
        fetchEvents(1, itemsPerPage, eventFilters);
    };

    const handleSearchPackets = (e) => {
        e.preventDefault();
        setPacketPage(1);
        fetchPackets(1, itemsPerPage, packetFilters);
    };

    const handleItemsPerPageChange = (e) => {
        const newLimit = parseInt(e.target.value);
        setItemsPerPage(newLimit);

        setEventPage(1);
        setPacketPage(1);
        fetchEvents(1, newLimit, eventFilters);
        fetchPackets(1, newLimit, packetFilters);
    };
    const handleLogout = async () => {
        try {
            const token = localStorage.getItem('token');

            if (token) {
                await authApi.post('/logout', { token: token });
                console.log("Server logout successful (Token Blacklisted)");
            }
        } 
        catch (err) {
            console.warn("Server logout failed or endpoint missing:", err);
        }
        finally {
            localStorage.removeItem('token');
            navigate('/login');
        }

    };

    // --- Client actions ---
     const handleCreateProfile = async (e) => {
        e.preventDefault();
        try {
            const payload = {
                email: user.email,
                nume: profileData.nume,
                prenume: profileData.prenume,
            };

            const response = await clientApi.post('/profile/', payload);

            setClientProfile(response.data);
            setShowProfileForm(false);

            alert("Profile created successfully! You can now buy tickets.");
        }
        catch (err)
        {
            console.error("Error creating profile:", err);
            let errorMessage = "Unknown error";
            if (err.response && err.response.data) 
            {
                if (err.response.data.detail) 
                {
                    errorMessage = err.response.data.detail;
                } 
                else if (err.response.data.message) 
                {
                    errorMessage = err.response.data.message;
                }
                 else 
                {
                    errorMessage = JSON.stringify(err.response.data);
                }
            } else if (err.message) {
                errorMessage = err.message;
            }

            alert("Failed to create profile: " + errorMessage + "\nPlease try again.");
        }
    };
    const handleBuy = async (itemId, type) => {
        if (!clientProfile)
        {
            setShowProfileForm(true);
            alert("You need to create a client profile before buying tickets.");
            return;
        }

        try {
            const ticketsHref = getLink(clientProfile._links, 'bilete');

            if (!ticketsHref) {
                throw new Error("HATEOAS link for 'bilete' not found in profile.");
            }

            const relativeUrl = cleanHateoasUrl(ticketsHref, '/api/client-manager');

            console.log(`HATEOAS Buy: Using link ${ticketsHref} -> calling ${relativeUrl}`);

            const payload ={};

            if (type === 'event')
                payload.eveniment_id = itemId;

            if (type === 'packet')
                payload.pachet_id = itemId;
            
            await clientApi.post(relativeUrl, payload);
            alert("Ticket purchased successfully!");

            await fetchEvents(eventPage, itemsPerPage, eventFilters);
            await fetchPackets(packetPage, itemsPerPage, packetFilters);
            if (viewingPackets) {
                setViewingPackets(null); 
            }
            if (viewingPacketEvents) {
                setViewingPacketEvents(null);
            }
            
        }
        catch (err)
        {
            console.error("Error purchasing ticket:", err);
            alert("Failed to purchase ticket: " + (err.response?.data?.detail || err.message) + ". Please try again.");
        }
        
    };

    const navigateToTickets = () => {
        if (clientProfile)
        {
            const ticketsHref = getLink(clientProfile._links, 'bilete');
            if (ticketsHref) {
                navigate('/my-tickets', { state: { apiLink : ticketsHref } });
            }
            else
            {
                alert("Error: HATEOAS link for tickets not found.");
            }
        }
    }

    const handleCheckPackets = async (event) =>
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
            setViewingPackets({
                eventName: event.nume,
                packets: res.data
            });

            setTimeout(() => {
                const element = document.getElementById('packets-viewer');
                if (element)
                    element.scrollIntoView({behavior: 'smooth'});
            }, 100);
        }
        catch (err)
        {
            console.log(err);
            alert("Error fetching packets: " + (err.response?.data?.detail || err.message));
        }
    }

    const handleCheckPacketEvents = async (packet) =>
    {
        try {
            const eventsHref = getLink(packet._links, 'events');

            if (!eventsHref)
            {
                alert("Cannot check events for this packet (HATEOAS missing)")
                console.log("HATEOAS: Missing events link for this packet");
                return;
            }

            const relativeUrl = cleanHateoasUrl(eventsHref, '/api/event-manager');
            console.log(`HATEOAS: Checking events for packet ${packet.id} via ${relativeUrl}`);

            const res = await eventApi.get(relativeUrl);
            setViewingPacketEvents({
                packetName: packet.nume,
                events: res.data
            });

            setTimeout(() => {
                const element = document.getElementById('packet-events-viewer');
                if (element)
                    element.scrollIntoView({behavior: 'smooth'});
            }, 100);
        }
        catch (err)
        {
            console.log(err);
            alert("Error fetching packet events: " + (err.response?.data?.detail || err.message));
        }
    }
    // --- Owner actions ---
    const handleCreateEvent = async (e) => {
        e.preventDefault();
        try {
            await eventApi.post('/events/', eventData);
            alert("Event created successfully!");
            setShowEventForm(false);
            setEventData({ nume: '', descriere: '', locatie: '', numar_locuri: 0 });
            fetchEvents();
        }
        catch(err)
        {
            console.error("Error creating event:", err);
            alert("Failed to create event: " + (err.response?.data?.detail || err.message) + ". Please try again.");
        }
    };

    if (loading) return <div style={{textAlign: 'center', marginTop:'20px'}}>Loading...</div>;

    return (
        <div className="dashboard-container">
            <header className="dashboard-header">
                <h1 className='header-title'>Event Platform</h1>
                <div className='user-info'>
                    <span>Welcome, <strong>{user?.sub}</strong></span>
                    <button onClick={handleLogout} className="btn-logout">Logout</button>
                </div>
            </header>
        { showProfileForm && (
            <div className="client-panel">
                <h3 className="panel-title">Create Client Profile</h3>
                <form onSubmit={handleCreateProfile}>
                    <div className="form-group">
                        <label className="form-label">First Name:</label>
                        <input type="text" className="form-input" value={profileData.nume} onChange={(e) => setProfileData({...profileData, nume: e.target.value})} required />
                    </div>
                    <div className="form-group">
                        <label className="form-label">Last Name:</label>
                        <input type="text" className="form-input" value={profileData.prenume} onChange={(e) => setProfileData({...profileData, prenume: e.target.value})} required />
                    </div>
                    <button type="submit" className="btn-success">Create Profile</button>
                    <button type="button" className="btn-secondary" onClick={() => setShowProfileForm(false)}>Cancel</button>
                </form>
            </div>
        )}
        { showEventForm && (
            <div className="owner-panel">
                <h3 className="panel-title">Create New Event</h3>
                <form onSubmit={handleCreateEvent}>
                    <div className="form-group">
                        <label className="form-label">Event Name:</label>
                        <input type="text" className="form-input" value={eventData.nume} onChange={(e) => setEventData({...eventData, nume: e.target.value})} required />
                    </div>

                    <div className="form-group">
                        <label className="form-label">Location:</label>
                        <input type="text" className="form-input" value={eventData.locatie} onChange={(e) => setEventData({...eventData, locatie: e.target.value})} required />
                    </div>
                    <div className="form-group">
                        <label className="form-label">Description:</label>
                        <input type="text" className="form-input" value={eventData.descriere} onChange={(e) => setEventData({...eventData, descriere: e.target.value})} required />
                    </div>
                    <div className="form-group">
                        <label className="form-label">Seats available:</label>
                        <input type="number" className="form-input" min="1" value={eventData.numar_locuri} onChange={(e) => setEventData({...eventData, numar_locuri: e.target.value})} required />
                    </div>
                    <button type="submit" className="btn-success">Publish event</button>
                    <button type="button" className="btn-secondary" onClick={() => setShowEventForm(false)}>Cancel</button>
                </form>
            </div>
        )}
        <div>
            {user?.role === 'client' && (
                <div className ="client-panel">
                    <h3 className="panel-title">Client panel</h3>
                    <p>Status client profile: {clientProfile ? <span style={{color:'green', fontWeight:'bold'}}>Active</span> : <span style={{color:'red', fontWeight:'bold'}}>Inactive</span>}</p>
                    <button className="panel-btn" onClick={() => navigate('/my-profile')}>My profile</button>
                    <button className="panel-btn" onClick={navigateToTickets} disabled={!clientProfile}>My tickets</button>
                </div>
            )}

            {user?.role === 'owner' && (
                <div className ="owner-panel">
                    <h3 className="panel-title">Owner panel</h3>
                    <button className="panel-btn" onClick = {() => setShowEventForm(true)}>Add new event</button> 
                    <button className="panel-btn" onClick={() => navigate('/owner/my-events')}>My events</button>
                    <button className="panel-btn" onClick={() => navigate('/owner/create-packet')}>My Packets and Sales</button>
                </div>
            )}
        </div>


        <div style={{maxWidth: '1200px', margin: '20px auto', padding: '0 20px', display: 'flex', justifyContent: 'flex-end', alignItems: 'center'}}>
                <label style={{marginRight: '10px', fontWeight: 'bold'}}>Items per page:</label>
                <select value={itemsPerPage} onChange={handleItemsPerPageChange} style={{padding: '5px', borderRadius: '4px', border: '1px solid #ccc'}}>
                    <option value="5">5</option>
                    <option value="10">10</option>
                    <option value="20">20</option>
                    <option value="50">50</option>
                </select>
        </div>

        {/* --- Event section and filters --- */}
        
        <h3 className='panel-title'>Available events</h3>
        <div className="filters-section">
            <form onSubmit={handleSearchEvents} className="filter-form">
                <div className="form-group">
                    <label className="form-label">Search by Name:</label>
                    <input type="text" className="form-input" value={eventFilters.name} onChange={(e) => setEventFilters({...eventFilters, name: e.target.value})} />
                </div>
                <div className="form-group">
                    <label className="form-label">Filter by location:</label>
                    <input type="text" className="form-input" value={eventFilters.location} onChange={(e) => setEventFilters({...eventFilters, location: e.target.value})} />
                </div>
                <button type="submit" className="btn-primary">Search</button>
                <button type="button" className="btn-secondary" onClick={() => { setEventFilters({ name: '', location: '' }); fetchEvents(); }}>Clear</button>
            </form>
        </div>
        

        {viewingPackets && (
            <div id="packets-viewer" className="tickets-section">
                <div className="events-grid">
                    <h3 className="panel-title">Packets for {viewingPackets.eventName}</h3>
                </div>
                <button className="btn-secondary" onClick={() => setViewingPackets(null)}>Close Deals</button>
            

                {viewingPackets.packets.length === 0 ? (
                    <p>This event is not part of any packet.</p>
                ) : (
                <div className="events-grid">
                    {viewingPackets.packets.map(pkt => (
                        <div key={pkt.id} className="event-card">
                            <h4>{pkt.nume}</h4>
                            <p>{pkt.descriere}</p>
                            <div className="event-details">
                                <strong>Events included:</strong> {pkt.evenimente ? pkt.evenimente.length : 0} <br />
                                <strong>Available tickets:</strong> {pkt.numar_locuri}
                            </div>
                            {user?.role === 'client' && (
                                <button onClick={() => handleBuy(pkt.id, 'packet')} className="btn-buy">Buy packet deal</button>
                            )}
                        </div>
                    ))}
                </div>
            )}
            </div>
        )}
        {events.length === 0 ? (
            <p>No events found.</p>
        ) : (
            <div className="events-grid">
                {events.map((ev) => {
                    const hasPacketsLink = getLink(ev._links, 'event_packets');

                    return (
                        <div key={ev.id} className="event-card">
                        <h4 className="event-title">{ev.nume}</h4>
                        <p className="event-description">{ev.descriere || 'No description'}</p>
                        <div className="event-details">
                            <strong>Location:</strong> {ev.locatie}<br />
                            <strong>Seats available:</strong> {ev.numar_locuri}
                        </div>

                        {user?.role === 'client' && (
                            <button onClick={() => handleBuy(ev.id, 'event')} className="btn-buy">Buy Ticket</button>
                        )}

                        {hasPacketsLink && (
                            <button onClick={() => handleCheckPackets(ev)} className="btn-secondary">Check included packets</button>
                        )}
                    </div>
                    )
                    
                })}

                <div className="pagination-controls">
                    <button className="btn-secondary" disabled={eventPage === 1} onClick={() => fetchEvents(eventPage - 1, itemsPerPage)}>Previous</button>
                    <span style={{margin: '0 15px', fontWeight: 'bold'}}>Page {eventPage}</span>
                    <button className="btn-secondary" disabled={events.length < itemsPerPage}onClick={() => fetchEvents(eventPage + 1, itemsPerPage)}>Next</button>
                 </div>
            </div>
        )}


        {/* --- Packet section and filters --- */}

        <h3 className='panel-title'>Available packets</h3>
        <div className="filters-section">
            <form onSubmit={handleSearchPackets}>
                <div className="form-group">
                    <label className="form-label">Search by description:</label>
                    <input type="text" className="form-input" value={packetFilters.type} onChange={(e) => setPacketFilters({...packetFilters, type: e.target.value})} />
                </div>
                <div className="form-group">
                    <label className="form-label">Filter by minimum available tickets:</label>
                    <input type="text" className="form-input" value={packetFilters.available_tickets} onChange={(e) => setPacketFilters({...packetFilters, available_tickets: e.target.value})} />
                </div>
                <button type="submit" className="btn-primary">Search</button>
                <button type="button" className="btn-secondary" onClick={() => { setPacketFilters({ type: '', available_tickets: '' }); fetchPackets(); }}>Clear</button>
            </form>
        </div>


        {viewingPacketEvents && (
            <div id="packet-events-viewer" className="tickets-section">
                <div className="events-grid">
                    <h3 className="panel-title">Events included in {viewingPacketEvents.eventName}</h3>
                </div>
                <button className="btn-secondary" onClick={() => setViewingPacketEvents(null)}>Close Events</button>
            

                {viewingPacketEvents.events.length === 0 ? (
                    <p>This packet has no events.</p>
                ) : (
                <div className="events-grid">
                    {viewingPacketEvents.events.map(ev => (
                        <div key={ev.id} className="event-card">
                            <h4>{ev.nume}</h4>
                            <p>{ev.descriere}</p>
                            <div className="event-details">
                                <strong>Location:</strong> {ev.locatie} <br />
                                <strong>Available tickets:</strong> {ev.numar_locuri}
                            </div>
                            {user?.role === 'client' && (
                                <button onClick={() => handleBuy(ev.id, 'event')} className="btn-buy">Buy ticket only for this event</button>
                            )}
                        </div>
                    ))}
                </div>
            )}
            </div>
        )}

        {packets.length === 0 ? (
            <p>No packets available at the moment.</p>
        ) : (
            <div className="events-grid">
                {packets.map((pkt) => {
                    const hasEventsLink = getLink(pkt._links, 'events');
                    return (
                    <div key={pkt.id} className="event-card">
                        <h4 className="event-title">{pkt.nume}</h4>
                        <p className="event-description">{pkt.descriere || 'No description'}</p>
                        <div className="event-details">
                            {pkt.evenimente && pkt.evenimente.length > 0 && (
                                <div className="event-description">
                                    <strong>Included events: </strong> {pkt.evenimente.map(e => e.nume).join(', ')}
                                </div>
                            )}
                            <div><strong>Total events:</strong> {pkt.evenimente ? pkt.evenimente.length : 0} <br /></div>
                            <div><strong>Tickets available:</strong> {pkt.numar_locuri}</div>
                        </div>

                        {user?.role === 'client' && (
                            <button onClick={() => handleBuy(pkt.id, 'packet')} className="btn-buy">Buy packet</button>
                        )}

                        {hasEventsLink && (
                            <button onClick={() => handleCheckPacketEvents(pkt)} className="btn-secondary">View included events</button>
                        )}
                    </div>
                    );
                })}

                <div className="pagination-controls">
                    <button className="btn-secondary" disabled={packetPage === 1} onClick={() => fetchPackets(packetPage - 1, itemsPerPage)}>Previous</button>
                    <span style={{margin: '0 15px', fontWeight: 'bold'}}>Page {packetPage}</span>
                    <button className="btn-secondary" disabled={packets.length < itemsPerPage}onClick={() => fetchPackets(packetPage + 1, itemsPerPage)}>Next</button>
                </div>
            </div>

            
        )}
        </div>

        
    );

}

export default Dashboard;