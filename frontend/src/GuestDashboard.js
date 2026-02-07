import { useEffect, useState, useCallback } from 'react';
import { eventApi } from './api';
import { useNavigate } from 'react-router-dom';
import { getLink, cleanHateoasUrl } from './utils';
import './App.css';

function GuestDashboard() {
    const [events, setEvents] = useState([]);
    const [packets, setPackets] = useState([]);
    const [loading, setLoading] = useState(true);
    
    const [viewingPackets, setViewingPackets] = useState(null); 
    const [viewingPacketEvents, setViewingPacketEvents] = useState(null);

    const [eventFilters, setEventFilters] = useState({ name: '', location: '' });
    const [packetFilters, setPacketFilters] = useState({ type: '', available_tickets: '' });

    const navigate = useNavigate();

    
    useEffect(() => {
        fetchEvents();
        fetchPackets();
        setLoading(false);
    }, []);

    const fetchEvents = async (filters = {}) => {
        try {
            let query = '/events/?page=1&items_per_page=50';
            if (filters.name) query += `&name=${filters.name}`;
            if (filters.location) query += `&location=${filters.location}`;


            const response = await eventApi.get(query);
            setEvents(response.data);
        }
        catch (err)
        {
            console.error("Error loading the events:", err);
        }
    };

    const fetchPackets = async (filters = {}) => {
        try {
            let query = '/event-packets/?page=1&items_per_page=50';
            if (filters.type) query += `&type=${filters.type}`;
            if (filters.available_tickets) query += `&available_tickets=${filters.available_tickets}`;
            const response = await eventApi.get(query);
            setPackets(response.data);
        }
        catch (err)
        {
            console.error("Error loading the packets:", err);
        }
    };

    const handleSearchEvents = (e) => {
        e.preventDefault();
        fetchEvents(eventFilters);
    };

    const handleSearchPackets = (e) => {
        e.preventDefault();
        fetchPackets(packetFilters);
    };

    const handleLoginRedirect = () => {
        navigate('/login');
    };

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
    
    if (loading) return <div style={{textAlign: 'center', marginTop:'20px'}}>Loading...</div>;


    return (
        <div className="dashboard-container">
            <header className="dashboard-header">
                <h1 className='header-title'>Event Platform</h1>
                <div className='user-info'>
                    <span>You are viewing as a <strong>guest</strong></span>
                    <button onClick={handleLoginRedirect} className="btn-logout">Login</button>
                </div>
            </header>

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
                            <div className="btn-secondary">Log in to purchase</div>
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
                        {hasPacketsLink && (
                            <button onClick={() => handleCheckPackets(ev)} className="btn-secondary">Check included packets</button>
                        )}
                    </div>
                    )
                    
                })}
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
                            <div className="btn-secondary">Log in to purchase</div>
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

                        {hasEventsLink && (
                            <button onClick={() => handleCheckPacketEvents(pkt)} className="btn-secondary">View included events</button>
                        )}
                    </div>
                    );
                })}
            </div>
        )}
        </div>

        
    );

}


export default GuestDashboard;