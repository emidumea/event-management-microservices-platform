import { useEffect, useState } from 'react';
import { clientApi } from './api';
import { useNavigate } from 'react-router-dom';
import { getLink, cleanHateoasUrl } from './utils';
import './App.css';

function UserProfile() {
    const [profile, setProfile] = useState(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState('');
    const [isEditing, setIsEditing] = useState(false);
    const [editData, setEditData] = useState({ nume: '', prenume: '' });
    const navigate = useNavigate();

    useEffect(() => {
        fetchProfile();
    }, []);

    const fetchProfile = async () => {
        try {
            const response = await clientApi.get('/profile/me');
            setProfile(response.data);
            setEditData({
                nume: response.data.nume,
                prenume: response.data.prenume
            });
        }
        catch (err) {
            console.error("Error fetching profile:", err);
            if (err.response && err.response.status === 404) 
            {
                setError('Failed to load profile. You might not have a profile yet. Please create one in the Dashboard.');
            }
            else
            {
                setError('An error occurred while fetching the profile.');
            }
        }
        finally {
            setLoading(false);
        }
    };

    const handleEditToggle = () => {
        setIsEditing(!isEditing);
        if (isEditing && profile) {
            setEditData({
                nume: profile.nume,
                prenume: profile.prenume
            });
        }
    };

    const handleSave = async (e) => {
        e.preventDefault();
        try {
            const editHref = getLink(profile._links, 'edit');
            const selfHref = getLink(profile._links, 'self');
            
            const targetHref = editHref || selfHref;

            if (!targetHref) {
                alert("Cannot update profile (HATEOAS link missing).");
                return;
            }

            const relativeUrl = cleanHateoasUrl(targetHref, '/api/client-manager');
            
            await clientApi.put(relativeUrl, editData);
            
            alert("Profile updated successfully!");
            setIsEditing(false);
            fetchProfile();
        } 
        catch(err) {
            console.error("Update error:", err);
            alert("Failed to update profile: " + (err.response?.data?.detail || err.message));
        }
    }
    if (loading) return <div style={{textAlign: 'center', marginTop:'20px'}}>Loading...</div>;

    return (
        <div className="dashboard-container">
            <div className="dashboard-header">
                <h1 className='header-title'>My data</h1>
                <button className="btn-secondary" onClick={() => navigate('/dashboard')}>Back to Dashboard</button>
            </div>

            <div className="auth-container">
                {error ? (
                    <div className="auth-error">{error}</div>
                ) : (
                <div>
                    <div>
                        <div className="dashboard-header">
                             <h2 className="">Profile Details</h2>
                             <button className="btn-secondary" onClick={handleEditToggle}>
                                 {isEditing ? 'Cancel' : 'Edit Profile'}
                             </button>
                        </div>
                    </div>

                    {!isEditing ? (
                    <>
                        <div className="form-group">
                            <label className="form-label">Email (Read-only):</label>
                            <div className="form-input" style={{ backgroundColor: '#f9f9f9' }}>{profile.email}</div>
                        </div>
                        <div className="form-group">
                            <label className="form-label">Name:</label>
                            <div className="form-input">{profile.nume}</div>
                        </div>
                        <div className="form-group">
                            <label className="form-label">Surname:</label>
                            <div className="form-input">{profile.prenume}</div>
                        </div>
                    </>
                    ) : (
                        <form onSubmit={handleSave}>
                                <div className="form-group">
                                    <label className="form-label">Email (Cannot be changed):</label>
                                    <input type="text" className="form-input" value={profile.email} disabled style={{backgroundColor:'#e9ecef'}} />
                                </div>
                                <div className="form-group">
                                    <label className="form-label">Name:</label>
                                    <input type="text" className="form-input" value={editData.nume} onChange={(e) => setEditData({...editData, nume: e.target.value})} required minLength={2}/>
                                </div>
                                <div className="form-group">
                                    <label className="form-label">Surname:</label>
                                    <input type="text" className="form-input" value={editData.prenume} onChange={(e) => setEditData({...editData, prenume: e.target.value})} required minLength={2}/>
                                </div>
                                <button type="submit" className="btn-success">Save Changes</button>
                        </form>
                    )}
                </div>
            )}
            </div>
        </div>

        
    );
}

export default UserProfile;