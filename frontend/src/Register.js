import { useState } from 'react';
import { authApi } from './api';
import { useNavigate, Link } from 'react-router-dom';
import './App.css';

function Register() {
    const [formData, setFormData] = useState({
        username: '',
        password: '',
        email: '',
        role: 'client'
    });
    const [error, setError] = useState('');
    const [success, setSuccess] = useState('');
    const navigate = useNavigate();

    const handleChange = (e) => {
        setFormData({ ...formData, [e.target.name]: e.target.value });
    }

    const handleRegister = async (e) => {
        e.preventDefault();
        setError('');
        setSuccess('');

        try 
        {
            await authApi.post('/register', formData);
            setSuccess('Registration succesful! Redirecting to login...');
            setTimeout(() => navigate('/login'), 2000);
        }
        catch (err)
        {
            console.error("Registration error:", err);
            setError(err.response?.data?.detail || 'Registration failed. Please try again.');
        }
    }

    return (
        <div className="auth-container">
            <h2 className="auth-title">Register</h2>

            {error && <div className="auth-error">{error}</div>}
            {success && <div className="auth-success">{success}</div>}

            <form onSubmit={handleRegister}>
                <div className="form-group">
                    <label className="form-label">Username:</label>
                    <input name="username" type="text" onChange={handleChange} className="form-input" required />
                </div>

                <div className="form-group">
                    <label className="form-label">Email:</label>
                    <input name="email" type="email" onChange={handleChange} className="form-input" required />
                </div>

                <div className="form-group">
                    <label className="form-label">Password:</label>
                    <input name="password" type="password" onChange={handleChange} className="form-input" required />
                </div>

                <div className="form-group">
                    <label className="form-label">Role:</label>
                    <select name="role" onChange={handleChange} className="form-select">
                        <option value="client">Client</option>
                        <option value="Owner">Owner</option>
                    </select>
                </div>

                <button type="submit" className="btn-primary">Create account</button>
            </form>

            <div className="auth-links">
                <p>You already have an account? <Link to="/login">Log in here</Link></p>
                <p><Link to="/guest">Continue as Guest</Link></p>
            </div>
        </div>
    );
}

export default Register;