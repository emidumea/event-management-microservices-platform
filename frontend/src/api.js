import axios from 'axios';

export const authApi = axios.create({
    baseURL: 'http://localhost:8080',
});

export const clientApi = axios.create({
    baseURL: 'http://localhost:8001/api/client-manager',
});

export const eventApi = axios.create({
    baseURL: 'http://localhost:8000/api/event-manager',
});

const addTokenInterceptor = (instance) => {
    instance.interceptors.request.use((config) => {
        const token = localStorage.getItem('token');
        if (token)
        {
            config.headers['Authorization'] = `Bearer ${token}`;
        }
        return config;
    });
}

addTokenInterceptor(clientApi);
addTokenInterceptor(eventApi);

