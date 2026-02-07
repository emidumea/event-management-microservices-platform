import { useState } from 'react';
import { authApi } from './api';
import { useNavigate, Link } from 'react-router-dom';
import './App.css';

function Login() {
    const [username, setUsername] = useState('');
    const [password, setPassword] = useState('');
    const [error, setError] = useState('');
    const navigate = useNavigate();

    const handleLogin = async (e) => {
        e.preventDefault();
        try 
        {
            const response = await authApi.post('/login', { username, password });
            localStorage.setItem('token', response.data.token);
            navigate('/dashboard');

        }
        catch (err)
        {
            console.error("Login error:", err);
            setError(err.response?.data?.message || 'Login failed. Check your credentials and try again.');
        }
    };

    return (
        <div className="auth-container">
            <h2 className="auth-title">Login</h2>

            {error && <div className="auth-error">{error}</div>}

            <form onSubmit={handleLogin}>
                <div className="form-group">
                    <label className="form-label">Username:</label>
                    <input type="text" value={username} onChange={(e) => setUsername(e.target.value)} className="form-input" required />
                </div>

                <div className="form-group">
                    <label className="form-label">Password:</label>
                    <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} className="form-input" required />
                </div>
                <button type="submit" className="btn-primary">Login</button>
            </form>

            <div className="auth-links">
                <p>You don't have an account? <Link to="/register">Register here</Link></p>
                <p><Link to="/guest">Continue as Guest</Link></p>
            </div>
        </div>
    );
}

export default Login;